param(
    [string]$Destination,
    [string]$BuildRoot = (Join-Path ([IO.Path]::GetTempPath()) 'cvc-native-build'),
    [string]$CpuRuntimeSource,
    [switch]$ReuseBuild
)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$docsRoot = if (Test-Path -LiteralPath (Join-Path $root 'LICENSE')) { $root } else { Split-Path -Parent $root }
if (-not $Destination) {
    $Destination = Join-Path (Split-Path -Parent $root) 'Codex Voice Control Setup.exe'
}
$Destination = [IO.Path]::GetFullPath($Destination)
$compiler = (Get-Command makensis.exe -ErrorAction SilentlyContinue).Source
if (-not $compiler) { $compiler = Join-Path ${env:ProgramFiles(x86)} 'NSIS\makensis.exe' }
if (-not (Test-Path -LiteralPath $compiler -PathType Leaf)) { throw 'NSIS compiler not found.' }
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Run Przygotuj.cmd first.' }

Push-Location -LiteralPath $root
try {
    $icon = Join-Path $BuildRoot 'CodexVoiceControl.ico'
    & $python -B -c "from bar_art import save_tray_icon; from pathlib import Path; import sys; save_tray_icon(Path(sys.argv[1]))" $icon
    if ($LASTEXITCODE -ne 0) { throw 'Could not build the application icon.' }
    if (-not $ReuseBuild) {
        # A fresh comtypes wheel creates its gen package on the first client
        # import. Nuitka needs the package itself for in-memory UIA bindings,
        # but not any machine-specific wrapper modules beneath it.
        & $python -B -c "import comtypes.client, comtypes.gen; from pathlib import Path; import sys; sys.exit(0 if any((Path(p) / '__init__.py').is_file() for p in comtypes.gen.__path__) else 1)"
        if ($LASTEXITCODE -ne 0) { throw 'Cannot prepare comtypes.gen in the build environment.' }
        & $python -B -m nuitka --standalone --msvc=latest --assume-yes-for-downloads --jobs=8 --enable-plugin=tk-inter `
            --include-package=comtypes '--nofollow-import-to=comtypes.test,comtypes.gen.*,av' --no-prefer-source-code `
            "--windows-icon-from-ico=$icon" '--product-name=Codex Voice Control' --file-version=0.1.0.4 `
            "--user-package-configuration-file=$(Join-Path $root 'windows-bundle.nuitka-package.config.yml')" `
            --windows-console-mode=attach --include-data-files=translations.json=translations.json `
            --include-data-files=codex_voice_labels.json=codex_voice_labels.json --include-package-data=faster_whisper `
            --include-package-data=_sounddevice_data --output-filename=Cvc.exe "--output-dir=$BuildRoot" distribution.py
        if ($LASTEXITCODE -ne 0) { throw 'Nuitka compilation failed.' }
    }
    $app = Join-Path $BuildRoot 'distribution.dist'
    if (-not (Test-Path -LiteralPath (Join-Path $app 'Cvc.exe') -PathType Leaf)) { throw 'Missing compiled application.' }
    # SoXR 1.2 uses the stable Python ABI. Nuitka can omit its forwarding
    # library even when it bundles python312.dll. Take both runtime files
    # from the matching interpreter, independent of the host system PATH.
    $basePython = & $python -B -c "import sys; print(sys.base_prefix)"
    if ($LASTEXITCODE -ne 0 -or -not $basePython) { throw 'Could not find the base Python runtime.' }
    foreach ($dll in 'python3.dll','vcruntime140_1.dll') {
        $runtime = Join-Path $basePython $dll
        if (-not (Test-Path -LiteralPath $runtime -PathType Leaf)) { throw "Missing runtime file: $runtime" }
        Copy-Item -LiteralPath $runtime -Destination $app -Force
    }
    if ($CpuRuntimeSource) {
        $revision = & git -C $CpuRuntimeSource rev-parse HEAD
        if ($LASTEXITCODE -ne 0 -or $revision -ne '9682411cc1fe1251617838ea02e70fa91112159b') {
            throw 'Unexpected CTranslate2 source revision.'
        }
        $cpuDll = Join-Path $CpuRuntimeSource 'out\Release\ctranslate2.dll'
        Copy-Item -LiteralPath $cpuDll -Destination (Join-Path $app 'ctranslate2.dll') -Force
        $intel = Join-Path $app 'libiomp5md.dll'
        if (Test-Path -LiteralPath $intel -PathType Leaf) {
            Move-Item -LiteralPath $intel -Destination (Join-Path $BuildRoot 'libiomp5md.dll') -Force
        }
    }
    $sourceNames = Get-ChildItem -LiteralPath $root -File | Where-Object Extension -in '.py','.pyw' | Select-Object -ExpandProperty BaseName
    $unexpected = Get-ChildItem -LiteralPath $app -Recurse -File | Where-Object {
        $_.Extension -in '.py','.pyw','.pyc' -and ($_.BaseName -split '\.')[0] -in $sourceNames
    }
    if ($unexpected) { throw "Application source in distribution: $($unexpected.FullName -join ', ')" }
    if (Get-ChildItem -LiteralPath $app -Recurse -File | Where-Object Name -Match '^(avcodec|avformat|avutil|avdevice|avfilter|swscale|swresample)-.*\.dll$') {
        throw 'Unexpected FFmpeg DLL in the Windows distribution.'
    }
    $exe = Join-Path $app 'Cvc.exe'
    @'
import subprocess
import sys

from branding import APP_NAME, VERSION

for option, expected in (("--version", f"{APP_NAME} {VERSION}".encode()),
                         ("--help", b"--from-wav"), ("--check-automation", b"UI Automation OK")):
    result = subprocess.run([sys.argv[1], "voice", option], capture_output=True, timeout=60,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode or expected not in result.stdout:
        sys.stderr.buffer.write(result.stderr)
        raise SystemExit(f"Startup check failed: {option}")
'@ | & $python -B - $exe
    if ($LASTEXITCODE -ne 0) { throw 'Compiled voice mode failed its startup check.' }

    $notices = Join-Path $BuildRoot 'licenses'
    New-Item -ItemType Directory -Force -Path $notices | Out-Null
    foreach ($notice in 'LICENSE', 'THIRD_PARTY_NOTICES.md') {
        Copy-Item -LiteralPath (Join-Path $docsRoot $notice) -Destination $notices
    }
    if ($CpuRuntimeSource) {
        $cpuNotices = @{
            'CTranslate2' = 'LICENSE'
            'Ruy' = 'third_party/ruy/LICENSE'
            'cpu_features' = 'third_party/cpu_features/LICENSE'
            'spdlog' = 'third_party/spdlog/LICENSE'
            'cpuinfo' = 'third_party/ruy/third_party/cpuinfo/LICENSE'
            'clog' = 'third_party/ruy/third_party/cpuinfo/deps/clog/LICENSE'
        }
        foreach ($item in $cpuNotices.GetEnumerator()) {
            Copy-Item -LiteralPath (Join-Path $CpuRuntimeSource $item.Value) -Destination (Join-Path $notices "$($item.Key)-LICENSE.txt")
        }
    }
    $model = Join-Path $root '.models\whisper-base'
    & $python -B build_assets.py $model $app $notices
    if ($LASTEXITCODE -ne 0) { throw 'Speech or license assets failed verification.' }
    @'
from importlib.metadata import distributions
from pathlib import Path
import re
import shutil
import sys

root = Path(sys.argv[1])
for dist in distributions():
    key = re.sub(r"[^a-zA-Z0-9._-]", "_", dist.metadata["Name"])
    if key.lower() == "av":
        continue
    files = [item for item in dist.files or ()
             if item.name.lower().startswith(("license", "licence", "copying", "notice", "authors"))]
    for item in files:
        source = dist.locate_file(item)
        if source.is_file() and not item.is_absolute() and ".." not in item.parts:
            target = root / key / item
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
license_file = Path(sys.base_prefix) / "LICENSE.txt"
if license_file.is_file():
    shutil.copyfile(license_file, root / "Python-LICENSE.txt")
for license_file in (Path(sys.base_prefix) / "tcl").glob("*/license.terms"):
    shutil.copyfile(license_file, root / f"{license_file.parent.name}-license.terms")
'@ | & $python -B - $notices
    if ($LASTEXITCODE -ne 0) { throw 'Could not gather third-party license notices.' }
    & $compiler /V2 "/DAPPDIST=$app" "/DNOTICES=$notices" "/DOUTFILE=$Destination" `
        "/DAPPMODEL=$model" "/DAPPICON=$icon" "/DAPPDOCS=$docsRoot" `
        "/DAPPREADME=$(Join-Path $docsRoot 'README.md')" (Join-Path $root 'Codex Voice Control Setup.nsi')
    if ($LASTEXITCODE -ne 0) { throw 'Could not build the installer.' }
    $package = Get-Item -LiteralPath $Destination
    $version = & $python -B -c "from branding import VERSION; print(VERSION)"
    if ($LASTEXITCODE -ne 0 -or $package.VersionInfo.ProductVersion -ne $version) {
        throw 'Installer product version does not match the application.'
    }
    $package | Select-Object FullName,Length
} finally {
    Pop-Location
}
