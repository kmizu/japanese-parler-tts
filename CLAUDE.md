# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Japanese Text-to-Speech synthesis using the Parler TTS models (`2121-8/japanese-parler-tts-{mini,large}-bate`) from Hugging Face.

## Setup / Running

Dependencies are managed with uv via `pyproject.toml` (torch from the CUDA 12.4 index on Windows/Linux; `parler-tts`, `rubyinserter` and the transitive `descript-audiotools` come from pinned GitHub archive tarballs, not git URLs, so `uv sync` works without Git).

```bash
uv sync
uv run app.py        # Gradio Web UI on http://127.0.0.1:7860 (--inbrowser to auto-open)
start.bat            # Windows one-click: finds or auto-installs uv, uv sync, launches UI in browser
uv run tts.py        # CLI one-shot (see `uv run tts.py -h`)
```

## Notes

- Launcher packages: `.github/workflows/build.yml` builds a Windows Inno Setup installer (`packaging/windows/installer.iss`) and a macOS arm64 `.dmg` (`packaging/macos/build_dmg.sh`) on `v*` tags and publishes a Release. They bundle sources + uv only; deps install on first launch. To bump a GitHub-sourced dep, change its archive URL (commit SHA) in `pyproject.toml` and run `uv lock`.

- `start.bat` must keep CRLF line endings (`.gitattributes`: `*.bat eol=crlf`); it is UTF-8 with `chcp 65001`.

- Generated audio from the Web UI is saved to `outputs/` (WAV or MP3, via soundfile/libsndfile).
- `sentencepiece` is pinned `<0.2.1` because `descript-audiotools` caps protobuf below 5.
- torch / torchaudio come from the PyTorch cu124 index (`[tool.uv.sources]`).

## Architecture

1. **Device Selection**: CUDA if available (fp16), otherwise CPU (fp32)
2. **Model Loading**: `app.py` loads models lazily and caches them (`load_model`, lru_cache)
3. **Text Processing**: `rubyinserter.add_ruby` inserts readings for proper Japanese pronunciation
4. **Generation**: two inputs
   - `description`: English text describing voice characteristics (pitch, tone, speed)
   - `prompt`: Japanese text to synthesize
5. **Output**: WAV at the model's native sampling rate
