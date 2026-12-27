"""Reproduce the Windows microphone test with synthetic audio only."""

import argparse
import sys
import tempfile
from pathlib import Path

import numpy as np
import soxr
from windows_voice_smoke import synthesize

BLOCK = 2400  # 50 ms at 48 kHz
CONDITIONS = ((0.35, 0.0007), (0.14, 0.0014), (0.08, 0.0028))
CASES = (
    ("415", "pl", ("Friday, jesteś?", "bez odbioru", "Friday", "Dobra, słuchaj")),
    ("409", "en", ("Start conversation", "End conversation", "Hello Friday", "Friday")),
)


def samples(friday):
    with tempfile.TemporaryDirectory() as temp:
        for lcid, lang, phrases in CASES:
            for index, phrase in enumerate(phrases):
                path = Path(temp) / f"{lang}-{index}.wav"
                synthesize(lcid, phrase, path)
                audio = np.pad(friday.read_wave(path), (12800, 14400))
                audio = soxr.resample(audio, friday.RATE, 48000)
                audio = np.pad(audio, (0, -len(audio) % BLOCK))
                yield lang, phrase, audio, ("start", "stop", None, None)[index]


def run(model_path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import friday
    from voice_settings import DEFAULT_STARTS

    model = friday.WhisperModel(str(model_path), device="cpu", compute_type="int8",
                                cpu_threads=4, local_files_only=True)
    fixtures = list(samples(friday))
    failures = 0
    for warmup in (0, 160):
        for gain, noise in CONDITIONS:
            rng = np.random.default_rng(42)
            for lang, phrase, audio, expected in fixtures:
                starts = DEFAULT_STARTS if lang == "pl" else ("Start conversation",)
                stops = ("bez odbioru",) if lang == "pl" else ("End conversation",)
                mic = friday.Microphone("test", 48000, 1, friday.Utterances(48000))
                mixed = audio * gain + rng.normal(0, noise, len(audio))
                leading = rng.normal(0, noise, BLOCK * warmup)
                blocks = (np.concatenate((leading, mixed)) * 32767).astype(np.int16).reshape(-1, BLOCK)
                seen = []
                for block in blocks:
                    for clip in mic.add(block.tobytes()):
                        command, _ = friday.recognize(model, clip, starts, stops, lang)
                        if command:
                            seen.append(command)
                if seen != ([expected] if expected else []):
                    failures += 1
                    print(f"{phrase!r} expected {expected}, heard {seen}", flush=True)
            print(f"Warm-up {warmup / 20:g} s, gain {gain}, noise {noise}, cumulative errors {failures}",
                  flush=True)
    if failures:
        raise SystemExit(f"{failures} audio cases failed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    run(parser.parse_args().model.resolve(strict=True))
