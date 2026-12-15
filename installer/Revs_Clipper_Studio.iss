; ==============================================================================
; Revs Clipper Studio v1.0 — Master Edition (V)
; Inno Setup 6 Installer Script (Revs Hub Ecosystem Standard: --onedir)
; ==============================================================================

#define MyAppName "Revs Clipper Studio"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Revs Studio"
#define MyAppExeName "Revs_Clipper_Studio.exe"
#define MyAppId "{{3F8B1C92-6A4D-4E70-B215-9E4A7301C804}"
#ifndef AppSourceDir
  #define AppSourceDir "..\dist\Revs_Clipper_Studio"
#endif

[Setup]
AppId={#MyAppId}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} v{#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName=C:\Program Files\Revs\Revs_Clipper_Studio
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
CloseApplicationsFilter=*.exe
RestartApplications=no
OutputDir=..\release
OutputBaseFilename=Revs_Clipper_Studio_Setup
SetupIconFile=..\app_icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName} v{#MyAppVersion}
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
LanguageDetectionMethod=uilanguage
ShowLanguageDialog=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Dirs]
Name: "C:\ProgramData\Revs"; Permissions: users-modify
Name: "C:\ProgramData\Revs\ClipperStudio"; Permissions: users-modify
Name: "C:\ProgramData\Revs\installed"; Permissions: users-modify
Name: "C:\Revs_Library"; Permissions: users-modify
Name: "C:\Revs_Library\Clips"; Permissions: users-modify

[Files]
Source: "{#AppSourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
function JsonEscape(const S: string): string;
begin
  Result := S;
  StringChangeEx(Result, '\', '\\', True);
  StringChangeEx(Result, '"', '\"', True);
end;

procedure WriteRevsManifestAndFlag();
var
  ManifestDir, ManifestPath, FlagPath, JsonContent, InstallDir, ExePath, UninstPath, Timestamp: string;
begin
  InstallDir := ExpandConstant('{app}');
  FlagPath := InstallDir + '\installed_mode.flag';
  SaveStringToFile(FlagPath, 'installed=1' + #13#10 + 'version={#MyAppVersion}' + #13#10, False);

  ManifestDir := 'C:\ProgramData\Revs\installed';
  ForceDirectories(ManifestDir);
  ManifestPath := ManifestDir + '\revs_clipper_studio.json';

  ExePath := InstallDir + '\{#MyAppExeName}';
  UninstPath := ExpandConstant('{uninstallexe}');
  Timestamp := GetDateTimeString('yyyy-mm-dd"T"hh:nn:ss', '-', ':');

  JsonContent :=
    '{' + #13#10 +
    '  "id": "revs_clipper_studio",' + #13#10 +
    '  "name": "{#MyAppName}",' + #13#10 +
    '  "version": "{#MyAppVersion}",' + #13#10 +
    '  "install_dir": "' + JsonEscape(InstallDir) + '",' + #13#10 +
    '  "exe_path": "' + JsonEscape(ExePath) + '",' + #13#10 +
    '  "uninstaller_path": "' + JsonEscape(UninstPath) + '",' + #13#10 +
    '  "silent_uninstall_args": "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART",' + #13#10 +
    '  "data_dir": "C:\\ProgramData\\Revs\\ClipperStudio",' + #13#10 +
    '  "library_dir": "C:\\Revs_Library\\Clips",' + #13#10 +
    '  "shared_bin_dir": "C:\\Program Files\\Revs\\Shared\\bin",' + #13#10 +
    '  "installed_at": "' + Timestamp + '"' + #13#10 +
    '}' + #13#10;

  SaveStringToFile(ManifestPath, JsonContent, False);
end;

procedure RemoveRevsManifestAndFlag();
var
  ManifestPath, FlagPath: string;
begin
  ManifestPath := 'C:\ProgramData\Revs\installed\revs_clipper_studio.json';
  if FileExists(ManifestPath) then
    DeleteFile(ManifestPath);
  FlagPath := ExpandConstant('{app}') + '\installed_mode.flag';
  if FileExists(FlagPath) then
    DeleteFile(FlagPath);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    WriteRevsManifestAndFlag();
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    RemoveRevsManifestAndFlag();
end;
