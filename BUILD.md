# Building the Windows installer

Use Windows x64, PowerShell, `uv`, the MSVC C++ build tools, and NSIS with `makensis.exe` available. Run these commands from the repository root:

```powershell
cd app
.\Przygotuj.cmd
uv pip install --python .\.venv\Scripts\python.exe nuitka==4.4.4 zstandard==0.26.0
& .\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
& '.\Zbuduj instalator.ps1'
```

The installer is written to the repository root by default. Pass `-Destination` to choose another path. The Windows runtime pins are in `app/windows.lock`. The build verifies four Whisper files, the Silero model and the downloaded license and source files. It includes the stable ABI loader `python3.dll` and `vcruntime140_1.dll` from the build interpreter. The startup checks exercise the compiled command line and Windows UI Automation. The script also compares the installer version to `branding.py`. Use a fresh build directory after changing dependencies. Use `-ReuseBuild` only for packaging an unchanged application.

To test the compiled app without touching a microphone or a chat, run `python -B tests/windows_voice_smoke.py <Cvc.exe> <model-directory>` with the project environment. This requires Windows SAPI voices for Polish and US English. The test synthesizes WAV files and uses temporary settings.

To check the settings window, run `python -B tests/windows_settings_matrix.py` from `app` in the same environment. It uses a private Windows desktop, sample preferences and a simulated chat. It checks control bounds and label widths across all locales and layouts at 96 and 144 DPI. It needs no microphone, Codex session or access to the user's visible desktop.

The build imports `comtypes.client` before compilation so a new virtual environment contains the `comtypes.gen` package. Machine-specific bindings are excluded from the bundle. The application generates them in memory on the destination machine. A failed `--check-automation` startup check stops packaging.

Run `python -B tests/windows_audio_matrix.py .models/whisper-base` from `app` with that environment for 48 synthetic speech and noise cases. These use the source listener and the active environment's CPU runtime. The matrix covers immediate start and eight seconds of warm-up at three signal levels. Results can vary with the installed SAPI voices and runtime.

For the CPU runtime used in the public beta, build CTranslate2 at the revision and with the options listed in [Third-party software](THIRD_PARTY_NOTICES.md). Build its Release target into `out\Release` and pass the CTranslate2 checkout directory to `-CpuRuntimeSource`. The script replaces the runtime DLL and gathers the corresponding license notices.
