# BOS + Retest Strategy — Parameter Optimizer

A systematic backtesting framework for the **Break of Structure (BOS) + Retest** trading strategy, applied to EUR/USD on 4-hour timeframes. The optimizer runs a grid search across 243 parameter combinations to identify statistically robust settings.

---

## Strategy Overview

The BOS + Retest strategy is rooted in **Smart Money Concepts (SMC)** and **market structure analysis**:

1. **Break of Structure (BOS)** — Detects when price breaks a prior swing high (bullish BOS) or swing low (bearish BOS), signalling a potential trend continuation.
2. **EMA 200 Filter** — Trades are only taken in the direction of the macro trend (above EMA for longs, below for shorts).
3. **Retest Entry** — After a BOS, the system waits for price to pull back and retest the broken structure level within a defined tolerance band.
4. **Risk Management** — Stop-loss is placed at the recent swing low/high; take-profit is set at a fixed Risk:Reward ratio.

---

## Features

- Fetches live OHLCV data via `yfinance`
- Grid search across 5 parameters (243 combinations)
- Filters combinations with fewer than 10 closed trades
- Calculates: Win Rate, Profit Factor, Net R, Max Drawdown
- Produces 3 diagnostic charts (Net R distribution, Win Rate vs PF scatter, RR boxplot)
- Exports full results to CSV

---

## Parameters Optimized

| Parameter | Values Tested | Description |
|-----------|--------------|-------------|
| `LOOKBACK` | 3, 5, 8 | Candles used to define structural highs/lows |
| `TOLERANCE` | 0.0008, 0.001, 0.0015 | Retest proximity band (% of price) |
| `SL_LOOKBACK` | 5, 10, 15 | Candles used to compute stop-loss level |
| `RR_TARGET` | 1.5, 2.0, 3.0 | Risk:Reward ratio for take-profit |
| `COOLDOWN` | 5, 10, 20 | Minimum bars between trades |

---

## Setup

### Prerequisites
- Python 3.9+
- Anaconda (recommended) or virtualenv

### Installation

```bash
git clone https://github.com/YOUR_USERNAME/bos-retest-optimizer.git
cd bos-retest-optimizer

# With pip
pip install -r requirements.txt

# With conda
conda create -n bos-optimizer python=3.11
conda activate bos-optimizer
pip install -r requirements.txt
```

### Run the Optimizer

```bash
python bos_optimizer.py
```

Or use the Jupyter Notebook:

```bash
jupyter notebook BOS_Retest_Optimizer.ipynb
```

---

## Output

| File | Description |
|------|-------------|
| `bos_optimization_results.csv` | All valid parameter combinations with metrics |
| `bos_optimization.png` | 3-panel diagnostic chart |

### Sample Output (Top 3)

```
 lookback  tolerance  sl_lookback  rr_target  cooldown  trades  win_rate  profit_factor  net_r  max_dd
        5     0.0010           10        3.0        10      48      62.5           5.63   49.5    -4.0
        8     0.0008           15        3.0         5      41      60.9           4.68   37.3    -3.0
        3     0.0015            5        2.0        20      62      58.1           2.77   21.5    -6.0
```

---

## Project Structure

```
bos-retest-optimizer/
├── bos_optimizer.py              # Main grid-search script
├── BOS_Retest_Optimizer.ipynb    # Interactive Jupyter Notebook
├── requirements.txt              # Python dependencies
├── .gitignore
└── README.md
```

---

## Limitations & Disclaimer

- Backtesting uses `yfinance` data which may have gaps on intraday timeframes.
- Results do not account for spread, slippage, or swap costs.
- Past performance does not guarantee future results.
- This project is for **educational and research purposes only** and does not constitute financial advice.

---

## Author

**Dharnesh** — B.E. Computer Science & Engineering, Anna University (2021–2025)  
Interest areas: Quantitative Finance, Economic Data Analysis, Forex Market Microstructure

---

## License

MIT License — free to use, modify, and distribute with attribution.
