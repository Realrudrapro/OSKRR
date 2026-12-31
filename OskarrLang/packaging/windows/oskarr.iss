; Inno Setup 6 script. Produces dist\OskarrLang-Setup.exe
[Setup]
AppName=OskarrLang
AppVersion=1.0.0
DefaultDirName={autopf}\OskarrLang
DefaultGroupName=OskarrLang
PrivilegesRequired=lowest
OutputDir=..\..\dist
OutputBaseFilename=OskarrLang-Setup
ChangesAssociations=yes
ChangesEnvironment=yes
Compression=lzma2
SolidCompression=yes

[Files]
Source: "..\..\dist\oskarr.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\examples\*.oskrr"; DestDir: "{app}\examples"

[Icons]
Name: "{group}\OskarrLang REPL"; Filename: "{app}\oskarr.exe"
Name: "{group}\Uninstall OskarrLang"; Filename: "{uninstallexe}"

[Registry]
Root: HKA; Subkey: "Software\Classes\.oskrr"; ValueType: string; ValueData: "OskarrLang.File"; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\OskarrLang.File"; ValueType: string; ValueData: "OskarrLang script"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\OskarrLang.File\DefaultIcon"; ValueType: string; ValueData: "{app}\oskarr.exe,0"
Root: HKA; Subkey: "Software\Classes\OskarrLang.File\shell\open\command"; ValueType: string; ValueData: """{app}\oskarr.exe"" run --pause ""%1"""
Root: HKCU; Subkey: "Environment"; ValueType: expandsz; ValueName: "Path"; ValueData: "{olddata};{app}"; Check: NeedsPath

[Code]
function NeedsPath: Boolean;
var
  Current: string;
begin
  if not RegQueryStringValue(HKCU, 'Environment', 'Path', Current) then
    Current := '';
  Result := Pos(';' + Uppercase(ExpandConstant('{app}')) + ';', ';' + Uppercase(Current) + ';') = 0;
end;
