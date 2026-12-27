[Code]
{ Finds a copy that is already installed and asks what to do with it. Shared by copy: AcerFanController, AsusFanController, TapoControl.
  Include after [Setup]. AppId, AppName and AppVersion come from there. }

type
  TInstalledCopy = record
    Found: Boolean;
    Version, Folder, Uninstaller: String;
  end;

const
  AnswerInstall = 101;
  AnswerMove = 102;
  AnswerUninstall = 103;

var
  Existing: TInstalledCopy;
  Moving: Boolean;  { the user chose to put the installed copy in another folder }

function ReadCopy(const RootKey: Integer; var Copy: TInstalledCopy): Boolean;
var
  Key: String;
begin
  Key := 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#SetupSetting("AppId")}_is1';
  Result := RegQueryStringValue(RootKey, Key, 'UninstallString', Copy.Uninstaller) and
    RegQueryStringValue(RootKey, Key, 'Inno Setup: App Path', Copy.Folder);
  if Result then
  begin
    Copy.Found := True;
    Copy.Uninstaller := RemoveQuotes(Copy.Uninstaller);
    if not RegQueryStringValue(RootKey, Key, 'DisplayVersion', Copy.Version) then
      Copy.Version := '0';
  end;
end;

function FindCopy(const ForAllUsers: Boolean; var Copy: TInstalledCopy): Boolean;
begin
  if ForAllUsers then
    Result := ReadCopy(HKLM64, Copy) or ReadCopy(HKLM32, Copy)
  else
    Result := ReadCopy(HKCU, Copy);
end;

{ Below 0 when the installed copy is older than this Setup, 0 when it is the same. }
function InstalledAgainstSetup: Integer;
var
  Installed, Ours: Int64;
begin
  if not StrToVersion(Existing.Version, Installed) then
    Installed := 0;
  StrToVersion('{#SetupSetting("AppVersion")}', Ours);
  Result := ComparePackedVersion(Installed, Ours);
end;

procedure UninstallExisting;
var
  ExitCode: Integer;
begin
  if not Exec(Existing.Uninstaller, '', '', SW_SHOWNORMAL, ewWaitUntilTerminated, ExitCode) then
    MsgBox('The uninstaller could not be started. Start Setup again and choose the first option, then uninstall.', mbError, MB_OK);
end;

{ Adds a choice below the others. }
procedure AddChoice(const Form: TSetupForm; var Top: Integer; const Text, Hint: String; const Answer: Integer);
var
  Button: TNewButton;
begin
  Button := TNewButton.Create(Form);
  Button.Parent := Form;
  Button.Style := bsCommandLink;
  Button.SetBounds(ScaleX(12), Top, Form.ClientWidth - ScaleX(24), ScaleY(56));
  Button.Caption := Text;
  Button.CommandLinkHint := Hint;
  Button.ModalResult := Answer;
  Top := Top + Button.Height + ScaleY(4);
end;

{ An own window, because a Windows message has room for three buttons only. }
function AskWhatToDo(const Order: Integer): Integer;
var
  Form: TSetupForm;
  Info: TNewStaticText;
  Cancel: TNewButton;
  Top: Integer;
begin
  Form := CreateCustomForm(ScaleX(440), ScaleY(360), False, False);
  try
    Form.Caption := '{#SetupSetting("AppName")} is already installed';
    Info := TNewStaticText.Create(Form);
    Info.Parent := Form;
    Info.AutoSize := False;
    Info.WordWrap := True;
    Info.SetBounds(ScaleX(16), ScaleY(14), Form.ClientWidth - ScaleX(32), ScaleY(20));
    Info.Caption := 'Installed: version ' + Existing.Version + ' in ' + Existing.Folder + #13#10 +
      'This Setup: version {#SetupSetting("AppVersion")}';
    if Order > 0 then
      Info.Caption := Info.Caption + #13#10 + 'The installed version is newer than this Setup.';
    Info.AdjustHeight;
    Top := Info.Top + Info.Height + ScaleY(12);

    if Order < 0 then
    begin
      AddChoice(Form, Top, 'Update', 'Install the new version. Your settings are kept.', AnswerInstall);
      AddChoice(Form, Top, 'Update and move', 'Install the new version in another folder.', AnswerMove);
    end
    else if Order = 0 then
    begin
      AddChoice(Form, Top, 'Repair', 'Install the same version again. Your settings are kept.', AnswerInstall);
      AddChoice(Form, Top, 'Move', 'Put the app in another folder or on another drive. Your settings are kept.', AnswerMove);
    end
    else
      AddChoice(Form, Top, 'Replace with the older version', 'Not recommended: it may not read your newer settings.', AnswerInstall);
    AddChoice(Form, Top, 'Uninstall', 'Remove it from this PC.', AnswerUninstall);

    Cancel := TNewButton.Create(Form);
    Cancel.Parent := Form;
    Cancel.Caption := SetupMessage(msgButtonCancel);
    Cancel.SetBounds(Form.ClientWidth - ScaleX(91), Top + ScaleY(8), ScaleX(75), ScaleY(23));
    Cancel.Cancel := True;
    Cancel.ModalResult := mrCancel;
    Form.ClientHeight := Cancel.Top + Cancel.Height + ScaleY(14);
    Result := Form.ShowModal;
  finally
    Form.Free;
  end;
end;

function AskAboutExisting: Boolean;
var
  Order, Answer: Integer;
begin
  Order := InstalledAgainstSetup;
  if WizardSilent then
  begin
    Result := Order <= 0;
    exit;
  end;
  Answer := AskWhatToDo(Order);
  Moving := Answer = AnswerMove;
  Result := Moving or (Answer = AnswerInstall);
  if Answer = AnswerUninstall then
    UninstallExisting;
end;

{ One Setup of ours at a time. The SetupMutex setting comes too late: two of them could ask about the same copy. }
function IsOnlySetup: Boolean;
begin
  Result := not CheckForMutexes('ScutiSetup,Global\ScutiSetup');
  if Result then
  begin
    CreateMutex('ScutiSetup');
    CreateMutex('Global\ScutiSetup');
  end
  else
    SuppressibleMsgBox('Another Setup is already running. Finish or close it, then start this one again.', mbError, MB_OK, IDOK);
end;

{ False ends Setup: nothing to install, or the user chose something else. }
function ContinueWithExisting: Boolean;
var
  Other: TInstalledCopy;
  Owner: String;
begin
  Result := True;
  if FindCopy(IsAdminInstallMode, Existing) then
    Result := AskAboutExisting
  else if FindCopy(not IsAdminInstallMode, Other) then
  begin
    { Setup cannot change its rights any more, and two copies would share one set of settings. }
    if IsAdminInstallMode then
      Owner := 'only for your account'
    else
      Owner := 'for all users';
    SuppressibleMsgBox('{#SetupSetting("AppName")} ' + Other.Version + ' is already installed ' + Owner + '.' + #13#10#13#10 +
      'Start Setup again and make the same choice to update, repair or uninstall it.', mbError, MB_OK, IDOK);
    Result := False;
  end;
end;

{ -- folder -- }

{ For Check: in the sections. }
function IsMoving: Boolean;
begin
  Result := Moving;
end;

function KeepsFolder: Boolean;
begin
  Result := Existing.Found and not Moving;
end;

{ Empty when the folder fits the answer. }
function PlaceProblem(const NewFolder: String): String;
var
  Old, New: String;
begin
  Result := '';
  if not Existing.Found then
    exit;
  Old := AddBackslash(Lowercase(Existing.Folder));
  New := AddBackslash(Lowercase(NewFolder));
  if Moving then
  begin
    if Pos(Old, New) = 1 then
      Result := 'The app is in this folder now. Choose a folder outside ' + Existing.Folder + '.';
  end
  else if Old <> New then
    Result := '{#SetupSetting("AppName")} is installed in ' + Existing.Folder + '. To use another folder, start Setup again and choose to move it.';
end;

{ After the new copy is in place. Names what Setup installs, so files of the user in the same folder stay. }
procedure RemoveOldCopy(const Programs: array of String);
var
  Base, NewApp, Entry: String;
  Users: TArrayOfString;
  Index: Integer;
  Clean: Boolean;
begin
  if not Moving then
    exit;
  Base := AddBackslash(Existing.Folder);
  Clean := DelTree(Base + '_internal', True, True, True) or not DirExists(Base + '_internal');
  for Index := 0 to GetArrayLength(Programs) - 1 do
    Clean := (DeleteFile(Base + Programs[Index]) or not FileExists(Base + Programs[Index])) and Clean;
  DeleteFile(Existing.Uninstaller);
  DeleteFile(ChangeFileExt(Existing.Uninstaller, '.dat'));
  DeleteFile(ChangeFileExt(Existing.Uninstaller, '.msg'));
  RemoveDir(Existing.Folder);
  if not Clean then
    SuppressibleMsgBox('The app was moved, but some old files are still in use. Restart Windows, then delete ' +
      Existing.Folder + '.', mbInformation, MB_OK, IDOK);

  { Start with Windows of every user who is signed in; others turn it on again in the app. }
  NewApp := ExpandConstant('{app}\') + Programs[0];
  if RegGetSubkeyNames(HKEY_USERS, '', Users) then
    for Index := 0 to GetArrayLength(Users) - 1 do
      if RegQueryStringValue(HKEY_USERS, Users[Index] + '\Software\Microsoft\Windows\CurrentVersion\Run', ChangeFileExt(Programs[0], ''), Entry) and
        (Pos(Lowercase(Base), Lowercase(Entry)) > 0) then
        RegWriteStringValue(HKEY_USERS, Users[Index] + '\Software\Microsoft\Windows\CurrentVersion\Run', ChangeFileExt(Programs[0], ''),
          '"' + NewApp + '" --minimized');
end;
