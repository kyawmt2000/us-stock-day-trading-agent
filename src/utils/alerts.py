"""
src/utils/alerts.py
Send trade alerts via Telegram, Slack, or Email.
"""

import logging
import requests
from typing import List
from config.settings import Settings

logger = logging.getLogger(__name__)


class AlertManager:
    """Send trade alerts to configured channels."""

    def __init__(self, settings: Settings):
        self.settings = settings

    def send_brief(self, brief_text: str, picks):
        """Send daily brief to all configured channels."""
        if self.settings.TELEGRAM_BOT_TOKEN and self.settings.TELEGRAM_CHAT_ID:
            summary = self._picks_summary(picks)
            self._telegram(f"📈 *Trade Brief Ready*\n\n{summary}")

        if self.settings.SLACK_WEBHOOK_URL:
            self._slack(brief_text[:2000])  # Slack 2000 char limit

    def send_scan_alert(self, candidates):
        """Send scanner alert for top setups."""
        if not candidates:
            return
        msg = "🔍 *Scanner Alert*\n"
        for c in candidates[:3]:
            msg += f"• {c.ticker} — Score {c.technical_score}/100  Vol {c.volume_spike:.1f}x\n"
        
        if self.settings.TELEGRAM_BOT_TOKEN and self.settings.TELEGRAM_CHAT_ID:
            self._telegram(msg)

    def _picks_summary(self, picks) -> str:
        lines = []
        for i, rec in enumerate(picks, 1):
            lines.append(
                f"{i}. *{rec.ticker}* {rec.score}/100 — "
                f"Entry ${rec.entry_mid:.2f}  Target ${rec.target_1:.2f}  "
                f"Stop ${rec.stop_loss:.2f}"
            )
        return "\n".join(lines)

    def _telegram(self, message: str):
        """Send Telegram message."""
        try:
            url = f"https://api.telegram.org/bot{self.settings.TELEGRAM_BOT_TOKEN}/sendMessage"
            payload = {
                "chat_id": self.settings.TELEGRAM_CHAT_ID,
                "text": message,
                "parse_mode": "Markdown",
            }
            resp = requests.post(url, json=payload, timeout=10)
            resp.raise_for_status()
            logger.info("Telegram alert sent.")
        except Exception as e:
            logger.warning(f"Telegram alert failed: {e}")

    def _slack(self, message: str):
        """Send Slack webhook message."""
        try:
            resp = requests.post(
                self.settings.SLACK_WEBHOOK_URL,
                json={"text": message},
                timeout=10,
            )
            resp.raise_for_status()
            logger.info("Slack alert sent.")
        except Exception as e:
            logger.warning(f"Slack alert failed: {e}")
