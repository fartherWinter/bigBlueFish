#define BigBlueFishVersion "3.1.0"

[Setup]
AppId={{C4A6FB7F-05CD-4143-90DB-F36EB237C6E1}
AppName=BigBlueFish
AppVersion={#BigBlueFishVersion}
VersionInfoVersion={#BigBlueFishVersion}.0
SetupIconFile=.cache\upstream\assets\icon.ico
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\BigBlueFish
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=dist
OutputBaseFilename=BigBlueFish-Setup
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
RestartApplications=no
UninstallDisplayIcon={app}\BigBlueFish.exe
Uninstallable=not CheckOnly
CreateUninstallRegKey=not CheckOnly

[Languages]
Name: "chinesesimp"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist\BigBlueFish\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "NOTICE.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\BigBlueFish"; Filename: "{app}\BigBlueFish.exe"; Check: not CheckOnly
Name: "{autodesktop}\BigBlueFish"; Filename: "{app}\BigBlueFish.exe"; Tasks: desktopicon; Check: not CheckOnly

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "BigBlueFish"; ValueType: none; Flags: dontcreatekey uninsdeletevalue; Check: not CheckOnly

[Run]
Filename: "{app}\BigBlueFish.exe"; Description: "{cm:LaunchProgram,BigBlueFish}"; Flags: nowait postinstall skipifsilent; Check: not CheckOnly

[Code]
function CheckOnly: Boolean;
begin
  Result := ExpandConstant('{param:CHECKONLY|0}') = '1';
end;

function IsUpgrade: Boolean;
begin
  Result := FileExists(ExpandConstant('{app}\BigBlueFish.exe'));
end;

function ProfileDir: String;
begin
  if CheckOnly then
    Result := ExpandConstant('{app}\test-profile')
  else
    Result := ExpandConstant('{localappdata}\BigBlueFish');
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo,
  MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := MemoDirInfo;
  if MemoTasksInfo <> '' then
    Result := Result + NewLine + NewLine + MemoTasksInfo;
  if IsUpgrade then
    Result := Result + NewLine + NewLine +
      '检测到已安装的深深。请先从托盘退出旧版，无需卸载。' + NewLine +
      '覆盖前将设置、记忆和聊天记录备份至：' + NewLine + Space + ProfileDir + '\backups';
end;

function BackupFile(const Src, Dest: String): Boolean;
begin
  Result := not FileExists(Src) or CopyFile(Src, Dest, True);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Root, Backup, Sessions: String;
  Match: TFindRec;
begin
  Result := '';
  if not IsUpgrade or not DirExists(ProfileDir) then
    Exit;
  Root := ProfileDir + '\';
  Backup := Root + 'backups\before-{#BigBlueFishVersion}-' + GetDateTimeString('yyyymmdd-hhnnss', '-', ':') + '\';
  Sessions := 'sessions\shenshen\';
  Result := '备份失败，尚未覆盖旧版本。请退出深深并检查磁盘空间和目录权限：' + Backup;
  if not ForceDirectories(Backup + Sessions) or
     not BackupFile(Root + 'settings.ini', Backup + 'settings.ini') or
     not BackupFile(Root + 'memory.json', Backup + 'memory.json') then
    Exit;
  if FindFirst(Root + Sessions + '*.json', Match) then begin
    try
      repeat
        if not CopyFile(Root + Sessions + Match.Name, Backup + Sessions + Match.Name, True) then
          Exit;
      until not FindNext(Match);
    finally
      FindClose(Match);
    end;
  end;
  Result := '';
end;
