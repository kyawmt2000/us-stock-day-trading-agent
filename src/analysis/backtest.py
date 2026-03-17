"""
src/analysis/backtest.py
Simple event-driven backtester — replays historical signals and tracks P&L.
"""

import logging
from dataclasses import dataclass, field
from typing import List
from datetime import datetime, timedelta

import pandas as pd
import numpy as np

from config.settings import Settings
from src.data.market_data import MarketDataClient
from src.analysis.technical import TechnicalAnalyzer
from config.watchlist import get_universe

logger = logging.getLogger(__name__)


@dataclass
class BacktestTrade:
    ticker: str
    entry_date: str
    exit_date: str
    entry_price: float
    exit_price: float
    shares: int
    pnl: float
    pnl_pct: float
    result: str  # WIN | LOSS | BREAKEVEN


@dataclass
class BacktestResults:
    trades: List[BacktestTrade] = field(default_factory=list)
    initial_capital: float = 100_000
    final_capital: float = 100_000

    @property
    def total_trades(self) -> int:
        return len(self.trades)

    @property
    def wins(self) -> int:
        return sum(1 for t in self.trades if t.result == "WIN")

    @property
    def win_rate(self) -> float:
        return (self.wins / self.total_trades * 100) if self.total_trades else 0

    @property
    def total_pnl(self) -> float:
        return sum(t.pnl for t in self.trades)

    @property
    def total_return_pct(self) -> float:
        return (self.total_pnl / self.initial_capital) * 100

    @property
    def avg_win_pct(self) -> float:
        wins = [t.pnl_pct for t in self.trades if t.result == "WIN"]
        return np.mean(wins) if wins else 0

    @property
    def avg_loss_pct(self) -> float:
        losses = [t.pnl_pct for t in self.trades if t.result == "LOSS"]
        return np.mean(losses) if losses else 0

    @property
    def max_drawdown(self) -> float:
        """Peak-to-trough drawdown as % of peak equity."""
        equity = self.initial_capital
        peak = equity
        max_dd = 0.0
        for t in self.trades:
            equity += t.pnl
            if equity > peak:
                peak = equity
            dd = (peak - equity) / peak * 100
            if dd > max_dd:
                max_dd = dd
        return round(max_dd, 2)

    def summary(self) -> str:
        lines = [
            "",
            "═" * 50,
            "   📊  BACKTEST RESULTS",
            "═" * 50,
            f"   Total Trades:    {self.total_trades}",
            f"   Win Rate:        {self.win_rate:.1f}%",
            f"   Total P&L:       ${self.total_pnl:+,.0f}",
            f"   Total Return:    {self.total_return_pct:+.1f}%",
            f"   Avg Win:         {self.avg_win_pct:+.2f}%",
            f"   Avg Loss:        {self.avg_loss_pct:+.2f}%",
            f"   Max Drawdown:    -{self.max_drawdown:.1f}%",
            f"   Final Capital:   ${self.initial_capital + self.total_pnl:,.0f}",
            "═" * 50,
            "",
        ]
        return "\n".join(lines)


class BacktestEngine:
    """
    Simplified walk-forward backtest.
    For each week in the date range, scores the universe,
    takes the top picks, and simulates a 2-day hold.
    """

    def __init__(self, settings: Settings, initial_capital: float = 100_000):
        self.settings = settings
        self.capital = initial_capital
        self.data_client = MarketDataClient(
            alpha_vantage_key=settings.ALPHA_VANTAGE_API_KEY,
            polygon_key=settings.POLYGON_API_KEY,
        )
        self.analyzer = TechnicalAnalyzer()

    def run(self, start_date: str, end_date: str) -> BacktestResults:
        results = BacktestResults(initial_capital=self.capital)
        tickers = get_universe(self.settings.SCAN_UNIVERSE)

        logger.info(f"Fetching historical data for {len(tickers)} tickers...")
        all_data = self.data_client.get_bulk_data(tickers, period="2y")

        # Generate weekly entry dates
        dates = pd.date_range(start=start_date, end=end_date, freq="W-MON")
        logger.info(f"Running {len(dates)} weekly cycles...")

        for entry_dt in dates:
            try:
                trades = self._run_week(entry_dt, all_data)
                results.trades.extend(trades)
            except Exception as e:
                logger.debug(f"Week {entry_dt.date()} error: {e}")

        logger.info(f"Backtest complete: {results.total_trades} trades")
        return results

    def _run_week(self, entry_dt: pd.Timestamp, all_data: dict) -> List[BacktestTrade]:
        """Simulate one weekly cycle: score Monday, exit Wednesday."""
        trades = []
        scored = []

        for ticker, df in all_data.items():
            # Only use data available up to entry date
            hist = df[df.index <= entry_dt]
            if len(hist) < 30:
                continue
            sig = self.analyzer.analyze(ticker, hist)
            if (sig.technical_score >= self.settings.MIN_SCORE
                    and sig.volume_spike >= self.settings.MIN_VOLUME_SPIKE
                    and sig.trend == "bullish"):
                scored.append((sig.technical_score, ticker, hist))

        scored.sort(reverse=True)
        top = scored[:self.settings.MAX_PICKS_PER_DAY]

        for score, ticker, hist in top:
            # Entry = close on entry day
            try:
                entry_bar = hist.iloc[-1]
                entry_price = float(entry_bar["Close"])
                entry_atr = float(
                    (hist["High"] - hist["Low"]).tail(14).mean()
                )

                # Look for exit 2 trading days later
                full_df = all_data[ticker]
                future = full_df[full_df.index > entry_dt].head(2)
                if future.empty:
                    continue

                exit_bar = future.iloc[-1]
                exit_price = float(exit_bar["Close"])

                # Position sizing: risk 1 ATR, use 1% account risk
                risk_per_share = entry_atr
                if risk_per_share <= 0:
                    continue
                shares = int(
                    (self.capital * self.settings.MAX_RISK_PER_TRADE) / risk_per_share
                )
                if shares == 0:
                    continue

                pnl = (exit_price - entry_price) * shares
                pnl_pct = ((exit_price - entry_price) / entry_price) * 100
                result = "WIN" if pnl > 0 else ("LOSS" if pnl < 0 else "BREAKEVEN")
                self.capital += pnl

                trades.append(BacktestTrade(
                    ticker=ticker,
                    entry_date=entry_dt.strftime("%Y-%m-%d"),
                    exit_date=future.index[-1].strftime("%Y-%m-%d"),
                    entry_price=round(entry_price, 2),
                    exit_price=round(exit_price, 2),
                    shares=shares,
                    pnl=round(pnl, 2),
                    pnl_pct=round(pnl_pct, 2),
                    result=result,
                ))
            except Exception as e:
                logger.debug(f"Trade sim error {ticker}: {e}")

        return trades
