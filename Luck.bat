@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
title Luck Assistant
if /i "%~1"=="--start" goto start
if /i "%~1"=="--diagnostico" goto diagnostico

:menu
echo.
echo   LUCK ASSISTENTE
echo   1. Abrir assistente
echo   2. Instalar ou atualizar componentes principais
echo   3. Instalar reconhecimento de voz offline
echo   4. Preparar IA local com Ollama
echo   5. Diagnostico
echo   6. Sair
choice /c 123456 /n /m "Escolha uma opcao: "
if errorlevel 6 exit /b 0
if errorlevel 5 goto diagnostico
if errorlevel 4 goto ollama
if errorlevel 3 goto voz
if errorlevel 2 goto instalar
goto start

:ambiente
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import sys; raise SystemExit(sys.version_info < (3,11))" >nul 2>nul
  if not errorlevel 1 exit /b 0
  echo O ambiente .venv existente esta invalido. Consulte o diagnostico; seus arquivos foram preservados.
  exit /b 1
)
set "LUCK_PY="
for %%V in (3.11 3.12 3.13 3.14) do call :probe %%V
if defined LUCK_PY goto criar
python -c "import sys; raise SystemExit(sys.version_info < (3,11))" >nul 2>nul
if errorlevel 1 (
  echo Instale Python 3.11 ou superior em https://www.python.org/downloads/
  exit /b 1
)
python -m venv .venv
exit /b %errorlevel%
:probe
if defined LUCK_PY exit /b 0
py -%1 -c "import sys" >nul 2>nul
if not errorlevel 1 set "LUCK_PY=-%1"
exit /b 0
:criar
py %LUCK_PY% -m venv .venv
exit /b %errorlevel%

:instalar
call :ambiente
if errorlevel 1 goto erro
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto erro
echo Componentes principais instalados.
goto start

:start
if not exist ".venv\Scripts\python.exe" goto instalar
".venv\Scripts\python.exe" -c "import ddgs, win32com.client" >nul 2>nul
if errorlevel 1 goto instalar
".venv\Scripts\python.exe" -m luck.launcher
if errorlevel 1 goto erro
exit /b 0

:voz
call :ambiente
if errorlevel 1 goto erro
".venv\Scripts\python.exe" -m pip install -r requirements.txt -r requirements-voice.txt
if errorlevel 1 goto erro
echo Preparando o modelo Whisper base. O primeiro download pode demorar.
".venv\Scripts\python.exe" -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8')"
if errorlevel 1 goto erro
echo Voz offline pronta. Selecione Whisper e modelo Base nas configuracoes.
pause
goto menu

:ollama
set "LUCK_OLLAMA="
for /f "delims=" %%O in ('where ollama 2^>nul') do set "LUCK_OLLAMA=%%O"
if not defined LUCK_OLLAMA if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" set "LUCK_OLLAMA=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
if defined LUCK_OLLAMA goto modelo
where winget >nul 2>nul
if errorlevel 1 (
  echo Instale Ollama em https://ollama.com/download e volte a esta opcao.
  goto erro
)
winget install -e --id Ollama.Ollama --accept-source-agreements --accept-package-agreements
if errorlevel 1 goto erro
set "LUCK_OLLAMA=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
if not exist "%LUCK_OLLAMA%" (
  echo Reabra este arquivo apos a instalacao para atualizar o PATH.
  goto erro
)
:modelo
echo Preparando o servico e baixando llama3.2:3b. Sao necessarios varios GB.
powershell -NoProfile -Command "try { Invoke-RestMethod http://127.0.0.1:11434/api/tags -TimeoutSec 2 | Out-Null } catch { Start-Process -FilePath $env:LUCK_OLLAMA -ArgumentList 'serve' -WindowStyle Hidden }; for ($luckAttempt=0; $luckAttempt -lt 30; $luckAttempt++) { try { Invoke-RestMethod http://127.0.0.1:11434/api/tags -TimeoutSec 1 | Out-Null; exit 0 } catch { Start-Sleep -Milliseconds 500 } }; exit 1"
if errorlevel 1 goto erro
"%LUCK_OLLAMA%" pull llama3.2:3b
if errorlevel 1 goto erro
echo IA local preparada.
pause
goto menu

:diagnostico
call :ambiente
if errorlevel 1 goto erro
".venv\Scripts\python.exe" -m luck.launcher --diagnostico
if errorlevel 1 goto erro
pause
exit /b 0

:erro
echo.
echo Nao foi possivel concluir. Consulte a mensagem acima e os logs na pasta data.
pause
exit /b 1
