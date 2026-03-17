"""
config/watchlist.py
Predefined stock universes for scanning.
"""

# Top momentum / high-volume day-trading stocks
MOMENTUM_WATCHLIST = [
    "NVDA", "TSLA", "AAPL", "MSFT", "META", "GOOGL", "AMZN", "AMD",
    "NFLX", "COIN", "MSTR", "PLTR", "IONQ", "SMCI", "ARM", "AVGO",
    "UBER", "LYFT", "SNAP", "RBLX", "HOOD", "SOFI", "RIVN", "LCID",
]

# S&P 500 top 50 by volume
SP500_TOP50 = [
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "BRK.B",
    "AVGO", "JPM", "LLY", "V", "UNH", "XOM", "MA", "JNJ", "PG",
    "HD", "COST", "MRK", "ABBV", "CVX", "WMT", "BAC", "NFLX",
    "KO", "CRM", "PEP", "TMO", "ORCL", "AMD", "ADBE", "CSCO",
    "ACN", "MCD", "ABT", "NEE", "DHR", "LIN", "TXN", "QCOM",
    "PM", "UNP", "LOW", "MS", "GS", "AMGN", "RTX", "SPGI", "CAT",
]

# Nasdaq 100
NASDAQ100 = [
    "AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "TSLA", "AVGO",
    "COST", "NFLX", "AMD", "ADBE", "QCOM", "INTC", "TXN", "INTU",
    "AMGN", "CMCSA", "HON", "SBUX", "GILD", "MDLZ", "ISRG", "VRTX",
    "REGN", "LRCX", "KLAC", "MRVL", "SNPS", "CDNS", "FTNT", "PANW",
    "CRWD", "ZS", "DDOG", "TEAM", "WDAY", "OKTA", "MDB", "SNOW",
    "PLTR", "ARM", "SMCI", "ASML", "MELI", "BKNG", "CSX", "PCAR",
    "KDP", "PDD", "TTWO", "ABNB", "DASH", "LYFT", "RBLX",
]

# High-volatility / options favorites
HIGH_BETA = [
    "TSLA", "NVDA", "COIN", "MSTR", "PLTR", "IONQ", "SMCI", "AMD",
    "RIVN", "LCID", "HOOD", "SOFI", "GME", "AMC", "BBBY", "UPST",
    "AFRM", "SHOP", "SQ", "PYPL",
]


def get_universe(name: str) -> list:
    """Return ticker list for a named universe."""
    universes = {
        "momentum": MOMENTUM_WATCHLIST,
        "sp500": SP500_TOP50,
        "nasdaq100": NASDAQ100,
        "high_beta": HIGH_BETA,
    }
    result = universes.get(name.lower())
    if result is None:
        raise ValueError(f"Unknown universe '{name}'. Options: {list(universes.keys())}")
    return result
