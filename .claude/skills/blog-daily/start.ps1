# Opens a "블로그 주제" tab in the "기술 블로그" herdr space running Claude with /blog-daily.
# Opens the herdr window first if it is closed; falls back to a background hc terminal if that fails.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
# Windows PowerShell 5.1 strips bare double quotes from native-command arguments, so escape them.
$argv = '[\"claude\",\"--permission-mode\",\"auto\"]'
# Scheduled runs have no visible console, so record which path ran and why (production_artifacts is git-ignored).
$log = "$root\production_artifacts\blog-daily\start.log"
function Write-Log($message) {
    New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
    Add-Content -Encoding UTF8 $log "$(Get-Date -Format s) $message"
}
function Get-HerdrSpaces {
    # ls exits 1 with { "error": ... } when no window is open.
    $out = herdr-app ls | Out-String
    if ($LASTEXITCODE -eq 0) { ($out | ConvertFrom-Json).spaces }
}
try {
    $spaces = Get-HerdrSpaces
    if (-not $spaces) {
        Write-Log 'herdr window closed, opening it'
        Start-Process herdr-app
        for ($i = 0; $i -lt 15 -and -not $spaces; $i++) {
            Start-Sleep -Seconds 2
            $spaces = Get-HerdrSpaces
        }
        if (-not $spaces) { throw 'herdr window did not open within 30 seconds' }
    }
    # Close earlier topic tabs unless their session is still working or waiting for an approval.
    $oldTabs = $spaces.tabs | Where-Object {
        $_.name -eq '블로그 주제' -and -not ($_.terminals | Where-Object { $_.status -in 'working', 'blocked' })
    }
    foreach ($tab in $oldTabs) { herdr-app do tab.close --id $tab.id --confirmed true | Out-Null }
    $space = $spaces | Where-Object name -eq '기술 블로그' | Select-Object -First 1
    $tabArgs = @('do', 'tab.new', '--name', '블로그 주제', '--folder', $root, '--argv', $argv, '--task', '/blog-daily', '--focus', 'false')
    if ($space) { $tabArgs += @('--space', $space.id) }
    herdr-app @tabArgs
    if ($LASTEXITCODE -ne 0) { throw "herdr-app tab.new failed: $LASTEXITCODE" }
    Write-Log 'herdr tab opened'
} catch {
    Write-Log "herdr tab failed, using background terminal: $_"
    $hc = "$env:LOCALAPPDATA\Programs\herdr-core\hc.exe"
    $name = "blog-daily-$(Get-Random -Maximum 99999)"
    & $hc run --bg --no-parent --name $name --label job=blog-daily --cwd $root claude --permission-mode auto
    # hc run drops a prompt passed as an argument, so send it after startup.
    & $hc wait $name --timeout 60
    # A send typed while Claude is still drawing its start screen is lost, so resend until a turn starts.
    # --if idle keeps a resend from queuing a second /blog-daily behind one that did start.
    for ($try = 1; $try -le 3; $try++) {
        & $hc send --if idle $name '/blog-daily'
        Start-Sleep -Seconds 15
        $terminal = (& $hc ls --json | Out-String | ConvertFrom-Json).terminals | Where-Object name -eq $name
        if ($terminal.turn -gt 0) { break }
    }
    Write-Log "background terminal $name, turn $($terminal.turn)"
}
