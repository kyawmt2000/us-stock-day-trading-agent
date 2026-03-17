# Contributing to US Stock Day Trading AI Agent

Thank you for your interest in contributing! Here's how to get started.

## Getting Started

1. **Fork** the repo and clone your fork
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Install dev dependencies: `pip install -r requirements.txt pytest flake8`
4. Make your changes and add tests
5. Run tests: `pytest tests/ -v`
6. Run linter: `flake8 src/ main.py --max-line-length=120`
7. Push and open a Pull Request against `main`

## Project Areas Open for Contribution

### 🔧 Data Sources
- Add Polygon.io real-time websocket feed
- Add Alpaca Markets integration (for live paper trading)
- Add SEC EDGAR earnings calendar
- Add options flow data (unusual activity scanner)

### 📊 Technical Indicators
- Add more patterns: cup-and-handle, head-and-shoulders, wedges
- Add Ichimoku Cloud
- Add OBV (On-Balance Volume)
- Add Fibonacci retracement levels

### 🤖 AI Improvements
- Add multi-agent architecture (separate scanner agent, risk agent, execution agent)
- Add memory / learning from past trade outcomes
- Add sector rotation analysis

### 🖥️ Interface
- Add a web dashboard (FastAPI + React)
- Add a Streamlit UI
- Add Discord bot integration

### 🧪 Testing
- Improve backtest engine with slippage and commission modeling
- Add Monte Carlo simulation
- Add more unit tests

## Code Style

- Python 3.10+ type hints encouraged
- Docstrings for all public methods
- Keep functions small and single-purpose
- No secrets or API keys in code

## Reporting Bugs

Please open a GitHub Issue with:
- Python version
- OS
- Full error traceback
- Steps to reproduce

## License

By contributing, you agree your contributions will be licensed under the MIT License.
