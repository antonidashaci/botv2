# Botv2 Trading Bot Skeleton

This repository contains a modular, extensible Python codebase for a 24/7 high-frequency spot trading bot targeting the Bitget exchange. The implementation emphasises risk management, social sentiment awareness, and specialised handling of newly listed assets.

## Features

- **Risk Management**: Position sizing, stop-loss, take-profit, trailing stops, and circuit breaker protection.
- **Continuous Trading**: Event-driven strategy architecture leveraging asyncio for low-latency execution.
- **New Listing Strategy**: "Absolutely precise" module optimised for launch-phase volatility using order book microstructure and sentiment data.
- **Social & External Data**: Streaming scrapers with NLP-based sentiment scoring integrated into trading decisions.
- **Backtesting & Monitoring**: Hooks for simulation, dashboard publication, alerting, and self-healing task supervision.

## Project Layout

```
botv2/
  config.py                  # Environment-driven configuration dataclasses
  main.py                    # Async entrypoint orchestrating services and strategies
  core/                      # Portfolio, risk, PnL, and trading engine components
  strategies/                # Continuous and new listing strategies
  services/                  # Bitget API client, social scraping, sentiment models
  infrastructure/            # Retry policy, circuit breaker, self-healing utilities
  monitoring/                # Dashboard and alerting integrations
  backtesting/               # Simulation scaffolding
  utils/                     # Logging and asyncio helpers
```

Tests reside under `tests/` and cover critical business logic for confidence and future extension.

## Prerequisites

- Python 3.11+
- Bitget API credentials stored in environment variables:
  - `BITGET_API_KEY`
  - `BITGET_API_SECRET`
  - `BITGET_PASSPHRASE`

Optional overrides can be provided via JSON payloads in `BOTV2_RISK_OVERRIDES` and `BOTV2_TRADING_OVERRIDES`.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Running the Bot

```bash
export BITGET_API_KEY=...
export BITGET_API_SECRET=...
export BITGET_PASSPHRASE=...
python start_bot.py
```

Running the repository module directly also works:

```bash
python -m botv2.main
```

The bot uses asyncio tasks and WebSockets for high-frequency responsiveness. Monitoring, alerting, and self-healing systems provide operational resilience.

## Running a Mock Simulation

You can exercise the full orchestration loop without touching the live Bitget APIs by replaying synthetic market data:

```bash
python -m botv2.backtesting.simulation --steps 180 --initial-balance 100
```

Adjust `--initial-balance` to change the simulated starting capital (defaults to 10,000 USDT). The command spins up the risk manager, continuous strategy, and the "absolutely precise" new-listing module against deterministic price and order-book feeds. It prints every simulated order alongside the final net asset value so you can validate behaviour end-to-end before going live.

## Testing

```bash
pytest
```

## Docker Support

A container-friendly design enables packaging with a simple Dockerfile (to be supplied) and deployment within microservices architectures or orchestration platforms.

## Publishing the Code to Your Own GitHub Repository

If you would like the complete project tree to appear in a personal GitHub repository, follow these steps from the root of this workspace after configuring `git` with your GitHub credentials:

```bash
git remote add origin https://github.com/<your-account>/<your-repo>.git
git branch -M main  # optional: rename the current branch to main
git push -u origin main
```

If the remote repository is empty, the push will upload every tracked file (including all modules listed above). For subsequent updates, run `git status` to confirm your changes, commit them, and then execute `git push` to synchronise with GitHub.
