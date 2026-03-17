#!/usr/bin/env python3
"""
US Stock Day Trading AI Agent
Entry point — run this file to start the agent.

Usage:
    python main.py --mode brief
    python main.py --mode scan
    python main.py --mode analyze --ticker NVDA
    python main.py --mode backtest --start 2024-01-01 --end 2024-12-31
    python main.py --mode schedule
"""

import click
import sys
from dotenv import load_dotenv
from src.agents.trading_agent import TradingAgent
from src.utils.logger import setup_logger
from config.settings import Settings

load_dotenv()
logger = setup_logger(__name__)


@click.command()
@click.option("--mode", 
              type=click.Choice(["brief", "scan", "analyze", "backtest", "schedule"]),
              default="brief",
              help="Agent operating mode")
@click.option("--ticker", default=None, help="Specific ticker for analyze mode")
@click.option("--start", default="2024-01-01", help="Backtest start date (YYYY-MM-DD)")
@click.option("--end", default="2024-12-31", help="Backtest end date (YYYY-MM-DD)")
@click.option("--universe", default=None, help="Stock universe override (sp500/nasdaq100/custom)")
@click.option("--initial-capital", default=100000, type=float, help="Backtest initial capital")
@click.option("--output", default="console", type=click.Choice(["console", "file", "both"]))
def main(mode, ticker, start, end, universe, initial_capital, output):
    """🤖 US Stock Day Trading AI Agent"""
    
    settings = Settings()
    if universe:
        settings.SCAN_UNIVERSE = universe

    agent = TradingAgent(settings)

    try:
        if mode == "brief":
            click.echo("\n🤖 Generating daily trade brief...\n")
            agent.run_daily_brief(output=output)

        elif mode == "scan":
            click.echo("\n🔍 Starting real-time market scanner...\n")
            agent.run_scanner()

        elif mode == "analyze":
            if not ticker:
                click.echo("❌ --ticker is required for analyze mode", err=True)
                sys.exit(1)
            click.echo(f"\n📊 Analyzing {ticker.upper()}...\n")
            agent.analyze_ticker(ticker.upper(), output=output)

        elif mode == "backtest":
            click.echo(f"\n🧪 Running backtest {start} → {end}...\n")
            agent.run_backtest(start_date=start, end_date=end, initial_capital=initial_capital)

        elif mode == "schedule":
            click.echo("\n⏰ Starting scheduled agent...\n")
            agent.run_scheduled()

    except KeyboardInterrupt:
        click.echo("\n\n👋 Agent stopped.")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        click.echo(f"\n❌ Error: {e}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
