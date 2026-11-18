#define MyAppName "Skyline ERP"
#define MyAppVersion "1.3.0"
#define MyAppPublisher "Skyline Project"
#define MyAppExeName "SkylineERP.exe"

[Setup]
AppId={{A8D4B9E2-4F72-4F0B-9D91-2D5B7E13C130}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName=C:\SkylineERP
DefaultGroupName=Skyline ERP
DisableProgramGroupPage=yes
OutputDir=Output
OutputBaseFilename=SkylineERP_Setup_v1.3.0
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=SkylineERP.ico
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
ArchitecturesAllowed=x64
UninstallDisplayIcon={app}\{#MyAppExeName}
CloseApplications=yes
RestartApplications=no

[Dirs]
Name: "{app}\data"; Permissions: users-modify
Name: "{app}\backups"; Permissions: users-modify
Name: "{app}\data\files"; Permissions: users-modify
Name: "{app}\data\photos"; Permissions: users-modify

[Files]
; Copy application/runtime files on every install/upgrade, but never overwrite live data/backups.
Source: "..\QMS_Project\dist\SkylineERP\*"; DestDir: "{app}"; Excludes: "data\*,backups\*"; Flags: ignoreversion recursesubdirs createallsubdirs
; Seed data and backups only on first install. Existing files are preserved during upgrades.
Source: "..\QMS_Project\dist\SkylineERP\data\*"; DestDir: "{app}\data"; Flags: ignoreversion recursesubdirs createallsubdirs onlyifdoesntexist skipifsourcedoesntexist
Source: "..\QMS_Project\dist\SkylineERP\backups\*"; DestDir: "{app}\backups"; Flags: ignoreversion recursesubdirs createallsubdirs onlyifdoesntexist skipifsourcedoesntexist

[Icons]
Name: "{autoprograms}\Skyline ERP"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\Skyline ERP"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch Skyline ERP"; WorkingDir: "{app}"; Flags: postinstall nowait skipifsilent

[Code]
function InitializeSetup(): Boolean;
begin
  Result := True;
  if not IsWin64 then
  begin
    MsgBox('Skyline ERP v1.3.0 requires 64-bit Windows 10 or Windows 11.', mbError, MB_OK);
    Result := False;
  end;
end;
