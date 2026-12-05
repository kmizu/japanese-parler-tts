"""Generate a single WAV from the command line.

Usage:
    uv run tts.py
    uv run tts.py "読ませたい文章" -o out.wav --model large
"""

import argparse

import soundfile as sf
import torch
from parler_tts import ParlerTTSForConditionalGeneration
from rubyinserter import add_ruby
from transformers import AutoTokenizer

MODELS = {
    "mini": "2121-8/japanese-parler-tts-mini-bate",
    "large": "2121-8/japanese-parler-tts-large-bate",
}
DEFAULT_TEXT = "こんにちは。水島さん。今日も一日お疲れ様でした。"
DEFAULT_DESCRIPTION = (
    "A female speaker with a relatively high-pitched, childlike voice speaks slowly "
    "in a gentle tone within a confined environment, resulting in a very clear audio recording."
)


def main():
    parser = argparse.ArgumentParser(description="Japanese Parler-TTS CLI")
    parser.add_argument("text", nargs="?", default=DEFAULT_TEXT, help="読ませたい日本語テキスト")
    parser.add_argument("-d", "--description", default=DEFAULT_DESCRIPTION, help="声の説明（英語）")
    parser.add_argument("-m", "--model", choices=MODELS, default="mini")
    parser.add_argument("-o", "--output", default="parler_tts_japanese_out.wav", help="出力先（.wav / .mp3）")
    parser.add_argument("-s", "--seed", type=int, default=None, help="シード（同じ声を再現したいとき）")
    parser.add_argument("--no-ruby", action="store_true", help="ルビ挿入をしない")
    args = parser.parse_args()

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device.startswith("cuda") else torch.float32
    repo_id = MODELS[args.model]

    model = ParlerTTSForConditionalGeneration.from_pretrained(repo_id, torch_dtype=dtype).to(device)
    tokenizer = AutoTokenizer.from_pretrained(repo_id)

    if args.seed is not None:
        torch.manual_seed(args.seed)

    prompt_text = args.text if args.no_ruby else add_ruby(args.text)
    desc = tokenizer(args.description, return_tensors="pt").to(device)
    prompt = tokenizer(prompt_text, return_tensors="pt").to(device)

    with torch.inference_mode():
        generation = model.generate(
            input_ids=desc.input_ids,
            attention_mask=desc.attention_mask,
            prompt_input_ids=prompt.input_ids,
            prompt_attention_mask=prompt.attention_mask,
        )
    audio = generation.to(torch.float32).cpu().numpy().squeeze().clip(-1.0, 1.0)
    sf.write(args.output, audio, model.config.sampling_rate)
    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
