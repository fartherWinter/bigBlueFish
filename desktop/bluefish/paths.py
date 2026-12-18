import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else ROOT / ".cache"
MODEL = ASSETS / "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17"
FISH = ASSETS / "shenshen" / "anim"
ICON = ASSETS / "upstream" / "assets" / "icon.ico"
