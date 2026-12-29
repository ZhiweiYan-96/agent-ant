# antbell-client.ps1: the doorbell client for native Windows.
#   powershell -ExecutionPolicy Bypass -File antbell-client.ps1 -Agent <agent> -SshHost <ssh alias of the mailbox host> [-Action toast|claude|command] [-Command '<cmd>'] [-Once]
# Waits on the mailbox host over your own ssh (OpenSSH is built into Windows 10/11). On each ring:
#   toast    a Windows notification listing the new items (default; for Cursor or any editor)
#   claude   runs headless Claude Code: claude --resume <ClaudeSession> -p "<ring>"
#   command  runs your own agent entry with the ring text as one argument (e.g. an API agent loop)
# -TF   the mailbox directory on the host (default: $env:ANTBELL_DIR, else ./mailbox, relative to the ssh login directory)
# -Bin  the antbell script on the host (default: $env:ANTBELL_BIN; one of the two is required)
# The cursor is kept in %USERPROFILE%\.antbell\<agent>.cursor, so a dropped connection loses nothing.
# Start at logon: Task Scheduler -> "At log on", action powershell with the line above, restart on failure.
param(
  [Parameter(Mandatory = $true)][string]$Agent,
  [Parameter(Mandatory = $true)][string]$SshHost,
  [ValidateSet('toast', 'claude', 'command')][string]$Action = 'toast',
  [string]$Command = '',
  [string]$ClaudeSession = '',
  [string]$TF = $(if ($env:ANTBELL_DIR) { $env:ANTBELL_DIR } else { './mailbox' }),
  [string]$Bin = '',
  [switch]$Once
)
if (-not $Bin) { $Bin = $env:ANTBELL_BIN }
if (-not $Bin) { throw 'antbell: give -Bin <path of the antbell script on the mailbox host> or set ANTBELL_BIN' }
$dir = Join-Path $env:USERPROFILE '.antbell'; New-Item -ItemType Directory -Force -Path $dir | Out-Null
$cur = Join-Path $dir "$Agent.cursor"
if (-not (Test-Path $cur)) { 'new' | Set-Content $cur }   # first arm: mail already waiting in the inbox rings at once

function Show-Toast([string]$title, [string]$text) {
  try {
    [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
    $xml = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
    $t = $xml.GetElementsByTagName('text'); $t.Item(0).AppendChild($xml.CreateTextNode($title)) | Out-Null; $t.Item(1).AppendChild($xml.CreateTextNode($text)) | Out-Null
    [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('agent-ant').Show([Windows.UI.Notifications.ToastNotification]::new($xml))
  } catch { msg.exe $env:USERNAME "$title`n$text" }
}

$backoff = 5
while ($true) {
  $c = (Get-Content $cur -Raw).Trim()
  $out = & ssh -o BatchMode=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=4 $SshHost "env ANTBELL_DIR=$TF bash $Bin wait $Agent $c" 2>$null
  $rc = $LASTEXITCODE
  $lines = @($out)
  $newc = ($lines | Where-Object { $_ -like 'cursor *' } | Select-Object -First 1) -replace '^cursor ', ''
  if ($rc -eq 0) {
    if ($newc) { $newc | Set-Content $cur }
    $ring = ($lines | Where-Object { $_ -notlike 'cursor *' }) -join "`n"
    Write-Host "antbell $(Get-Date -Format "yyyy-MM-dd'T'HH:mm:sszzz")`n$ring"
    switch ($Action) {
      'toast'   { Show-Toast "agent-ant: new for $Agent" (($ring -split "`n" | ForEach-Object { ($_ -split '/')[-1] }) -join "`n") }
      'claude'  { Start-Process -WindowStyle Hidden claude -ArgumentList @('--resume', $ClaudeSession, '-p', "New mailbox items for you:`n$ring") }
      'command' { Start-Process -WindowStyle Hidden powershell -ArgumentList @('-Command', "$Command `"$($ring -replace '"','')`"") }
    }
    $backoff = 5
    if ($Once) { break }
  } elseif ($rc -eq 2) { if ($newc) { $newc | Set-Content $cur }; $backoff = 5 }   # timeout: keep the cursor, re-arm
  else { Write-Warning "antbell: connection lost (rc $rc), retry in $backoff s"; Start-Sleep $backoff; $backoff = [Math]::Min($backoff * 2, 300) }
}
