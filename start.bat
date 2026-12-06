@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

rem --- uv を探す（同梱版 → PATH → 既定のインストール先） ---
set "UV=uv"
if exist "%~dp0uv.exe" (
    set "UV=%~dp0uv.exe"
    goto :uv_found
)
where uv >nul 2>nul
if errorlevel 1 (
    if exist "%USERPROFILE%\.local\bin\uv.exe" (
        set "UV=%USERPROFILE%\.local\bin\uv.exe"
    ) else (
        echo uv が見つからないため、公式インストーラ https://astral.sh/uv でインストールします...
        powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
        if not exist "%USERPROFILE%\.local\bin\uv.exe" (
            echo uv のインストールに失敗しました。
            goto :fail
        )
        set "UV=%USERPROFILE%\.local\bin\uv.exe"
    )
)

:uv_found

rem --- システムの Python（python.org 版など署名済み）を uv 管理版より優先する。 ---
rem     Smart App Control 等で uv 管理の Python がブロックされる環境向け。無ければ uv 管理版を使う。
if not defined UV_PYTHON_PREFERENCE set "UV_PYTHON_PREFERENCE=system"

rem --- 依存パッケージを揃える（初回は数分かかる） ---
echo 依存パッケージを確認しています...
call "%UV%" sync
if errorlevel 1 (
    echo uv sync に失敗しました。
    goto :fail
)

rem --- Web UI を起動してブラウザを開く（追加の引数はそのまま app.py に渡す） ---
echo Web UI を起動します。終了するにはこのウィンドウを閉じるか Ctrl+C を押してください。
call "%UV%" run app.py --inbrowser %*
if errorlevel 1 goto :fail
exit /b 0

:fail
echo.
pause
exit /b 1
