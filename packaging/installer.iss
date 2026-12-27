; Inno Setup script. Compile after PyInstaller: ISCC packaging/installer.iss  ->  dist\TapoControl-Setup.exe
[Setup]
; Never change AppId: Setup finds an installed copy by it.
AppId=TapoControl
AppName=TapoControl
AppVersion=0.1.2
; Setup itself runs in 32-bit mode like every earlier version, so {autopf} would be the x86 folder for all users.
DefaultDirName={code:DefaultFolder}
DefaultGroupName=TapoControl
; Asked at the first install and when the app is moved.
DisableDirPage=no
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
; Windows 10 1809, the oldest that Qt 6 supports.
MinVersion=10.0.17763
ArchitecturesAllowed=x64compatible
OutputDir=../dist
OutputBaseFilename=TapoControl-Setup
Compression=lzma
SolidCompression=yes
; Closing the window only hides it to the tray, so an upgrade has to force it.
CloseApplications=force
UninstallDisplayIcon={app}\TapoControl.exe
SetupIconFile=TapoControl.ico

#include "installer_existing.iss"

[Tasks]
Name: "startup"; Description: "Start with Windows for my account, minimized to the tray"
Name: "desktopicon"; Description: "Create a desktop shortcut"

[InstallDelete]
; Files of an older version would stay beside the new ones.
Type: filesandordirs; Name: "{app}\_internal"
; One that is not wanted any more would point to the old folder.
Type: files; Name: "{autodesktop}\TapoControl.lnk"; Check: IsMoving

[Files]
Source: "../dist\TapoControl\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\TapoControl"; Filename: "{app}\TapoControl.exe"
Name: "{autodesktop}\TapoControl"; Filename: "{app}\TapoControl.exe"; Tasks: desktopicon

[Run]
; Same value as src/core/autostart.py. As the user who started Setup, also when an administrator approved it.
Filename: "{sys}\reg.exe"; Parameters: "add HKCU\Software\Microsoft\Windows\CurrentVersion\Run /v TapoControl /t REG_SZ /d ""\""{app}\TapoControl.exe\"" --minimized"" /f"; Flags: runhidden runasoriginaluser; Tasks: startup
Filename: "{app}\TapoControl.exe"; Description: "Launch TapoControl"; Flags: nowait postinstall skipifsilent

[Code]
function DefaultFolder(Param: String): String;
begin
  if IsAdminInstallMode then
    Result := ExpandConstant('{commonpf64}\TapoControl')
  else
    Result := ExpandConstant('{userpf}\TapoControl');
end;

function InitializeSetup: Boolean;
begin
  Result := IsOnlySetup and ContinueWithExisting;
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := (PageID = wpSelectDir) and KeepsFolder;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Problem: String;
begin
  Result := True;
  if (CurPageID <> wpSelectDir) or WizardSilent then
    exit;
  Problem := PlaceProblem(WizardDirValue);
  Result := Problem = '';
  if not Result then
    MsgBox(Problem, mbError, MB_OK);
end;

{ Windows closes only programs in the new folder by itself. }
procedure RegisterExtraCloseApplicationsResources;
begin
  if Moving then
    RegisterExtraCloseApplicationsResource(False, AddBackslash(Existing.Folder) + 'TapoControl.exe');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := PlaceProblem(ExpandConstant('{app}'));
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    RemoveOldCopy(['TapoControl.exe']);
end;

{ Each user has an own entry; without administrator rights only the own one can be removed. }
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Users: TArrayOfString;
  Index: Integer;
begin
  if (CurUninstallStep = usUninstall) and RegGetSubkeyNames(HKEY_USERS, '', Users) then
    for Index := 0 to GetArrayLength(Users) - 1 do
      RegDeleteValue(HKEY_USERS, Users[Index] + '\Software\Microsoft\Windows\CurrentVersion\Run', 'TapoControl');
end;
