# 🤖 US Stock Day Trading AI Agent

An autonomous AI-powered day trading analysis system for US markets. Uses Claude AI + real-time market data to identify high-probability intraday trading opportunities, generate entry/exit signals, and produce professional trade briefs.

> ⚠️ **Disclaimer**: This project is for **educational and research purposes only**. It does not constitute financial advice. Always do your own research and consult a licensed financial advisor before trading.

---

## ✨ Features

- 🔍 **Market Scanner** — Scans hundreds of US stocks for volume spikes, momentum, and pattern setups
- 🧠 **AI Analysis Engine** — Uses Claude AI to reason about technical + sentiment signals
- 📊 **Multi-Factor Scoring** — RSI, MACD, VWAP, volume profile, news sentiment
- 📰 **News & Sentiment** — Integrates live news feed analysis per ticker
- 🎯 **Trade Recommendations** — Entry price, stop-loss, target, risk/reward ratio
- 📋 **Daily Trade Brief** — Generates a professional morning brief with top picks
- 🔔 **Alerts** — Optional Telegram / Slack / Email notifications
- 📈 **Backtesting Module** — Test strategies on historical data

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Trading Agent                      │
│                                                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────┐  │
│  │  Market  │  │   News   │  │  Technical       │  │
│  │ Scanner  │  │Sentiment │  │  Analysis        │  │
│  └────┬─────┘  └────┬─────┘  └────────┬─────────┘  │
│       └─────────────┴─────────────────┘             │
│                       │                             │
│              ┌─────────▼──────────┐                 │
│              │   Claude AI Core   │                 │
│              │  (Reasoning Layer) │                 │
│              └─────────┬──────────┘                 │
│                        │                            │
│         ┌──────────────┼──────────────┐             │
│         ▼              ▼              ▼             │
│   Trade Signals   Risk Manager   Trade Brief        │
└─────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/us-stock-day-trading-agent.git
cd us-stock-day-trading-agent
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set up environment variables

```bash
cp .env.example .env
# Edit .env with your API keys
```

### 4. Run the agent

```bash
# Generate today's trade brief
python main.py --mode brief

# Scan for real-time opportunities
python main.py --mode scan

# Analyze a specific ticker
python main.py --mode analyze --ticker NVDA

# Run backtest
python main.py --mode backtest --start 2024-01-01 --end 2024-12-31
```

---

## 🔑 Required API Keys

| Service | Purpose | Free Tier |
|---------|---------|-----------|
| [Anthropic](https://console.anthropic.com) | AI reasoning engine | ✅ Yes |
| [Alpha Vantage](https://www.alphavantage.co) | Market data & technicals | ✅ Yes |
| [Polygon.io](https://polygon.io) | Real-time quotes & news | ✅ Limited |
| [NewsAPI](https://newsapi.org) | Financial news sentiment | ✅ Yes |

Optional:
- Telegram Bot Token (for alerts)
- Slack Webhook (for alerts)

---

## 📁 Project Structure

```
us-stock-day-trading-agent/
├── main.py                    # Entry point
├── requirements.txt
├── .env.example
├── config/
│   ├── settings.py            # All configuration
│   └── watchlist.py           # Stock watchlists
├── src/
│   ├── agents/
│   │   ├── trading_agent.py   # Main orchestrator agent
│   │   └── risk_agent.py      # Risk management
│   ├── analysis/
│   │   ├── technical.py       # Technical indicators
│   │   ├── sentiment.py       # News sentiment analysis
│   │   └── scanner.py         # Market scanner
│   ├── data/
│   │   ├── market_data.py     # Data fetching layer
│   │   └── news_data.py       # News data fetching
│   └── utils/
│       ├── formatter.py       # Output formatting
│       ├── alerts.py          # Notification system
│       └── logger.py          # Logging
└── tests/
    ├── test_technical.py
    └── test_agent.py
```

---

## 📊 Sample Output

```
════════════════════════════════════════════════════
   📈 US MARKET DAY TRADING BRIEF — March 18, 2026
════════════════════════════════════════════════════

🏆 TOP PICKS TODAY

┌─────────────────────────────────────────────────┐
│ #1  NVDA  ★★★★★  Score: 92/100               │
│ Entry: $875.00 – $877.00                        │
│ Target: $895.00  (+2.1%)                        │
│ Stop: $868.00  (-0.8%)                          │
│ R/R Ratio: 2.6:1                                │
│                                                 │
│ Setup: Momentum breakout above 20-day high      │
│ Volume: +145% vs avg  RSI: 67  MACD: Bullish    │
│ News: Strong AI chip demand narrative           │
└─────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────┐
│ #2  TSLA  ★★★★☆  Score: 84/100               │
│ Entry: $245.00 – $246.50                        │
│ Target: $253.00  (+2.9%)                        │
│ Stop: $241.00  (-1.6%)                          │
│ R/R Ratio: 1.8:1                                │
│                                                 │
│ Setup: VWAP reclaim + inside day breakout       │
│ Volume: +89% vs avg  RSI: 58  MACD: Crossover   │
│ News: Delivery beat expectations                │
└─────────────────────────────────────────────────┘

📋 MARKET CONTEXT
• SPY Trend: Bullish (above 20/50 EMA)
• VIX: 16.2 (Low fear — favorable for longs)
• Sector Leaders: Tech, Energy
• Key levels: SPY 500 support, 510 resistance
```

---

## ⚙️ Configuration

Edit `config/settings.py` to customize:

```python
# Scanning universe
SCAN_UNIVERSE = "sp500"  # Options: sp500, nasdaq100, custom

# Signal thresholds
MIN_VOLUME_SPIKE = 1.5      # 150% of average volume
MIN_SCORE = 70              # Minimum AI score to include
MAX_PICKS_PER_DAY = 5       # Max trade recommendations

# Risk parameters
MAX_RISK_PER_TRADE = 0.02   # 2% account risk per trade
MIN_RR_RATIO = 1.5          # Minimum risk/reward ratio

# Schedule (runs automatically if using cron)
BRIEF_TIME = "08:00"        # ET — before market open
SCAN_INTERVAL_MINUTES = 15
```

---

## 🔄 Automated Scheduling (Optional)

Run automatically every morning before market open:

```bash
# Add to crontab
0 8 * * 1-5 cd /path/to/agent && python main.py --mode brief
```

Or use the built-in scheduler:

```bash
python main.py --mode schedule
```

---

## 🧪 Backtesting

```bash
python main.py --mode backtest \
  --start 2024-01-01 \
  --end 2024-12-31 \
  --universe nasdaq100 \
  --initial-capital 100000
```

Sample output:
```
Backtest Results (2024)
────────────────────────
Total Trades:    247
Win Rate:        61.5%
Avg R Multiple:  1.4R
Total Return:    +28.3%
Max Drawdown:    -8.7%
Sharpe Ratio:    1.92
```

---

## 🤝 Contributing

1. Fork the repo
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m 'Add my feature'`
4. Push and open a PR

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## ⭐ Star History

If this project helps you, please give it a ⭐ on GitHub!
