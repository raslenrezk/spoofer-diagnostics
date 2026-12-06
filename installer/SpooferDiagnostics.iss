#define AppName "Spoofer Diagnostics"
#define AppVersion "0.6.0"
#define AppExeName "SpooferDiagnostics.exe"

[Setup]
AppId={{D28A5B16-3F91-4E68-9B73-4D9F6C1E2A80}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Spoofer Diagnostics
DefaultDirName={localappdata}\Programs\SpooferDiagnostics
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
OutputDir=..\dist
OutputBaseFilename=SpooferDiagnostics-Setup-{#AppVersion}
SetupIconFile=
UninstallDisplayIcon={app}\{#AppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
VersionInfoVersion=0.6.0.0
VersionInfoCompany=Spoofer Diagnostics
VersionInfoDescription=Read-only Windows hardware inventory and system diagnostics
VersionInfoProductName={#AppName}
VersionInfoProductVersion={#AppVersion}

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "..\dist\{#AppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch {#AppName}"; Flags: postinstall nowait skipifsilent
