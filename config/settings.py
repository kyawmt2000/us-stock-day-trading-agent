"""
config/settings.py
Central configuration for the trading agent.
"""

import os
from dataclasses import dataclass, field
from typing import List


@dataclass
class Settings:
    # ── API Keys ──────────────────────────────────────────────────────
    ANTHROPIC_API_KEY: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    ALPHA_VANTAGE_API_KEY: str = field(default_factory=lambda: os.getenv("ALPHA_VANTAGE_API_KEY", ""))
    POLYGON_API_KEY: str = field(default_factory=lambda: os.getenv("POLYGON_API_KEY", ""))
    NEWS_API_KEY: str = field(default_factory=lambda: os.getenv("NEWS_API_KEY", ""))

    # ── AI Model ──────────────────────────────────────────────────────
    CLAUDE_MODEL: str = "claude-opus-4-5"
    MAX_TOKENS: int = 4096

    # ── Scanning Universe ─────────────────────────────────────────────
    SCAN_UNIVERSE: str = "sp500"  # sp500 | nasdaq100 | custom
    MAX_PICKS_PER_DAY: int = 5
    MIN_SCORE: int = 70           # Minimum AI score (0–100) to include

    # ── Technical Signal Thresholds ───────────────────────────────────
    MIN_VOLUME_SPIKE: float = 1.5       # 1.5x = 150% of avg volume
    RSI_OVERSOLD: float = 35
    RSI_OVERBOUGHT: float = 70
    MACD_SIGNAL_THRESHOLD: float = 0.0

    # ── Risk Management ───────────────────────────────────────────────
    MAX_RISK_PER_TRADE: float = 0.02    # 2% of account per trade
    MIN_RR_RATIO: float = 1.5           # Minimum risk/reward ratio
    DEFAULT_STOP_PCT: float = 0.008     # 0.8% default stop-loss

    # ── Scheduling ────────────────────────────────────────────────────
    BRIEF_TIME: str = "08:00"           # ET — morning brief time
    SCAN_INTERVAL_MINUTES: int = 15
    TIMEZONE: str = "America/New_York"

    # ── Output ────────────────────────────────────────────────────────
    OUTPUT_DIR: str = "output"
    LOG_LEVEL: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))

    # ── Alerts ───────────────────────────────────────────────────────
    TELEGRAM_BOT_TOKEN: str = field(default_factory=lambda: os.getenv("TELEGRAM_BOT_TOKEN", ""))
    TELEGRAM_CHAT_ID: str = field(default_factory=lambda: os.getenv("TELEGRAM_CHAT_ID", ""))
    SLACK_WEBHOOK_URL: str = field(default_factory=lambda: os.getenv("SLACK_WEBHOOK_URL", ""))

    def validate(self):
        """Raise if required keys are missing."""
        missing = []
        if not self.ANTHROPIC_API_KEY:
            missing.append("ANTHROPIC_API_KEY")
        if not self.ALPHA_VANTAGE_API_KEY and not self.POLYGON_API_KEY:
            missing.append("ALPHA_VANTAGE_API_KEY or POLYGON_API_KEY")
        if missing:
            raise ValueError(f"Missing required env vars: {', '.join(missing)}\n"
                             f"Copy .env.example to .env and fill in your API keys.")
