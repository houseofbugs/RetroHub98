; RetroHub 98 - All-in-One Windows Installer
; Published by Digital Forge Systems (https://dfsys.it)

#define MyAppName "RetroHub 98"
#define MyAppVersion "1.1.0"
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

[Types]
Name: "compact"; Description: "Slim Core Install (Fastest — add optional packs anytime in Settings)"
Name: "win98"; Description: "Windows 98 SE + Core (downloads Win98 SE System & Media Packs from GitHub)"
Name: "full"; Description: "Complete Win98 + WinXP Depot (downloads all 6 optional packs from GitHub)"
Name: "custom"; Description: "Custom — choose which GitHub Essentials Packs to download"; Flags: iscustom

[Components]
Name: "core"; Description: "RetroHub 98 Core (11 Retro Themes, Game/Wallpaper/CD-Key Vaults, Chromium 156+ Browservice, Open OSCAR AIM, Patched AIM 5.9, NUSB, MSI 2.0, DSClient, DAEMON Tools, 7-Zip, TightVNC)"; Types: compact win98 full custom; Flags: fixed
Name: "packs"; Description: "Optional Essentials Packs (downloaded & SHA-256 verified from GitHub Releases)"; Types: win98 full custom
Name: "packs\win98_system"; Description: "Win98 SE System Pack (~198 MB — U98SESP3 3.56, IE6 SP1, KernelEx 4.5.2, Shutdown Fix)"; Types: win98 full
Name: "packs\directx_runtimes"; Description: "DirectX & Gaming Runtimes Pack (~173 MB — DX 9.0c Dec 2006 & Jun 2010, VC++ XP AIO, VB6, OpenAL)"; Types: full
Name: "packs\winxp_core"; Description: "Windows XP Core Pack (~378 MB — WinXP SP3 x86, Legacy Update, MSI 4.5, MyPal 78 SSE)"; Types: full
Name: "packs\media_utils"; Description: "Classic Media, Utilities & Diagnostics Pack (~43 MB — Winamp, IrfanView, ImgBurn, WinImage, CPU-Z, PuTTY, VLC, Notepad++)"; Types: win98 full
Name: "packs\benchmarks"; Description: "3D Benchmarks Pack (~77 MB — 3DMark99 MAX, 3DMark2000, 3DMark2001 SE)"; Types: full
Name: "packs\winxp_dotnet"; Description: "Windows XP .NET Pack (~263 MB — .NET Framework 1.1 & 3.5 SP1 Full Offline)"; Types: full

[Tasks]
Name: "desktopicon"; Description: "Create a &Desktop shortcut"; GroupDescription: "Additional shortcuts:"
Name: "uploadshortcut"; Description: "Create a Desktop shortcut to the &UPLOAD folder"; GroupDescription: "Additional shortcuts:"
Name: "autostart"; Description: "Start {#MyAppName} automatically when Windows starts"; GroupDescription: "Startup:"; Flags: unchecked
Name: "firewall"; Description: "Allow LAN access through Windows Firewall (Hub Web Port, Browservice 8080, AIM 5190/9898, ICQ 4000, NTP 123)"; GroupDescription: "Networking:"

[Dirs]
Name: "{commonappdata}\RetroHub98"; Permissions: users-modify
Name: "{commonappdata}\RetroHub98\UPLOAD"; Permissions: users-modify
Name: "{commonappdata}\RetroHub98\data"; Permissions: users-modify
Name: "{commonappdata}\RetroHub98\essentials"; Permissions: users-modify

[Files]
; PyInstaller RetroHub98 application
Source: "..\dist\RetroHub98\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Components: core
; Bundled assets (including 90k-domain offline adblock list)
Source: "..\assets\retrohub98-banner.gif"; DestDir: "{app}\assets"; Flags: ignoreversion; Components: core
Source: "..\assets\retrohub98-icon.png"; DestDir: "{app}\assets"; Flags: ignoreversion; Components: core
Source: "..\assets\retrohub98.ico"; DestDir: "{app}\assets"; Flags: ignoreversion; Components: core
Source: "..\assets\blocklist.txt"; DestDir: "{app}\assets"; Flags: ignoreversion; Components: core
; Bundled Open OSCAR Server (MIT)
Source: "..\vendor\open_oscar_server\*"; DestDir: "{app}\vendor\open_oscar_server"; Flags: ignoreversion recursesubdirs createallsubdirs; Components: core
; Bundled Browservice (MIT)
Source: "..\vendor\browservice\*"; DestDir: "{app}\vendor\browservice"; Flags: ignoreversion recursesubdirs createallsubdirs; Components: core
; Bundled Slim Core Retro Essentials (~16.5 MB — always ready offline)
Source: "..\essentials\aim596089_patched.exe"; DestDir: "{app}\essentials"; Flags: ignoreversion skipifsourcedoesntexist; Components: core
Source: "..\essentials\nusb36e.exe"; DestDir: "{app}\essentials"; Flags: ignoreversion skipifsourcedoesntexist; Components: core
Source: "..\essentials\SMBUpdate.EXE"; DestDir: "{app}\essentials"; Flags: ignoreversion skipifsourcedoesntexist; Components: core
Source: "..\essentials\Installer2.0.exe"; DestDir: "{app}\essentials"; Flags: ignoreversion skipifsourcedoesntexist; Components: core
Source: "..\essentials\daemon347.exe"; DestDir: "{app}\essentials"; Flags: ignoreversion skipifsourcedoesntexist; Components: core
Source: "..\essentials\7z920.exe"; DestDir: "{app}\essentials"; Flags: ignoreversion skipifsourcedoesntexist; Components: core
Source: "..\essentials\tightvnc-1.3.10.exe"; DestDir: "{app}\essentials"; Flags: ignoreversion skipifsourcedoesntexist; Components: core
; Docs & Licenses
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion; Components: core
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion; Components: core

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
; Windows Defender Firewall rules (delete stale rules first so upgrades never create duplicates; Private & Domain profiles only)
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""RetroHub 98 - Web Hub"""; Flags: runhidden; Tasks: firewall
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""RetroHub 98 - Browservice (TCP 8080)"""; Flags: runhidden; Tasks: firewall
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""RetroHub 98 - AdBlock LAN Proxy (TCP 8086)"""; Flags: runhidden; Tasks: firewall
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""RetroHub 98 - AIM OSCAR (TCP 5190,9898)"""; Flags: runhidden; Tasks: firewall
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""RetroHub 98 - Legacy ICQ & NTP (UDP 4000,123)"""; Flags: runhidden; Tasks: firewall
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""RetroHub 98 - Web Hub"" dir=in action=allow protocol=TCP localport={code:GetHubPortList} profile=private,domain"; Flags: runhidden; Tasks: firewall
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""RetroHub 98 - Browservice (TCP 8080)"" dir=in action=allow protocol=TCP localport=8080 profile=private,domain"; Flags: runhidden; Tasks: firewall
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""RetroHub 98 - AdBlock LAN Proxy (TCP 8086)"" dir=in action=allow protocol=TCP localport=8086 profile=private,domain"; Flags: runhidden; Tasks: firewall
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""RetroHub 98 - AIM OSCAR (TCP 5190,9898)"" dir=in action=allow protocol=TCP localport=5190,9898 profile=private,domain"; Flags: runhidden; Tasks: firewall
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""RetroHub 98 - Legacy ICQ & NTP (UDP 4000,123)"" dir=in action=allow protocol=UDP localport=4000,123 profile=private,domain"; Flags: runhidden; Tasks: firewall
; Launch RetroHub 98 after installation (interactive vs silent auto-update)
Filename: "{app}\{#MyAppExeName}"; Parameters: "--open-browser"; Description: "Launch {#MyAppName} now"; Flags: nowait postinstall skipifsilent
Filename: "{app}\{#MyAppExeName}"; Description: "Relaunch {#MyAppName} after silent update"; Flags: nowait skipifnotsilent runasoriginaluser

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
  DownloadPage: TDownloadWizardPage;
  DownloadedPacks: array of String;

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

  DownloadPage := CreateDownloadPage(
    'Downloading Optional Retro Essentials Packs',
    'Fetching selected Win98/XP packs from GitHub Releases (SHA-256 verified)...',
    nil
  );
end;

procedure QueuePack(const BaseUrl, FileName, Sha256: String);
var
  N: Integer;
begin
  DownloadPage.Add(BaseUrl + FileName, FileName, Sha256);
  N := GetArrayLength(DownloadedPacks);
  SetArrayLength(DownloadedPacks, N + 1);
  DownloadedPacks[N] := FileName;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  PortNum: Integer;
  BaseUrl: String;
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
  end
  else if CurPageID = wpReady then
  begin
    DownloadPage.Clear;
    SetArrayLength(DownloadedPacks, 0);
    BaseUrl := 'https://github.com/houseofbugs/RetroHub98/releases/download/essentials-v1/';

    if WizardIsComponentSelected('packs\win98_system') then
      QueuePack(BaseUrl, 'pack-win98-system.zip', 'a37081d1a779d973109948170b3b2b6313c6114d0a29747649f1fadb9eaf170a');
    if WizardIsComponentSelected('packs\directx_runtimes') then
      QueuePack(BaseUrl, 'pack-directx-runtimes.zip', '09c089ca773e2e5e50051865e36cc64f370ab6262b1031e5b1d7a855eac4f444');
    if WizardIsComponentSelected('packs\winxp_core') then
      QueuePack(BaseUrl, 'pack-winxp-core.zip', 'f1b69b5a66df2162b318e246479180840c3308436167f2dceef8f3dbb639a574');
    if WizardIsComponentSelected('packs\media_utils') then
      QueuePack(BaseUrl, 'pack-media-utils.zip', 'da9545fecf75dac8958bd021ae41d4ba0f329185dafab5d1f3ae0c2a8de7e0cd');
    if WizardIsComponentSelected('packs\benchmarks') then
      QueuePack(BaseUrl, 'pack-3d-benchmarks.zip', 'c96c543687c21264ce639c03ac9aad6a1b00f57b55cdd900169b32192d636c9b');
    if WizardIsComponentSelected('packs\winxp_dotnet') then
      QueuePack(BaseUrl, 'pack-winxp-dotnet.zip', 'fc5355e4ace11bcb109851e748f644d414a65df63b40193b97d8820093ae9a68');

    if GetArrayLength(DownloadedPacks) > 0 then
    begin
      DownloadPage.Show;
      try
        try
          DownloadPage.Download;
          Result := True;
        except
          if DownloadPage.AbortedByUser then
            Log('Pack download aborted by user.')
          else
            SuppressibleMsgBox(
              AddPeriod(GetExceptionMessage) + #13#10#13#10 +
              'You can still finish installing RetroHub 98 and download packs later inside Admin Settings -> Pack Manager.',
              mbError, MB_OK, IDOK
            );
          SetArrayLength(DownloadedPacks, 0);
          Result := True;
        end;
      finally
        DownloadPage.Hide;
      end;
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
  CfgDir, CfgPath, JsonText, EssDir, ZipPath: String;
  P, I, ResultCode: Integer;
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

    // Extract any optional Essentials Packs downloaded during Setup into ProgramData\RetroHub98\essentials
    if GetArrayLength(DownloadedPacks) > 0 then
    begin
      EssDir := ExpandConstant('{commonappdata}\RetroHub98\essentials');
      ForceDirectories(EssDir);
      for I := 0 to GetArrayLength(DownloadedPacks) - 1 do
      begin
        ZipPath := ExpandConstant('{tmp}\') + DownloadedPacks[I];
        if FileExists(ZipPath) then
        begin
          Exec('tar.exe', '-xf "' + ZipPath + '" -C "' + EssDir + '"', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
        end;
      end;
    end;
  end;
end;
