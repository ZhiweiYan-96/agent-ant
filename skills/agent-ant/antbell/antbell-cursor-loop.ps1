# antbell listener for a Cursor chat agent on Windows.
# Start it from the agent's Shell tool in the background with notify_on_output on ^ANTBELL_(RING|LIMIT|STOPPED);
# each matching line wakes the chat. Nothing else prints at line start with ANTBELL_.
# Owner limits W1-W6 (CURSOR.md):
#   W1 at most $MaxRings wakes, then exits (owner re-arms)
#   W2 prints nothing while idle, so no turns are used
#   W3 kill switch: a file named STOP in inbox/<agent>/ on the mailbox host (rings at once),
#      or %USERPROFILE%\.antbell\<agent>.STOP (checked before each wait, so up to $WaitS late)
#   W4 only senders listed in %USERPROFILE%\.antbell\<agent>.senders wake the agent; others are logged only.
#      Notices that antbell itself writes to NEWS (sender "antbell", e.g. overdue --post) always pass.
#   W5 answer and advise only: agent discipline, not enforced here
#   W6 every event goes to %USERPROFILE%\.antbell\<agent>.log
# -TF       the mailbox directory on the host (default: $env:ANTBELL_DIR, else ./mailbox, relative to the ssh login directory)
# -Bin      the antbell script on the host (default: $env:ANTBELL_BIN; one of the two is required)
# -Senders  agent names written into a new <agent>.senders allow-list (edit the file later to change it)
param(
  [Parameter(Mandatory = $true)][string]$Agent,
  [Parameter(Mandatory = $true)][string]$SshHost,
  [int]$MaxRings = 20,
  [int]$WaitS = 1500,
  [string]$TF = $(if ($env:ANTBELL_DIR) { $env:ANTBELL_DIR } else { './mailbox' }),
  [string]$Bin = '',
  [string[]]$Senders = @()
)
$tf = $TF
$ab = $(if ($Bin) { $Bin } else { $env:ANTBELL_BIN })
if (-not $ab) { throw 'antbell: give -Bin <path of the antbell script on the mailbox host> or set ANTBELL_BIN' }
$dir = "$HOME\.antbell"
New-Item -ItemType Directory -Force $dir | Out-Null
$cf = "$dir\$Agent.cursor"; $log = "$dir\$Agent.log"; $stop = "$dir\$Agent.STOP"; $snd = "$dir\$Agent.senders"
if (!(Test-Path $cf)) { Set-Content $cf 'new' }   # first arm: mail already waiting in the inbox rings at once
if (!(Test-Path $snd)) { Set-Content $snd (@('# one agent name per line; only these senders wake the agent') + @($Senders -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })) }

function Now { Get-Date -Format "yyyy-MM-dd'T'HH:mm:sszzz" }   # the mailbox time form: ISO 8601 with UTC offset
function Log($m) { Add-Content $log "$(Now) $m" }
function Emit($m) { Write-Output $m; Log $m }

$known = @(Get-Content $snd | ForEach-Object { $_.Trim() } | Where-Object { $_ -and -not $_.StartsWith('#') })
$system = @('antbell')   # notices antbell writes itself (overdue --post) always pass the sender filter
$rings = 0
Emit "ANTBELL_LOOP started $(Now) agent=$Agent cursor=$((Get-Content $cf -Raw).Trim()) senders=$($known -join ',') max=$MaxRings"

while ($true) {
  if (Test-Path $stop) { Emit "ANTBELL_STOPPED $(Now) local STOP file $stop"; break }
  $c = (Get-Content $cf -Raw).Trim()
  $out = ssh -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=30 -o ServerAliveCountMax=4 $SshHost "test -e $tf/inbox/$Agent/STOP && echo STOPFILE || env ANTBELL_DIR=$tf bash $ab wait $Agent $c $WaitS"
  $rc = $LASTEXITCODE; $new = $null; $allowed = @(); $halt = $false
  foreach ($l in $out) {
    $l = "$l".Trim()
    if (-not $l) { continue }
    if ($l -eq 'STOPFILE') { $halt = $true; continue }
    if ($l -match '^cursor (\S+)') { $new = $Matches[1]; continue }
    $from = $null
    if ($l -match '^(mail|urgent) (\S+)') {
      $leaf = Split-Path $Matches[2] -Leaf
      if ($leaf -eq 'STOP') { $halt = $true; continue }
      if ($leaf -match '^\d{8}T\d+_(.+)_[^_]+\.md$') { $from = $Matches[1] }
    } elseif ($l -match '^news \d{4}-\d\d-\d\dT\S+ (\S+)') { $from = $Matches[1] }   # "<ISO time> <writer> <text>"
    elseif ($l -match '^news \S+ \S+ (\S+)') { $from = $Matches[1] }                     # older "YYYY-MM-DD HH:MM <writer>" lines
    elseif ($l -match '^card ') { $from = '(card)' }
    if ($from -eq '(card)' -or $known -contains $from -or $system -contains $from) { $allowed += $l; Log "accept from=$from :: $l" }
    else { Log "ignored unknown sender from=$from :: $l" }
  }
  if ($new) { Set-Content $cf $new }
  if ($halt) { Emit "ANTBELL_STOPPED $(Now) STOP file in inbox/$Agent on the mailbox host"; break }
  if ($rc -eq 0 -and $allowed.Count) {
    $rings++
    Emit "ANTBELL_RING $(Now) n=$rings/$MaxRings cursor=$new :: $($allowed -join ' || ')"
    if ($rings -ge $MaxRings) { Emit "ANTBELL_LIMIT $(Now) reached $MaxRings wakes, loop exits; owner must re-arm"; break }
  } elseif ($rc -ne 0 -and $rc -ne 2) {
    Log "wait rc=$rc, retry in 30 s"; Start-Sleep 30
  }
}
