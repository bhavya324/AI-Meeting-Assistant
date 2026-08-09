"""
One-time conversion script: Oriserve/Whisper-Hindi2Hinglish-Swift → CTranslate2 format.
Bypasses the dtype kwarg issue in ct2-transformers-converter by patching load_model.
"""
import os
import shutil
import torch
import ctranslate2
from ctranslate2.converters.transformers import TransformersConverter
from transformers import WhisperForConditionalGeneration

OUTPUT_DIR = "./models/whisper-hinglish"

# ── Patch: strip dtype=None from from_pretrained() call ──────────────────────
_orig_load_model = TransformersConverter.load_model

def _patched_load_model(self, model_class, model_name_or_path, **kwargs):
    kwargs.pop("dtype", None)          # remove dtype — not accepted by Whisper init
    kwargs.pop("config", None)         # let from_pretrained reload config itself
    print(f"Loading model {model_name_or_path} on CPU (float32)...")
    return model_class.from_pretrained(model_name_or_path, torch_dtype=torch.float32)

TransformersConverter.load_model = _patched_load_model
# ─────────────────────────────────────────────────────────────────────────────

if os.path.exists(OUTPUT_DIR):
    shutil.rmtree(OUTPUT_DIR)

print("Starting conversion to CTranslate2 int8 format...")
converter = TransformersConverter(
    model_name_or_path="Oriserve/Whisper-Hindi2Hinglish-Swift",
    low_cpu_mem_usage=True,
)
converter.convert(OUTPUT_DIR, quantization="int8", force=True)

# Copy required tokenizer/processor files
from huggingface_hub import snapshot_download
import glob

cache_dir = os.path.expanduser(
    "~/.cache/huggingface/hub/models--Oriserve--Whisper-Hindi2Hinglish-Swift"
)
snapshot_dirs = glob.glob(os.path.join(cache_dir, "snapshots", "*"))
if snapshot_dirs:
    src = snapshot_dirs[0]
    for f in ["tokenizer.json", "vocab.json", "merges.txt", "tokenizer_config.json",
              "preprocessor_config.json", "special_tokens_map.json", "normalizer.json"]:
        src_f = os.path.join(src, f)
        if os.path.exists(src_f):
            shutil.copy(src_f, OUTPUT_DIR)
            print(f"Copied {f}")

print(f"\n✅ Conversion complete! Model saved to: {OUTPUT_DIR}")
print("Update .env: WHISPER_MODEL=./models/whisper-hinglish")
