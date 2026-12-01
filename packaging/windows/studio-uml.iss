; Inno Setup script — Windows installer for Studio UML
;   iscc /DAppVersion=1.0.0 packaging\windows\studio-uml.iss
; Expects the PyInstaller output in dist\StudioUML\

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#define AppName "Studio UML"
#define AppExe "StudioUML.exe"

[Setup]
AppId={{6B0E2C4A-8D3F-4E7B-9A51-5C2D7F1E9B30}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Studio UML contributors
AppPublisherURL=https://github.com/Dexsirko/studio-uml
AppSupportURL=https://github.com/Dexsirko/studio-uml/issues
DefaultDirName={autopf}\Studio UML
DefaultGroupName=Studio UML
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\..\dist
OutputBaseFilename=StudioUML-{#AppVersion}-windows-x64-setup
SetupIconFile=..\icons\studio-uml.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
ChangesAssociations=yes
LicenseFile=..\..\LICENSE

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "assoc"; Description: "Ouvrir les fichiers .huml avec Studio UML"; GroupDescription: "Associations :"

[Files]
Source: "..\..\dist\StudioUML\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
Root: HKA; Subkey: "Software\Classes\.huml"; ValueType: string; ValueName: ""; ValueData: "StudioUML.Project"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\StudioUML.Project"; ValueType: string; ValueName: ""; ValueData: "Projet Studio UML"; Flags: uninsdeletekey; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\StudioUML.Project\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#AppExe},0"; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\StudioUML.Project\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"" ""%1"""; Tasks: assoc

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
