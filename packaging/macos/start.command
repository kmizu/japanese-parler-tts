#!/bin/bash
# Japanese Parler-TTS launcher (macOS). Opened in Terminal by the .app bundle.
#
# The .app itself is never written to: the app sources are copied to
# ~/Library/Application Support/Japanese Parler-TTS, and the virtual environment
# and generated audio (outputs/) live there.
set -euo pipefail

RES="$(cd "$(dirname "$0")" && pwd)"
DATA="$HOME/Library/Application Support/Japanese Parler-TTS"

echo "== Japanese Parler-TTS =="
mkdir -p "$DATA/outputs"
for f in app.py tts.py pyproject.toml uv.lock README.md LICENSE; do
    cp -f "$RES/app/$f" "$DATA/$f"
done

if command -v uv >/dev/null 2>&1; then
    UV="$(command -v uv)"
else
    UV="$RES/uv"
fi

cd "$DATA"
echo "依存パッケージを確認しています...（初回は数 GB のダウンロードがあり、数分かかります）"
if ! "$UV" sync; then
    echo
    echo "uv sync に失敗しました。このウィンドウの内容を確認してください。"
    read -r -p "Enter キーで閉じます..." _
    exit 1
fi

echo "Web UI を起動します。終了するにはこのウィンドウを閉じるか Ctrl+C を押してください。"
echo "生成した音声の保存先: $DATA/outputs"
exec "$UV" run app.py --inbrowser "$@"
