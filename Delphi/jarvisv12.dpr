program jarvisv12;

uses
  Vcl.Forms,
  MainForm in 'MainForm.pas' {MainForm};

{$R *.res}

begin
  Application.Initialize;
  Application.MainFormOnTaskbar := True;
  Application.Title := 'JARVIS MOBIN azimi pour V12';
  Application.CreateForm(TMainForm, MainForm);
  Application.Run;
end.
