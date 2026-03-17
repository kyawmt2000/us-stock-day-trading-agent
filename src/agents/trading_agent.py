"""
src/agents/trading_agent.py
Main orchestrator — uses Claude AI to reason over technical signals,
news sentiment, and market context to generate trade recommendations.
"""

import os
import json
import logging
import schedule
import time
from datetime import datetime
from typing import List, Optional

import anthropic

from config.settings import Settings
from config.watchlist import get_universe
from src.analysis.scanner import MarketScanner
from src.analysis.technical import TechnicalAnalyzer, TechnicalSignals
from src.data.market_data import MarketDataClient
from src.data.news_data import NewsDataClient
from src.agents.risk_agent import RiskAgent, TradeRecommendation
from src.utils.formatter import TradeBriefFormatter
from src.utils.alerts import AlertManager
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


SYSTEM_PROMPT = """You are an expert US equity day trader and quantitative analyst with 20+ years of experience.
You analyze technical signals, market context, and news to identify high-probability intraday trading opportunities.

Your role:
- Evaluate technical setups (RSI, MACD, volume, trend, VWAP, Bollinger Bands)
- Factor in recent news sentiment
- Assess market conditions (VIX, SPY trend, sector momentum)
- Calculate specific entry zones, stop-loss levels, and price targets
- Explain your reasoning concisely and professionally

Rules:
- Only recommend stocks with a clear catalyst and technical confirmation
- Never recommend chasing extended moves (RSI > 75 without consolidation)
- Always specify risk/reward ratio — minimum 1.5:1
- Be specific about entry, stop, and target prices
- Flag any red flags or reasons to avoid a trade

Output format: Always respond in valid JSON as specified in the user message.
"""


class TradingAgent:
    """Main AI trading agent orchestrator."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.scanner = MarketScanner(settings)
        self.analyzer = TechnicalAnalyzer()
        self.data_client = MarketDataClient(
            alpha_vantage_key=settings.ALPHA_VANTAGE_API_KEY,
            polygon_key=settings.POLYGON_API_KEY,
        )
        self.news_client = NewsDataClient(news_api_key=settings.NEWS_API_KEY)
        self.risk_agent = RiskAgent(settings)
        self.formatter = TradeBriefFormatter()
        self.alerts = AlertManager(settings)

    # ── Public Modes ──────────────────────────────────────────────────

    def run_daily_brief(self, output: str = "console"):
        """Generate the morning trade brief — main daily workflow."""
        logger.info("Starting daily trade brief generation...")
        
        # 1. Get market context
        print("📡 Fetching market context...")
        market_ctx = self.data_client.get_market_context()

        # 2. Scan for setups
        print(f"🔍 Scanning {self.settings.SCAN_UNIVERSE} universe...")
        candidates = self.scanner.scan(
            universe_name=self.settings.SCAN_UNIVERSE,
            top_n=15,  # Scan wider, AI narrows down
        )

        if not candidates:
            print("⚠️  No qualifying setups found today. Market may be choppy.")
            return

        print(f"✅ Found {len(candidates)} candidates. Analyzing with AI...\n")

        # 3. AI analysis on top candidates
        recommendations = []
        for i, sig in enumerate(candidates[:8]):  # Analyze top 8
            print(f"   🤖 Analyzing {sig.ticker} ({i+1}/8)...")
            rec = self._ai_analyze_ticker(sig, market_ctx)
            if rec and rec.score >= self.settings.MIN_SCORE:
                recommendations.append(rec)

        # Sort by score and take top N
        recommendations.sort(key=lambda r: r.score, reverse=True)
        top_picks = recommendations[:self.settings.MAX_PICKS_PER_DAY]

        # 4. Format and output brief
        brief = self.formatter.format_daily_brief(
            picks=top_picks,
            market_ctx=market_ctx,
            date=datetime.now(),
        )

        if output in ("console", "both"):
            print(brief)

        if output in ("file", "both"):
            filepath = self._save_brief(brief)
            print(f"\n💾 Brief saved to: {filepath}")

        # 5. Send alerts if configured
        if top_picks:
            self.alerts.send_brief(brief, top_picks)

        return top_picks

    def analyze_ticker(self, ticker: str, output: str = "console"):
        """Deep analysis of a single ticker."""
        # Fetch data
        df = self.data_client.get_ohlcv(ticker, period="90d")
        intraday = self.data_client.get_intraday(ticker, interval="5m")
        sig = self.analyzer.analyze(ticker, df, intraday)
        market_ctx = self.data_client.get_market_context()

        # AI analysis
        rec = self._ai_analyze_ticker(sig, market_ctx, verbose=True)

        # Format output
        result = self.formatter.format_single_analysis(ticker, sig, rec, market_ctx)
        if output in ("console", "both"):
            print(result)
        if output in ("file", "both"):
            filepath = self._save_brief(result, name=f"analysis_{ticker}")
            print(f"\n💾 Analysis saved to: {filepath}")

        return rec

    def run_scanner(self):
        """Continuous scanner — refresh every N minutes during market hours."""
        print(f"🔍 Scanner started. Refreshing every {self.settings.SCAN_INTERVAL_MINUTES} min.")
        print("Press Ctrl+C to stop.\n")
        
        def scan_cycle():
            now = datetime.now().strftime("%H:%M:%S")
            print(f"\n[{now}] Scanning market...")
            candidates = self.scanner.scan(top_n=10)
            summary = self.scanner.quick_scan_summary(candidates)
            print(summary)
            if candidates:
                self.alerts.send_scan_alert(candidates[:3])

        scan_cycle()  # Run immediately
        schedule.every(self.settings.SCAN_INTERVAL_MINUTES).minutes.do(scan_cycle)
        while True:
            schedule.run_pending()
            time.sleep(30)

    def run_backtest(self, start_date: str, end_date: str, initial_capital: float = 100000):
        """Simple backtest: replay history and score the strategy."""
        from src.analysis.backtest import BacktestEngine
        engine = BacktestEngine(self.settings, initial_capital=initial_capital)
        results = engine.run(start_date=start_date, end_date=end_date)
        print(results.summary())

    def run_scheduled(self):
        """Scheduler: run daily brief at configured time."""
        print(f"⏰ Agent scheduled to run daily at {self.settings.BRIEF_TIME} ET")
        schedule.every().monday.at(self.settings.BRIEF_TIME).do(self.run_daily_brief)
        schedule.every().tuesday.at(self.settings.BRIEF_TIME).do(self.run_daily_brief)
        schedule.every().wednesday.at(self.settings.BRIEF_TIME).do(self.run_daily_brief)
        schedule.every().thursday.at(self.settings.BRIEF_TIME).do(self.run_daily_brief)
        schedule.every().friday.at(self.settings.BRIEF_TIME).do(self.run_daily_brief)
        while True:
            schedule.run_pending()
            time.sleep(60)

    # ── AI Core ───────────────────────────────────────────────────────

    def _ai_analyze_ticker(self, sig: TechnicalSignals, market_ctx: dict,
                           verbose: bool = False) -> Optional["TradeRecommendation"]:
        """
        Call Claude to analyze a ticker and return a structured recommendation.
        """
        # Fetch news for this ticker
        articles = self.news_client.get_ticker_news(sig.ticker, days_back=2)
        news_text = self.news_client.format_for_ai(articles)

        # Fetch stock info
        stock_info = self.data_client.get_stock_info(sig.ticker)

        prompt = f"""Analyze this day trading setup and return a JSON recommendation.

## TICKER: {sig.ticker}
Company: {stock_info.get('name', sig.ticker)} | Sector: {stock_info.get('sector', 'Unknown')}
Current Price: ${sig.current_price}

## TECHNICAL SIGNALS
- Trend: {sig.trend} (above SMA20: {sig.current_price > sig.sma_20}, above SMA50: {sig.current_price > sig.sma_50})
- RSI(14): {sig.rsi_14}
- MACD: {sig.macd:.4f} | Signal: {sig.macd_signal:.4f} | Histogram: {sig.macd_histogram:.4f} | Crossover: {sig.macd_crossover}
- Volume Spike: {sig.volume_spike:.1f}x average (today: {sig.volume_today:,})
- ATR(14): ${sig.atr_14:.2f}
- Bollinger Position: {sig.bb_position:.2f} (0=lower, 1=upper band)
- Near 52wk Breakout: {sig.is_near_breakout} ({sig.distance_from_52wk_high:.1f}% from high)
- 1d Change: {sig.pct_change_1d:+.1f}% | 5d Change: {sig.pct_change_5d:+.1f}%
- VWAP: ${sig.vwap:.2f} | Above VWAP: {sig.above_vwap}
- Technical Score: {sig.technical_score}/100

## MARKET CONTEXT
{json.dumps(market_ctx, indent=2)}

## RECENT NEWS ({len(articles)} articles)
{news_text}

## TASK
Analyze this setup for a DAY TRADE (hold time: intraday to 2 days max).

Return ONLY a valid JSON object with these exact fields:
{{
  "ticker": "{sig.ticker}",
  "action": "BUY" | "SELL" | "SKIP",
  "score": <integer 0-100>,
  "entry_low": <float — lower bound of entry zone>,
  "entry_high": <float — upper bound of entry zone>,
  "stop_loss": <float — max loss price>,
  "target_1": <float — first target>,
  "target_2": <float — stretch target>,
  "risk_reward": <float — ratio>,
  "setup_type": <string — e.g. "VWAP reclaim", "Momentum breakout", "Inside day", "Bull flag">,
  "catalyst": <string — why now? volume, news, pattern?>,
  "risk_factors": <string — what could go wrong?>,
  "ai_summary": <string — 2-3 sentence professional trade narrative>,
  "confidence": "HIGH" | "MEDIUM" | "LOW"
}}

Only return JSON. No markdown, no explanation outside JSON.
"""

        try:
            response = self.client.messages.create(
                model=self.settings.CLAUDE_MODEL,
                max_tokens=self.settings.MAX_TOKENS,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
            
            raw = response.content[0].text.strip()
            # Strip markdown code blocks if present
            raw = raw.strip("```json").strip("```").strip()
            data = json.loads(raw)

            rec = TradeRecommendation(
                ticker=data["ticker"],
                action=data.get("action", "SKIP"),
                score=int(data.get("score", 0)),
                entry_low=float(data.get("entry_low", sig.current_price)),
                entry_high=float(data.get("entry_high", sig.current_price)),
                stop_loss=float(data.get("stop_loss", sig.current_price * 0.99)),
                target_1=float(data.get("target_1", sig.current_price * 1.02)),
                target_2=float(data.get("target_2", sig.current_price * 1.03)),
                risk_reward=float(data.get("risk_reward", 0)),
                setup_type=data.get("setup_type", ""),
                catalyst=data.get("catalyst", ""),
                risk_factors=data.get("risk_factors", ""),
                ai_summary=data.get("ai_summary", ""),
                confidence=data.get("confidence", "LOW"),
                technical=sig,
            )

            if verbose:
                logger.info(f"{sig.ticker} AI result: {rec.action} score={rec.score}")

            return rec if rec.action != "SKIP" else None

        except Exception as e:
            logger.error(f"AI analysis failed for {sig.ticker}: {e}")
            return None

    # ── Helpers ───────────────────────────────────────────────────────

    def _save_brief(self, text: str, name: str = "trade_brief") -> str:
        os.makedirs(self.settings.OUTPUT_DIR, exist_ok=True)
        date_str = datetime.now().strftime("%Y-%m-%d_%H%M")
        filepath = os.path.join(self.settings.OUTPUT_DIR, f"{name}_{date_str}.txt")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(text)
        return filepath
