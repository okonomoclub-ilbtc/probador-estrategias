import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src" / "python_modules"))

import pandas as pd
import numpy as np
from strategies import _resolve_friction_bps, macro_trend_momentum

print("Testing _resolve_friction_bps...")
df = pd.DataFrame({
    "open": [100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0, 110.0],
    "high": [102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0, 110.0, 111.0, 112.0],
    "low": [99.0, 100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0],
    "close": [101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0, 110.0, 111.0],
    "volume": [1000, 1000, 1000, 1000, 1000, 1000, 1000, 1000, 1000, 1000, 1000]
}, index=pd.date_range("2023-01-01", periods=11, freq="D"))

slip, comm = _resolve_friction_bps(df, None, None)
print(f"Resolved friction: slippage={slip}, commission={comm}")

print("Testing strategy with friction resolution...")
res = macro_trend_momentum(df, threshold=1.0)
print("Strategy result:", res.strategy_name, len(res.net_returns))
print("NO NAMEERROR ENCOUNTERED!")
