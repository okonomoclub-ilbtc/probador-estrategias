import sys
import traceback
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
SRC_MODULES = PROJECT_ROOT / "src" / "python_modules"
sys.path.insert(0, str(SRC_MODULES))

try:
    print("Importing modules...")
    from data_engine import load_market_data
    from strategies import custom_rule_strategy

    print("Loading synthetic market data...")
    data = load_market_data(
        asset_class="Synthetic Noise",
        symbol="GBM-42",
        timeframe="1D",
        seed=42
    )
    df = data.df.copy()
    print("Data loaded. Rows:", df.shape)

    print("Running custom_rule_strategy with natural language rule and indicators in 0...")
    result = custom_rule_strategy(
        df=df,
        rule_text="Comprar cuando RSI(14) < 30 y Cerrar cuando Precio > SMA(200), Salida 5 días",
        custom_name="Audit Simulation Custom",
        rsi_thresh=0.0,
        rsi_period=0,
        sma_trend=0,
        sma_exit=0,
    )
    print("SUCCESS! Backtest result obtained without ValueError:")
    print("Strategy Name:", result.strategy_name)
    print("Net Returns len:", len(result.net_returns))
    print("Final Equity:", result.equity_curve.iloc[-1] if not result.equity_curve.empty else "N/A")
except Exception as e:
    print("ERROR ENCOUNTERED:")
    traceback.print_exc()
    sys.exit(1)

