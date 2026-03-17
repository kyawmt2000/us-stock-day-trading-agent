"""
src/agents/risk_agent.py
Risk management — validates trade recommendations and computes position sizing.
"""

from dataclasses import dataclass, field
from typing import Optional
from config.settings import Settings
from src.analysis.technical import TechnicalSignals


@dataclass
class TradeRecommendation:
    ticker: str
    action: str           # BUY | SELL | SKIP
    score: int            # 0–100
    entry_low: float
    entry_high: float
    stop_loss: float
    target_1: float
    target_2: float
    risk_reward: float
    setup_type: str
    catalyst: str
    risk_factors: str
    ai_summary: str
    confidence: str       # HIGH | MEDIUM | LOW
    technical: Optional[TechnicalSignals] = None

    @property
    def entry_mid(self) -> float:
        return round((self.entry_low + self.entry_high) / 2, 2)

    @property
    def risk_per_share(self) -> float:
        return round(self.entry_mid - self.stop_loss, 2)

    @property
    def reward_per_share(self) -> float:
        return round(self.target_1 - self.entry_mid, 2)

    @property
    def stop_pct(self) -> float:
        if self.entry_mid > 0:
            return round((self.risk_per_share / self.entry_mid) * 100, 2)
        return 0.0


class RiskAgent:
    """Validates trade recommendations against risk rules."""

    def __init__(self, settings: Settings):
        self.settings = settings

    def validate(self, rec: TradeRecommendation) -> tuple[bool, str]:
        """
        Returns (is_valid, reason).
        Filters out trades that don't meet risk criteria.
        """
        if rec.action == "SKIP":
            return False, "Action is SKIP"

        if rec.risk_reward < self.settings.MIN_RR_RATIO:
            return False, f"R/R {rec.risk_reward:.1f} below minimum {self.settings.MIN_RR_RATIO}"

        if rec.stop_pct > 3.0:
            return False, f"Stop loss {rec.stop_pct:.1f}% too wide (max 3%)"

        if rec.entry_mid <= 0 or rec.stop_loss <= 0:
            return False, "Invalid price levels"

        if rec.stop_loss >= rec.entry_mid:
            return False, "Stop loss above entry — invalid"

        if rec.target_1 <= rec.entry_mid:
            return False, "Target below entry — invalid"

        return True, "OK"

    def position_size(self, rec: TradeRecommendation, account_size: float) -> int:
        """
        Calculate shares to trade based on fixed % risk per trade.
        
        Args:
            rec:          Trade recommendation
            account_size: Total account value in USD
        Returns:
            Number of shares
        """
        max_risk_dollars = account_size * self.settings.MAX_RISK_PER_TRADE
        risk_per_share = rec.risk_per_share
        if risk_per_share <= 0:
            return 0
        shares = int(max_risk_dollars / risk_per_share)
        return max(0, shares)
