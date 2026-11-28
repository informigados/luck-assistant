"""Optional Windows notification-area entry and foreground shortcut."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import logging
import sqlite3
import sys
import time
from uuid import uuid4

from . import APP_NAME
from .config import ROOT_DIR
from .reminders import dispatch_due_notifications


def run_tray(window, closed) -> None:
    import win32api
    import win32con
    import win32gui

    callback = win32con.WM_APP + 1
    user32 = ctypes.windll.user32
    user32.RegisterHotKey.argtypes = (wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT)
    user32.UnregisterHotKey.argtypes = (wintypes.HWND, ctypes.c_int)
    user32.SetTimer.argtypes = (wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p)
    user32.SetTimer.restype = ctypes.c_size_t
    user32.KillTimer.argtypes = (wintypes.HWND, ctypes.c_size_t)
    instance = win32api.GetModuleHandle(None)
    icons = []
    registered = False
    added = False
    hwnd = None
    timer_id = 0
    next_alert = 0.0

    def show():
        # A visible window can be closed immediately. Give WebView2 time to
        # initialize while still hidden so that closing won't abort its startup.
        window.events.loaded.wait(3)
        if not closed.is_set():
            window.show()
            window.restore()

    def notification():
        return hwnd, 1, win32gui.NIF_MESSAGE | win32gui.NIF_ICON | win32gui.NIF_TIP, callback, icon, APP_NAME

    def show_alert(count):
        # Keep reminder text out of notification previews and the lock screen.
        win32gui.Shell_NotifyIcon(win32gui.NIM_MODIFY, (
            hwnd, 1, win32gui.NIF_INFO, callback, icon, APP_NAME,
            f"{count} reminder(s) due. Open Luck to view them.", 0, APP_NAME,
            win32gui.NIIF_INFO | 0x80,  # NIIF_RESPECT_QUIET_TIME
        ))

    taskbar_created = win32gui.RegisterWindowMessage("TaskbarCreated")

    def handle_message(handle, message, wparam, lparam):
        nonlocal next_alert
        if message == taskbar_created and added:
            win32gui.Shell_NotifyIcon(win32gui.NIM_ADD, notification())
        elif message == win32con.WM_HOTKEY or (message == callback and lparam in (win32con.WM_LBUTTONUP, win32con.WM_USER + 5)):
            show()
        elif message == callback and lparam == win32con.WM_RBUTTONUP:
            menu = win32gui.CreatePopupMenu()
            try:
                win32gui.AppendMenu(menu, win32con.MF_STRING, 1, "Open Luck Assistant")
                win32gui.AppendMenu(menu, win32con.MF_STRING, 3, "Hide window")
                win32gui.AppendMenu(menu, win32con.MF_STRING, 2, "Close window and tray")
                x, y = win32gui.GetCursorPos()
                try:
                    win32gui.SetForegroundWindow(handle)
                except win32gui.error:
                    pass
                selected = win32gui.TrackPopupMenu(menu, win32con.TPM_RETURNCMD | win32con.TPM_RIGHTBUTTON,
                                                 x, y, 0, handle, None)
                if selected == 1:
                    show()
                elif selected == 2:
                    window.events.loaded.wait(3)
                    window.destroy()
                elif selected == 3 and not closed.is_set():
                    window.hide()
                win32gui.PostMessage(handle, win32con.WM_NULL, 0, 0)
            finally:
                win32gui.DestroyMenu(menu)
        elif message == win32con.WM_TIMER:
            if closed.is_set():
                win32gui.PostQuitMessage(0)
            elif time.monotonic() >= next_alert:
                next_alert = time.monotonic() + 10
                try:
                    dispatch_due_notifications(show_alert)
                except (OSError, sqlite3.Error, win32gui.error):
                    logging.getLogger("luck").warning("A notificação de lembretes será reavaliada.", exc_info=True)
        else:
            return win32gui.DefWindowProc(handle, message, wparam, lparam)
        return 0

    registration = win32gui.WNDCLASS()
    registration.hInstance = instance
    registration.lpszClassName = f"LuckTray{uuid4().hex}"
    registration.lpfnWndProc = handle_message
    win32gui.RegisterClass(registration)
    try:
        hwnd = win32gui.CreateWindow(registration.lpszClassName, "", 0, 0, 0, 0, 0, 0, 0, instance, None)
        resource = ROOT_DIR / "packaging" / "luck.ico"
        if getattr(sys, "frozen", False):
            large, small = win32gui.ExtractIconEx(sys.executable, 0, 1)
            icons.extend(small + large)
        elif resource.is_file():
            icons.append(win32gui.LoadImage(0, str(resource), win32con.IMAGE_ICON, 16, 16, win32con.LR_LOADFROMFILE))
        icon = icons[0] if icons else win32gui.LoadIcon(0, win32con.IDI_APPLICATION)
        win32gui.Shell_NotifyIcon(win32gui.NIM_ADD, notification())
        added = True
        registered = bool(user32.RegisterHotKey(hwnd, 1, win32con.MOD_CONTROL | win32con.MOD_ALT | 0x4000, ord("L")))
        if not registered:
            logging.getLogger("luck").info("Ctrl+Alt+L is already unavailable.")
        timer_id = user32.SetTimer(hwnd, 1, 500, None)
        if not timer_id:
            raise OSError("Could not start tray monitoring.")
        win32gui.PumpMessages()
    finally:
        if hwnd:
            if timer_id:
                user32.KillTimer(hwnd, timer_id)
            if registered:
                user32.UnregisterHotKey(hwnd, 1)
            if added:
                win32gui.Shell_NotifyIcon(win32gui.NIM_DELETE, notification())
            win32gui.DestroyWindow(hwnd)
        for icon_handle in set(icons):
            win32gui.DestroyIcon(icon_handle)
        win32gui.UnregisterClass(registration.lpszClassName, instance)
