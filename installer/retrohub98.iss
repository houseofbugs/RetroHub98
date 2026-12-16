; RetroHub 98 - All-in-One Windows Installer
; Published by Digital Forge Systems (https://dfsys.it)

#define MyAppName "RetroHub 98"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Digital Forge Systems"
#define MyAppURL "https://dfsys.it"
#define MyAppExeName "RetroHub98.exe"

[Setup]
AppId={{8D4F6E1B-98A4-4D3E-B7C2-1998DF598001}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
LicenseFile=..\LICENSE
OutputDir=..\dist\installer
OutputBaseFilename=RetroHub98-Setup-{#MyAppVersion}
SetupIconFile=..\assets\retrohub98.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/fast
SolidCompression=no
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
CloseApplications=yes
AppMutex=Global\DigitalForgeSystems_RetroHub98_Mutex

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &Desktop shortcut"; GroupDescription: "Additional shortcuts:"
Name: "uploadshortcut"; Description: "Create a Desktop shortcut to the &UPLOAD folder"; GroupDescription: "Additional shortcuts:"
Name: "autostart"; Description: "Start {#MyAppName} automatically when Windows starts"; GroupDescription: "Startup:"; Flags: unchecked
Name: "firewall"; Description: "Allow LAN access through Windows Firewall (Hub Web Port, Browservice 8080, AIM 5190/9898, ICQ 4000, NTP 123)"; GroupDescription: "Networking:"

[Dirs]
Name: "{commonappdata}\RetroHub98"; Permissions: users-modify
Name: "{commonappdata}\RetroHub98\UPLOAD"; Permissions: users-modify
Name: "{commonappdata}\RetroHub98\data"; Permissions: users-modify

[Files]
; PyInstaller RetroHub98 application
Source: "..\dist\RetroHub98\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Bundled assets (including 90k-domain offline adblock list)
Source: "..\assets\retrohub98-banner.gif"; DestDir: "{app}\assets"; Flags: ignoreversion
Source: "..\assets\retrohub98-icon.png"; DestDir: "{app}\assets"; Flags: ignoreversion
Source: "..\assets\retrohub98.ico"; DestDir: "{app}\assets"; Flags: ignoreversion
Source: "..\assets\blocklist.txt"; DestDir: "{app}\assets"; Flags: ignoreversion
; Bundled Open OSCAR Server (MIT)
Source: "..\vendor\open_oscar_server\*"; DestDir: "{app}\vendor\open_oscar_server"; Flags: ignoreversion recursesubdirs createallsubdirs
; Bundled Browservice (MIT)
Source: "..\vendor\browservice\*"; DestDir: "{app}\vendor\browservice"; Flags: ignoreversion recursesubdirs createallsubdirs
; Bundled Retro Essentials Depot (9 core tools: AIM 5.9, 7-Zip, DAEMON Tools, TightVNC, NUSB, DSClient, Installer 2.0, IE6 SP1, U98SESP3)
Source: "..\essentials\*"; DestDir: "{app}\essentials"; Flags: ignoreversion recursesubdirs createallsubdirs skipifsourcedoesntexist
; Docs & Licenses
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\assets\retrohub98.ico"
Name: "{group}\Open UPLOAD Folder"; Filename: "{commonappdata}\RetroHub98\UPLOAD"
Name: "{group}\RetroHub 98 Start Page"; Filename: "{code:GetDashboardUrl}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\assets\retrohub98.ico"; Tasks: desktopicon
Name: "{autodesktop}\RetroHub 98 UPLOAD"; Filename: "{commonappdata}\RetroHub98\UPLOAD"; Tasks: uploadshortcut

[Registry]
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "RetroHub98"; ValueData: """{app}\{#MyAppExeName}"""; Flags: uninsdeletevalue; Tasks: autostart

[Run]
; Windows Defender Firewall rules (Private & Domain profiles only for LAN safety)
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""RetroHub 98 - Web Hub"" dir=in action=allow protocol=TCP localport={code:GetHubPortList} profile=private,domain"; Flags: runhidden; Tasks: firewall
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""RetroHub 98 - Browservice (TCP 8080)"" dir=in action=allow protocol=TCP localport=8080 profile=private,domain"; Flags: runhidden; Tasks: firewall
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""RetroHub 98 - AdBlock LAN Proxy (TCP 8086)"" dir=in action=allow protocol=TCP localport=8086 profile=private,domain"; Flags: runhidden; Tasks: firewall
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""RetroHub 98 - AIM OSCAR (TCP 5190,9898)"" dir=in action=allow protocol=TCP localport=5190,9898 profile=private,domain"; Flags: runhidden; Tasks: firewall
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""RetroHub 98 - Legacy ICQ & NTP (UDP 4000,123)"" dir=in action=allow protocol=UDP localport=4000,123 profile=private,domain"; Flags: runhidden; Tasks: firewall
; Launch RetroHub 98 after installation
Filename: "{app}\{#MyAppExeName}"; Parameters: "--open-browser"; Description: "Launch {#MyAppName} now"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "taskkill"; Parameters: "/F /IM RetroHub98.exe"; Flags: runhidden; RunOnceId: "KillRetroHub"
Filename: "taskkill"; Parameters: "/F /IM browservice.exe"; Flags: runhidden; RunOnceId: "KillBrowservice"
Filename: "taskkill"; Parameters: "/F /IM open_oscar_server.exe"; Flags: runhidden; RunOnceId: "KillOscar"
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""RetroHub 98 - Web Hub"""; Flags: runhidden; RunOnceId: "DelFW1"
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""RetroHub 98 - Browservice (TCP 8080)"""; Flags: runhidden; RunOnceId: "DelFW2"
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""RetroHub 98 - AdBlock LAN Proxy (TCP 8086)"""; Flags: runhidden; RunOnceId: "DelFW3"
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""RetroHub 98 - AIM OSCAR (TCP 5190,9898)"""; Flags: runhidden; RunOnceId: "DelFW4"
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""RetroHub 98 - Legacy ICQ & NTP (UDP 4000,123)"""; Flags: runhidden; RunOnceId: "DelFW5"

[Code]
var
  PortPage: TInputQueryWizardPage;

procedure InitializeWizard();
begin
  PortPage := CreateInputQueryPage(
    wpSelectTasks,
    'RetroHub 98 Network Port Configuration',
    'Choose the preferred HTTP port for your retro PCs.',
    'RetroHub 98 serves plain HTTP (no HTTPS) so vintage IE 5+ browsers can connect effortlessly on your LAN. ' +
    'Default is port 80 for clean http://your-ip/ homepages. If your chosen port is already occupied at launch, ' +
    'RetroHub 98 will automatically step up to the next free port (e.g., 81, 82...).'
  );
  PortPage.Add('Preferred Hub HTTP Port (1-65535):', False);
  PortPage.Values[0] := '80';
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  PortNum: Integer;
begin
  Result := True;
  if CurPageID = PortPage.ID then
  begin
    PortNum := StrToIntDef(Trim(PortPage.Values[0]), -1);
    if (PortNum < 1) or (PortNum > 65535) then
    begin
      MsgBox('Please enter a valid TCP port number between 1 and 65535.', mbError, MB_OK);
      Result := False;
    end;
  end;
end;

function GetHubPort(): Integer;
begin
  Result := StrToIntDef(Trim(PortPage.Values[0]), 80);
  if (Result < 1) or (Result > 65535) then
    Result := 80;
end;

function GetHubPortList(Param: String): String;
var
  P: Integer;
begin
  P := GetHubPort();
  if P = 80 then
    Result := '80,81,82'
  else
    Result := IntToStr(P) + ',' + IntToStr(P + 1);
end;

function GetDashboardUrl(Param: String): String;
var
  P: Integer;
begin
  P := GetHubPort();
  if P = 80 then
    Result := 'http://127.0.0.1/'
  else
    Result := 'http://127.0.0.1:' + IntToStr(P) + '/';
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  CfgDir, CfgPath, JsonText: String;
  P: Integer;
begin
  if CurStep = ssPostInstall then
  begin
    CfgDir := ExpandConstant('{commonappdata}\RetroHub98\data');
    ForceDirectories(CfgDir);
    CfgPath := CfgDir + '\config.json';
    // Only write initial config.json on fresh installs so upgrades preserve user settings
    if not FileExists(CfgPath) then
    begin
      P := GetHubPort();
      JsonText := '{' + #13#10 +
                  '  "hub": {' + #13#10 +
                  '    "port": ' + IntToStr(P) + #13#10 +
                  '  }' + #13#10 +
                  '}' + #13#10;
      SaveStringToFile(CfgPath, JsonText, False);
    end;
  end;
end;
