#define MyAppName "AFTERGLOW FM"
#define MyAppVersion "1.0.5"
#define MyAppPublisher "AFTERGLOW"
#define MyAppExeName "AFTERGLOW FM.exe"

[Setup]
AppId={{F68204C4-9289-4290-82C1-234A9754BE47}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\AFTERGLOW FM
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
OutputDir=..\installer-output
OutputBaseFilename=AFTERGLOW-FM-Setup-1.0.5
SetupIconFile=..\assets\afterglow.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
SetupLogging=yes
Uninstallable=yes
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
; Install the launcher explicitly in the application root. This is separate
; from PyInstaller 6's _internal runtime folder.
Source: "..\dist\AFTERGLOW FM\AFTERGLOW FM.exe"; DestDir: "{app}"; Flags: ignoreversion
; Copy Python, Qt, SciPy, NumPy, PyAV and all other collected runtime files.
Source: "..\dist\AFTERGLOW FM\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch AFTERGLOW FM"; Flags: postinstall nowait skipifsilent
