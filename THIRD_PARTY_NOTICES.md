# Third-party software

Codex Voice Control is distributed separately from the third-party components listed below. Their licenses and notices apply independently. The Windows installer includes the applicable upstream notices in the `licenses` directory.

| Component | Version and license | Corresponding source |
| --- | --- | --- |
| Python-SoXR and libsoxr | Python-SoXR 1.2.0, LGPL-2.1-or-later | [Source including libsoxr](https://files.pythonhosted.org/packages/e4/a7/cd99c520343c2e080704912d1cf3c94afcbc4ff1e7c6f3360b9a0d272641/soxr-1.2.0.tar.gz), included in `licenses` |
| tqdm | 4.70.2, MIT and MPL-2.0 | [Source](https://files.pythonhosted.org/packages/68/5d/76f17d96e65e5f163a14e16be5e52e6b86aab549c9fd36a016e731256081/tqdm-4.70.2.tar.gz), included in `licenses` |
| Silero VAD | v6, MIT | [Source and license](https://github.com/snakers4/silero-vad/tree/v6.0). The ONNX model comes from faster-whisper. |
| Hugging Face Tokenizers | 0.23.3, Apache-2.0 | [Source](https://github.com/huggingface/tokenizers/tree/v0.23.3) and [license](https://github.com/huggingface/tokenizers/blob/v0.23.3/LICENSE). The installer includes the license separately from the Python wheel. |
| MCP Python SDK and mcp-types | 2.4.1, MIT | [SDK](https://pypi.org/project/mcp/2.4.1/), [protocol types](https://pypi.org/project/mcp-types/2.4.1/) |
| faster-whisper | 1.2.1, MIT | [Upstream source](https://github.com/SYSTRAN/faster-whisper/tree/v1.2.1). The installer uses the NumPy input path and disables the optional PyAV file decoder at build time. |
| CTranslate2 | 4.9.5, MIT | [Source revision and pinned submodules](https://github.com/OpenNMT/CTranslate2/tree/9682411cc1fe1251617838ea02e70fa91112159b). The CPU build uses Ruy and CTranslate2's internal threading. |
| PortAudio | MIT | [Upstream source and license](https://github.com/PortAudio/portaudio/tree/v19.7.0). The installer includes the standard Windows audio backends. |
| Whisper base model | Systran conversion of OpenAI Whisper base, MIT | [Packaged model revision](https://huggingface.co/Systran/faster-whisper-base/tree/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66) |

The SoXR extension is a separate file at `app/soxr/soxr_ext.pyd`. It may be replaced with a compatible build. The terms for the application do not restrict modification of LGPL components or reverse engineering for debugging such modifications.

The CTranslate2 CPU build uses the upstream source, including its pinned `spdlog`, `cpu_features` and `ruy` submodules. Build it with MSVC using `-DBUILD_SHARED_LIBS=ON -DBUILD_CLI=OFF -DBUILD_TESTS=OFF -DWITH_MKL=OFF -DWITH_DNNL=OFF -DWITH_RUY=ON -DWITH_CUDA=OFF -DOPENMP_RUNTIME=NONE`. The bundled DLL is built in Release configuration.

The compatibility table app/codex_voice_labels.json contains short control names used to identify voice buttons in the OpenAI Codex desktop interface.

The [Beta 1 archives](https://github.com/AlphaStudioDE/codex-voice-control/releases/tag/v0.1.0-beta.1) retain the corresponding sources of Python-SoXR 1.0.0, certifi 2026.10.23 and tqdm 4.70.1 for earlier builds. The earlier CPU build uses [CTranslate2 4.9.0](https://github.com/OpenNMT/CTranslate2/tree/a22ba1c63ee35d1a0d25db149aa2a66d36a6a732).
