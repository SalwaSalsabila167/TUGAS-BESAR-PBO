#define MyAppName "BizFlow"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "BizFlow"
#define MyAppExeName "BizFlow.exe"

[Setup]
AppId={{A83D45C1-9F21-4B56-8C6E-71D2B9A013F4}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\BizFlow
DefaultGroupName=BizFlow
OutputDir=installer
OutputBaseFilename=BizFlow_Setup_1.0.0
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Buat ikon di Desktop"; GroupDescription: "Ikon tambahan:"; Flags: unchecked

[Files]
Source: "dist\BizFlow\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\BizFlow"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\BizFlow"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Jalankan BizFlow"; Flags: nowait postinstall skipifsilent
