"""
tests/test_technical.py
Unit tests for the technical analysis module.
"""

import pytest
import pandas as pd
import numpy as np
from src.analysis.technical import TechnicalAnalyzer, TechnicalSignals


def make_sample_df(n=80, trend="up") -> pd.DataFrame:
    """Generate synthetic OHLCV data."""
    np.random.seed(42)
    base = 100.0
    closes = [base]
    for _ in range(n - 1):
        change = np.random.normal(0.2 if trend == "up" else -0.2, 1.5)
        closes.append(max(1.0, closes[-1] + change))
    closes = np.array(closes)
    highs  = closes + np.abs(np.random.normal(0, 0.5, n))
    lows   = closes - np.abs(np.random.normal(0, 0.5, n))
    opens  = np.roll(closes, 1)
    opens[0] = closes[0]
    vols   = np.random.randint(1_000_000, 5_000_000, n).astype(float)
    # Add a volume spike on the last bar
    vols[-1] = vols[-1] * 3

    idx = pd.date_range(end="2026-03-18", periods=n, freq="B")
    return pd.DataFrame({
        "Open": opens, "High": highs, "Low": lows,
        "Close": closes, "Volume": vols,
    }, index=idx)


class TestTechnicalAnalyzer:
    def setup_method(self):
        self.analyzer = TechnicalAnalyzer()

    def test_returns_signals_object(self):
        df = make_sample_df()
        sig = self.analyzer.analyze("TEST", df)
        assert isinstance(sig, TechnicalSignals)
        assert sig.ticker == "TEST"

    def test_current_price(self):
        df = make_sample_df()
        sig = self.analyzer.analyze("TEST", df)
        assert sig.current_price == round(float(df["Close"].iloc[-1]), 2)

    def test_rsi_range(self):
        df = make_sample_df()
        sig = self.analyzer.analyze("TEST", df)
        assert 0 <= sig.rsi_14 <= 100

    def test_volume_spike_detected(self):
        df = make_sample_df()
        sig = self.analyzer.analyze("TEST", df)
        # Last bar volume is 3x average by design
        assert sig.volume_spike > 1.5

    def test_bullish_trend(self):
        df = make_sample_df(trend="up")
        sig = self.analyzer.analyze("TEST", df)
        # With a clear uptrend, should be bullish or neutral
        assert sig.trend in ("bullish", "neutral")

    def test_bearish_trend(self):
        df = make_sample_df(n=80, trend="down")
        sig = self.analyzer.analyze("TEST", df)
        assert sig.trend in ("bearish", "neutral")

    def test_score_range(self):
        df = make_sample_df()
        sig = self.analyzer.analyze("TEST", df)
        assert 0 <= sig.technical_score <= 100

    def test_macd_computed(self):
        df = make_sample_df()
        sig = self.analyzer.analyze("TEST", df)
        assert sig.macd is not None
        assert sig.macd_signal is not None

    def test_empty_df_returns_safe(self):
        sig = self.analyzer.analyze("BAD", pd.DataFrame())
        assert sig.ticker == "BAD"
        assert sig.current_price == 0.0
        assert sig.technical_score == 0

    def test_short_df_returns_safe(self):
        df = make_sample_df(n=5)
        sig = self.analyzer.analyze("SHORT", df)
        assert sig.ticker == "SHORT"

    def test_bb_position_bounded(self):
        df = make_sample_df()
        sig = self.analyzer.analyze("TEST", df)
        assert 0 <= sig.bb_position <= 1.5  # can exceed 1 in extreme moves


class TestRSI:
    def test_rsi_all_up(self):
        """RSI should be high when all bars are up."""
        prices = pd.Series([float(100 + i) for i in range(30)])
        rsi = TechnicalAnalyzer._rsi(prices, 14)
        assert float(rsi.iloc[-1]) > 70

    def test_rsi_all_down(self):
        """RSI should be low when all bars are down."""
        prices = pd.Series([float(100 - i) for i in range(30)])
        rsi = TechnicalAnalyzer._rsi(prices, 14)
        assert float(rsi.iloc[-1]) < 30
