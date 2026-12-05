"""Japanese Parler-TTS Web UI (Gradio)."""

from __future__ import annotations

import argparse
import random
import re
import sys
import tempfile
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import gradio as gr
import numpy as np
import soundfile as sf
import torch
from parler_tts import ParlerTTSForConditionalGeneration
from rubyinserter import add_ruby
from transformers import AutoTokenizer


def _silence_proactor_connection_reset() -> None:
    """Windows の asyncio で、ブラウザ側が接続を閉じたときに出る無害な
    ConnectionResetError (WinError 10054) のトレースバックを抑止する。"""
    if sys.platform != "win32":
        return
    from asyncio.proactor_events import _ProactorBasePipeTransport

    original = _ProactorBasePipeTransport._call_connection_lost

    def _call_connection_lost(self, exc):
        try:
            original(self, exc)
        except ConnectionResetError:
            # 元の処理は sock.shutdown() で例外になると後片付けを飛ばすので、ここで済ませる
            if self._sock is not None:
                self._sock.close()
                self._sock = None
            if self._server is not None:
                self._server._detach()
                self._server = None
            self._called_connection_lost = True

    _ProactorBasePipeTransport._call_connection_lost = _call_connection_lost


_silence_proactor_connection_reset()

MODELS = {
    "mini (軽量・高速)": "2121-8/japanese-parler-tts-mini-bate",
    "large (高品質)": "2121-8/japanese-parler-tts-large-bate",
}

ROOT = Path(__file__).parent
OUTPUT_DIR = ROOT / "outputs"

DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"
DTYPE = torch.float16 if DEVICE.startswith("cuda") else torch.float32

DEFAULT_TEXT = "こんにちは。水島さん。今日も一日お疲れ様でした。"
DEFAULT_DESCRIPTION = (
    "A female speaker with a relatively high-pitched, childlike voice speaks slowly "
    "in a gentle tone within a confined environment, resulting in a very clear audio recording."
)

DESCRIPTION_PRESETS = [
    [DEFAULT_DESCRIPTION],
    ["A female speaker with a slightly high-pitched voice speaks quickly and cheerfully, with very clear audio."],
    ["A male speaker with a low-pitched voice delivers his words at a moderate pace in a calm tone, with very clear audio."],
    ["A female speaker speaks in a whisper, very slowly and softly, in a quiet room with very clear audio."],
]


@lru_cache(maxsize=2)
def load_model(repo_id: str):
    print(f"Loading {repo_id} on {DEVICE} ...", flush=True)
    model = ParlerTTSForConditionalGeneration.from_pretrained(repo_id, torch_dtype=DTYPE).to(DEVICE)
    model.eval()
    tokenizer = AutoTokenizer.from_pretrained(repo_id)
    print("Model loaded.", flush=True)
    return model, tokenizer


@torch.inference_mode()
def generate_speech(text: str, description: str, model_name: str, use_ruby: bool, seed, fmt: str, auto_save: bool):
    if not text or not text.strip():
        raise gr.Error("テキストを入力してね")
    if not description or not description.strip():
        description = DEFAULT_DESCRIPTION

    model, tokenizer = load_model(MODELS[model_name])

    processed = add_ruby(text) if use_ruby else text
    # ランダム時も実際に使ったシードを残して、同じ声を再現できるようにする
    seed = int(seed) if seed is not None and int(seed) >= 0 else random.randint(0, 2**31 - 1)
    torch.manual_seed(seed)

    desc = tokenizer(description, return_tensors="pt").to(DEVICE)
    prompt = tokenizer(processed, return_tensors="pt").to(DEVICE)

    generation = model.generate(
        input_ids=desc.input_ids,
        attention_mask=desc.attention_mask,
        prompt_input_ids=prompt.input_ids,
        prompt_attention_mask=prompt.attention_mask,
    )
    audio = np.clip(generation.to(torch.float32).cpu().numpy().squeeze(), -1.0, 1.0)
    sr = model.config.sampling_rate

    preview = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
    preview.close()
    sf.write(preview.name, audio, sr)

    last = {"audio": audio, "sr": sr, "text": text, "seed": seed}
    file_out, status = (None, "")
    if auto_save:
        file_out, status = save_audio(last, fmt)
    return preview.name, processed, seed, last, file_out, status


def save_audio(last: dict | None, fmt: str):
    if not last:
        raise gr.Error("先に音声を生成してね")
    ext = "mp3" if fmt == "MP3" else "wav"
    OUTPUT_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    label = re.sub(r'[\\/:*?"<>|\s。、！？!?.,]+', "_", last["text"].strip())[:20].strip("_") or "voice"
    path = OUTPUT_DIR / f"{stamp}_{label}_s{last['seed']}.{ext}"
    if ext == "mp3":
        sf.write(path, last["audio"], last["sr"], format="MP3")
    else:
        sf.write(path, last["audio"], last["sr"], subtype="PCM_16")
    return str(path), f"保存したよ: `{path.relative_to(ROOT)}`"


def build_ui() -> gr.Blocks:
    with gr.Blocks(title="日本語 Parler-TTS") as demo:
        gr.Markdown(f"# 日本語 Parler-TTS\nデバイス: `{DEVICE}`")
        last_audio = gr.State(None)

        with gr.Row():
            with gr.Column():
                text_input = gr.Textbox(label="テキスト（日本語）", value=DEFAULT_TEXT, lines=4)
                description_input = gr.Textbox(label="声の説明（英語）", value=DEFAULT_DESCRIPTION, lines=3)
                gr.Examples(DESCRIPTION_PRESETS, inputs=[description_input], label="説明プリセット")
                with gr.Row():
                    model_input = gr.Dropdown(list(MODELS), value=list(MODELS)[0], label="モデル")
                    seed_input = gr.Number(value=-1, precision=0, label="シード（-1でランダム）")
                ruby_input = gr.Checkbox(value=True, label="ルビ挿入（読み補正）")
                generate_btn = gr.Button("生成", variant="primary")

            with gr.Column():
                audio_output = gr.Audio(label="生成された音声", type="filepath")
                processed_output = gr.Textbox(label="モデルに渡したテキスト", interactive=False)
                used_seed = gr.Number(label="使用したシード", precision=0, interactive=False)

                with gr.Group():
                    with gr.Row():
                        fmt_input = gr.Radio(["WAV", "MP3"], value="WAV", label="保存形式")
                        auto_save_input = gr.Checkbox(value=False, label="生成時に自動保存")
                    save_btn = gr.Button("保存")
                save_status = gr.Markdown()
                file_output = gr.File(label="保存したファイル", interactive=False)

        generate_btn.click(
            generate_speech,
            inputs=[text_input, description_input, model_input, ruby_input, seed_input, fmt_input, auto_save_input],
            outputs=[audio_output, processed_output, used_seed, last_audio, file_output, save_status],
        )
        save_btn.click(save_audio, inputs=[last_audio, fmt_input], outputs=[file_output, save_status])
    return demo


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=7860)
    parser.add_argument("--share", action="store_true")
    parser.add_argument("--inbrowser", action="store_true", help="起動後にブラウザを自動で開く")
    parser.add_argument("--preload", action="store_true", help="起動時にデフォルトモデルを読み込む")
    args = parser.parse_args()

    if args.preload:
        load_model(MODELS[list(MODELS)[0]])

    build_ui().queue().launch(
        server_name=args.host, server_port=args.port, share=args.share, inbrowser=args.inbrowser
    )


if __name__ == "__main__":
    main()
