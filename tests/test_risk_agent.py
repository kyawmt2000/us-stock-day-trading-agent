"""
tests/test_risk_agent.py
Unit tests for risk management and position sizing.
"""

import pytest
from src.agents.risk_agent import RiskAgent, TradeRecommendation
from config.settings import Settings


def make_rec(**kwargs) -> TradeRecommendation:
    defaults = dict(
        ticker="NVDA",
        action="BUY",
        score=85,
        entry_low=100.0,
        entry_high=101.0,
        stop_loss=98.5,
        target_1=104.0,
        target_2=107.0,
        risk_reward=2.0,
        setup_type="Momentum breakout",
        catalyst="Volume spike + MACD crossover",
        risk_factors="Market may gap down",
        ai_summary="Strong bullish setup.",
        confidence="HIGH",
    )
    defaults.update(kwargs)
    return TradeRecommendation(**defaults)


class TestTradeRecommendation:
    def test_entry_mid(self):
        rec = make_rec(entry_low=100.0, entry_high=102.0)
        assert rec.entry_mid == 101.0

    def test_risk_per_share(self):
        rec = make_rec(entry_low=100.0, entry_high=102.0, stop_loss=99.0)
        # entry_mid = 101, stop = 99 → risk = 2.0
        assert rec.risk_per_share == 2.0

    def test_stop_pct(self):
        rec = make_rec(entry_low=100.0, entry_high=100.0, stop_loss=99.0)
        assert rec.stop_pct == 1.0


class TestRiskAgent:
    def setup_method(self):
        self.agent = RiskAgent(Settings())

    def test_valid_trade_passes(self):
        rec = make_rec(risk_reward=2.0, stop_loss=98.5)
        valid, reason = self.agent.validate(rec)
        assert valid, reason

    def test_skip_action_rejected(self):
        rec = make_rec(action="SKIP")
        valid, _ = self.agent.validate(rec)
        assert not valid

    def test_low_rr_rejected(self):
        rec = make_rec(risk_reward=1.0)  # below min 1.5
        valid, reason = self.agent.validate(rec)
        assert not valid
        assert "R/R" in reason

    def test_wide_stop_rejected(self):
        rec = make_rec(entry_low=100.0, entry_high=100.0, stop_loss=90.0)
        valid, reason = self.agent.validate(rec)
        assert not valid

    def test_position_sizing(self):
        # account=100k, risk 2% = $2000
        # risk per share = entry_mid(101) - stop(99) = 2
        # shares = 2000 / 2 = 1000
        rec = make_rec(entry_low=100.0, entry_high=102.0, stop_loss=99.0)
        shares = self.agent.position_size(rec, account_size=100_000)
        assert shares == 1000

    def test_zero_risk_per_share(self):
        rec = make_rec(entry_low=100.0, entry_high=100.0, stop_loss=100.0)
        shares = self.agent.position_size(rec, account_size=100_000)
        assert shares == 0
