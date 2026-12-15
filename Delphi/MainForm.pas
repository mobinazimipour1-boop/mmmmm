unit MainForm;

interface

uses
  Winapi.Windows,
  Winapi.ShellAPI,
  System.SysUtils,
  System.IOUtils,
  Vcl.Forms,
  Vcl.Controls,
  Vcl.StdCtrls,
  Vcl.ExtCtrls,
  Vcl.Graphics,
  Vcl.Dialogs;

type
  TMainForm = class(TForm)
  private
    FProcessInfo: TProcessInformation;
    FRunning: Boolean;
    FStatusLabel: TLabel;
    FDetailsLabel: TLabel;
    FStartButton: TButton;
    FStopButton: TButton;
    FFolderButton: TButton;
    FPollTimer: TTimer;
    function FindJarvisCore: string;
    procedure UpdateStatus(const AText: string; AColor: TColor);
    procedure StartJarvis(Sender: TObject);
    procedure StopJarvis(Sender: TObject);
    procedure OpenJarvisFolder(Sender: TObject);
    procedure PollProcess(Sender: TObject);
  public
    constructor Create(AOwner: TComponent); override;
    destructor Destroy; override;
  end;

var
  MainForm: TMainForm;

implementation

constructor TMainForm.Create(AOwner: TComponent);
var
  Header, Content: TPanel;
  TitleLabel, SubtitleLabel, InfoLabel: TLabel;
begin
  inherited CreateNew(AOwner);

  FillChar(FProcessInfo, SizeOf(FProcessInfo), 0);
  FRunning := False;

  Caption := 'JARVIS MOBIN azimi pour | V12.0';
  Position := poScreenCenter;
  Width := 700;
  Height := 460;
  Constraints.MinWidth := 620;
  Constraints.MinHeight := 400;
  Color := RGB(5, 11, 22);
  Font.Name := 'Segoe UI';
  Font.Size := 10;
  DoubleBuffered := True;

  Header := TPanel.Create(Self);
  Header.Parent := Self;
  Header.Align := alTop;
  Header.Height := 112;
  Header.BevelOuter := bvNone;
  Header.Color := RGB(10, 23, 40);

  TitleLabel := TLabel.Create(Self);
  TitleLabel.Parent := Header;
  TitleLabel.Caption := 'J.A.R.V.I.S';
  TitleLabel.Left := 24;
  TitleLabel.Top := 17;
  TitleLabel.Font.Name := 'Segoe UI Semibold';
  TitleLabel.Font.Size := 27;
  TitleLabel.Font.Color := RGB(101, 232, 255);
  TitleLabel.Transparent := True;

  SubtitleLabel := TLabel.Create(Self);
  SubtitleLabel.Parent := Header;
  SubtitleLabel.Caption := 'MOBIN AZIMI POUR  |  VERSION 12.0';
  SubtitleLabel.Left := 28;
  SubtitleLabel.Top := 69;
  SubtitleLabel.Font.Name := 'Segoe UI';
  SubtitleLabel.Font.Size := 9;
  SubtitleLabel.Font.Color := RGB(234, 248, 255);
  SubtitleLabel.Transparent := True;

  Content := TPanel.Create(Self);
  Content.Parent := Self;
  Content.Align := alClient;
  Content.BevelOuter := bvNone;
  Content.Color := RGB(5, 11, 22);

  FStatusLabel := TLabel.Create(Self);
  FStatusLabel.Parent := Content;
  FStatusLabel.Left := 28;
  FStatusLabel.Top := 27;
  FStatusLabel.Caption := 'READY';
  FStatusLabel.Font.Name := 'Segoe UI Semibold';
  FStatusLabel.Font.Size := 12;
  FStatusLabel.Font.Color := RGB(75, 227, 162);
  FStatusLabel.Transparent := True;

  FDetailsLabel := TLabel.Create(Self);
  FDetailsLabel.Parent := Content;
  FDetailsLabel.Left := 28;
  FDetailsLabel.Top := 62;
  FDetailsLabel.Width := 620;
  FDetailsLabel.Height := 126;
  FDetailsLabel.AutoSize := False;
  FDetailsLabel.WordWrap := True;
  FDetailsLabel.Font.Name := 'Segoe UI';
  FDetailsLabel.Font.Size := 10;
  FDetailsLabel.Font.Color := RGB(180, 202, 220);
  FDetailsLabel.Transparent := True;
  FDetailsLabel.Caption :=
    'Standalone mode: Python runtime is bundled inside jarvis-core.exe.' + sLineBreak +
    'No Python installation is required on this PC.' + sLineBreak +
    'Publisher: Mobin Azimi Pour' + sLineBreak +
    'Creators: Mobin Azimi Pour & ChatGPT';

  InfoLabel := TLabel.Create(Self);
  InfoLabel.Parent := Content;
  InfoLabel.Left := 28;
  InfoLabel.Top := 190;
  InfoLabel.Width := 620;
  InfoLabel.Height := 28;
  InfoLabel.AutoSize := False;
  InfoLabel.Font.Name := 'Segoe UI';
  InfoLabel.Font.Size := 9;
  InfoLabel.Font.Color := RGB(129, 156, 178);
  InfoLabel.Transparent := True;
  InfoLabel.Caption := 'Place jarvis-core.exe beside jarvisv12.exe, then press START JARVIS.';

  FStartButton := TButton.Create(Self);
  FStartButton.Parent := Content;
  FStartButton.SetBounds(28, 245, 180, 46);
  FStartButton.Caption := 'START JARVIS';
  FStartButton.Font.Name := 'Segoe UI Semibold';
  FStartButton.Font.Size := 10;
  FStartButton.OnClick := StartJarvis;

  FStopButton := TButton.Create(Self);
  FStopButton.Parent := Content;
  FStopButton.SetBounds(222, 245, 160, 46);
  FStopButton.Caption := 'STOP JARVIS';
  FStopButton.Font.Name := 'Segoe UI Semibold';
  FStopButton.Font.Size := 10;
  FStopButton.Enabled := False;
  FStopButton.OnClick := StopJarvis;

  FFolderButton := TButton.Create(Self);
  FFolderButton.Parent := Content;
  FFolderButton.SetBounds(396, 245, 230, 46);
  FFolderButton.Caption := 'OPEN JARVIS FOLDER';
  FFolderButton.OnClick := OpenJarvisFolder;

  FPollTimer := TTimer.Create(Self);
  FPollTimer.Interval := 800;
  FPollTimer.OnTimer := PollProcess;
  FPollTimer.Enabled := True;
end;

destructor TMainForm.Destroy;
begin
  if Assigned(FPollTimer) then
    FPollTimer.Enabled := False;

  if FProcessInfo.hProcess <> 0 then
  begin
    if WaitForSingleObject(FProcessInfo.hProcess, 0) = WAIT_TIMEOUT then
    begin
      TerminateProcess(FProcessInfo.hProcess, 0);
      WaitForSingleObject(FProcessInfo.hProcess, 2000);
    end;
    CloseHandle(FProcessInfo.hProcess);
  end;

  if FProcessInfo.hThread <> 0 then
    CloseHandle(FProcessInfo.hThread);

  inherited Destroy;
end;

function TMainForm.FindJarvisCore: string;
var
  AppDir, Candidate: string;
begin
  Result := '';
  AppDir := ExtractFilePath(ParamStr(0));

  Candidate := TPath.Combine(AppDir, 'jarvis-core.exe');
  if FileExists(Candidate) then
    Exit(Candidate);

  Candidate := TPath.Combine(AppDir, 'core\jarvis-core.exe');
  if FileExists(Candidate) then
    Exit(Candidate);
end;

procedure TMainForm.UpdateStatus(const AText: string; AColor: TColor);
begin
  FStatusLabel.Caption := '●  ' + AText;
  FStatusLabel.Font.Color := AColor;
end;

procedure TMainForm.StartJarvis(Sender: TObject);
var
  CorePath, CommandLine, WorkDir: string;
  StartupInfo: TStartupInfo;
  ProcessInfo: TProcessInformation;
begin
  if FRunning then
    Exit;

  CorePath := FindJarvisCore;
  if CorePath = '' then
  begin
    MessageDlg(
      'jarvis-core.exe was not found.' + sLineBreak +
      'Place it beside jarvisv12.exe or inside the core folder.',
      mtError, [mbOK], 0);
    Exit;
  end;

  WorkDir := ExtractFilePath(CorePath);
  CommandLine := '"' + CorePath + '"';
  UniqueString(CommandLine);

  FillChar(StartupInfo, SizeOf(StartupInfo), 0);
  StartupInfo.cb := SizeOf(StartupInfo);
  FillChar(ProcessInfo, SizeOf(ProcessInfo), 0);

  if not CreateProcess(
    PChar(CorePath), PChar(CommandLine), nil, nil, False, 0, nil,
    PChar(WorkDir), StartupInfo, ProcessInfo) then
  begin
    MessageDlg(
      'Could not start JARVIS core. Windows error: ' + IntToStr(GetLastError),
      mtError, [mbOK], 0);
    Exit;
  end;

  FProcessInfo := ProcessInfo;
  if FProcessInfo.hThread <> 0 then
  begin
    CloseHandle(FProcessInfo.hThread);
    FProcessInfo.hThread := 0;
  end;

  FRunning := True;
  FStartButton.Enabled := False;
  FStopButton.Enabled := True;
  UpdateStatus('JARVIS CORE RUNNING', RGB(75, 227, 162));
end;

procedure TMainForm.StopJarvis(Sender: TObject);
var
  ExitCode: Cardinal;
begin
  if (not FRunning) or (FProcessInfo.hProcess = 0) then
    Exit;

  if MessageDlg('Stop JARVIS?', mtConfirmation, [mbYes, mbNo], 0) <> mrYes then
    Exit;

  if GetExitCodeProcess(FProcessInfo.hProcess, ExitCode) and (ExitCode = STILL_ACTIVE) then
  begin
    TerminateProcess(FProcessInfo.hProcess, 0);
    WaitForSingleObject(FProcessInfo.hProcess, 2000);
  end;

  PollProcess(nil);
end;

procedure TMainForm.OpenJarvisFolder(Sender: TObject);
var
  Folder: string;
begin
  Folder := ExtractFilePath(ParamStr(0));
  ShellExecute(Handle, 'open', PChar(Folder), nil, nil, SW_SHOWNORMAL);
end;

procedure TMainForm.PollProcess(Sender: TObject);
var
  ExitCode: Cardinal;
begin
  if (not FRunning) or (FProcessInfo.hProcess = 0) then
    Exit;

  if WaitForSingleObject(FProcessInfo.hProcess, 0) = WAIT_OBJECT_0 then
  begin
    GetExitCodeProcess(FProcessInfo.hProcess, ExitCode);
    CloseHandle(FProcessInfo.hProcess);
    FProcessInfo.hProcess := 0;
    FRunning := False;
    FStartButton.Enabled := True;
    FStopButton.Enabled := False;
    UpdateStatus('CORE EXITED: ' + IntToStr(ExitCode), RGB(255, 119, 119));
  end;
end;

end.
