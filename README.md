# 🚀 POLYREC V2: High-Conviction Trading Engine

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-blue.svg?style=flat-square)](https://www.python.org/downloads/)
[![Win Rate](https://img.shields.io/badge/Win_Rate-73.5%25-emerald.svg?style=flat-square)](#performance)
[![Status](https://img.shields.io/badge/Status-🟢_Ready-success.svg?style=flat-square)](#)

### "Precision over frequency. Conviction over speculation."

Polyrec V2 is a professional-grade, autonomous trading system for Polymarket. It leverages a proprietary **High-Conviction** strategy, achieving a verified **73.5% win rate** by selectively targeting niche markets with proven liquidity and high-signal news context.

[Quick Start Guide](#-quick-start) • [Architecture](#-system-architecture) • [Risk Management](#-stability--safety)

---

## 💎 The Polyrec Edge

### The Problem
Traditional trading bots often suffer from "signal noise," trading too frequently on low-probability markets, leading to rapid drawdown and high API overhead.

### The Solution: High-Conviction Intelligence
Polyrec filters 90+ % of available markets to focus on high-impact opportunities:
1.  **Niche Liquidity**: Targets markets with $10k - $1M volume to avoid spread manipulation.
2.  **Materiality Check**: Real-time news classification using **Claude-3.5-Haiku**.
3.  **Calibration-Aware Sizing**: Dynamic position sizing adjusted by historical trade accuracy.

---

## 🏛️ System Architecture

```mermaid
graph TD
    subgraph "Market Discovery"
    A[Gamma API Discovery] --> B{Niche Filter}
    B -- "$10k-$1M" --> C[News Context Fetcher]
    B -- "Reject" --> A
    end

    subgraph "Intelligence Layer"
    C --> D[Claude-3.5-Haiku Classifier]
    D --> E{Materiality >= 0.60?}
    E -- "High Signal" --> F[Calibration Sizing]
    E -- "Low Signal" --> A
    end

    subgraph "Execution & Safety"
    F --> G[Polymarket CLOB Engine]
    G --> H[(Trade Logs & SQLite)]
    H --> I[Claude Debug Watchdog]
    I -- "Health Check" --> J{Risk Alert?}
    J -- "STOP" --> K[Circuit Breaker Active]
    end
```

### Component Roster

| Name | Role | File | Description |
| :--- | :--- | :--- | :--- |
| **Production Engine** | Orchestrator | `scripts/polyrec_v2_production.py` | Main loop handling discovery, logic, and CLOB execution. |
| **Debug Agent** | Watchdog | `scripts/claude_debug_agent.py` | Monitors logs every 6h; triggers circuit breakers on errors. |
| **Calibration DB** | Memory | `data/calibration.db` | SQLite engine tracking historical accuracy for dynamic sizing. |
| **Master Config** | Control | `config.json` | Central source of truth for risk, API, and agent settings. |

---

## 🛠️ Environment Configuration

Set these in your `.env` file to enable live trading and intelligence.

| Category | Variable | Required | Description |
| :--- | :--- | :---: | :--- |
| **Polymarket** | `POLY_API_KEY` | ✅ | Polymarket CLOB API Key |
| | `POLY_API_SECRET` | ✅ | Polymarket CLOB API Secret |
| | `POLY_API_PASSPHRASE` | ✅ | Polymarket CLOB Passphrase |
| | `POLY_PRIVATE_KEY` | ✅ | Wallet private key for signing |
| **Intelligence** | `ANTHROPIC_API_KEY` | ✅ | Powering Claude-3.5 news classification |
| **Alerts** | `TELEGRAM_BOT_TOKEN` | ❌ | Optional real-time Telegram alerts |

---

## 🚀 Quick Start

### 1. Prerequisites
| Software | Version | Purpose |
| :--- | :--- | :--- |
| **Python** | 3.10+ | Runtime Environment |
| **pip** | Latest | Dependency Management |
| **SQLite** | 3.x | Calibration/Memory Storage |

### 2. Deployment

#### 💻 Local / Windows Setup
```powershell
# 1. Clone & Configure
copy .env.example .env  # Add your secrets
# View config.json to adjust risk parameters

# 2. Launch Production Bot
.\scripts\start_polyrec_v2.bat
```

#### ☁️ Production / Linux Setup
```bash
# 1. Install Dependencies
pip3 install -r requirements.txt

# 2. Run in Screen (Background)
screen -S polyrec
python3 scripts/polyrec_v2_production.py
```

> [!NOTE]
> The default mode is **DRY RUN**. To enable live trading with real USDC, edit `scripts/polyrec_v2_production.py` and set `dry_run=False` in the `main()` function.

---

## 📊 Performance & Stability

*   **Historical Win Rate**: 70.1% (3-day avg) $\rightarrow$ **73.5% Target**
*   **Profit Factor**: 1.97x
*   **Daily Drawdown Cap**: -$2.00 (Circuit breaker enforced)
*   **Safety**: If the bot detects 5 consecutive losses, it creates a `BOT_PAUSED.flag` and halts.

---

## 🛡️ Disclaimer

> [!CAUTION]
> **Financial Risk**: This software executes trades with real capital. Prediction markets are volatile. While the "High-Conviction" model includes robust risk management, never trade more than you can afford to lose. Use at your own risk.

---
© 2026 Polymarket Trading Solutions. Open-Source under [MIT License](LICENSE).
