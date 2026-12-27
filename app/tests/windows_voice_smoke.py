"""Optional local Windows integration test. The synth writes to WAV, never to the speakers."""

import argparse
import asyncio
import json
import os
import subprocess
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from win32com.client import Dispatch


def synthesize(language, text, path):
    speech = Dispatch("SAPI.SpVoice")
    voices = speech.GetVoices(f"Language={language}")
    if not voices.Count:
        raise RuntimeError(f"No Windows SAPI voice installed for LCID {language}.")
    speech.Voice = voices.Item(0)
    stream = Dispatch("SAPI.SpFileStream")
    stream.Format.Type = 18  # SAFT16kHz16BitMono
    stream.Open(str(path), 3, False)
    try:
        speech.AudioOutputStream = stream
        speech.Speak(text)
    finally:
        stream.Close()


async def check_mcp(exe, directory):
    parameters = StdioServerParameters(
        command=str(exe), args=["mcp"], env={"LOCALAPPDATA": str(directory)},
    )
    async with stdio_client(parameters) as (read, write), ClientSession(read, write) as session:
        hello = await session.initialize()
        names = {tool.name for tool in (await session.list_tools()).tools}
        if hello.server_info.name != "Codex Voice Control" or len(names) != 9 or "notify_answer_ready" not in names:
            raise RuntimeError(f"Unexpected MCP server: {hello.server_info.name}, {names}")
        # Exercise the automation worker without touching a browser window.
        for action, args, expected in (
            ("browser_type", {"text": ""}, "1500"),
            ("browser_click", {"label": ""}, "przycisku"),
        ):
            result = await session.call_tool(action, args)
            if not result.is_error or expected not in str(result.content):
                raise RuntimeError(f"Unexpected result from {action}: {result.content}")
        print("MCP OK, nine tools registered, worker validation OK", flush=True)


def smoke(exe, model, directory):
    for option in ("--version", "--list-devices", "--check-automation"):
        result = subprocess.run(
            [str(exe), "voice", option], check=False, capture_output=True, timeout=60,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if result.returncode:
            raise RuntimeError(f"{option}: {result.stderr!r}")
        print(option, "OK", flush=True)
    asyncio.run(asyncio.wait_for(check_mcp(exe, directory), 90))
    local = directory / "Codex Voice Control"
    local.mkdir(exist_ok=True)
    tests = {
        "pl": ("415", ["Friday, zgłoś się", "Friday, jesteś?", "Friday, słuchaj", "Friday, a co myślisz?"],
               "bez odbioru", ["Friday", "Dobra, słuchaj", "Hej, jesteś?"]),
        "en": ("409", ["Hello Friday"], "Goodbye Friday", ["Friday", "What are you doing?"]),
    }
    for language, (lcid, starts, stop, negatives) in tests.items():
        settings = {"starts": starts, "stops": [stop], "speech_language": language,
                    "ui_locale": "pl-PL" if language == "pl" else "en"}
        (local / "frazy.json").write_text(json.dumps(settings), encoding="utf-8")
        for index, phrase in enumerate([*starts, stop, *negatives]):
            path = directory / f"{language}-{index}.wav"
            synthesize(lcid, phrase, path)
            expected = "start" if phrase in starts else "stop" if phrase == stop else "brak"
            result = subprocess.run(
                [str(exe), "voice", "--model-dir", str(model), "--from-wav", str(path)],
                env={**os.environ, "LOCALAPPDATA": str(directory), "PYTHONUTF8": "1"},
                check=False, capture_output=True, timeout=90, creationflags=subprocess.CREATE_NO_WINDOW,
            )
            if result.returncode or not result.stdout.startswith(f"{expected}:".encode()):
                raise RuntimeError(f"{phrase!r}: expected {expected}, got {result.stdout!r} {result.stderr!r}")
            print(f"{phrase!r} -> {expected}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("executable", type=Path)
    parser.add_argument("model", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        smoke(args.executable.resolve(strict=True), args.model.resolve(strict=True), Path(temp))
