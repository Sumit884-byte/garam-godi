"""Pre-record every fixed sentence the app speaks, with the Kokoro voice, as small MP3s.

    python infra/make_voice.py

Writes web/public/voice/<hash>.mp3 and web/src/voice.json (sentence -> file). The web app plays
these clips for "read aloud" and falls back to the browser voice for any sentence not listed,
such as a reply the language model worded itself. Run it again after changing backend/texts.py.

Needs kokoro-onnx, soundfile and ffmpeg, with kokoro-v1.0.onnx and voices-v1.0.bin in
$KOKORO_DIR (default ~/.cache/kokoro-onnx). Runs offline.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
import seed  # noqa: E402
import texts  # noqa: E402

VOICE = "hf_alpha"  # Kokoro's Hindi female voice, used for English too so it sounds like one person
LANG = {"hi": "hi", "en": "en-us"}
SPEED = 0.92
OUT = ROOT / "web/public/voice"
MANIFEST = ROOT / "web/src/voice.json"

# Must match sentences() in web/src/voice.js.
SENTENCE = re.compile(r"[^।.?!]+[।.?!]*")


def sentences(text):
    return [" ".join(s.split()) for s in SENTENCE.findall(text) if s.strip()]


def strings(value, lang):
    """Every hi/en string inside the nested dicts of texts.py."""
    if isinstance(value, dict):
        if lang in value and isinstance(value[lang], str):
            yield value[lang]
        for v in value.values():
            if isinstance(v, dict):
                yield from strings(v, lang)


def all_texts():
    names = {"en": [h[1] for h in seed.HOUSEHOLDS]}
    names["hi"] = [seed.NAMES_HI[n] for n in names["en"]]
    for lang in texts.LANGS:
        for table in (texts.REASONS, texts.GUIDE, texts.QUESTIONS, texts.RESULT, texts.UNCLEAR, texts.THANKS,
                      texts.ASHA_TOLD, texts.ASHA_NOT_TOLD, texts.ASHA_LISTED, texts.NOT_SURE):
            for s in strings(table, lang):
                yield lang, s
        for greeting in (texts.GREETING, texts.GREETING_COLD):
            for name in names[lang]:
                yield lang, greeting[lang].format(name=name)


def main():
    from kokoro_onnx import Kokoro

    d = Path(os.environ.get("KOKORO_DIR", Path.home() / ".cache/kokoro-onnx"))
    kokoro = Kokoro(str(d / "kokoro-v1.0.onnx"), str(d / "voices-v1.0.bin"))
    OUT.mkdir(parents=True, exist_ok=True)

    wanted = {}
    for lang, text in all_texts():
        for s in sentences(text):
            wanted[f"{lang}|{s}"] = (lang, s)

    manifest, made = {}, 0
    for key, (lang, s) in sorted(wanted.items()):
        name = hashlib.sha1(key.encode()).hexdigest()[:12] + ".mp3"
        manifest[key] = name
        if (OUT / name).exists():
            continue
        audio, rate = kokoro.create(s, voice=VOICE, speed=SPEED, lang=LANG[lang])
        audio = audio / max(float(np.abs(audio).max()), 1e-6) * 0.9  # even loudness, no clipping
        with tempfile.NamedTemporaryFile(suffix=".wav") as wav:
            sf.write(wav.name, audio, rate)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav.name, "-ac", "1", "-b:a", "40k",
                            str(OUT / name)], check=True)
        made += 1
        print(f"  {name}  {s}")

    for old in OUT.glob("*.mp3"):  # drop clips for sentences that no longer exist
        if old.name not in manifest.values():
            old.unlink()
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    size = sum(f.stat().st_size for f in OUT.glob("*.mp3")) / 1e6
    print(f"{len(manifest)} sentences, {made} newly recorded, {size:.1f} MB in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
