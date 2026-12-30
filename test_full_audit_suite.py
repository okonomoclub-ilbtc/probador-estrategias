import sys
import traceback
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
SRC_MODULES = PROJECT_ROOT / "src" / "python_modules"
sys.path.insert(0, str(SRC_MODULES))

print("IMPORTING...")
from data_engine import load_market_data
from strategies import custom_rule_strategy
from torture_engine import run_institutional_audit

print("LOADING DATA...")
ingestion = load_market_data(
    asset_class="Synthetic Noise",
    symbol="GBM-42",
    timeframe="1D",
    seed=42
)
print("DATA LOADED:", ingestion.rows)

strategy_kwargs = {
    "rule_text": "Comprar cuando RSI(14) < 30 y Cerrar cuando Precio > SMA(200), Salida 5 días",
    "custom_name": "Mi Estrategia Custom",
    "rsi_thresh": 0.0,
    "rsi_period": 0,
    "sma_trend": 0,
    "sma_exit": 0,
}

param_items = [item for item in strategy_kwargs.items() if not isinstance(item[1], (str, bool)) and item[0] not in ("rule_text", "custom_name", "seed")]
robust_param1 = param_items[0] if param_items else ("rsi_thresh", 30.0)
robust_param2 = param_items[1] if len(param_items) > 1 else robust_param1

param_grid = {
    "rsi_thresh": [0.0, 10.0, 20.0],
    "rsi_period": [0, 7, 14],
    "sma_trend": [0, 50, 100],
    "sma_exit": [0, 5, 10],
}

print("RUNNING INSTITUTIONAL AUDIT...")
try:
    res = run_institutional_audit(
        ingestion=ingestion,
        strategy_fn=custom_rule_strategy,
        strategy_kwargs=strategy_kwargs,
        param_grid=param_grid,
        robust_param1=robust_param1,
        robust_param2=robust_param2,
    )
    print("AUDIT SUCCESSFUL! Verdict:", res["verdict"])
    print("Sharpe Net:", res["sharpe_net"])
    print("Robustness:", res["robustness"]["status"])
    sys.exit(0)
except Exception as e:
    tb = traceback.format_exc()
    with open("audit_error.txt", "w") as f:
        f.write(tb)
    print("ERROR CAUGHT:\n", tb)
    sys.exit(1)

