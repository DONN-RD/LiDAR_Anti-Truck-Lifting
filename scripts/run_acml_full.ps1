$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath '<REPO_ROOT>'

& cmd.exe /c scripts\run_acml_full.cmd @args
if ($LASTEXITCODE -ne 0) {
    throw "run_acml_full.cmd failed with exit code $LASTEXITCODE"
}
