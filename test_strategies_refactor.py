import sys
from pathlib import Path
import pandas as pd
import numpy as np

PROJECT_DIR = Path(r"C:\Users\LAFOU\proyectos\probador-estrategias\src\python_modules")
sys.path.insert(0, str(PROJECT_DIR))

from strategies import (
    macro_trend_momentum,
    cointegrated_pair_spread,
    curve_fitted_trap,
    random_walk_control,
    mean_reversion_rsi2_connors,
    custom_rule_strategy,
)

def generate_dummy_df(n=300):
    np.random.seed(42)
    dates = pd.date_range(start="2023-01-01", periods=n, freq="B")
    close = 100.0 * (1.0 + np.random.normal(0.0005, 0.01, size=n)).cumprod()
    high = close * (1.0 + np.random.uniform(0.001, 0.01, size=n))
    low = close * (1.0 - np.random.uniform(0.001, 0.01, size=n))
    open_p = close * (1.0 + np.random.normal(0.0, 0.002, size=n))
    volume = np.random.randint(1000, 100000, size=n)
    
    df = pd.DataFrame({
        "open": open_p,
        "high": high,
        "low": low,
        "close": close,
        "volume": volume,
        "secondary_close": close * 1.05 + np.random.normal(0, 1, size=n)
    }, index=dates)
    return df

def test_all_strategies():
    print("Generating synthetic market data...")
    df = generate_dummy_df(300)
    
    strategies_to_test = [
        ("Macro Trend Momentum", lambda d: macro_trend_momentum(d, threshold=1.0)),
        ("Cointegrated Pair Spread", lambda d: cointegrated_pair_spread(d, z_entry=1.8)),
        ("Curve-Fitted Trap", lambda d: curve_fitted_trap(d, fast_ema=7)),
        ("Random Walk Control", lambda d: random_walk_control(d, lookback=20)),
        ("Mean Reversion RSI(2)", lambda d: mean_reversion_rsi2_connors(d, rsi_threshold=10)),
        ("Custom Rule Strategy", lambda d: custom_rule_strategy(d, rule_text="RSI < 30 and Close > SMA(200)")),
    ]
    
    for name, strat_fn in strategies_to_test:
        print(f"Testing {name}...")
        res = strat_fn(df)
        assert res is not None, f"{name} returned None"
        assert len(res.net_returns) == len(df), f"{name} return length mismatch"
        assert not res.equity_curve.isna().any(), f"{name} equity curve contains NaNs"
        print(f"  -> SUCCESS! Final Equity: {res.equity_curve.iloc[-1]:.2f}")

    print("ALL STRATEGIES EXECUTED CLEANLY WITHOUT ERRORS!")

if __name__ == "__main__":
    test_all_strategies()
