"""
src/utils/formatter.py
Formats trade recommendations into human-readable trade briefs.
"""

from datetime import datetime
from typing import List
from src.agents.risk_agent import TradeRecommendation


STARS = {range(90, 101): "★★★★★", range(75, 90): "★★★★☆",
         range(60, 75): "★★★☆☆", range(0, 60): "★★☆☆☆"}


def _stars(score: int) -> str:
    for r, s in STARS.items():
        if score in r:
            return s
    return "★☆☆☆☆"


class TradeBriefFormatter:

    def format_daily_brief(self, picks: List[TradeRecommendation],
                           market_ctx: dict, date: datetime) -> str:
        date_str = date.strftime("%B %d, %Y")
        lines = [
            "",
            "═" * 60,
            f"   📈  US MARKET DAY TRADING BRIEF — {date_str}",
            "═" * 60,
            "",
        ]

        # Market context
        lines += self._market_context_block(market_ctx)
        lines.append("")

        if not picks:
            lines.append("⚠️  No high-probability setups identified today.")
            lines.append("    Consider staying flat or reducing size.")
            return "\n".join(lines)

        lines.append(f"🏆  TOP {len(picks)} PICKS TODAY")
        lines.append("")

        for i, rec in enumerate(picks, 1):
            lines += self._recommendation_block(rec, rank=i)
            lines.append("")

        # Footer
        lines += [
            "─" * 60,
            "⚠️  DISCLAIMER: Educational purposes only. Not financial advice.",
            "    Always manage your own risk. Never risk more than you can afford to lose.",
            "═" * 60,
            "",
        ]
        return "\n".join(lines)

    def format_single_analysis(self, ticker: str, sig, rec,
                                market_ctx: dict) -> str:
        lines = [
            "",
            "═" * 60,
            f"   🔬  DEEP ANALYSIS: {ticker}",
            "═" * 60,
            "",
        ]
        # Technical
        if sig:
            lines += [
                "📊 TECHNICAL SIGNALS",
                f"   Price:       ${sig.current_price}",
                f"   Trend:       {sig.trend.upper()}",
                f"   RSI(14):     {sig.rsi_14}",
                f"   MACD:        {sig.macd_crossover or 'no crossover'}",
                f"   Volume:      {sig.volume_spike:.1f}x average",
                f"   ATR:         ${sig.atr_14:.2f}",
                f"   Score:       {sig.technical_score}/100",
                "",
            ]

        if rec:
            lines += self._recommendation_block(rec, rank=None)
        else:
            lines.append("❌ No actionable trade setup identified.")

        lines += self._market_context_block(market_ctx)
        return "\n".join(lines)

    def _recommendation_block(self, rec: TradeRecommendation, rank) -> List[str]:
        prefix = f"#{rank}  " if rank else ""
        entry_pct_up = round(((rec.target_1 - rec.entry_mid) / rec.entry_mid) * 100, 1)
        entry_pct_dn = round(((rec.entry_mid - rec.stop_loss) / rec.entry_mid) * 100, 1)

        conf_emoji = {"HIGH": "🟢", "MEDIUM": "🟡", "LOW": "🔴"}.get(rec.confidence, "⚪")

        lines = [
            f"┌{'─' * 58}┐",
            f"│ {prefix}{rec.ticker}  {_stars(rec.score)}  Score: {rec.score}/100  {conf_emoji} {rec.confidence:<6}{'':>5}│",
            f"│                                                          │",
            f"│  Setup:  {rec.setup_type:<48} │",
            f"│  Entry:  ${rec.entry_low:.2f} – ${rec.entry_high:.2f}{'':<30}│",
            f"│  Target: ${rec.target_1:.2f}  (+{entry_pct_up}%)   Stretch: ${rec.target_2:.2f}{'':<10}│",
            f"│  Stop:   ${rec.stop_loss:.2f}  (-{entry_pct_dn}%)   R/R: {rec.risk_reward:.1f}:1{'':<15}│",
            f"│                                                          │",
        ]

        # Wrap catalyst
        catalyst_lines = self._wrap(f"Catalyst: {rec.catalyst}", 56)
        for l in catalyst_lines:
            lines.append(f"│  {l:<56}│")

        lines.append(f"│                                                          │")

        # Wrap summary
        summary_lines = self._wrap(rec.ai_summary, 56)
        for l in summary_lines:
            lines.append(f"│  {l:<56}│")

        if rec.risk_factors:
            lines.append(f"│                                                          │")
            lines.append(f"│  ⚠️  Risk: {rec.risk_factors[:50]:<50}│")

        lines.append(f"└{'─' * 58}┘")
        return lines

    def _market_context_block(self, ctx: dict) -> List[str]:
        lines = ["📊 MARKET CONTEXT"]
        sym_map = {"SPY": "S&P 500", "QQQ": "Nasdaq", "IWM": "Russell 2K", "VIX": "VIX"}
        for sym, label in sym_map.items():
            if sym in ctx:
                d = ctx[sym]
                chg = d.get("pct_change", 0)
                arrow = "▲" if chg >= 0 else "▼"
                lines.append(f"   {label:<12} ${d['price']:>8.2f}  {arrow} {abs(chg):.2f}%")
        return lines

    @staticmethod
    def _wrap(text: str, width: int) -> List[str]:
        """Wrap text to given width."""
        words = text.split()
        lines = []
        current = ""
        for word in words:
            if len(current) + len(word) + 1 <= width:
                current += (" " if current else "") + word
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines or [""]
