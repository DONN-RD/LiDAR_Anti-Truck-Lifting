param(
    [string]$LogPath = ''
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath '<REPO_ROOT>'

if ($LogPath -eq '') {
    $latest = Get-ChildItem -LiteralPath 'logs' -Filter '*_full.log' -File -Recurse -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1
    if ($null -eq $latest) {
        Write-Host 'No full-run log found under logs\ yet.'
        exit 0
    }
    $LogPath = $latest.FullName
}

Write-Host "Watching: $LogPath"
Write-Host 'Press Ctrl+C to stop watching. This does not stop the experiment run.'
Get-Content -LiteralPath $LogPath -Tail 80 -Wait
