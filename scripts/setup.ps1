$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot/.."
function Invoke-CheckedCommand {
    $program, $arguments = $args
    & $program @arguments
    if ($LASTEXITCODE -ne 0) { throw "$program failed" }
}
Invoke-CheckedCommand cargo test --locked
Invoke-CheckedCommand cargo build --locked -p cdesk-daemon
Invoke-CheckedCommand cargo run --locked -p cdesk -- check config/default.toml
Invoke-CheckedCommand python -m venv .venv
Invoke-CheckedCommand .\.venv\Scripts\python.exe -m pip install ./clients/textual
Invoke-CheckedCommand .\.venv\Scripts\python.exe -m unittest discover -s clients/textual/tests
