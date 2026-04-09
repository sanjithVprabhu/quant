# Quant HFT FreqAI Runbook

This repo is scaffolded for a 1m Binance Futures FreqAI workflow using `LightGBMRegressor`.

## What Was Corrected From The Initial Draft

- Binance futures pairs are configured as `BTC/USDT:USDT` format (required for futures mode).
- `model_training_parameters` are provided directly as key/value pairs (not nested under `LightGBMRegressor`).
- Confidence filtering is implemented in strategy as `pred_zscore` using model dispersion (`&-s_close_std`).

## Files You Will Use

- `user_data/config.json`
- `user_data/strategies/MyAI_HFT_Strategy.py`
- `scripts/setup_freqai_env.sh`
- `scripts/download_hft_data.sh`
- `scripts/backtest_hft.sh`
- `scripts/dryrun_hft.sh`
- `scripts/docker_download_hft_data.sh`
- `scripts/docker_backtest_hft.sh`
- `scripts/docker_trade_hft.sh`
- `scripts/docker_dryrun_hft.sh`
- `scripts/docker_show_trades.sh`

## 1) Install Environment

```bash
cd /home/sanjith/SanjithTS/QuantFund/freqtrade
./scripts/setup_freqai_env.sh
source .venv/bin/activate
```

If your host is missing Python `3.11+` / `python3-venv`, use Docker mode below instead.

## Docker Mode (Recommended Fallback)

```bash
cd /home/sanjith/SanjithTS/QuantFund/freqtrade
docker pull freqtradeorg/freqtrade:stable_freqai
./scripts/docker_download_hft_data.sh 45
./scripts/docker_backtest_hft.sh 20260301-20260407
```

## 2) Configure API Keys

Edit `user_data/config.json`:

- `exchange.key`
- `exchange.secret`

Keep `dry_run` as `true` until we validate behavior.

Recommended:

1. Copy `user_data/config.private.example.json` to `user_data/config.private.json`.
2. Put real API and Telegram credentials into `config.private.json`.
3. Keep `config.private.json` local only (it is ignored by git).

## 3) Download Data

```bash
./scripts/download_hft_data.sh 30
```

## 4) Backtest

```bash
./scripts/backtest_hft.sh 20250101-20260401
```

Short smoke test:

```bash
./scripts/backtest_hft.sh 20260301-20260401
```

## 5) Dry Run

```bash
./scripts/dryrun_hft.sh
```

Docker mode:

```bash
./scripts/docker_trade_hft.sh --paper
```

Paper trading writes to:

- `user_data/tradesv3.dryrun.sqlite`

To view executed paper trades:

```bash
./scripts/docker_show_trades.sh --paper
```

## Monitoring During Paper Trading

1. Terminal logs:
   Run `./scripts/docker_trade_hft.sh --paper` and keep it open to watch entries/exits live.
2. Trade history snapshot:
   Run `./scripts/docker_show_trades.sh --paper` in another terminal.
3. Telegram:
   Enable Telegram in `config.private.json` for instant entry/exit updates.
4. Optional web UI:
   Enable `api_server.enabled` in `config.private.json`, then run:

```bash
FT_ENABLE_UI=1 ./scripts/docker_trade_hft.sh --paper
```

Open:

- `http://127.0.0.1:8080` (or your chosen `FT_UI_BIND` / `FT_UI_PORT`)

## Telegram Setup

Telegram fields are wired in `user_data/config.json`.
Set these in `user_data/config.private.json`:

- `telegram.enabled`: `true`
- `telegram.token`: your bot token
- `telegram.chat_id`: your chat/user/group id

## Live Money Test (Micro Size)

Run this only after stable dry-run behavior:

```bash
FT_CONFIRM_LIVE=I_UNDERSTAND_LIVE_TRADING ./scripts/docker_trade_hft.sh --live
```

For first live test, keep risk tiny:

- `stake_amount`: `10`
- `max_open_trades`: `1`
- start with one pair only (e.g. `ETH/USDT:USDT`)

## Metrics To Track First

- Profit factor (target `> 1.3` for early prototype, `> 1.5` stronger)
- Max drawdown (target `< 20%` for this high-volatility setup)
- Average trade duration (should stay short on 1m strategy)
- Win/loss distribution by pair (find pair-specific overfitting)
