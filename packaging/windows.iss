#ifndef Version
  #define Version "1.2.0"
#endif
#ifndef Repository
  #define Repository ""
#endif
#ifndef BundleDir
  #define BundleDir "..\dist\Luck"
#endif
#ifdef VoiceBuild
  #define BuildSuffix "-voice"
#else
  #define BuildSuffix ""
#endif
#define AppName "Luck Assistant"

[Setup]
AppId={{4C01C03E-3472-4C62-AF63-3F3DFCD72591}
AppName={#AppName}
AppVersion={#Version}
AppPublisher=INformigados
VersionInfoVersion={#Version}
VersionInfoProductName={#AppName}
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
UninstallDisplayIcon={app}\LuckDesktop.exe
SetupIconFile=luck.ico
UninstallDisplayName={#AppName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
UsePreviousGroup=no
CloseApplications=yes
RestartApplications=no
ShowLanguageDialog=yes
LanguageDetectionMethod=none
OutputDir=..\dist
OutputBaseFilename=Luck-Setup-{#Version}-windows-x64{#BuildSuffix}
Compression=lzma2
SolidCompression=yes

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[CustomMessages]
en.LaunchLuck=Open {#AppName}
ptbr.LaunchLuck=Abrir {#AppName}
es.LaunchLuck=Abrir {#AppName}
en.CloseLuck=Close {#AppName} before continuing.
ptbr.CloseLuck=Feche o {#AppName} antes de continuar.
es.CloseLuck=Cierra {#AppName} antes de continuar.

[Files]
Source: "{#BundleDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion

[InstallDelete]
Type: files; Name: "{userdesktop}\Luck Assistente.lnk"; Check: IsLegacyUpgrade
Type: files; Name: "{userprograms}\Luck Assistente\Luck Assistente.lnk"; Check: IsLegacyUpgrade
Type: dirifempty; Name: "{userprograms}\Luck Assistente"; Check: IsLegacyUpgrade

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\LuckDesktop.exe"; WorkingDir: "{app}"; AppUserModelID: "Luck.Assistente.Desktop"
Name: "{group}\{#AppName} (tray)"; Filename: "{app}\LuckDesktop.exe"; Parameters: "--tray"; WorkingDir: "{app}"; AppUserModelID: "Luck.Assistente.Desktop"
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\LuckDesktop.exe"; WorkingDir: "{app}"; AppUserModelID: "Luck.Assistente.Desktop"

[INI]
Filename: "{app}\update-channel.ini"; Section: "updates"; Key: "repository"; String: "{#Repository}"; Flags: uninsdeleteentry uninsdeletesectionifempty

[Run]
Filename: "{app}\LuckDesktop.exe"; Description: "{cm:LaunchLuck}"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{app}\Luck.exe"; Parameters: "--parar"; Flags: runhidden; RunOnceId: "StopLuck"

[Code]
function IsLegacyUpgrade: Boolean;
var
  DisplayName: String;
begin
  Result := RegQueryStringValue(HKCU64,
    'Software\Microsoft\Windows\CurrentVersion\Uninstall\{4C01C03E-3472-4C62-AF63-3F3DFCD72591}_is1',
    'DisplayName', DisplayName) and (DisplayName = 'Luck Assistente');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Executable: String;
  ExitCode: Integer;
begin
  Result := '';
  Executable := ExpandConstant('{app}\Luck.exe');
  if FileExists(Executable) then
    if not Exec(Executable, '--parar', '', SW_HIDE, ewWaitUntilTerminated, ExitCode) or (ExitCode <> 0) then
      Result := CustomMessage('CloseLuck');
end;
