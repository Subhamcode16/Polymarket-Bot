# ===========================================================================
# POLYREC V2 - WINDOWS TASK SCHEDULER SETUP
# Run this script ONCE as Administrator to register both scheduled tasks.
#
# Usage (as Admin):
#   Right-click setup_scheduler.ps1 → "Run with PowerShell as Administrator"
# ===========================================================================

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe  = (Get-Command python -ErrorAction SilentlyContinue).Source
$BotScript  = Join-Path $ProjectDir "polyrec_v2_production.py"
$AgentScript= Join-Path $ProjectDir "claude_debug_agent.py"
$EnvFile    = Join-Path $ProjectDir ".env"

if (-not $PythonExe) {
    Write-Host "❌ Python not found in PATH. Please install Python and try again." -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "======================================================" -ForegroundColor Cyan
Write-Host "  POLYREC V2 — Windows Task Scheduler Setup" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan
Write-Host "  Python  : $PythonExe"
Write-Host "  Bot     : $BotScript"
Write-Host "  Agent   : $AgentScript"
Write-Host "  Env     : $EnvFile"
Write-Host ""

# ---------------------------------------------------------------------------
# HELPER: Load .env and build environment block string for task action
# ---------------------------------------------------------------------------
function Get-EnvArgs {
    if (-not (Test-Path $EnvFile)) {
        Write-Host "⚠️  .env file not found. Tasks will use system environment." -ForegroundColor Yellow
        return ""
    }
    $lines = Get-Content $EnvFile | Where-Object { $_ -notmatch "^\s*#" -and $_ -match "=" }
    $pairs = $lines | ForEach-Object {
        $k, $v = $_ -split "=", 2
        "`$env:$($k.Trim())='$($v.Trim())';"
    }
    return ($pairs -join " ")
}

# ---------------------------------------------------------------------------
# TASK 1: PolyrecBot — Start bot at SYSTEM BOOT
# ---------------------------------------------------------------------------
Write-Host "📋 Registering Task 1: PolyrecBot (On Boot)..." -ForegroundColor Yellow

$action1  = New-ScheduledTaskAction `
    -Execute $PythonExe `
    -Argument "`"$BotScript`"" `
    -WorkingDirectory $ProjectDir

$trigger1 = New-ScheduledTaskTrigger -AtStartup

$settings1 = New-ScheduledTaskSettingsSet `
    -ExecutionTimeLimit  (New-TimeSpan -Days 30) `
    -RestartCount        3 `
    -RestartInterval     (New-TimeSpan -Minutes 5) `
    -StartWhenAvailable

$principal1 = New-ScheduledTaskPrincipal `
    -UserId    ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name) `
    -RunLevel  Highest `
    -LogonType Interactive

try {
    Unregister-ScheduledTask -TaskName "PolyrecBot" -Confirm:$false -ErrorAction SilentlyContinue
    Register-ScheduledTask `
        -TaskName   "PolyrecBot" `
        -Action     $action1 `
        -Trigger    $trigger1 `
        -Settings   $settings1 `
        -Principal  $principal1 `
        -Description "Polyrec V2 trading bot — starts at system boot" | Out-Null
    Write-Host "  ✅ PolyrecBot task registered (runs at boot)" -ForegroundColor Green
} catch {
    Write-Host "  ❌ Failed to register PolyrecBot: $_" -ForegroundColor Red
}

# ---------------------------------------------------------------------------
# TASK 2: PolyrecClaudeAgent — Run debug agent every 6 hours
# ---------------------------------------------------------------------------
Write-Host "📋 Registering Task 2: PolyrecClaudeAgent (Every 6 Hours)..." -ForegroundColor Yellow

$action2  = New-ScheduledTaskAction `
    -Execute $PythonExe `
    -Argument "`"$AgentScript`"" `
    -WorkingDirectory $ProjectDir

# Repeating trigger every 6 hours, starting now
$trigger2 = New-ScheduledTaskTrigger -RepetitionInterval (New-TimeSpan -Hours 6) `
    -Once -At (Get-Date)

$settings2 = New-ScheduledTaskSettingsSet `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 30) `
    -StartWhenAvailable

try {
    Unregister-ScheduledTask -TaskName "PolyrecClaudeAgent" -Confirm:$false -ErrorAction SilentlyContinue
    Register-ScheduledTask `
        -TaskName   "PolyrecClaudeAgent" `
        -Action     $action2 `
        -Trigger    $trigger2 `
        -Settings   $settings2 `
        -Principal  $principal1 `
        -Description "Claude Debug Agent — reads bot logs and emails diagnosis every 6 hours" | Out-Null
    Write-Host "  ✅ PolyrecClaudeAgent task registered (every 6 hours)" -ForegroundColor Green
} catch {
    Write-Host "  ❌ Failed to register PolyrecClaudeAgent: $_" -ForegroundColor Red
}

# ---------------------------------------------------------------------------
# SUMMARY
# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "======================================================" -ForegroundColor Cyan
Write-Host "  ✅ SETUP COMPLETE — Verify in Task Scheduler:" -ForegroundColor Green
Write-Host "     Start → Search → 'Task Scheduler'" -ForegroundColor White
Write-Host "     Look for: PolyrecBot & PolyrecClaudeAgent" -ForegroundColor White
Write-Host ""
Write-Host "  📧 Before rebooting, make sure your .env has:" -ForegroundColor Yellow
Write-Host "     SENDER_EMAIL=your_gmail@gmail.com" -ForegroundColor White
Write-Host "     SENDER_APP_PASSWORD=xxxx-xxxx-xxxx-xxxx" -ForegroundColor White
Write-Host "     ANTHROPIC_API_KEY=sk-ant-..." -ForegroundColor White
Write-Host "======================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  💡 To test your email NOW (without waiting 6 hours):" -ForegroundColor Magenta
Write-Host "     python claude_debug_agent.py --test" -ForegroundColor White
Write-Host ""
