"""Verify the exact offline speech assets and third-party files for the Windows build."""

import hashlib
import sys
import urllib.request
from importlib.metadata import version
from pathlib import Path

MODEL_REVISION = "ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66"
MODEL = {
    "config.json": "56a6d8110d311f19c8f0471e562832c7527f146b567275bfca59fcf7c184da9a",
    "model.bin": "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9",
    "tokenizer.json": "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
    "vocabulary.txt": "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913",
}
VAD = "4cbf549b8326f60f80f2536d9eefeb450a9abe83365a098031c89719f1be17d2"
NOTICES = {
    "PortAudio-LICENSE.txt": (
        "https://raw.githubusercontent.com/PortAudio/portaudio/v19.7.0/LICENSE.txt",
        "ec52a1952d701f94e5135719a47376da4ee0b4a0201f1cafb49f61db6480ac3d",
    ),
    "Whisper-LICENSE.txt": (
        "https://raw.githubusercontent.com/openai/whisper/main/LICENSE",
        "b5d65a59060e68c4ff940e1eddfa6f94b2d68fdf58ed7f4dd57721c997e35e9d",
    ),
    "Silero-VAD-LICENSE.txt": (
        "https://raw.githubusercontent.com/snakers4/silero-vad/v6.0/LICENSE",
        "2e63e9a38b6e8fc0c7bc37ce174caca1862870856c6daf5697cfb785e925520b",
    ),
    "tokenizers-0.23.3-LICENSE.txt": (
        "https://raw.githubusercontent.com/huggingface/tokenizers/v0.23.3/LICENSE",
        "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4",
    ),
    "soxr-1.2.0.tar.gz": (
        "https://files.pythonhosted.org/packages/e4/a7/cd99c520343c2e080704912d1cf3c94afcbc4ff1e7c6f3360b9a0d272641/soxr-1.2.0.tar.gz",
        "e48aa895fe907029c83b0c3b3e711514d99fc70caf5cb30e85f932b797fefeef",
    ),
    "tqdm-4.70.2.tar.gz": (
        "https://files.pythonhosted.org/packages/68/5d/76f17d96e65e5f163a14e16be5e52e6b86aab549c9fd36a016e731256081/tqdm-4.70.2.tar.gz",
        "ade66c02b42aad5b97ae4ac56d6a3811e1bba404be081ae325e95d510f39079c",
    ),
}


def verified(path, expected):
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == expected


def check_model(model):
    for name, digest in MODEL.items():
        if not verified(model / name, digest):
            raise ValueError(f"Missing or unexpected speech asset: {name}")


def prepare(model):
    if not all(verified(model / name, digest) for name, digest in MODEL.items()):
        from faster_whisper.utils import download_model

        download_model("base", output_dir=str(model), revision=MODEL_REVISION)
    check_model(model)


def collect(model, app, notices):
    check_model(model)
    if not verified(app / "faster_whisper/assets/silero_vad_v6.onnx", VAD):
        raise ValueError("Missing or unexpected Silero VAD model.")
    for name in ("soxr", "tqdm"):
        if f"{name}-{version(name)}.tar.gz" not in NOTICES:
            raise ValueError(f"Missing matching source archive for {name}.")
    if f"tokenizers-{version('tokenizers')}-LICENSE.txt" not in NOTICES:
        raise ValueError("Missing matching license for tokenizers.")
    notices.mkdir(parents=True, exist_ok=True)
    for name, (url, digest) in NOTICES.items():
        path = notices / name
        if verified(path, digest):
            continue
        with urllib.request.urlopen(url, timeout=40) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected third-party file: {name}")
        path.write_bytes(data)
    (notices / "Whisper-model.txt").write_text(
        f"Systran/faster-whisper-base, revision {MODEL_REVISION} (MIT)\n", encoding="utf-8",
    )


if __name__ == "__main__":
    if len(sys.argv) == 2:
        prepare(Path(sys.argv[1]))
    elif len(sys.argv) == 4:
        collect(*(Path(arg) for arg in sys.argv[1:]))
    else:
        raise SystemExit("Usage: build_assets.py MODEL [APP NOTICES]")
