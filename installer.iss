; برنامج تثبيت ebo clipboard (Inno Setup 6).
; build_release.ps1 بيبنيه، وبيبعت AppVersion و SourceDir و OutDir و IconFile.
;   ISCC.exe /DAppVersion=2.4 /DSourceDir=... /DOutDir=... /DIconFile=... installer.iss
;
; التحديث التلقائي بيشغّله بـ /SILENT /SUPPRESSMSGBOXES /NORESTART /update=1
; فبيقفل النسخة الشغالة، يثبّت، ويفتح البرنامج تاني.

#define AppName "ebo clipboard"
#define AppExe "ebo clipboard.exe"
#define RunKey "Software\Microsoft\Windows\CurrentVersion\Run"

[Setup]
AppId={{237B9B16-FA36-4884-8BB2-182CBC0B3CA0}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=ebo360x
AppPublisherURL=https://github.com/ebo360x/ebo-clipboard-windows
AppUpdatesURL=https://github.com/ebo360x/ebo-clipboard-windows/releases
VersionInfoVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
DisableDirPage=auto
UsePreviousAppDir=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutDir}
OutputBaseFilename=ebo-clipboard-setup
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=force
RestartApplications=no
ShowLanguageDialog=no

[Languages]
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"

[Tasks]
Name: "desktopicon"; Description: "اعمل اختصار على سطح المكتب"; GroupDescription: "اختيارات إضافية:"
Name: "startup"; Description: "افتح البرنامج مع ويندوز"; GroupDescription: "اختيارات إضافية:"; Flags: unchecked

[InstallDelete]
; ملفات النسخة القديمة، علشان مايفضلش حاجة مش مستخدمة
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
; نفس القيمة اللي إعداد "افتح البرنامج مع ويندوز" جوه البرنامج بيكتبها.
; في التحديث التلقائي مابنلمسهاش، علشان مانرجّعش إعداد غيّرته من جوه البرنامج.
Root: HKCU; Subkey: "{#RunKey}"; ValueType: string; ValueName: "{#AppName}"; ValueData: """{app}\{#AppExe}"" --startup"; Tasks: startup; Check: not IsUpdate

[Run]
Filename: "{app}\{#AppExe}"; Description: "افتح {#AppName} دلوقتي"; Flags: nowait postinstall skipifsilent
Filename: "{app}\{#AppExe}"; Flags: nowait; Check: IsUpdate

[UninstallDelete]
Type: files; Name: "{app}\update.log"

[Code]
function IsUpdate: Boolean;
begin
  Result := ExpandConstant('{param:update|0}') = '1';
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    RegDeleteValue(HKEY_CURRENT_USER, '{#RunKey}', '{#AppName}');
end;
