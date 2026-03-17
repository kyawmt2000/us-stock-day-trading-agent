"""
src/analysis/scanner.py
Scans a universe of stocks, filters by technical criteria,
and returns a ranked shortlist for AI analysis.
"""

import logging
from typing import List, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

from src.data.market_data import MarketDataClient
from src.analysis.technical import TechnicalAnalyzer, TechnicalSignals
from config.watchlist import get_universe
from config.settings import Settings

logger = logging.getLogger(__name__)


class MarketScanner:
    """Scan a universe of stocks and surface the best day-trading setups."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.data_client = MarketDataClient(
            alpha_vantage_key=settings.ALPHA_VANTAGE_API_KEY,
            polygon_key=settings.POLYGON_API_KEY,
        )
        self.analyzer = TechnicalAnalyzer()

    def scan(self, universe_name: str = "sp500", 
             top_n: int = 10) -> List[TechnicalSignals]:
        """
        Scan a stock universe and return top N setups by technical score.
        
        Args:
            universe_name: "sp500" | "nasdaq100" | "momentum" | "high_beta"
            top_n:         Number of candidates to return
        Returns:
            List of TechnicalSignals sorted descending by score
        """
        tickers = get_universe(universe_name)
        logger.info(f"Scanning {len(tickers)} tickers in '{universe_name}' universe...")

        # Bulk fetch daily data
        bulk_data = self.data_client.get_bulk_data(tickers, period="90d")
        logger.info(f"Fetched data for {len(bulk_data)} tickers")

        # Parallel technical analysis
        results: List[TechnicalSignals] = []
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = {
                executor.submit(self._analyze_one, ticker, df): ticker
                for ticker, df in bulk_data.items()
            }
            for future in as_completed(futures):
                try:
                    sig = future.result()
                    if sig and sig.current_price > 0:
                        results.append(sig)
                except Exception as e:
                    logger.debug(f"Analysis error: {e}")

        # Filter: only bullish setups with sufficient volume
        filtered = [
            s for s in results
            if s.technical_score >= self.settings.MIN_SCORE
            and s.volume_spike >= self.settings.MIN_VOLUME_SPIKE
            and s.trend in ("bullish", "neutral")
            and s.rsi_14 < self.settings.RSI_OVERBOUGHT
        ]

        # Sort by score descending
        filtered.sort(key=lambda x: x.technical_score, reverse=True)

        logger.info(f"Scanner found {len(filtered)} qualifying setups. Returning top {top_n}.")
        return filtered[:top_n]

    def _analyze_one(self, ticker: str, df) -> TechnicalSignals:
        """Analyze a single ticker (thread-safe)."""
        try:
            return self.analyzer.analyze(ticker, df)
        except Exception as e:
            logger.debug(f"Failed to analyze {ticker}: {e}")
            return None

    def quick_scan_summary(self, signals: List[TechnicalSignals]) -> str:
        """Format scanner results as a text table."""
        if not signals:
            return "No qualifying setups found."
        
        lines = [
            f"{'Ticker':<8} {'Price':>8} {'Score':>6} {'RSI':>6} {'Vol Spike':>10} {'Trend':<10}",
            "-" * 55,
        ]
        for s in signals:
            lines.append(
                f"{s.ticker:<8} ${s.current_price:>7.2f} "
                f"{s.technical_score:>5}/100 "
                f"{s.rsi_14:>5.1f} "
                f"{s.volume_spike:>9.1f}x "
                f"{s.trend:<10}"
            )
        return "\n".join(lines)
