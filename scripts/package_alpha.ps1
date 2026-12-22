# Run after scripts/setup.ps1. Build dependency: .\.venv\Scripts\python -m pip install pyinstaller==6.22.3
$ErrorActionPreference = 'Stop'
$previousPythonPath = $env:PYTHONPATH
Push-Location "$PSScriptRoot/.."
try {
    $python = (Resolve-Path .venv/Scripts/python.exe).Path
    & $python -c "import platform,sys;sys.exit(platform.machine() != 'AMD64' or sys.maxsize < 2**32)"
    if ($LASTEXITCODE) { throw 'Windows x64 Python required' }
    cargo build -j 1 --locked --release --workspace
    if ($LASTEXITCODE) { throw 'Release build failed' }
    $stage = Join-Path (Resolve-Path target).Path ("alpha-" + [guid]::NewGuid())
    New-Item -ItemType Directory $stage | Out-Null
    $env:PYTHONPATH = (Resolve-Path clients/textual).Path
    & $python -m PyInstaller --onedir --console --noupx --name cdesk-ui --log-level WARN `
        --collect-submodules textual --collect-submodules cdesk --copy-metadata textual --copy-metadata cdesk-client `
        --distpath $stage --workpath "$stage/work" --specpath $stage scripts/entry_alpha.py
    if ($LASTEXITCODE) { throw 'PyInstaller failed' }
    $app = "$stage/cdesk-ui"
    Copy-Item target/release/cdesk.exe,target/release/cdeskd.exe,README.md,CHANGELOG.md,ROADMAP.md,SECURITY.md -Destination $app
    Copy-Item docs -Destination "$app/docs" -Recurse
    $version = & $python -c "import tomllib,pathlib;print(tomllib.loads(pathlib.Path('clients/textual/pyproject.toml').read_text())['project']['version'])"
    $actual = & "$app/cdesk-ui.exe" --version
    if ($LASTEXITCODE -or $actual -ne "CDESK $version") { throw 'Portable client version mismatch. Rerun setup.' }
    & "$app/cdesk-ui.exe" --smoke-test
    if ($LASTEXITCODE) { throw 'Portable smoke check failed' }
    & "$app/cdesk.exe" --version
    if ($LASTEXITCODE) { throw 'CLI failed' }
    & "$app/cdeskd.exe" --help | Out-Null
    if ($LASTEXITCODE) { throw 'Daemon failed' }
    $meta = "$stage/cargo.json"
    cargo metadata --locked --format-version 1 --filter-platform x86_64-pc-windows-msvc | Set-Content -Encoding utf8 $meta
    if ($LASTEXITCODE) { throw 'Cargo metadata failed' }
    @"
import json, sys, shutil
from pathlib import Path
from importlib.metadata import distribution
dest = Path(sys.argv[1]) / 'notices'
dest.mkdir()
shutil.copy2(Path(sys.base_prefix) / 'LICENSE.txt', dest / 'Python.txt')

def copy(name, paths):
    for path in paths:
        if path.is_file() and path.name.upper().startswith(('COPYING','LICENSE','LICENCE','NOTICE')):
            target = dest / name
            target.mkdir(exist_ok=True)
            shutil.copyfile(path, target / path.name)

for name in ('textual rich pygments pyte wcwidth markdown-it-py mdit-py-plugins mdurl '
             'linkify-it-py platformdirs typing-extensions pyinstaller').split():
    module = distribution(name)
    copy(name + '-' + module.version, (Path(module.locate_file(p)) for p in module.files))
for pkg in json.loads(Path(sys.argv[2]).read_text(encoding='utf-8-sig'))['packages']:
    if pkg['source']:
        copy(pkg['name'] + '-' + pkg['version'], Path(pkg['manifest_path']).parent.iterdir())
"@ | & $python - $app $meta
    if ($LASTEXITCODE) { throw 'Notice collection failed' }
    $zip = Join-Path (Resolve-Path target).Path 'CDESK-Early-Alpha-windows-x64.zip'
    & $python -m zipfile -c $zip $app
    if ($LASTEXITCODE) { throw 'Archive creation failed' }
    $digest = Get-FileHash -LiteralPath $zip -Algorithm SHA256
    "$($digest.Hash.ToLowerInvariant())  $(Split-Path $zip -Leaf)" |
        Set-Content -Encoding ascii -LiteralPath target/SHA256SUMS.txt
    $digest
} finally {
    $env:PYTHONPATH = $previousPythonPath
    Pop-Location
}


