#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import mlx.core as mx
import mlx.utils as mlx_utils
from mlx_qwen3_asr.convert import quantize_model
from mlx_qwen3_asr.load_models import load_model


TOKENIZER_FILES = (
    "README.md",
    "chat_template.json",
    "config.json",
    "generation_config.json",
    "merges.txt",
    "preprocessor_config.json",
    "special_tokens_map.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "vocab.json",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Quantize Qwen Lyrics-Viet for Apple MLX")
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--bits", type=int, choices=(4, 8), default=8)
    parser.add_argument("--group-size", type=int, choices=(32, 64, 128), default=64)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    model_path = args.model.resolve()
    output_dir = args.output_dir.resolve()
    if not (model_path / "config.json").is_file():
        raise SystemExit(f"Missing Qwen config: {model_path}")
    if not list(model_path.glob("*.safetensors")):
        raise SystemExit(f"Missing Qwen weights: {model_path}")

    model, _ = load_model(str(model_path), dtype=mx.float16)
    quantize_model(model, bits=args.bits, group_size=args.group_size)
    mx.eval(model.parameters())

    output_dir.mkdir(parents=True, exist_ok=True)
    flat_weights = dict(mlx_utils.tree_flatten(model.parameters()))
    mx.save_safetensors(str(output_dir / "weights.safetensors"), flat_weights)
    for filename in TOKENIZER_FILES:
        source = model_path / filename
        if source.is_file():
            shutil.copy2(source, output_dir / filename)
    (output_dir / "quantization_config.json").write_text(
        json.dumps(
            {
                "bits": args.bits,
                "group_size": args.group_size,
                "source_model": "sunbv56/Qwen3-ASR-1.7B-Lyrics-Viet",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Saved {args.bits}-bit MLX model to {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
