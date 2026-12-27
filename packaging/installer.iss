; Inno Setup script. Compile after PyInstaller: ISCC packaging/installer.iss  ->  dist\TapoControl-Setup.exe
[Setup]
AppName=TapoControl
AppVersion=0.3.0
DefaultDirName={autopf}\TapoControl
DefaultGroupName=TapoControl
PrivilegesRequired=lowest
OutputDir=../dist
OutputBaseFilename=TapoControl-Setup
Compression=lzma
SolidCompression=yes
; Closing the window only hides it to the tray, so an upgrade has to force it.
CloseApplications=force
UninstallDisplayIcon={app}\TapoControl.exe
SetupIconFile=TapoControl.ico

[Tasks]
Name: "startup"; Description: "Start with Windows, minimized to the tray"
Name: "desktopicon"; Description: "Create a desktop shortcut"

[InstallDelete]
; Files of an older version would stay beside the new ones.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "../dist\TapoControl\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\TapoControl"; Filename: "{app}\TapoControl.exe"
Name: "{autodesktop}\TapoControl"; Filename: "{app}\TapoControl.exe"; Tasks: desktopicon

[Registry]
; Same value as src/core/autostart.py. Also replaces an entry that points to an old folder.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "TapoControl"; ValueData: """{app}\TapoControl.exe"" --minimized"; Flags: uninsdeletevalue; Tasks: startup

[Run]
Filename: "{app}\TapoControl.exe"; Description: "Launch TapoControl"; Flags: nowait postinstall skipifsilent
