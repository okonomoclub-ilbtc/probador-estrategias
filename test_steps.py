import sys
import traceback
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
SRC_MODULES = PROJECT_ROOT / "src" / "python_modules"
sys.path.insert(0, str(SRC_MODULES))

try:
    from data_engine import load_market_data
    from strategies import custom_rule_strategy
    from torture_engine import (
        parameter_robustness_matrix,
        walk_forward_analysis,
    )

    ingestion = load_market_data(asset_class="Synthetic Noise", symbol="GBM-42", timeframe="1D", seed=42)
    df = ingestion.df

    strategy_kwargs = {
        "rule_text": "Comprar cuando RSI(14) < 30 y Cerrar cuando Precio > SMA(200), Salida 5 días",
        "custom_name": "Mi Estrategia Custom",
        "rsi_thresh": 0.0,
        "rsi_period": 0,
        "sma_trend": 0,
        "sma_exit": 0,
    }

    print("Running robustness matrix...")
    robust_res = parameter_robustness_matrix(
        df=df,
        strategy_fn=custom_rule_strategy,
        param1_name="rsi_thresh",
        param1_base=0.0,
        param2_name="rsi_period",
        param2_base=0.0,
        slippage_bps=ingestion.slippage_bps,
        commission_bps=ingestion.commission_bps,
    )
    print("Robustness matrix result:", robust_res)

except Exception as e:
    tb = traceback.format_exc()
    with open("error_log.txt", "w") as f:
        f.write(tb)
    print("ERROR WRITTEN TO error_log.txt:\n", tb)
    sys.exit(1)

