# Japanese Parler-TTS Web UI

[2121-8/japanese-parler-tts](https://huggingface.co/2121-8) を使って、日本語の文章を音声にするツール。ブラウザで操作できる Gradio の Web UI と、1 回だけ実行する CLI スクリプトの 2 つがある。

- 声の特徴は英語の文章で指定する（例: "A female speaker with a high-pitched voice speaks slowly..."）
- [RubyInserter](https://github.com/getuka/RubyInserter) で漢字に読みを付けて、読み間違いを減らす
- mini（軽量・高速）と large（高品質）のモデルを切り替えられる
- シードを固定すると、同じ声を再現できる
- 生成した音声は WAV または MP3 で保存できる

## 必要なもの

- Python 3.10〜3.12
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- NVIDIA GPU（推奨。CUDA 12.4 版の PyTorch が入る。GPU がなければ CPU で動くが遅い）

## 配布パッケージで使う（Git・Python の準備不要）

[Releases](https://github.com/kmizu/japanese-parler-tts/releases) から自分の OS 用のファイルを取ってくる。

| OS | ファイル | 使い方 |
| --- | --- | --- |
| Windows (x64) | `JapaneseParlerTTS-Setup-<版>.exe` | インストールして、スタートメニューの「Japanese Parler-TTS」を起動する |
| macOS (Apple Silicon, macOS 14 以降) | `JapaneseParlerTTS-<版>-macos-arm64.dmg` | 開いて `Japanese Parler-TTS.app` を「アプリケーション」に入れ、起動する |

- どちらも中身はアプリ本体と [uv](https://docs.astral.sh/uv/) だけの小さなパッケージ。初回起動時に PyTorch などを数 GB ダウンロードするので、数分かかる。2 回目からはすぐ起動する。
- 署名していないので、初回は警告が出る。Windows は SmartScreen の「詳細情報」→「実行」、macOS は右クリック →「開く」で起動する。Windows の Smart App Control がオンの PC では、Python の拡張モジュールがブロックされて動かない。
- 保存した音声の場所: Windows はインストール先（既定は `%LOCALAPPDATA%\Programs\JapaneseParlerTTS\outputs`）、macOS は `~/Library/Application Support/Japanese Parler-TTS/outputs`。
- macOS には CUDA がないので、CPU で生成する（Windows の NVIDIA GPU より遅い）。

## セットアップ

```bash
git clone https://github.com/kmizu/japanese-parler-tts.git
cd japanese-parler-tts
uv sync
```

`uv sync` で `.venv` が作られ、PyTorch（CUDA 版）・parler-tts・RubyInserter・Gradio などがまとめて入る。初回は PyTorch のダウンロードに数分かかる。

## Web UI を起動する

### Windows: start.bat をダブルクリック

`start.bat` を実行するだけで、セットアップ（`uv sync`）から Web UI の起動、ブラウザを開くところまで自動で行う。uv が入っていなければ自動でインストールする。起動オプションは `start.bat --port 8000` のように引数で渡せる。

### コマンドで起動する

```bash
uv run app.py
```

ブラウザで http://127.0.0.1:7860 を開く（`--inbrowser` を付けると自動で開く）。初回の生成時に、Hugging Face からモデルがダウンロードされる。

### 使い方

1. 「テキスト（日本語）」に読ませたい文章を入れる
2. 「声の説明（英語）」で声の特徴を書く。プリセットをクリックして選んでもよい
3. 「生成」を押す
4. 気に入った音声ができたら、「保存形式」で WAV か MP3 を選んで「保存」を押す

保存したファイルは `outputs/` に入り、画面からもダウンロードできる。「生成時に自動保存」をオンにすると、生成のたびに自動で保存される。

同じ声で別の文章を読ませたいときは、「使用したシード」に出た値を「シード」欄に入れて生成する。

### 起動オプション

| オプション | 説明 |
| --- | --- |
| `--host 0.0.0.0` | LAN 内の別の端末から接続できるようにする |
| `--port 7860` | ポート番号を変える |
| `--share` | Gradio の公開共有リンクを発行する |
| `--inbrowser` | 起動後にブラウザを自動で開く |
| `--preload` | 起動時に mini モデルを読み込んでおく（初回生成が速くなる） |

## CLI で生成する

```bash
# デフォルトの文章と声で parler_tts_japanese_out.wav を作る
uv run tts.py

# 文章・出力先・モデル・シードを指定する（.mp3 にすると MP3 で保存）
uv run tts.py "今日はいい天気ですね。" -o hello.mp3 --model large --seed 42
```

| オプション | 説明 |
| --- | --- |
| `-d`, `--description` | 声の説明（英語） |
| `-m`, `--model` | `mini`（デフォルト）または `large` |
| `-o`, `--output` | 出力ファイル。拡張子で WAV / MP3 が決まる |
| `-s`, `--seed` | シード。同じ値なら同じ声になる |
| `--no-ruby` | ルビ挿入をしない |

## 配布パッケージをビルドする

`.github/workflows/build.yml` が、Windows のインストーラー（Inno Setup）と macOS の `.dmg` を作る。

- `v0.1.0` のようなタグを push すると、両方をビルドして GitHub Release に添付する
- PR や手動実行（Actions タブの「Run workflow」）では、ビルド結果を Artifacts としてアップロードするだけ

```bash
git tag v0.1.0
git push origin v0.1.0
```

パッケージの中身は `packaging/` にある（`windows/installer.iss`、`macos/build_dmg.sh` など）。

## トラブルシューティング

**モデルのダウンロードで `401 Unauthorized` が出る**

以前ログインした Hugging Face のトークンが期限切れになっている可能性がある。モデルは公開されているので、ログインし直すか、トークンを使わずにダウンロードする。

```bash
# ログインし直す
uv run hf auth login

# またはトークンを使わずに起動する（PowerShell）
$env:HF_HUB_DISABLE_IMPLICIT_TOKEN="1"; uv run app.py
```

**`cannot import name 'runtime_version' from 'google.protobuf'` が出る**

sentencepiece と protobuf のバージョンが合っていない。`pyproject.toml` では sentencepiece を 0.2.0 に固定しているので、`uv sync` をやり直す。

## クレジット

- モデル: [2121-8/japanese-parler-tts](https://huggingface.co/2121-8)
- [huggingface/parler-tts](https://github.com/huggingface/parler-tts)
- [getuka/RubyInserter](https://github.com/getuka/RubyInserter)

モデルの利用条件は、それぞれの Hugging Face のモデルページを確認してください。

## ライセンス

このリポジトリのコードは [MIT License](LICENSE)。モデルと依存ライブラリには、それぞれのライセンスが適用される。
