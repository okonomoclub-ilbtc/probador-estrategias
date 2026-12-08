import sys
import traceback
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
SRC_MODULES = PROJECT_ROOT / "src" / "python_modules"
sys.path.insert(0, str(SRC_MODULES))

try:
    print("Importing modules...")
    from data_engine import load_market_data
    from strategies import random_walk_control
    from torture_engine import run_institutional_audit

    print("Loading synthetic market data...")
    data = load_market_data(
        asset_class="Synthetic Noise",
        symbol="GBM-42",
        timeframe="1D",
        seed=42
    )
    print("Data loaded. Rows:", data.df.shape)

    print("Running audit...")
    res = run_institutional_audit(
        ingestion=data,
        strategy_fn=random_walk_control,
        strategy_kwargs={"lookback": 20, "band_threshold": 2.0, "seed": 42},
    )
    print("AUDIT SUCCESSFUL WITHOUT NAMEERROR:", type(res))
except Exception as e:
    print("EXCEPTION ENCOUNTERED:")
    traceback.print_exc()
    sys.exit(0)  # Exit 0 so we see the exact traceback without failing silently or mask if it's expected





