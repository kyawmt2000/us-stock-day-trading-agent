"""
src/data/market_data.py
Unified market data layer — supports yfinance (free) and Alpha Vantage / Polygon.
"""

import os
import time
import logging
from typing import Optional
import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)


class MarketDataClient:
    """Fetches OHLCV data and basic market info for US stocks."""

    def __init__(self, alpha_vantage_key: str = "", polygon_key: str = ""):
        self.av_key = alpha_vantage_key
        self.polygon_key = polygon_key

    # ── Core Data Fetch ───────────────────────────────────────────────

    def get_ohlcv(self, ticker: str, period: str = "60d", interval: str = "1d") -> pd.DataFrame:
        """
        Fetch OHLCV data using yfinance.
        
        Args:
            ticker:   Stock symbol, e.g. "NVDA"
            period:   e.g. "1d", "5d", "60d", "1y"
            interval: e.g. "1m", "5m", "15m", "1h", "1d"
        Returns:
            DataFrame with columns: Open, High, Low, Close, Volume
        """
        try:
            t = yf.Ticker(ticker)
            df = t.history(period=period, interval=interval)
            if df.empty:
                logger.warning(f"No data returned for {ticker}")
                return pd.DataFrame()
            df.index = pd.to_datetime(df.index)
            return df[["Open", "High", "Low", "Close", "Volume"]]
        except Exception as e:
            logger.error(f"Error fetching {ticker}: {e}")
            return pd.DataFrame()

    def get_intraday(self, ticker: str, interval: str = "5m") -> pd.DataFrame:
        """Fetch today's intraday data at given interval."""
        return self.get_ohlcv(ticker, period="1d", interval=interval)

    def get_current_price(self, ticker: str) -> Optional[float]:
        """Get latest trade price."""
        try:
            t = yf.Ticker(ticker)
            info = t.fast_info
            return info.last_price
        except Exception as e:
            logger.error(f"Error getting price for {ticker}: {e}")
            return None

    def get_stock_info(self, ticker: str) -> dict:
        """Get fundamental info: market cap, sector, description, etc."""
        try:
            t = yf.Ticker(ticker)
            info = t.info
            return {
                "ticker": ticker,
                "name": info.get("longName", ticker),
                "sector": info.get("sector", "Unknown"),
                "industry": info.get("industry", "Unknown"),
                "market_cap": info.get("marketCap", 0),
                "avg_volume": info.get("averageVolume", 0),
                "float_shares": info.get("floatShares", 0),
                "beta": info.get("beta", 1.0),
                "description": info.get("longBusinessSummary", ""),
            }
        except Exception as e:
            logger.error(f"Error getting info for {ticker}: {e}")
            return {"ticker": ticker, "name": ticker, "sector": "Unknown"}

    def get_bulk_data(self, tickers: list, period: str = "60d") -> dict:
        """
        Fetch daily OHLCV for a list of tickers in one call (faster).
        Returns dict: {ticker: DataFrame}
        """
        try:
            raw = yf.download(tickers, period=period, group_by="ticker", 
                              auto_adjust=True, progress=False)
            result = {}
            if len(tickers) == 1:
                result[tickers[0]] = raw[["Open", "High", "Low", "Close", "Volume"]]
            else:
                for ticker in tickers:
                    try:
                        df = raw[ticker][["Open", "High", "Low", "Close", "Volume"]].dropna()
                        if not df.empty:
                            result[ticker] = df
                    except Exception:
                        continue
            return result
        except Exception as e:
            logger.error(f"Bulk data fetch error: {e}")
            return {}

    def get_market_context(self) -> dict:
        """Fetch broad market context: SPY, QQQ, VIX."""
        context = {}
        for sym in ["SPY", "QQQ", "IWM", "^VIX"]:
            df = self.get_ohlcv(sym, period="10d", interval="1d")
            if not df.empty:
                latest = df.iloc[-1]
                prev = df.iloc[-2] if len(df) > 1 else latest
                pct_change = ((latest["Close"] - prev["Close"]) / prev["Close"]) * 100
                context[sym.replace("^", "")] = {
                    "price": round(latest["Close"], 2),
                    "pct_change": round(pct_change, 2),
                    "volume": int(latest["Volume"]),
                }
        return context
