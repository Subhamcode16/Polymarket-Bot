#!/usr/bin/env python3
"""
CLAUDE DEBUG AGENT — Autonomous Polymarket Bot Monitor
Runs every 6 hours via Windows Task Scheduler.

Flow:
  1. Read last N lines from polyrec_bot.log
  2. Read calibration.db summary
  3. Read recent LIVE_TRADES.jsonl entries
  4. Send everything to Claude API for diagnosis
  5. Email the diagnosis to subhamrath1116@gmail.com
  6. If crash detected → write BOT_PAUSED.flag + send CRASH ALERT email

Usage:
  python claude_debug_agent.py          # normal 6-hour health check
  python claude_debug_agent.py --test   # send one test email and exit
"""

import argparse
import json
import os
import smtplib
import sqlite3
import sys
import time
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

# ---------------------------------------------------------------------------
# AI PROVIDER IMPORT
# ---------------------------------------------------------------------------
import sys
# Convert Path object to string for sys.path
sys.path.append(str(BASE_DIR.parent))
try:
    from src.utils.ai_provider import AIProvider
    AI_PROVIDER_AVAILABLE = True
except ImportError:
    log.error("❌ src/utils/ai_provider.py not found. AI features disabled.")
    AI_PROVIDER_AVAILABLE = False

# ---------------------------------------------------------------------------
# PATHS  (all relative to this script's directory)
# ---------------------------------------------------------------------------
BASE_DIR       = Path(__file__).parent
CONFIG_PATH    = BASE_DIR / 'config.json'
BOT_LOG_FILE   = BASE_DIR / 'polyrec_bot.log'
CALIBRATION_DB = BASE_DIR / 'calibration.db'
TRADE_LOG      = BASE_DIR / 'LIVE_TRADES.jsonl'
PAUSE_FLAG     = BASE_DIR / 'BOT_PAUSED.flag'
AGENT_LOG      = BASE_DIR / 'debug_agent.log'

# ---------------------------------------------------------------------------
# LOGGING
# ---------------------------------------------------------------------------
import logging
logging.basicConfig(
    filename=str(AGENT_LOG),
    level=logging.INFO,
    format='%(asctime)s - [AGENT] - %(levelname)s - %(message)s'
)
console = logging.StreamHandler()
console.setFormatter(logging.Formatter('%(asctime)s - [AGENT] - %(message)s'))
logging.getLogger().addHandler(console)
log = logging.getLogger()


# ===========================================================================
# DATA COLLECTION
# ===========================================================================

def read_bot_logs(n_lines: int = 500) -> str:
    """Read the last N lines from the bot log file."""
    if not BOT_LOG_FILE.exists():
        return "⚠️  polyrec_bot.log does not exist yet."
    with open(BOT_LOG_FILE, encoding='utf-8', errors='replace') as f:
        lines = f.readlines()
    tail = lines[-n_lines:] if len(lines) > n_lines else lines
    return "".join(tail)


def read_calibration_summary() -> dict:
    """Pull key metrics from calibration.db."""
    if not CALIBRATION_DB.exists():
        return {"error": "calibration.db not found"}
    try:
        import sqlite3
        with sqlite3.connect(str(CALIBRATION_DB)) as conn:
            total    = conn.execute("SELECT COUNT(*) FROM classifications").fetchone()[0]
            resolved = conn.execute(
                "SELECT COUNT(*) FROM classifications WHERE market_resolved=1").fetchone()[0]
            correct  = conn.execute(
                "SELECT COUNT(*) FROM classifications WHERE market_resolved=1 AND correct=1"
            ).fetchone()[0]
            recent   = conn.execute('''
                SELECT trade_id, market_question, predicted_direction, materiality_score, timestamp
                FROM classifications
                ORDER BY timestamp DESC LIMIT 5
            ''').fetchall()
        accuracy = round(correct / resolved, 3) if resolved else None
        return {
            "total_classifications": total,
            "resolved": resolved,
            "correct": correct,
            "accuracy": accuracy,
            "recent_trades": [
                {"id": r[0], "question": r[1][:60], "direction": r[2],
                 "materiality": r[3], "ts": r[4]} for r in recent
            ]
        }
    except Exception as exc:
        return {"error": str(exc)}


def read_recent_trades(n: int = 10) -> list:
    """Read the last N trade records from LIVE_TRADES.jsonl."""
    if not TRADE_LOG.exists():
        return []
    trades = []
    try:
        with open(TRADE_LOG, encoding='utf-8', errors='replace') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        trades.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
        return trades[-n:]
    except Exception:
        return []


def detect_crash(log_text: str) -> bool:
    """Return True if the log indicates the bot crashed or is stuck."""
    crash_keywords = [
        'Traceback', 'CRITICAL', 'bot stopped', 'connection refused',
        'KeyboardInterrupt', 'SystemExit', 'Exception in main loop'
    ]
    return any(kw.lower() in log_text.lower() for kw in crash_keywords)


# ===========================================================================
# CLAUDE DIAGNOSIS
# ===========================================================================

def get_claude_diagnosis(log_text: str, calib: dict, trades: list, config: dict) -> str:
    """Send context to the configured AI Provider and return the diagnosis."""
    if not AI_PROVIDER_AVAILABLE:
        return (
            "⚠️ AI Provider utility not found. Cannot generate AI diagnosis.\n\n"
            f"Raw Calibration Data:\n{json.dumps(calib, indent=2)}"
        )

    ai = AIProvider()
    if not ai.client:
        return "⚠️ AI Client not initialized. Check your .env credentials."

    trades_summary = json.dumps(trades[-5:], indent=2) if trades else "No trades yet."
    calib_summary  = json.dumps(calib, indent=2)

    prompt = f"""You are an autonomous trading bot monitor and debugger.
The user is NOT present. You must diagnose the bot's current state accurately and concisely.

=== BOT LOGS (last 500 lines) ===
{log_text[-8000:]}

=== CALIBRATION SUMMARY ===
{calib_summary}

=== RECENT TRADES ===
{trades_summary}

Please provide a structured report covering:
1. **Overall Health**: Is the bot running correctly? Any crashes or errors?
2. **Signal Quality**: What is the current prediction accuracy? Is it above 50%?
3. **Risk Status**: Are any risk limits being approached or breached?
4. **Errors Found**: List ALL errors with their exact log timestamps.
5. **Root Cause**: For each error, what is the likely cause?
6. **Recommended Fix**: Specific code or config changes to resolve each issue.
7. **Action Taken**: State clearly if you are recommending a PAUSE or it's safe to continue.

Be direct. The user trusts this report to take action."""

    try:
        diagnosis = ai.chat(prompt, system_prompt="You are an autonomous trading bot monitor and debugger.")
        return diagnosis
    except Exception as exc:
        log.error(f"AI Provider error: {exc}")
        return f"❌ AI call failed: {exc}\n\nRaw logs excerpt:\n{log_text[-2000:]}"


# ===========================================================================
# EMAIL
# ===========================================================================

def build_html_report(diagnosis: str, calib: dict, crash: bool, run_time: str) -> str:
    status_color  = "#e74c3c" if crash else "#27ae60"
    status_label  = "🔴 CRASH DETECTED — BOT PAUSED" if crash else "🟢 HEALTHY"
    accuracy_val  = calib.get('accuracy')
    accuracy_str  = f"{accuracy_val:.1%}" if accuracy_val is not None else "Not enough data"
    diagnosis_html = diagnosis.replace('\n', '<br>').replace('**', '<strong>').replace('**', '</strong>')

    return f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body      {{ font-family: 'Segoe UI', sans-serif; background: #0f0f0f; color: #e0e0e0; margin:0; padding:20px; }}
  .card     {{ background: #1a1a2e; border-radius: 12px; padding: 24px; margin-bottom: 16px; }}
  .header   {{ background: linear-gradient(135deg, #16213e, #0f3460); border-radius: 12px; padding: 24px; text-align:center; margin-bottom: 20px; }}
  .title    {{ font-size: 26px; font-weight: 700; color: #e94560; margin:0; }}
  .subtitle {{ color: #a0aec0; font-size: 13px; margin-top: 6px; }}
  .badge    {{ display:inline-block; padding: 6px 14px; border-radius: 20px; font-weight:700;
               background: {status_color}22; color: {status_color}; border: 1px solid {status_color}; }}
  .stat     {{ display:inline-block; background:#0f0f0f; border-radius:8px; padding:12px 20px;
               margin:6px; text-align:center; min-width:120px; }}
  .stat-val {{ font-size:22px; font-weight:700; color:#e94560; }}
  .stat-lbl {{ font-size:11px; color:#718096; margin-top:4px; }}
  .diagnosis{{ background:#0f0f0f; border-left: 4px solid #e94560; padding:16px; border-radius:8px;
               font-size:14px; line-height:1.7; white-space: pre-wrap; }}
  .footer   {{ text-align:center; font-size:11px; color:#4a5568; padding-top:16px; }}
</style>
</head>
<body>
<div class="header">
  <div class="title">🤖 Polyrec V2 — Autonomous Debug Report</div>
  <div class="subtitle">Generated at {run_time} UTC by Claude Debug Agent</div>
  <br>
  <span class="badge">{status_label}</span>
</div>

<div class="card">
  <h3 style="color:#a0aec0; margin-top:0;">📊 System Snapshot</h3>
  <div class="stat"><div class="stat-val">{calib.get('total_classifications', 0)}</div><div class="stat-lbl">Total Signals</div></div>
  <div class="stat"><div class="stat-val">{calib.get('resolved', 0)}</div><div class="stat-lbl">Resolved Trades</div></div>
  <div class="stat"><div class="stat-val">{accuracy_str}</div><div class="stat-lbl">AI Accuracy</div></div>
  <div class="stat"><div class="stat-val">{"PAUSED ⏸" if crash else "ACTIVE ✅"}</div><div class="stat-lbl">Bot Status</div></div>
</div>

<div class="card">
  <h3 style="color:#a0aec0; margin-top:0;">🧠 Claude's Diagnosis</h3>
  <div class="diagnosis">{diagnosis_html}</div>
</div>

{"<div class='card' style='border: 2px solid #e74c3c;'><h3 style='color:#e74c3c;'>🚨 CRASH ACTION REQUIRED</h3><p>The bot has been automatically <strong>paused</strong>. A <code>BOT_PAUSED.flag</code> file has been created.<br><br>To <strong>resume the bot</strong>, delete the file: <code>polyrec_bot/BOT_PAUSED.flag</code><br>Then confirm the fix is applied before restarting.</p></div>" if crash else ""}

<div class="footer">Polyrec V2 Autonomous Debug Agent • Report frequency: every 6 hours</div>
</body>
</html>
"""


def send_email(subject: str, html_body: str, config: dict):
    """Send an HTML email via Gmail SMTP."""
    email_cfg = config['email']
    sender    = os.getenv(email_cfg['sender_email_env'])
    password  = os.getenv(email_cfg['sender_password_env'])
    recipient = email_cfg['recipient_email']

    if not sender or not password:
        log.error(
            "SENDER_EMAIL or SENDER_APP_PASSWORD env vars not set. "
            "Cannot send email.")
        return False

    msg                 = MIMEMultipart('alternative')
    msg['Subject']      = subject
    msg['From']         = f"Polyrec Bot <{sender}>"
    msg['To']           = recipient
    msg.attach(MIMEText(html_body, 'html'))

    try:
        with smtplib.SMTP(email_cfg['smtp_host'], email_cfg['smtp_port']) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.login(sender, password)
            smtp.sendmail(sender, recipient, msg.as_string())
        log.info(f"✅ Email sent to {recipient}")
        return True
    except Exception as exc:
        log.error(f"❌ Email send failed: {exc}")
        return False


# ===========================================================================
# MAIN AGENT FLOW
# ===========================================================================

def run_health_check(config: dict, test_mode: bool = False):
    run_time = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    log.info(f"{'='*60}")
    log.info(f"🤖 Claude Debug Agent starting — {run_time} UTC")
    log.info(f"{'='*60}")

    # 1. Collect data
    log_text = "TEST MODE — no real log read." if test_mode else read_bot_logs(500)
    calib    = {"total_classifications": 0, "resolved": 0, "correct": 0,
                "accuracy": None, "recent_trades": []} if test_mode else read_calibration_summary()
    trades   = [] if test_mode else read_recent_trades(10)

    # 2. Detect crash
    crash = False if test_mode else detect_crash(log_text)
    if crash:
        log.warning("🚨 CRASH DETECTED — writing BOT_PAUSED.flag")
        PAUSE_FLAG.write_text(
            f"Bot paused by Claude Debug Agent at {run_time} UTC\n"
            f"Reason: crash keywords detected in logs.\n"
            f"Delete this file to resume after fixing the issue.")

    # 3. Get Claude diagnosis
    log.info("🧠 Requesting Claude diagnosis...")
    diagnosis = (
        "TEST MODE — This is a test email from your Polyrec V2 Bot. "
        "Claude Debug Agent is correctly configured and will monitor your bot every 6 hours.\n\n"
        "✅ Email delivery: Working\n✅ Gmail SMTP: Connected\n✅ Claude Agent: Ready"
    ) if test_mode else get_claude_diagnosis(log_text, calib, trades, config)

    # 4. Build & send email
    prefix  = config['email']['subject_prefix']
    subject = (
        f"{prefix} 🧪 TEST — Agent Configuration Verified"  if test_mode else
        f"{prefix} 🚨 CRASH ALERT — Bot Paused, Action Required" if crash else
        f"{prefix} 📊 6h Health Report — {run_time[:10]}"
    )
    html = build_html_report(diagnosis, calib, crash, run_time)
    send_email(subject, html, config)
    log.info("✅ Health check complete.")


# ===========================================================================
# ENTRY POINT
# ===========================================================================

def main():
    parser = argparse.ArgumentParser(description='Polyrec Claude Debug Agent')
    parser.add_argument('--test', action='store_true',
                        help='Send a one-shot test email and exit')
    args = parser.parse_args()

    with open(CONFIG_PATH) as f:
        config = json.load(f)

    run_health_check(config, test_mode=args.test)


if __name__ == '__main__':
    main()
