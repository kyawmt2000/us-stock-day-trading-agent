"""
src/analysis/technical.py
Computes technical indicators and returns a structured signal dict for each ticker.
"""

import logging
import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class TechnicalSignals:
    ticker: str
    current_price: float

    # Trend
    sma_20: float = 0.0
    sma_50: float = 0.0
    ema_9: float = 0.0
    trend: str = "neutral"       # bullish | bearish | neutral

    # Momentum
    rsi_14: float = 50.0
    macd: float = 0.0
    macd_signal: float = 0.0
    macd_histogram: float = 0.0
    macd_crossover: str = "none"  # bullish | bearish | none

    # Volume
    volume_today: int = 0
    avg_volume_20d: int = 0
    volume_spike: float = 1.0    # ratio vs avg

    # Volatility
    atr_14: float = 0.0
    bb_upper: float = 0.0
    bb_lower: float = 0.0
    bb_position: float = 0.5     # 0=at lower, 1=at upper

    # Price action
    pct_change_1d: float = 0.0
    pct_change_5d: float = 0.0
    distance_from_52wk_high: float = 0.0
    is_near_breakout: bool = False

    # VWAP (intraday)
    vwap: float = 0.0
    above_vwap: bool = False

    # Score
    technical_score: int = 0     # 0–100

    def to_dict(self) -> dict:
        return self.__dict__

    def summary(self) -> str:
        """Human-readable one-liner."""
        return (
            f"RSI={self.rsi_14:.1f}  MACD={self.macd_crossover}  "
            f"Vol={self.volume_spike:.1f}x  Trend={self.trend}  "
            f"Score={self.technical_score}/100"
        )


class TechnicalAnalyzer:
    """Compute technical indicators from OHLCV DataFrames."""

    def analyze(self, ticker: str, df: pd.DataFrame,
                intraday_df: Optional[pd.DataFrame] = None) -> TechnicalSignals:
        """
        Full technical analysis on a daily OHLCV DataFrame.
        
        Args:
            ticker:       Ticker symbol
            df:           Daily OHLCV data (at least 60 rows recommended)
            intraday_df:  5m or 15m data for VWAP (optional)
        Returns:
            TechnicalSignals dataclass
        """
        if df is None or df.empty or len(df) < 20:
            logger.warning(f"Insufficient data for {ticker}")
            return TechnicalSignals(ticker=ticker, current_price=0.0)

        close = df["Close"].astype(float)
        high  = df["High"].astype(float)
        low   = df["Low"].astype(float)
        vol   = df["Volume"].astype(float)

        sig = TechnicalSignals(
            ticker=ticker,
            current_price=round(float(close.iloc[-1]), 2),
        )

        # ── Moving Averages ───────────────────────────────────────────
        sig.ema_9  = round(float(close.ewm(span=9).mean().iloc[-1]), 2)
        sig.sma_20 = round(float(close.rolling(20).mean().iloc[-1]), 2)
        sig.sma_50 = round(float(close.rolling(min(50, len(close))).mean().iloc[-1]), 2)

        # Trend
        if sig.current_price > sig.sma_20 > sig.sma_50:
            sig.trend = "bullish"
        elif sig.current_price < sig.sma_20 < sig.sma_50:
            sig.trend = "bearish"
        else:
            sig.trend = "neutral"

        # ── RSI ───────────────────────────────────────────────────────
        sig.rsi_14 = round(float(self._rsi(close, 14).iloc[-1]), 1)

        # ── MACD ─────────────────────────────────────────────────────
        ema12 = close.ewm(span=12).mean()
        ema26 = close.ewm(span=26).mean()
        macd_line = ema12 - ema26
        signal_line = macd_line.ewm(span=9).mean()
        histogram = macd_line - signal_line

        sig.macd           = round(float(macd_line.iloc[-1]), 4)
        sig.macd_signal    = round(float(signal_line.iloc[-1]), 4)
        sig.macd_histogram = round(float(histogram.iloc[-1]), 4)

        # Crossover detection (last two bars)
        prev_hist = float(histogram.iloc[-2]) if len(histogram) > 1 else 0
        if prev_hist < 0 and sig.macd_histogram > 0:
            sig.macd_crossover = "bullish"
        elif prev_hist > 0 and sig.macd_histogram < 0:
            sig.macd_crossover = "bearish"

        # ── Bollinger Bands ───────────────────────────────────────────
        sma20 = close.rolling(20).mean()
        std20 = close.rolling(20).std()
        sig.bb_upper = round(float((sma20 + 2 * std20).iloc[-1]), 2)
        sig.bb_lower = round(float((sma20 - 2 * std20).iloc[-1]), 2)
        bb_range = sig.bb_upper - sig.bb_lower
        if bb_range > 0:
            sig.bb_position = round((sig.current_price - sig.bb_lower) / bb_range, 2)

        # ── ATR ───────────────────────────────────────────────────────
        sig.atr_14 = round(float(self._atr(high, low, close, 14).iloc[-1]), 2)

        # ── Volume ────────────────────────────────────────────────────
        sig.volume_today    = int(vol.iloc[-1])
        sig.avg_volume_20d  = int(vol.rolling(20).mean().iloc[-1]) if len(vol) >= 20 else int(vol.mean())
        if sig.avg_volume_20d > 0:
            sig.volume_spike = round(sig.volume_today / sig.avg_volume_20d, 2)

        # ── Price Performance ─────────────────────────────────────────
        if len(close) >= 2:
            sig.pct_change_1d = round(
                ((float(close.iloc[-1]) - float(close.iloc[-2])) / float(close.iloc[-2])) * 100, 2
            )
        if len(close) >= 6:
            sig.pct_change_5d = round(
                ((float(close.iloc[-1]) - float(close.iloc[-6])) / float(close.iloc[-6])) * 100, 2
            )

        # 52-week high
        wk52_high = float(high.tail(252).max()) if len(high) >= 252 else float(high.max())
        sig.distance_from_52wk_high = round(
            ((wk52_high - sig.current_price) / wk52_high) * 100, 1
        )
        sig.is_near_breakout = sig.distance_from_52wk_high <= 2.0

        # ── VWAP (intraday) ───────────────────────────────────────────
        if intraday_df is not None and not intraday_df.empty:
            sig.vwap = round(float(self._vwap(intraday_df)), 2)
            sig.above_vwap = sig.current_price > sig.vwap

        # ── Composite Score ───────────────────────────────────────────
        sig.technical_score = self._compute_score(sig)

        return sig

    # ── Indicator Helpers ─────────────────────────────────────────────

    @staticmethod
    def _rsi(close: pd.Series, period: int = 14) -> pd.Series:
        delta = close.diff()
        gain  = delta.clip(lower=0).rolling(period).mean()
        loss  = (-delta.clip(upper=0)).rolling(period).mean()
        rs    = gain / (loss + 1e-10)
        return 100 - (100 / (1 + rs))

    @staticmethod
    def _atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
        hl  = high - low
        hpc = (high - close.shift(1)).abs()
        lpc = (low  - close.shift(1)).abs()
        tr  = pd.concat([hl, hpc, lpc], axis=1).max(axis=1)
        return tr.rolling(period).mean()

    @staticmethod
    def _vwap(df: pd.DataFrame) -> float:
        typical = (df["High"] + df["Low"] + df["Close"]) / 3
        vwap = (typical * df["Volume"]).cumsum() / df["Volume"].cumsum()
        return float(vwap.iloc[-1])

    @staticmethod
    def _compute_score(s: TechnicalSignals) -> int:
        """
        Composite technical score 0–100.
        Higher = stronger bullish setup.
        """
        score = 50  # neutral baseline

        # Trend (+/-15)
        if s.trend == "bullish":     score += 15
        elif s.trend == "bearish":   score -= 15

        # RSI (+/-15): favor 45–70 range for longs
        if 45 <= s.rsi_14 <= 65:     score += 15
        elif 30 <= s.rsi_14 < 45:    score += 5
        elif s.rsi_14 > 75:          score -= 10  # overbought
        elif s.rsi_14 < 30:          score -= 5   # oversold (could bounce, but risky)

        # MACD (+/-10)
        if s.macd_crossover == "bullish": score += 10
        elif s.macd_crossover == "bearish": score -= 10
        elif s.macd > s.macd_signal:  score += 5
        else:                          score -= 5

        # Volume spike (+10 max)
        if s.volume_spike >= 2.0:    score += 10
        elif s.volume_spike >= 1.5:  score += 6
        elif s.volume_spike >= 1.2:  score += 3

        # Near breakout (+5)
        if s.is_near_breakout:       score += 5

        # BB position (+/-5)
        if 0.4 <= s.bb_position <= 0.7:  score += 5
        elif s.bb_position > 0.9:        score -= 5

        # VWAP (+5)
        if s.above_vwap:             score += 5

        return max(0, min(100, score))
