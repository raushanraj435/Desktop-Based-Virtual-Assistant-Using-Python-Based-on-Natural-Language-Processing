; Inno Setup script - open in Inno Setup and press Compile (after build_app.ps1)
[Setup]
AppName=JARVIS Assistant
AppVersion=1.0
AppPublisher=Sanvi
DefaultDirName={autopf}\JARVIS
DefaultGroupName=JARVIS
OutputDir=Output
OutputBaseFilename=JARVIS_Setup
PrivilegesRequired=lowest
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "dist\JARVIS\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\JARVIS"; Filename: "{app}\JARVIS.exe"
Name: "{autodesktop}\JARVIS"; Filename: "{app}\JARVIS.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\JARVIS.exe"; Description: "Start JARVIS now"; Flags: nowait postinstall skipifsilent
