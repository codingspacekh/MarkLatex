; The Windows installer, made by Inno Setup (tools/build_installer.py runs it):
;   iscc /DVersion=1.0.0 /DSource=dist\MarkLatex /DOutput=release /DRoot=. packaging\windows\installer.iss
; It installs for the user alone (no administrator password), into their own folder,
; with a Start menu shortcut. Run with /VERYSILENT by the app's own update, it asks
; nothing; /reopen=1 then opens MarkLatex again (Restart and update).

#define AppName "MarkLatex"

[Setup]
; The same AppId for every version: a new one installs over the old one.
AppId={{7C1E3B8A-5D2F-4E61-9A47-6B0C2D8E3F15}
AppName={#AppName}
AppVersion={#Version}
AppVerName={#AppName} {#Version}
AppPublisher=CodingSpaceKH
AppPublisherURL=https://codingspacekh.dev
AppSupportURL=https://github.com/codingspacekh/MarkLatex
AppCopyright=(c) 2026 CodingSpaceKH. GNU GPL v3.
VersionInfoVersion={#Version}
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
LicenseFile={#Root}\LICENSE
OutputDir={#Output}
OutputBaseFilename={#AppName}-Setup-{#Version}
SetupIconFile={#Root}\src\marklatex\assets\icon.ico
UninstallDisplayIcon={app}\{#AppName}.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; The old version's program files go first, so nothing of it is left behind.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#Source}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppName}.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppName}.exe"; Tasks: desktopicon

[Run]
; After a normal install: "Launch MarkLatex" (ticked).
Filename: "{app}\{#AppName}.exe"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
; After the app's own update, if the user chose Restart and update.
Filename: "{app}\{#AppName}.exe"; Flags: nowait; Check: Reopen

[Code]
function Reopen: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:reopen|0}') = '1');
end;
