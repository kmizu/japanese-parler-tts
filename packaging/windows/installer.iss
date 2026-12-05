; Inno Setup script for the Japanese Parler-TTS launcher installer.
;
; The installer is small: it ships the app sources, start.bat and a bundled uv.exe.
; Python packages (PyTorch etc., several GB) are downloaded by `uv sync` on first launch.
;
; Build (from the repository root):
;   ISCC /DAppVersion=0.1.0 /DUvExe=path\to\uv.exe packaging\windows\installer.iss
; Output: dist\JapaneseParlerTTS-Setup-<version>.exe

#ifndef AppVersion
  #define AppVersion "0.0.0-dev"
#endif
#ifndef UvExe
  #define UvExe "..\..\build\uv.exe"
#endif

#define AppName "Japanese Parler-TTS"
#define RepoRoot "..\.."

[Setup]
AppId={{8F3C2A61-4B7E-4D2C-9A55-6E1B0C7D3F21}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=kmizu
AppPublisherURL=https://github.com/kmizu/japanese-parler-tts
; Per-user install: no admin rights needed, and the folder stays writable for .venv and outputs.
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\JapaneseParlerTTS
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
LicenseFile={#RepoRoot}\LICENSE
OutputDir={#RepoRoot}\dist
OutputBaseFilename=JapaneseParlerTTS-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayName={#AppName}

[Languages]
Name: "japanese"; MessagesFile: "compiler:Languages\Japanese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#RepoRoot}\app.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#RepoRoot}\tts.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#RepoRoot}\pyproject.toml"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#RepoRoot}\uv.lock"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#RepoRoot}\start.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#RepoRoot}\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#RepoRoot}\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#UvExe}"; DestDir: "{app}"; Flags: ignoreversion

[Dirs]
Name: "{app}\outputs"

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\start.bat"; WorkingDir: "{app}"
Name: "{group}\{#AppName} - outputs"; Filename: "{app}\outputs"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\start.bat"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\start.bat"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: postinstall nowait skipifsilent shellexec

[UninstallDelete]
; The virtual environment is created on first launch (several GB). Generated audio in outputs\ is kept.
Type: filesandordirs; Name: "{app}\.venv"
