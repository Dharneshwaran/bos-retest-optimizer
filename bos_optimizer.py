"""
BOS + Retest Strategy — Parameter Optimizer
============================================
Tests multiple combinations to find the best settings.

Requirements:
    pip install yfinance pandas numpy matplotlib seaborn
"""

import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import itertools

# ─────────────────────────────────────────────
# SETTINGS
# ─────────────────────────────────────────────
SYMBOL   = "EURUSD=X"
INTERVAL = "4h"
PERIOD   = "2y"

# Parameter grid to test
PARAM_GRID = {
    "LOOKBACK"    : [3, 5, 8],
    "TOLERANCE"   : [0.0008, 0.001, 0.0015],
    "SL_LOOKBACK" : [5, 10, 15],
    "RR_TARGET"   : [1.5, 2.0, 3.0],
    "COOLDOWN"    : [5, 10, 20],
}

# ─────────────────────────────────────────────
# 1. FETCH DATA ONCE
# ─────────────────────────────────────────────
print(f"Downloading {SYMBOL} {INTERVAL} data …")
df_raw = yf.download(SYMBOL, period=PERIOD, interval=INTERVAL, auto_adjust=True)
df_raw.dropna(inplace=True)

if isinstance(df_raw.columns, pd.MultiIndex):
    df_raw.columns = [c[0].lower() for c in df_raw.columns]
else:
    df_raw.columns = [c.lower() for c in df_raw.columns]

print(f"  {len(df_raw)} candles  ({df_raw.index[0].date()} → {df_raw.index[-1].date()})\n")

# ─────────────────────────────────────────────
# 2. CORE BACKTEST FUNCTION
# ─────────────────────────────────────────────
def run_backtest(df, lookback, tolerance, sl_lookback, rr_target, cooldown,
                 min_rr=1.0, use_ema=True):

    df = df.copy()
    df["ema200"]       = df["close"].ewm(span=200, adjust=False).mean()
    df["struct_high"]  = df["high"].shift(2).rolling(lookback).max()
    df["struct_low"]   = df["low"].shift(2).rolling(lookback).min()
    df["bull_bos"]     = (df["close"].shift(1) > df["struct_high"]) & (df["close"] > df["struct_high"])
    df["bear_bos"]     = (df["close"].shift(1) < df["struct_low"])  & (df["close"] < df["struct_low"])
    df["in_uptrend"]   = df["close"] > df["ema200"] if use_ema else True
    df["in_downtrend"] = df["close"] < df["ema200"] if use_ema else True
    df["bull_bos"]     = df["bull_bos"] & df["in_uptrend"]
    df["bear_bos"]     = df["bear_bos"] & df["in_downtrend"]
    df["bull_sl"]      = df["low"].rolling(sl_lookback).min()
    df["bear_sl"]      = df["high"].rolling(sl_lookback).max()

    trades = []
    wait_bull = wait_bear = False
    bos_bull = bos_bear = np.nan
    last_bar = -cooldown

    for i in range(200, len(df)):
        row = df.iloc[i]

        if row["bull_bos"]:
            bos_bull  = row["struct_high"]
            wait_bull = True
            wait_bear = False
        if row["bear_bos"]:
            bos_bear  = row["struct_low"]
            wait_bear = True
            wait_bull = False

        if (i - last_bar) < cooldown:
            continue

        if (wait_bull and not np.isnan(bos_bull)
                and abs(row["low"] - bos_bull) / bos_bull < tolerance
                and row["close"] > bos_bull and row["in_uptrend"]):
            wait_bull = False
            last_bar  = i
            entry = row["close"]
            sl    = row["bull_sl"]
            risk  = entry - sl
            if risk > 0:
                tp = entry + risk * rr_target
                trades.append({"bar": i, "dir": "LONG",
                                "entry": entry, "sl": sl, "tp": tp})

        if (wait_bear and not np.isnan(bos_bear)
                and abs(row["high"] - bos_bear) / bos_bear < tolerance
                and row["close"] < bos_bear and row["in_downtrend"]):
            wait_bear = False
            last_bar  = i
            entry = row["close"]
            sl    = row["bear_sl"]
            risk  = sl - entry
            if risk > 0:
                tp = entry - risk * rr_target
                trades.append({"bar": i, "dir": "SHORT",
                                "entry": entry, "sl": sl, "tp": tp})

    # Simulate outcomes
    results = []
    for t in trades:
        outcome = "OPEN"
        for j in range(t["bar"] + 1, min(t["bar"] + 100, len(df))):
            hi, lo = df.iloc[j]["high"], df.iloc[j]["low"]
            if t["dir"] == "LONG":
                if lo <= t["sl"]: outcome = "LOSS"; break
                if hi >= t["tp"]: outcome = "WIN";  break
            else:
                if hi >= t["sl"]: outcome = "LOSS"; break
                if lo <= t["tp"]: outcome = "WIN";  break
        results.append(outcome)

    closed   = [r for r in results if r != "OPEN"]
    if len(closed) < 10:
        return None  # not enough trades to be meaningful

    wins     = closed.count("WIN")
    losses   = closed.count("LOSS")
    win_rate = wins / len(closed) * 100
    pf       = (wins * rr_target) / losses if losses > 0 else float("inf")
    net_r    = wins * rr_target - losses

    pnl = [rr_target if r == "WIN" else -1.0 for r in closed]
    equity   = np.cumsum(pnl)
    max_dd   = (equity - np.maximum.accumulate(equity)).min()

    return {
        "lookback"   : lookback,
        "tolerance"  : tolerance,
        "sl_lookback": sl_lookback,
        "rr_target"  : rr_target,
        "cooldown"   : cooldown,
        "trades"     : len(closed),
        "win_rate"   : round(win_rate, 1),
        "profit_factor": round(pf, 2),
        "net_r"      : round(net_r, 1),
        "max_dd"     : round(max_dd, 1),
    }

# ─────────────────────────────────────────────
# 3. RUN GRID SEARCH
# ─────────────────────────────────────────────
keys   = list(PARAM_GRID.keys())
values = list(PARAM_GRID.values())
combos = list(itertools.product(*values))

print(f"Testing {len(combos)} parameter combinations …\n")

all_results = []
for i, combo in enumerate(combos):
    params = dict(zip(keys, combo))
    result = run_backtest(
        df_raw,
        lookback    = params["LOOKBACK"],
        tolerance   = params["TOLERANCE"],
        sl_lookback = params["SL_LOOKBACK"],
        rr_target   = params["RR_TARGET"],
        cooldown    = params["COOLDOWN"],
    )
    if result:
        all_results.append(result)

    if (i + 1) % 50 == 0:
        print(f"  {i+1}/{len(combos)} done …")

results_df = pd.DataFrame(all_results)
results_df.sort_values("net_r", ascending=False, inplace=True)
results_df.reset_index(drop=True, inplace=True)

# ─────────────────────────────────────────────
# 4. PRINT TOP 10
# ─────────────────────────────────────────────
print("\n" + "=" * 75)
print("  TOP 10 PARAMETER COMBINATIONS  (sorted by Net R)")
print("=" * 75)
print(results_df.head(10).to_string(index=False))
print("=" * 75)

# ─────────────────────────────────────────────
# 5. CHARTS
# ─────────────────────────────────────────────
fig, axes = plt.subplots(1, 3, figsize=(16, 5))
fig.patch.set_facecolor("#0d1117")
for ax in axes:
    ax.set_facecolor("#0d1117")
    ax.tick_params(colors="#8b949e")
    ax.spines[:].set_color("#30363d")

# Net R distribution
axes[0].hist(results_df["net_r"], bins=20, color="#58a6ff", edgecolor="#0d1117")
axes[0].axvline(9.0, color="#f0e68c", linestyle="--", linewidth=1.5, label="Your current: 9R")
axes[0].set_title("Net R Distribution", color="white")
axes[0].set_xlabel("Net R", color="#8b949e")
axes[0].legend(facecolor="#161b22", labelcolor="white", fontsize=8)

# Win rate vs Profit Factor scatter
sc = axes[1].scatter(results_df["win_rate"], results_df["profit_factor"],
                     c=results_df["net_r"], cmap="RdYlGn", alpha=0.6, s=20)
axes[1].set_title("Win Rate vs Profit Factor", color="white")
axes[1].set_xlabel("Win Rate %", color="#8b949e")
axes[1].set_ylabel("Profit Factor", color="#8b949e")
plt.colorbar(sc, ax=axes[1], label="Net R")

# RR Target vs Net R boxplot
rr_groups = results_df.groupby("rr_target")["net_r"].apply(list)
axes[2].boxplot(rr_groups.values, labels=rr_groups.index,
                patch_artist=True,
                boxprops=dict(facecolor="#58a6ff", color="#8b949e"),
                medianprops=dict(color="#f0e68c"),
                whiskerprops=dict(color="#8b949e"),
                capprops=dict(color="#8b949e"))
axes[2].set_title("R:R Target vs Net R", color="white")
axes[2].set_xlabel("RR Target", color="#8b949e")
axes[2].set_ylabel("Net R", color="#8b949e")
axes[2].axhline(0, color="#f85149", linewidth=0.8, linestyle="--")

plt.suptitle(f"Parameter Optimization  |  {SYMBOL}  {INTERVAL}",
             color="white", fontsize=13, y=1.01)
plt.tight_layout()
plt.savefig("bos_optimization.png", dpi=150, bbox_inches="tight",
            facecolor="#0d1117")
plt.show()

results_df.to_csv("bos_optimization_results.csv", index=False)
print("\nFull results saved → bos_optimization_results.csv")
print("Chart saved        → bos_optimization.png")
