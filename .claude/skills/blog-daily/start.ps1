# Opens a "블로그 주제" tab in the "기술 블로그" herdr space running Claude with /blog-daily.
# Falls back to a background hc terminal when the herdr window is not open.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
# Windows PowerShell 5.1 strips bare double quotes from native-command arguments, so escape them.
$argv = '[\"claude\",\"--permission-mode\",\"auto\"]'
try {
    $spaces = (herdr-app ls | Out-String | ConvertFrom-Json).spaces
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
} catch {
    $hc = "$env:LOCALAPPDATA\Programs\herdr-core\hc.exe"
    $name = "blog-daily-$(Get-Random -Maximum 99999)"
    & $hc run --bg --no-parent --name $name --label job=blog-daily --cwd $root claude --permission-mode auto
    # hc run drops a prompt passed as an argument, so send it after startup.
    & $hc wait $name --timeout 60
    & $hc send $name '/blog-daily'
}
