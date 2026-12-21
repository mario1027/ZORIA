; ZORIA Dashboard — Inno Setup Installer
; =========================================
; Lo compila build.ps1, que pasa la version con /DMyAppVersion
; Requiere Inno Setup 6+ (https://jrsoftware.org/isinfo.php)

#define MyAppName "ZORIA Dashboard"
#ifndef MyAppVersion
  #error Compilar con build.ps1
#endif
#define MyAppPublisher "ZORIA Project"
#define MyAppURL "https://github.com/mario1027/ZORIA"
#define MyAppExeName "ZORIA.Launcher.exe"

[Setup]
AppId={{B8F4A5D2-3C9E-4A1B-8F6D-7E2C9A1B4D5F}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=..\dist
OutputBaseFilename=ZORIA-Setup-v{#MyAppVersion}
Compression=lzma2/ultra
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=commandline dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupIconFile=assets\icon.ico

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el escritorio"; GroupDescription: "Accesos directos:"; Flags: checkedonce
Name: "autostart"; Description: "Iniciar ZORIA automáticamente al iniciar sesión"; GroupDescription: "Opciones adicionales:"; Flags: unchecked

[InstallDelete]
; Restos del servidor anterior. No borrar ZORIA.Server entera: la 1.0.0 podia guardar
; ahi data\*.csv
Type: filesandordirs; Name: "{app}\ZORIA.Server\_internal"

[Files]
; Lanzador C#
Source: "..\dist\ZORIA.Launcher.exe"; DestDir: "{app}"; Flags: ignoreversion

; Servidor Python — COLLECT folder (one-folder bundle)
Source: "..\dist\ZORIA.Server\*"; DestDir: "{app}\ZORIA.Server"; Flags: ignoreversion recursesubdirs createallsubdirs

; Icono
Source: "assets\icon.ico"; DestDir: "{app}\assets"; Flags: ignoreversion

; Documentación
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\CHANGELOG.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\assets\icon.ico"
Name: "{group}\Desinstalar {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon; IconFilename: "{app}\assets\icon.ico"
Name: "{autostartup}\ZORIA Dashboard"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: autostart; IconFilename: "{app}\assets\icon.ico"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Iniciar {#MyAppName} ahora"; Flags: postinstall nowait skipifsilent shellexec

[UninstallRun]
; Detener el proceso del launcher antes de desinstalar
Filename: "taskkill"; Parameters: "/f /im ZORIA.Launcher.exe"; Flags: runhidden; RunOnceId: "StopLauncher"
Filename: "taskkill"; Parameters: "/f /im ZORIA.Server.exe"; Flags: runhidden; RunOnceId: "StopServer"

[Code]
// Cerrar ZORIA antes de actualizar: los .exe en uso no se pueden reemplazar
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  Exec('taskkill', '/f /im ZORIA.Launcher.exe', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Exec('taskkill', '/f /im ZORIA.Server.exe', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Result := '';
end;
