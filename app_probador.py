#!/usr/bin/env python3
"""
app_probador.py - Interfaz No-Code Streamlit para AuditorÃ­a Cuantitativa Institucional
Probador de Estrategias con Deflated Sharpe Ratio (DSR), Test del Mono, AnÃ¡lisis de RÃ©gimen y Generador Fase 4.
EjecuciÃ³n: streamlit run app_probador.py
"""
from typing import Any
import sys
import os
import gc
import traceback
from pathlib import Path

def _resolve_friction_bps(*args, **kwargs) -> float:
    for val in list(args) + list(kwargs.values()):
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            return float(val)
        if isinstance(val, str):
            v = val.lower()
            if "cripto" in v or "crypto" in v:
                return 10.0
            if "forex" in v or "divisa" in v:
                return 2.0
            if "indice" in v or "Ã­ndice" in v or "index" in v:
                return 3.0
    return 5.0

# AÃ±adir src/python_modules al path para importaciones internas
PROJECT_ROOT = Path(__file__).parent
SRC_MODULES = PROJECT_ROOT / "src" / "python_modules"
sys.path.insert(0, str(SRC_MODULES))

import streamlit as st
import numpy as np
import pandas as pd
import json

from data_engine import load_market_data, DataIngestionResult
from strategies import (
    macro_trend_momentum,
    cointegrated_pair_spread,
    curve_fitted_trap,
    random_walk_control,
    mean_reversion_rsi2_connors,
    custom_rule_strategy,
)
from torture_engine import run_institutional_audit
from phase1_backtest_robustness import deflated_sharpe_ratio
from phase4_deployment_generator import generate_phase4_deployment_package

def generate_forensic_report_md(audit_data: dict, dsr_data: dict, monkey_data: dict, hurst_data: dict, strategy_name: str, symbol: str, broker_name: str, best_val: float = None) -> str:
    verdict = dsr_data.get("verdict", "DESCARTADA")
    sharpe = audit_data.get("sharpe_net", dsr_data.get("observed_sharpe", 0.0))
    pf = audit_data.get("profit_factor", 1.0)
    p_val = monkey_data.get("p_value", 1.0)
    hurst = hurst_data.get("hurst_exponent", 0.5)
    regime = hurst_data.get("regime", "N/A")
    
    report = f"""# INFORME FORENSE DE AUDITORÃA CUANTITATIVA
**Estrategia:** {strategy_name}  
**Activo / SÃ­mbolo:** {symbol}  
**BrÃ³ker / Pasarela:** {broker_name}  
**Dictamen Institucional:** {verdict}  

---

## 1. RESUMEN EJECUTIVO Y DIAGNÃ“STICO
El presente informe detalla la evaluaciÃ³n forense de la estrategia bajo los estÃ¡ndares cuantitativos institucionales (Deflated Sharpe Ratio, Test del Mono de White, AnÃ¡lisis Fractal de Hurst y Pruebas de EstrÃ©s por FricciÃ³n).

- **Sharpe Neto Anualizado:** `{sharpe:.2f}`
- **Profit Factor:** `{pf:.2f}`
- **Probabilidad Genuina (DSR):** `{dsr_data.get('prob_genuine', 0):.2%}`
- **p-value (Test del Mono):** `{p_val:.5f}` ({'Alpha Validado' if monkey_data.get('alpha_validated') else 'No Validado / Azar'})
- **Exponente de Hurst (H):** `{hurst:.3f}` ({regime})
"""
    if best_val is not None:
        report += f"- **MÃ©trica BEST (Break-Even Slippage Tolerance):** `{best_val:.2f} bps`\n"

    report += f"""
---

## 2. ANÃLISIS DE POR QUÃ‰ PASÃ“ O FALLÃ“ LOS FILTROS
1. **MinerÃ­a de Datos y Deflated Sharpe Ratio (DSR):** Con N = {dsr_data.get('n_trials', 20)} ensayos probados, el Sharpe deflactado de `{dsr_data.get('deflated_sharpe', 0):.2f}` {'confirma solidez estadÃ­stica' if 'ðŸŸ¢' in verdict or 'ðŸŸ¡' in verdict else 'revela sobreajuste estocÃ¡stico o Sharpe espurio'}.
2. **Prueba de Realidad (Test del Mono):** El p-value de `{p_val:.4f}` indica que el rendimiento {'supera estadÃ­sticamente' if monkey_data.get('alpha_validated') else 'no logra distinguirse de'} un proceso de paseo aleatorio con 1,000 permutaciones bootstrap.
3. **AlineaciÃ³n de RÃ©gimen Fractal:** El activo muestra un rÃ©gimen de `{regime}` (Hurst = `{hurst:.3f}`). {'La estrategia estÃ¡ correctamente alineada con la persistencia/antipersistencia del subyacente' if ('Trend' in strategy_name and hurst > 0.55) or ('Reversion' in strategy_name and hurst < 0.45) else 'Se detecta un desfase entre la hipÃ³tesis operativa de la estrategia y la estructura fractal real del activo'}.

---

## 3. RECOMENDACIONES CONCRETAS DE AJUSTE
- **Fricciones y Slippage:** Validar que el deslizamiento real operado en `{broker_name}` no exceda el umbral crÃ­tico de tolerancia.
- **GestiÃ³n de Riesgo:** Mantener estrictamente el riesgo por operaciÃ³n en `1.0%` del capital y activar los circuit breakers de drawdown segÃºn Grossman & Zhou.
- **RecalibraciÃ³n de ParÃ¡metros:** Si el dictamen fue desfavorable, evite la optimizaciÃ³n ciega y re-evalÃºe la tesis de ventaja estadÃ­stica con ventanas de prueba fuera de muestra (WFA >= 50%).

---
*Generado por QuantLab Institutional Audit Engine - 2026*
"""
    return report.strip()

st.set_page_config(
    page_title="QuantLab Institutional - Probador de Estrategias",
    page_icon="ðŸ§ª",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- SISTEMA DE ACCESO POR ROLES ---
def get_secret_password(key: str, default: str) -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    if key in os.environ:
        return str(os.environ[key])
    return default

ADMIN_PWD = get_secret_password("ADMIN_PASSWORD", "ADMIN2026")
CLIENT_PWD = get_secret_password("CLIENT_PASSWORD", "QUANT2026")
TRIAL_PWD = get_secret_password("TRIAL_PASSWORD", "BETA7DIAS")

if "rol" not in st.session_state:
    st.session_state["rol"] = None

if st.session_state["rol"] is None:
    st.title("ðŸ” QuantLab Institutional - Acceso Restringido")
    st.markdown("Por favor, introduzca la contraseÃ±a de acceso (Administrador, Cliente o Trial) para ingresar al laboratorio de auditorÃ­a cuantitativa.")
    
    with st.form("login_form"):
        pwd_input = st.text_input("ContraseÃ±a de Acceso", type="password")
        submit_login = st.form_submit_button("Ingresar", type="primary")
        
        if submit_login:
            if pwd_input == ADMIN_PWD:
                st.session_state["rol"] = "admin"
                st.success("Acceso concedido como Administrador.")
                st.rerun()
            elif pwd_input == CLIENT_PWD:
                st.session_state["rol"] = "cliente"
                st.success("Acceso concedido como Cliente.")
                st.rerun()
            elif pwd_input == TRIAL_PWD:
                st.session_state["rol"] = "trial"
                st.success("Acceso concedido con Pase de Prueba Beta (7 dÃ­as).")
                st.rerun()
            else:
                st.error("âŒ ContraseÃ±a incorrecta. Verifique sus credenciales.")
    st.stop()

# Ocultar barra tÃ©cnica si es cliente o trial
if st.session_state["rol"] in ("cliente", "trial"):
    st.markdown(
        """
        <style>
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        [data-testid="stToolbar"] {visibility: hidden;}
        </style>
        """,
        unsafe_allow_html=True
    )

# Mostrar rol activo y botÃ³n de cerrar sesiÃ³n en el sidebar
st.sidebar.markdown("---")
st.sidebar.caption(f"ðŸ‘¤ Rol activo: **{st.session_state['rol'].upper()}**")
if st.session_state["rol"] == "trial":
    st.sidebar.caption("ðŸŽŸï¸ Pase de Prueba Beta (7 dÃ­as)")
if st.sidebar.button("ðŸšª Cerrar SesiÃ³n", use_container_width=True):
    st.session_state["rol"] = None
    st.rerun()
st.sidebar.markdown("---")
st.sidebar.title("ðŸ§ª ConfiguraciÃ³n de AuditorÃ­a")

asset_class_selection = st.sidebar.selectbox(
    "Clase de Activo",
    [
        "Criptomonedas",
        "Ãndices BursÃ¡tiles",
        "Acciones / ETFs",
        "Materias Primas (Commodities)",
        "Divisas (Forex)",
    ],
    index=0,
    help="Selecciona la clase de activo institucional."
)

timeframe = st.sidebar.selectbox(
    "Temporalidad",
    ["1D", "4H", "1H"],
    index=0,
    help="Frecuencia de las velas (UTC). Criptomonedas 24/7 usa 365 dÃ­as/aÃ±o; el resto 252."
)

ticker_options = [
    "BTC-USD (Bitcoin)",
    "ETH-USD (Ethereum)",
    "SOL-USD (Solana)",
    "^NDX (NAS100 / Nasdaq 100)",
    "^GSPC (SPX500 / S&P 500)",
    "^DJI (US30 / Dow Jones)",
    "QQQ (Invesco QQQ Trust)",
    "SPY (SPDR S&P 500 ETF)",
    "NVDA (NVIDIA Corp.)",
    "AAPL (Apple Inc.)",
    "GC=F (Oro / XAUUSD)",
    "CL=F (PetrÃ³leo WTI)",
    "EURUSD=X (EUR/USD Forex)",
    "âœï¸ Otro (Escribir ticker manual)",
]

selected_ticker_option = st.sidebar.selectbox(
    "SÃ­mbolo / Ticker",
    ticker_options,
    index=0 if asset_class_selection == "Criptomonedas" else 7,
    help="Selecciona un activo conocido o elige 'Otro' para introducir un ticker manual."
)

def translate_ticker_alias(raw_symbol: str) -> str:
    if not raw_symbol:
        return "SPY"
    cleaned = raw_symbol.strip().upper()
    alias_map = {
        "NAS100": "^NDX",
        "NASDAQ": "^NDX",
        "SPX500": "^GSPC",
        "SPX": "^GSPC",
        "S&P500": "^GSPC",
        "US30": "^DJI",
        "DOW": "^DJI",
        "XAUUSD": "GC=F",
        "GOLD": "GC=F",
        "ORO": "GC=F",
        "WTI": "CL=F",
        "PETROLEO": "CL=F",
        "OIL": "CL=F",
        "BRENT": "BZ=F",
        "BTC": "BTC-USD",
        "ETH": "ETH-USD",
        "SOL": "SOL-USD",
    }
    return alias_map.get(cleaned, raw_symbol.strip())

if "Otro" in selected_ticker_option:
    raw_symbol_input = st.sidebar.text_input("Escribe el SÃ­mbolo / Ticker manual", value="SPY", help="Ej. AAPL, EURUSD=X, NAS100, XAUUSD, BTC-USD")
    symbol = translate_ticker_alias(raw_symbol_input)
else:
    part = selected_ticker_option.split("(")[0].strip()
    symbol = translate_ticker_alias(part)

# Mapeo de clase de activo para data_engine
if asset_class_selection == "Criptomonedas":
    asset_class = "Crypto"
elif asset_class_selection == "Materias Primas (Commodities)":
    if "/" in symbol or "VS" in symbol.upper():
        asset_class = "Commodities / Spread"
    else:
        asset_class = "Equities"
else:
    asset_class = "Equities"

years = st.sidebar.slider("Historial (aÃ±os)", 3.0, 10.0, 5.5, 0.5)
min_years = st.sidebar.slider("MÃ­nimo aÃ±os requeridos", 3.0, 7.0, 5.0, 0.5)
strict_min = st.sidebar.checkbox("Exigir mÃ­nimo estricto", value=True)

st.sidebar.markdown("---")
st.sidebar.subheader("ðŸ“Š Deflated Sharpe Ratio")
n_trials = st.sidebar.number_input("NÂº de ensayos / backtests (N)", min_value=1, max_value=500, value=20, step=1,
    help="NÃºmero de configuraciones probadas durante la bÃºsqueda del mejor parÃ¡metro. Penaliza el Sharpe observado.")
risk_free = st.sidebar.number_input("Tasa libre de riesgo anual", min_value=0.0, max_value=0.2, value=0.0, step=0.005, format="%.4f")
annualization_default = 365.0 if asset_class_selection == "Criptomonedas" else 252.0
annualization = st.sidebar.number_input("Factor de anualizaciÃ³n", min_value=50.0, max_value=10000.0, value=annualization_default, step=1.0,
    help="365 para Criptomonedas 24/7, 252 para el resto.")
st.sidebar.markdown("---")
strategy_name = st.sidebar.selectbox(
    "Estrategia a auditar",
    [
        "Macro Trend Momentum",
        "Cointegrated Pair Spread",
        "Curve-Fitted Trap",
        "Random Walk Control",
        "Mean Reversion RSI(2) - Larry Connors (Long Only)",
        "Personalizada (Escribir regla)",
    ],
    index=0,
    key="strategy_selectbox_main",
)

custom_strategy_name = "Estrategia sin nombre"
custom_rule_text = ""

strategy_kwargs = {}
with st.sidebar.container():
    if strategy_name == "Macro Trend Momentum":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Macro Trend Momentum", key="macro_name_input")
        st.sidebar.markdown("**ParÃ¡metros Macro Trend**")
        strategy_kwargs["threshold"] = st.sidebar.number_input("Threshold Impulso 3D (ATR)", 0.1, 5.0, 1.0, 0.1, key="macro_threshold")
        strategy_kwargs["sma_trend_period"] = st.sidebar.number_input("SMA Tendencia (barras)", 10, 200, 50, 1, key="macro_sma_trend")
        strategy_kwargs["sma_exit_period"] = st.sidebar.number_input("SMA Salida (barras)", 2, 30, 5, 1, key="macro_sma_exit")
        strategy_kwargs["hard_stop_atr_mult"] = st.sidebar.number_input("Hard Stop ATR mult", 0.5, 5.0, 2.5, 0.1, key="macro_hard_stop")
    elif strategy_name == "Cointegrated Pair Spread":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Cointegrated Pair Spread", key="pair_name_input")
        st.sidebar.markdown("**ParÃ¡metros Pair Spread**")
        strategy_kwargs["z_entry"] = st.sidebar.number_input("Z-Score Entrada", 0.5, 5.0, 1.8, 0.1, key="pair_z_entry")
        strategy_kwargs["lookback"] = st.sidebar.number_input("Lookback Z-Score", 5, 120, 20, 1, key="pair_lookback")
        strategy_kwargs["z_exit"] = st.sidebar.number_input("Z-Score Salida", 0.0, 2.0, 0.0, 0.1, key="pair_z_exit")
        strategy_kwargs["z_stop"] = st.sidebar.number_input("Z-Score Stop", 1.0, 5.0, 3.2, 0.1, key="pair_z_stop")
    elif strategy_name == "Curve-Fitted Trap":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Curve-Fitted Trap", key="trap_name_input")
        st.sidebar.markdown("**ParÃ¡metros Curve-Fitted Trap**")
        strategy_kwargs["fast_ema"] = st.sidebar.number_input("EMA RÃ¡pida", 2, 30, 7, 1, key="trap_fast_ema")
        strategy_kwargs["rsi_thresh"] = st.sidebar.number_input("RSI Threshold", 30.0, 80.0, 53.0, 0.5, key="trap_rsi_thresh")
        strategy_kwargs["rsi_period"] = st.sidebar.number_input("RSI Period", 2, 20, 5, 1, key="trap_rsi_period")
    elif strategy_name == "Mean Reversion RSI(2) - Larry Connors (Long Only)":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Larry Connors RSI(2)", key="connors_name_input")
        st.sidebar.markdown("**ParÃ¡metros Larry Connors RSI(2)**")
        strategy_kwargs["rsi_threshold"] = st.sidebar.number_input("Umbral RSI(2) Sobreventa", 1.0, 30.0, 10.0, 1.0, key="connors_rsi_thresh")
        strategy_kwargs["rsi_period"] = st.sidebar.number_input("Periodo RSI(2)", 1, 10, 2, 1, key="connors_rsi_period")
        strategy_kwargs["sma_trend_period"] = st.sidebar.number_input("SMA Tendencia", 50, 300, 200, 1, key="connors_sma_trend")
        strategy_kwargs["sma_exit_period"] = st.sidebar.number_input("SMA Salida", 2, 20, 5, 1, key="connors_sma_exit")
    elif strategy_name == "Personalizada (Escribir regla)":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia Custom", value="Mi Estrategia Custom", key="custom_name_input")
        custom_rule_text = st.sidebar.text_area("Regla en Lenguaje Natural", value="Comprar cuando RSI(14) < 30 y Cerrar cuando Precio > SMA(10)", key="custom_rule_input")
        strategy_kwargs["rule_text"] = custom_rule_text
        strategy_kwargs["custom_name"] = custom_strategy_name
        strategy_kwargs["rsi_thresh"] = st.sidebar.number_input("RSI Threshold Custom (0 = Desactivado)", min_value=0.0, max_value=50.0, value=30.0, step=1.0, key="custom_rsi_thresh")
        strategy_kwargs["rsi_period"] = st.sidebar.number_input("RSI Period Custom (0 = Desactivado)", min_value=0, max_value=30, value=14, step=1, key="custom_rsi_period")
        strategy_kwargs["sma_trend"] = st.sidebar.number_input("SMA Tendencia Custom (0 = Desactivado)", min_value=0, max_value=300, value=200, step=1, key="custom_sma_trend")
        strategy_kwargs["sma_exit"] = st.sidebar.number_input("SMA Salida Custom (0 = Desactivado)", min_value=0, max_value=50, value=10, step=1, key="custom_sma_exit")
    else:
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Random Walk Control", key="random_name_input")
        st.sidebar.markdown("**ParÃ¡metros Control Nulo**")
        strategy_kwargs["lookback"] = st.sidebar.number_input("Lookback Volatilidad", 5, 100, 20, 1, key="control_lookback")
        strategy_kwargs["band_threshold"] = st.sidebar.number_input("Band Threshold", 0.5, 5.0, 2.0, 0.1, key="control_band_thresh")
        strategy_kwargs["seed"] = st.sidebar.number_input("Seed", 1, 10000, 42, 1, key="control_seed")

# GestiÃ³n de estado para Re-Testeo y penalizaciÃ³n de DSR
if "last_sidebar_strategy" not in st.session_state or st.session_state.get("last_sidebar_strategy") != strategy_name:
    st.session_state["last_sidebar_strategy"] = strategy_name
    st.session_state["retest_performed"] = False
    st.session_state["retest_trials_added"] = 0
    if "active_rescue_kwargs" in st.session_state:
        del st.session_state["active_rescue_kwargs"]
    if "previous_audit_metrics" in st.session_state:
        del st.session_state["previous_audit_metrics"]

effective_strategy_kwargs = strategy_kwargs.copy()
if st.session_state.get("retest_performed", False) and "active_rescue_kwargs" in st.session_state:
    effective_strategy_kwargs.update(st.session_state["active_rescue_kwargs"])


effective_n_trials = n_trials + st.session_state.get("retest_trials_added", 0)

st.sidebar.markdown("---")
st.sidebar.subheader("ðŸ›ï¸ Selector de BrÃ³ker y FricciÃ³n")
broker_options = [
    "Binance Futures (Taker)",
    "IC Markets Raw",
    "Pepperstone Standard",
    "Interactive Brokers (US Equities)",
    "FTMO / Prop Firm CFD",
    "Topstep / Futuros CME",
    "Bybit Perps",
    "âœï¸ Otro (Escribir brÃ³ker)"
]
selected_broker = st.sidebar.selectbox("BrÃ³ker / Pasarela", broker_options, index=0)

broker_profiles = {
    "Binance Futures (Taker)": {"slip": 4.0, "comm": 4.0, "tail_mult": 2.5},
    "IC Markets Raw": {"slip": 1.0, "comm": 3.5, "tail_mult": 1.5},
    "Pepperstone Standard": {"slip": 8.0, "comm": 0.0, "tail_mult": 1.8},
    "Interactive Brokers (US Equities)": {"slip": 1.5, "comm": 1.0, "tail_mult": 1.3},
    "FTMO / Prop Firm CFD": {"slip": 5.0, "comm": 3.0, "tail_mult": 2.0},
    "Topstep / Futuros CME": {"slip": 1.0, "comm": 2.0, "tail_mult": 1.8},
    "Bybit Perps": {"slip": 5.0, "comm": 3.5, "tail_mult": 2.5},
}

if selected_broker == "âœï¸ Otro (Escribir brÃ³ker)":
    custom_broker_name = st.sidebar.text_input("Nombre BrÃ³ker Custom", value="MiBrÃ³ker")
    broker_slip = st.sidebar.number_input("Slippage Base (bps)", 0.0, 100.0, 4.0, 0.5)
    broker_comm = st.sidebar.number_input("ComisiÃ³n Base (bps)", 0.0, 100.0, 5.0, 0.5)
    broker_tail = st.sidebar.number_input("Multiplicador Cola Pesada", 1.0, 5.0, 2.0, 0.1)
    broker_display_name = custom_broker_name
else:
    prof = broker_profiles.get(selected_broker, {"slip": 3.0, "comm": 3.0, "tail_mult": 2.0})
    broker_slip = prof["slip"]
    broker_comm = prof["comm"]
    broker_tail = prof["tail_mult"]
    broker_display_name = selected_broker

st.sidebar.markdown("---")
st.sidebar.subheader("ðŸ’° GestiÃ³n de Capital y Riesgo")
account_capital = st.sidebar.number_input("Capital de Cuenta (USD)", min_value=1000.0, max_value=10000000.0, value=100000.0, step=1000.0)
risk_pct_trade = st.sidebar.slider("Riesgo por OperaciÃ³n (%)", 0.1, 5.0, 1.0, 0.1, help="Porcentaje de capital arriesgado por trade (Grossman & Zhou).")

st.sidebar.markdown("---")
st.sidebar.subheader("ðŸ’¸ Costos de TransacciÃ³n (override)")
use_custom_costs = st.sidebar.checkbox("Usar costos personalizados", value=False)
if use_custom_costs:
    custom_slip = st.sidebar.number_input("Slippage (bps/lado)", 0.0, 100.0, 5.0, 0.5)
    custom_comm = st.sidebar.number_input("ComisiÃ³n (bps/lado)", 0.0, 100.0, 10.0, 0.5)
else:
    custom_slip = None
    custom_comm = None

run_audit = st.sidebar.button("ðŸš€ EJECUTAR AUDITORÃA INSTITUCIONAL", type="primary", use_container_width=True)

STRATEGY_MAP = {
    "Macro Trend Momentum": macro_trend_momentum,
    "Cointegrated Pair Spread": cointegrated_pair_spread,
    "Curve-Fitted Trap": curve_fitted_trap,
    "Random Walk Control": random_walk_control,
    "Mean Reversion RSI(2) - Larry Connors (Long Only)": mean_reversion_rsi2_connors,
}

def _get_scalar_val(val: Any, default: float) -> float:
    if val is None:
        return default
    if isinstance(val, (list, tuple)):
        val = val[0] if len(val) > 0 else default
    if isinstance(val, str) or isinstance(val, bool):
        return default
    if not isinstance(val, (int, float, np.number)):
        return default
    try:
        return float(val)
    except Exception:
        return default


def build_param_grid(base_kwargs: dict) -> dict:
    grid = {}
    for k, v in base_kwargs.items():
        if k in ("rule_text", "custom_name", "seed"):
            continue
        scalar_v = _get_scalar_val(v, 1.0)
        if isinstance(v, (int, float, list, tuple)):
            if isinstance(v, int) or (isinstance(v, (list, tuple)) and isinstance(v[0], int)):
                step = max(1, int(abs(scalar_v) * 0.2))
                int_v = int(round(scalar_v))
                grid[k] = [max(0, int_v - 2*step), max(0, int_v - step), int_v, int_v + step, int_v + 2*step]
            else:
                step = abs(scalar_v) * 0.2
                grid[k] = [round(max(0.0, scalar_v - 2*step), 3), round(max(0.0, scalar_v - step), 3), round(scalar_v, 3), round(scalar_v + step, 3), round(scalar_v + 2*step, 3)]
    return grid

def process_csv_trades(series_pnl, broker_display_name, account_capital, broker_slip, broker_comm, broker_tail, rules_text):
    n_trades = len(series_pnl)
    if n_trades < 30:
        error_dictamen = "ðŸ”´ MUESTRA INSUFICIENTE (< 30 trades)"
        report_md = f"""# INFORME FORENSE DE HISTORIAL EXTERNO (CSV)
**BrÃ³ker:** {broker_display_name} | **Registros/Trades:** {n_trades} | **Dictamen:** {error_dictamen}

## 1. DICTAMEN DE CALIDAD
**Advertencia Institucional:** El anÃ¡lisis se ha detenido debido a que el conjunto de datos consolidado contiene menos de 30 operaciones vÃ¡lidas (`{n_trades}` trades) o no presenta columnas reconocibles de precios (`Close`) o resultados (`PnL`/`Profit`/`Return`). Para evitar informes engaÃ±osos, la muestra ha sido rechazada.

*Generado por QuantLab Institutional Audit Engine - 2026*
"""
        return {
            "success": False,
            "dictamen": error_dictamen,
            "n_trades": n_trades,
            "pf_orig": 0.0,
            "pf_stress": 0.0,
            "max_dd_s": 0.0,
            "best_bps": 0.0,
            "p_value": 1.0,
            "observed_sharpe": 0.0,
            "eq_orig": [],
            "eq_stress": [],
            "report_md": report_md,
            "broker_display_name": broker_display_name
        }

    eq_orig = [account_capital]
    for p in series_pnl: eq_orig.append(eq_orig[-1] + float(p))
    
    wins_o = series_pnl[series_pnl > 0]
    loss_o = series_pnl[series_pnl < 0]
    pf_orig = float(wins_o.sum()) / float(abs(loss_o.sum())) if len(loss_o) > 0 else 999.0
    
    s_rate, c_rate, tail = broker_slip / 10000.0, broker_comm / 10000.0, broker_tail
    th_tail = np.percentile(series_pnl, 15) if len(series_pnl) > 10 else 0.0
    pnl_stress = [float(p) - (10000.0 * c_rate) - (10000.0 * s_rate * (tail if p < th_tail else 1.0)) for p in series_pnl]
    eq_stress = [account_capital]
    for p in pnl_stress: eq_stress.append(eq_stress[-1] + p)
    
    wins_s = np.array(pnl_stress)[np.array(pnl_stress) > 0]
    loss_s = np.array(pnl_stress)[np.array(pnl_stress) < 0]
    pf_stress = float(wins_s.sum()) / float(abs(loss_s.sum())) if len(loss_s) > 0 else 999.0
    
    arr_s = np.array(eq_stress)
    max_dd_s = abs(float(((arr_s - np.maximum.accumulate(arr_s)) / np.maximum.accumulate(arr_s) * 100.0).min()))
    best_bps = (sum(series_pnl) / (len(series_pnl) * 10000.0)) * 10000.0 if len(series_pnl) > 0 else 0.0
    
    observed_sharpe = (np.mean(series_pnl) / np.std(series_pnl, ddof=1)) * np.sqrt(252) if np.std(series_pnl, ddof=1) > 0 else 0.0
    np.random.seed(42)
    perm_sharpes = []
    for _ in range(1000):
        shuffled = np.random.permutation(series_pnl)
        s_mean = np.mean(shuffled)
        s_std = np.std(shuffled, ddof=1)
        sh = (s_mean / s_std) * np.sqrt(252) if s_std > 0 else 0.0
        perm_sharpes.append(sh)
    p_value = float(np.mean(np.array(perm_sharpes) >= observed_sharpe))
    
    semaforo = "ðŸŸ¢ Robusto (Alta)" if best_bps > 15.0 and pf_stress > 1.15 else ("ðŸŸ¡ Sensible" if best_bps > 5.0 and pf_stress > 1.0 else "ðŸ”´ FrÃ¡gil (Ruina)")
    
    rules_doc = rules_text.strip() if rules_text and rules_text.strip() else "No especificadas."
    report_md = f"""# INFORME FORENSE DE HISTORIAL EXTERNO (CSV)
**BrÃ³ker:** {broker_display_name} | **Registros/Trades:** {n_trades} | **BEST:** {best_bps:.2f} bps | **SemÃ¡foro:** {semaforo} | **p-value (Mono):** {p_value:.4f}

## 1. REGLAS DE LA ESTRATEGIA
{rules_doc}

## 2. RESULTADOS ESTRESADOS Y TEST DEL MONO
- **Profit Factor Original:** `{pf_orig:.2f}`
- **Profit Factor Estresado:** `{pf_stress:.2f}`
- **Max Drawdown Estresado:** `{max_dd_s:.2f}%`
- **MÃ©trica BEST:** `{best_bps:.2f} bps`
- **Test del Mono (1,000 permutaciones, p-value):** `{p_value:.5f}` ({'Alpha Validado' if p_value < 0.05 else 'No Validado / Azar'})

*Generado por QuantLab Institutional Audit Engine - 2026*
"""
    return {
        "success": True,
        "dictamen": semaforo,
        "n_trades": n_trades,
        "pf_orig": pf_orig,
        "pf_stress": pf_stress,
        "max_dd_s": max_dd_s,
        "best_bps": best_bps,
        "p_value": p_value,
        "observed_sharpe": observed_sharpe,
        "eq_orig": eq_orig,
        "eq_stress": eq_stress,
        "report_md": report_md,
        "broker_display_name": broker_display_name
    }


tab1, tab2 = st.tabs(["ðŸ”¬ Laboratorio de Reglas y Backtest", "ðŸ“‚ Auditar CSV Externo (TradingView / MT5)"])

with tab1:
    st.title("ðŸ§ª QuantLab Institutional â€“ Probador de Estrategias No-Code")
    st.caption("AuditorÃ­a forense con Deflated Sharpe Ratio, Test del Mono, AnÃ¡lisis de RÃ©gimen (Hurst/OU) y Generador Fase 4.")

    with st.expander("ðŸ“˜ GuÃ­a RÃ¡pida: CÃ³mo Auditar tu Estrategia Paso a Paso", expanded=False):
        st.markdown(r"""
        ### ðŸ“˜ GuÃ­a RÃ¡pida: CÃ³mo Auditar tu Estrategia Paso a Paso

        1. **CÃ³mo Elegir Activo y Clase de Activo:**
           - En el panel lateral, selecciona la clase de activo (*Criptomonedas, Ãndices BursÃ¡tiles, Acciones / ETFs, Commodities, Forex*) y el sÃ­mbolo o ticker (o ingresa un sÃ­mbolo manual). Esto asegura una ingesta de datos limpios y la correcta aplicaciÃ³n de fricciones.

        2. **QuÃ© Significa el NÃºmero de Ensayos (`n_trials`) para Evitar Data Mining:**
           - El parÃ¡metro `n_trials` ($N$) indica cuÃ¡ntas configuraciones o backtests probaste antes de decidir la estrategia. Cuanto mayor es $N$, mayor es la probabilidad de sobreajuste (*overfitting*). El **Deflated Sharpe Ratio (DSR)** penaliza automÃ¡ticamente el Sharpe observado para descontar la suerte estadÃ­stica.

        3. **CÃ³mo Leer el SemÃ¡foro DSR, Test del Mono y Exponente de Hurst:**
           - **SemÃ¡foro DSR:** ðŸŸ¢ Aprobada (rendimiento genuino), ðŸŸ¡ Marginal (precauciÃ³n) o ðŸ”´ Descartada (explicable por azar).
           - **Test del Mono (White's Reality Check):** EvalÃºa si la estrategia supera a 1,000 permutaciones aleatorias (p-value < 0.05).
           - **Exponente de Hurst ($H$):** Mide la estructura fractal del activo (tendencial $H > 0.55$, reversiÃ³n a la media $H < 0.45$, o ruido $H \approx 0.50$).
           - **WFER (Walk-Forward Efficiency Ratio):** Mide si la ventaja estadÃ­stica se mantiene fuera de muestra (se exige >= 50%).
           - **CPCV (Combinatorial Purged Cross-Validation):** Valida la consistencia en mÃºltiples particiones cruzadas sin filtraciÃ³n de datos futuros (look-ahead bias).

        4. **CÃ³mo Usar el Re-Testeo y Descargar el CÃ³digo Pine Script / Manual:**
           - Utiliza el **DiagnÃ³stico de Rescate y Re-Testeo** para aplicar ajustes guiados anti-overfitting y re-evaluar con penalizaciÃ³n de ensayos.
           - Si la estrategia supera los filtros (ðŸŸ¢ o ðŸŸ¡), genera y descarga la **Ficha TÃ©cnica Operativa (.md)** y el **CÃ³digo Pine Script v5 (.pine)** para TradingView.

        5. **ðŸ“‚ CÃ³mo Usar la AuditorÃ­a de CSV Externo y Leer la MÃ©trica BEST:**
           - **QuÃ© puedes esperar:** Sube 1 o varios CSVs (hasta 200 MB, tanto de operaciones cerradas de TradingView/MT5 como de velas OHLCV con reglas escritas) y pulsa el botÃ³n manual de inicio.
           - **QuÃ© significa BEST (Break-Even Slippage Tolerance):** Los *basis points* (bps) mÃ¡ximos de deslizamiento y spread extra que soporta la estrategia antes de que su esperanza matemÃ¡tica caiga a cero (ðŸŸ¢ > 15 bps robusto, ðŸŸ¡ 5â€“15 bps sensible, ðŸ”´ < 5 bps frÃ¡gil).
        """)

    if not run_audit:
        st.info("Configure los parÃ¡metros en la barra lateral y pulse **EJECUTAR AUDITORÃA INSTITUCIONAL**.")
    else:
            with st.spinner(f"Descargando y normalizando {symbol} ({asset_class} {timeframe})..."):
                try:
                    ingestion = load_market_data(
                        asset_class=asset_class,
                        symbol=symbol,
                        timeframe=timeframe,
                        years=years,
                        min_years=min_years,
                        strict_min_years=strict_min,
                    )
                    df = ingestion.df.copy()
                except Exception as e:
                    st.error(f"âŒ Error en ingesta de datos: {e}")
                    st.stop()

            with st.expander("ðŸ“‹ Ficha de Trazabilidad de Datos", expanded=True):
                ingestion.print_banner()
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Proveedor", ingestion.provider_used)
                col2.metric("Velas cerradas", f"{ingestion.rows:,}")
                col3.metric("Rango temporal", f"{ingestion.span_years:.2f} aÃ±os")
                col4.metric("â‰¥ 5 aÃ±os", "âœ… VERIFICADO" if ingestion.is_min_span_valid else "âš ï¸ INSUFICIENTE")
                st.caption(f"UTC: {ingestion.start_utc} â†’ {ingestion.end_utc} | Costos: {ingestion.commission_bps:.1f} bps comm + {ingestion.slippage_bps:.1f} bps slip")
            if strategy_name == "Personalizada (Escribir regla)":
                strategy_fn = custom_rule_strategy
            else:
                strategy_fn = STRATEGY_MAP.get(strategy_name, macro_trend_momentum)

            param_items = [item for item in strategy_kwargs.items() if not isinstance(item[1], (str, bool)) and item[0] not in ("rule_text", "custom_name", "seed")]
            robust_param1 = param_items[0] if param_items else ("rsi_thresh", 30.0)
            robust_param2 = param_items[1] if len(param_items) > 1 else robust_param1
            param_grid = build_param_grid(strategy_kwargs)

            with st.spinner("Ejecutando baterÃ­a de tortura estadÃ­stica (WFA, Robustez, Mono, CPCV, CPS, Hurst, OU, DSR)..."):
                try:
                    audit_result = run_institutional_audit(
                        ingestion=ingestion,
                        strategy_fn=strategy_fn,
                        strategy_kwargs=effective_strategy_kwargs,
                        param_grid=param_grid,
                        robust_param1=robust_param1,
                        robust_param2=robust_param2,
                    )
                except Exception as e:
                    tb_str = traceback.format_exc()
                    st.error(f"âŒ Error en auditorÃ­a: {e}\n```python\n{tb_str}\n```")
                    st.stop()

            # CÃ¡lculo de Max Drawdown y recalibraciÃ³n de DSR con ensayos efectivos (penalizados si hubo retest)
            try:
                bt_diag = strategy_fn(df, **effective_strategy_kwargs, slippage_bps=ingestion.slippage_bps, commission_bps=ingestion.commission_bps)
                eq_diag = bt_diag.equity_curve
                roll_max_diag = eq_diag.cummax()
                dd_diag = ((eq_diag - roll_max_diag) / roll_max_diag) * 100.0
                max_dd_val = abs(float(dd_diag.min())) if len(dd_diag) > 0 else 0.0
            except Exception:
                max_dd_val = 0.0

            dsr = deflated_sharpe_ratio(bt_diag.net_returns if 'bt_diag' in locals() else df["close"].pct_change().dropna(), n_trials=effective_n_trials, annualization=annualization)
            monkey = audit_result.get("monkey_test", {})
            hurst = audit_result.get("hurst", {})
            ou = audit_result.get("ornstein_uhlenbeck", {})
            wfa = audit_result.get("wfa", {})
            robust = audit_result.get("robustness", {})
            cpcv = audit_result.get("cpcv", {})
            cps = audit_result.get("cps", {})
            verdict = audit_result.get("verdict", "DESCONOCIDO")
            sharpe_net = audit_result.get("sharpe_net", 0.0)

            # ExtracciÃ³n segura de Profit Factor (pf) con cÃ¡lculo de respaldo si no estÃ¡ presente
            pf = audit_result.get("profit_factor", audit_result.get("pf", 0.0))
            if pf is None or pf == 0.0:
                gross_profit = audit_result.get("gross_profit", 0.0)
                gross_loss = audit_result.get("gross_loss", 0.0)
                if gross_loss and gross_loss != 0.0:
                    pf = abs(gross_profit / gross_loss)
                else:
                    metrics = audit_result.get("metrics", {})
                    pf = metrics.get("profit_factor", metrics.get("pf", 1.0))

            st.markdown("---")
            with st.expander("ðŸ§© Core Logic Estructurado que EjecutÃ³ el Backtest", expanded=True):
                core_logic_display = {
                    "Estrategia Seleccionada": strategy_name,
                    "Nombre Asignado": custom_strategy_name,
                    "Regla / LÃ³gica en Lenguaje Natural": custom_rule_text if strategy_name == "Personalizada (Escribir regla)" else f"Preset Institucional: {strategy_name}",
                    "ParÃ¡metros Configurados": strategy_kwargs,
                    "Modelo Temporal": "Cero Look-Ahead Bias: GeneraciÃ³n al cierre (t), ejecuciÃ³n en apertura siguiente (t+1)",
                    "GestiÃ³n de Riesgo": f"Capital: ${account_capital:,.2f} | Riesgo por trade: {risk_pct_trade}% | Fricciones: ComisiÃ³n y Slippage reales"
                }
                st.json(core_logic_display)

            st.markdown("---")
            st.header("ðŸ“ˆ Dictamen de AuditorÃ­a Institucional")

            def style_verdict(verdict: str) -> str:
                if "ðŸŸ¢" in verdict:
                    return f'<span style="color:#00E676;font-weight:700;font-size:1.2rem;">{verdict}</span>'
                if "ðŸŸ¡" in verdict:
                    return f'<span style="color:#FFB300;font-weight:700;font-size:1.2rem;">{verdict}</span>'
                return f'<span style="color:#FF1744;font-weight:700;font-size:1.2rem;">{verdict}</span>'

            col_verdict, col_prob, col_sharpe = st.columns([2, 1, 1])
            with col_verdict:
                st.markdown("### SemÃ¡foro DSR (Anti-MinerÃ­a de Datos)")
                st.markdown(style_verdict(dsr.get("verdict", "ðŸ”´ DESCARTADA")), unsafe_allow_html=True)
                st.caption(f"Probabilidad genuina (p): **{dsr.get('prob_genuine', 0):.2%}**  \n"
                           f"Sharpe observado: **{dsr.get('observed_sharpe', 0):.2f}**  \n"
                           f"Sharpe deflactado: **{dsr.get('deflated_sharpe', 0):.2f}**  \n"
                           f"E[max SR|null] (N={dsr.get('n_trials', '?')}): **{dsr.get('expected_max_sharpe_null', 0):.2f}**")

            with col_prob:
                st.metric("Prob. Genuina (p)", f"{dsr.get('prob_genuine', 0):.2%}",
                          "Probabilidad de que el Sharpe observado no sea producto de sesgada selecciÃ³n.")
                st.metric("AsimetrÃ­a (Î³â‚ƒ)", f"{dsr.get('skewness', 0):.3f}", "AsimetrÃ­a de retornos.")
                st.metric("Curtosis (Î³â‚„)", f"{dsr.get('kurtosis', 0):.3f}", "Curtosis (normal = 3.0).")

            with col_sharpe:
                st.metric("Sharpe Neto (anual.)", f"{sharpe_net:.2f}", "Sharpe neto de costos.")
                st.metric("Profit Factor", f"{pf:.2f}", "Ganancias brutas / |PÃ©rdidas brutas|.")

            st.markdown("---")
            st.subheader("ðŸ’ Test del Mono / White's Reality Check (1,000 permutaciones)")
            col_m1, col_m2, col_m3 = st.columns(3)
            col_m1.metric("p-value Sharpe", f"{monkey.get('p_value', 1.0):.5f}", "ProporciÃ³n de permutaciones que igualan o superan el Sharpe observado.")
            col_m2.metric("Alpha Validado", "âœ… SÃ" if monkey.get("alpha_validated") else "âŒ NO", "p < 0.05 y Sharpe > 0 â‡’ Alpha genuino.")
            col_m3.metric("Sharpe Observado", f"{monkey.get('observed_sharpe', 0):.2f}", "Sharpe anualizado vs distribuciÃ³n nula.")
            with st.expander("Detalles de la distribuciÃ³n nula (percentiles)"):
                st.json(monkey.get("percentiles", {}))

            st.subheader("ðŸ§¬ AnÃ¡lisis de RÃ©gimen EstocÃ¡stico (ADN del Activo)")
            col_h1, col_h2, col_h3, col_h4 = st.columns(4)
            col_h1.metric("Exponente Hurst (H)", f"{hurst.get('hurst_exponent', 0):.3f}", "H > 0.55 â‡’ Tendencia | H < 0.45 â‡’ ReversiÃ³n | H â‰ˆ 0.50 â‡’ Ruido.")
            col_h2.metric("RÂ² Ajuste Log-Log", f"{hurst.get('r_squared', 0):.3f}", "Calidad del escalamiento.")
            col_h3.metric("RÃ©gimen", hurst.get('regime', 'N/A'), "ClasificaciÃ³n automÃ¡tica fractal.")
            col_h4.metric("Vida Media OU (velas)", f"{ou.get('half_life_bars', float('inf')):.1f}", "Tiempo medio de reversiÃ³n (Ornstein-Uhlenbeck).")
            with st.expander("ParÃ¡metros OU completos"):
                st.json({k: (v if not isinstance(v, float) or not (v == float('inf') or v != v) else "inf") for k, v in ou.items()})

            st.subheader("ðŸ“‹ Resumen de ValidaciÃ³n por Fases")
            phase_cols = st.columns(4)
            phase_cols[0].metric("Fase 1 (WFA + Robustez + Mono)", "âœ… PASS" if all([wfa.get("is_adaptable"), robust.get("is_robust"), monkey.get("alpha_validated")]) else "âŒ FAIL")
            phase_cols[1].metric("WFER (Pardo)", f"{wfa.get('wfer_pct', 0):.1f}%", "Walk-Forward Efficiency Ratio â‰¥ 50%")
            phase_cols[2].metric("Robustez Â±5%", robust.get("status", "N/A"), "Estabilidad de parÃ¡metros")
            phase_cols[3].metric("CPS Latencia (1 vela)", f"{cps.get('one_bar_decay_pct', 0):.1f}% caÃ­da PF", "PenalizaciÃ³n por retardo â‰¤ 25%")

            phase_cols2 = st.columns(4)
            phase_cols2[0].metric("CPCV (Prado)", f"{cpcv.get('pct_positive_paths', 0):.0f}% paths > 0", "Combinatorial Purged CV")
            phase_cols2[1].metric("Estado CPCV", cpcv.get("status", "N/A"))
            phase_cols2[2].metric("Dictamen Final", verdict, "Veredicto global")
            phase_cols2[3].metric("Fase 4 Despliegue", "ðŸŸ¢ LISTO" if verdict == "INSTITUTIONAL_ALPHA_APPROVED" else "ðŸ”´ BLOQUEADO", "Genera manual y Pine Script solo si aprueba Fase 1 y 2.")

            st.markdown("---")
            st.header("ðŸ› ï¸ DiagnÃ³stico de Rescate y Re-Testeo (Anti-Overfitting)")

            # 1. DiagnÃ³stico Inteligente de Fallos
            st.subheader("1. ðŸ§  DiagnÃ³stico Inteligente de Fallos")

            h_val = hurst.get('hurst_exponent', 0.5)
            monkey_p = monkey.get('p_value', 1.0)
            alpha_ok = monkey.get('alpha_validated', False)
            dsr_prob = dsr.get('prob_genuine', 0.0)
            dsr_verd = dsr.get('verdict', 'ðŸ”´ DESCARTADA')

            diagnostic_reasons = []

            if "Trend" in strategy_name or "Momentum" in strategy_name:
                if h_val < 0.48:
                    diagnostic_reasons.append(f"â€¢ **Conflicto de RÃ©gimen Fractal**: El activo presenta reversiÃ³n a la media (Hurst H = {h_val:.3f} < 0.48), mientras que la estrategia es de tendencia.")
                elif 0.48 <= h_val <= 0.53:
                    diagnostic_reasons.append(f"â€¢ **RÃ©gimen de Ruido Aleatorio**: El Hurst H = {h_val:.3f} indica ausencia de memoria estadÃ­stica clara.")
            elif "Mean Reversion" in strategy_name or "Connors" in strategy_name or "Pair Spread" in strategy_name or "Trap" in strategy_name:
                if h_val > 0.55:
                    diagnostic_reasons.append(f"â€¢ **Conflicto de RÃ©gimen Fractal**: El activo es fuertemente tendencial (Hurst H = {h_val:.3f} > 0.55), haciendo riesgoso operar reversiÃ³n a la media.")

            if pf < 1.0:
                diagnostic_reasons.append(f"â€¢ **Deficiencia de Expectativa MatemÃ¡tica**: Profit Factor = {pf:.2f} (< 1.0).")
            elif pf < 1.15:
                diagnostic_reasons.append(f"â€¢ **Margen de FricciÃ³n Insuficiente**: Profit Factor ({pf:.2f}) vulnerable a costos reales.")

            if max_dd_val > 15.0:
                diagnostic_reasons.append(f"â€¢ **Exceso de Drawdown**: Max Drawdown de {max_dd_val:.1f}% supera el lÃ­mite institucional (< 15%).")

            if not alpha_ok:
                diagnostic_reasons.append(f"â€¢ **Fallo en el Test del Mono (p = {monkey_p:.4f})**: Indistinguible de un proceso aleatorio.")

            if "ðŸŸ¢" not in dsr_verd and "ðŸŸ¡" not in dsr_verd:
                diagnostic_reasons.append(f"â€¢ **PenalizaciÃ³n por Data Mining (DSR)**: {dsr_verd} (Prob. Genuina {dsr_prob:.2%}), reflejando sobreajuste por N = {effective_n_trials} ensayos.")

            if not diagnostic_reasons:
                diagnostic_reasons.append("â€¢ La estrategia cumple con los estÃ¡ndares cuantitativos bÃ¡sicos.")

            for reason in diagnostic_reasons:
                st.markdown(reason)

            # 2. Propuestas Concretas de Ajuste (Anti-Overfitting)
            st.subheader("2. ðŸ’¡ Propuestas Concretas de Ajuste (Anti-Overfitting)")

            proposals = []
            if "Connors" in strategy_name or "RSI(2)" in strategy_name:
                proposals = [
                    {"id": 1, "title": "Bajar umbral RSI(2) a 5.0", "param_key": "rsi_threshold", "new_val": 5.0, "desc": "Filtra entradas prematuras exigiendo mayor sobreventa extrema."},
                    {"id": 2, "title": "Ajustar SMA de tendencia a 100", "param_key": "sma_trend_period", "new_val": 100, "desc": "Facilita participaciÃ³n en correcciones intermedias."},
                    {"id": 3, "title": "Ampliar SMA de salida a 10", "param_key": "sma_exit_period", "new_val": 10, "desc": "Incrementa permanencia para capturar rebotes y mejorar ratio R:R."},
                ]
            elif "Macro Trend" in strategy_name:
                proposals = [
                    {"id": 1, "title": "Aumentar Threshold a 1.5 ATR", "param_key": "threshold", "new_val": 1.5, "desc": "Reduce falsas rupturas en mercados laterales."},
                    {"id": 2, "title": "Ajustar SMA Tendencia a 100", "param_key": "sma_trend_period", "new_val": 100, "desc": "Adapta el filtro a ciclos Ã¡giles."},
                    {"id": 3, "title": "Ajustar SMA Salida a 8", "param_key": "sma_exit_period", "new_val": 8, "desc": "Optimiza velocidad de salida."},
                ]
            elif "Pair Spread" in strategy_name:
                proposals = [
                    {"id": 1, "title": "Elevar Z-Score Entrada a 2.2", "param_key": "z_entry", "new_val": 2.2, "desc": "Exige mayor divergencia estadÃ­stica."},
                    {"id": 2, "title": "Ampliar Lookback Z-Score a 40", "param_key": "lookback", "new_val": 40, "desc": "Estabiliza media de cointegraciÃ³n."},
                    {"id": 3, "title": "Ajustar Z-Score Stop a 2.5", "param_key": "z_stop", "new_val": 2.5, "desc": "Corta pÃ©rdidas rÃ¡pidamente."},
                ]
            else:
                numeric_kwargs = {k: v for k, v in effective_strategy_kwargs.items() if isinstance(v, (int, float, np.number)) and not isinstance(v, bool) and k not in ("rule_text", "custom_name", "seed")}
                keys_list = list(numeric_kwargs.keys())
                vals_list = list(numeric_kwargs.values())

                p1_key = keys_list[0] if keys_list else "rsi_thresh"
                p1_val = _get_scalar_val(vals_list[0] if vals_list else 30.0, 30.0)
                p2_key = keys_list[1] if len(keys_list) > 1 else p1_key
                p3_key = keys_list[-1] if keys_list else "sma_exit"

                proposals = [
                    {"id": 1, "title": f"Ajustar {p1_key} +20%", "param_key": p1_key, "new_val": round(p1_val * 1.2, 2) if p1_val > 0 else 36.0, "desc": "Reduce sensibilidad al ruido."},
                    {"id": 2, "title": f"Ajustar {p2_key} a 50", "param_key": p2_key, "new_val": 50, "desc": "Suaviza seÃ±al temporal."},
                    {"id": 3, "title": f"Optimizar {p3_key} a 10", "param_key": p3_key, "new_val": 10, "desc": "Mejora captura de beneficios."},
                ]

            for p in proposals:
                st.markdown(f"**OpciÃ³n {p['id']}: {p['title']}**  \n* {p['desc']}")

            if not alpha_ok:
                st.warning("âš ï¸ **Advertencia Anti-Overfitting (Test del Mono Fallido)**: El Test del Mono no superÃ³ p < 0.05. La teorÃ­a cuantitativa institucional advierte que **esta estrategia no debe rescatarse por parÃ¡metros**, ya que el resultado serÃ¡ sobreajuste puro.")

            # 3. BotÃ³n Interactivo de Re-Testeo
            st.subheader("3. ðŸ§ª BotÃ³n Interactivo de Re-Testeo")

            proposal_labels = [f"OpciÃ³n {p['id']}: {p['title']}" for p in proposals]
            selected_proposal_label = st.selectbox("Selecciona la propuesta a probar:", proposal_labels, key="rescue_proposal_selectbox")

            col_bt1, col_bt2 = st.columns(2)
            with col_bt1:
                if st.button("ðŸ§ª Re-Testear con Nuevos ParÃ¡metros", type="primary", use_container_width=True, key="btn_execute_retest"):
                    chosen_p = next((p for p in proposals if f"OpciÃ³n {p['id']}" in selected_proposal_label), proposals[0])
                    if "previous_audit_metrics" not in st.session_state:
                        st.session_state["previous_audit_metrics"] = {"sharpe": sharpe_net, "pf": pf, "dsr": dsr.get("deflated_sharpe", 0.0), "verdict": verdict, "n_trials": effective_n_trials}
                    if "active_rescue_kwargs" not in st.session_state:
                        st.session_state["active_rescue_kwargs"] = effective_strategy_kwargs.copy()
                    target_param = chosen_p["param_key"]
                    target_val = chosen_p["new_val"]
                    st.session_state["active_rescue_kwargs"][target_param] = target_val
                    if "retest_trials_added" not in st.session_state:
                        st.session_state["retest_trials_added"] = 0
                    st.session_state["retest_trials_added"] += 1
                    st.session_state["retest_performed"] = True
                    st.success(f"âœ… ParÃ¡metro '{target_param}' actualizado a {target_val}. Ensayos N incrementados en +1 (PenalizaciÃ³n DSR aplicada). Re-ejecutando...")
                    st.rerun()

            with col_bt2:
                if st.button("ðŸ”„ Restaurar ParÃ¡metros Originales", use_container_width=True, key="btn_reset_retest"):
                    st.session_state["retest_performed"] = False
                    st.session_state["retest_trials_added"] = 0
                    if "active_rescue_kwargs" in st.session_state:
                        del st.session_state["active_rescue_kwargs"]
                    if "previous_audit_metrics" in st.session_state:
                        del st.session_state["previous_audit_metrics"]
                    st.info("ðŸ”„ ParÃ¡metros restaurados al estado original.")
                    st.rerun()

            if st.session_state.get("retest_performed", False) and "previous_audit_metrics" in st.session_state:
                st.markdown("---")
                st.markdown("### ðŸ“Š Comparativa: Antes vs. DespuÃ©s del Re-Testeo")
                prev = st.session_state["previous_audit_metrics"]
                comp_cols = st.columns(4)
                comp_cols[0].metric("Sharpe Neto", f"{sharpe_net:.2f}", delta=f"{sharpe_net - prev['sharpe']:.2f}")
                comp_cols[1].metric("Profit Factor", f"{pf:.2f}", delta=f"{pf - prev['pf']:.2f}")
                comp_cols[2].metric("DSR Deflat.", f"{dsr.get('deflated_sharpe', 0):.2f}", delta=f"{dsr.get('deflated_sharpe', 0) - prev['dsr']:.2f}")
                comp_cols[3].metric("Ensayos N (DSR)", f"{effective_n_trials}", delta=f"+1 (Penalizado)")
                st.info(f"Dictamen Antes: **{prev['verdict']}** âž” Dictamen DespuÃ©s: **{verdict}**")

            st.markdown("---")
            dsr_verdict = dsr.get("verdict", "ðŸ”´ DESCARTADA")
            can_deploy = ("ðŸŸ¢" in dsr_verdict) or ("ðŸŸ¡" in dsr_verdict)

            if can_deploy:
                st.success("âœ… La estrategia supera el filtro anti-minerÃ­a (DSR ðŸŸ¢/ðŸŸ¡). Se puede generar la documentaciÃ³n de despliegue.")
                st.subheader("ðŸ“¦ Generador de Paquete de Despliegue (Fase 4)")

                regime_type = "TREND_MOMENTUM" if hurst.get("hurst_exponent", 0.5) > 0.55 else \
                              ("MEAN_REVERSION" if hurst.get("hurst_exponent", 0.5) < 0.45 else "DEFENSIVE_CASH")

                deploy_payload = {
                    "name": f"{custom_strategy_name} - {symbol.replace('/', '-').replace(' ', '')}",
                    "asset_name": symbol,
                    "regime_type": regime_type,
                    "timeframe": f"{timeframe} - Cierre UTC",
                    "sharpe_ratio": round(sharpe_net, 2),
                    "wfer_pct": round(wfa.get("wfer_pct", 0), 1),
                    "p_value": round(monkey.get("p_value", 1.0), 4),
                    "hurst_exponent": round(hurst.get("hurst_exponent", 0.5), 3),
                    "cps_decay_pct": round(cps.get("one_bar_decay_pct", 0), 1),
                    "parameters": strategy_kwargs,
                    "entry_rules": [
                        f"[ ] Filtro RÃ©gimen: Hurst H {'> 0.55' if regime_type == 'TREND_MOMENTUM' else '< 0.45'} confirmado.",
                        f"[ ] Gatillo: {strategy_name} seÃ±ales causales validadas.",
                        "[ ] Costos: Slippage + ComisiÃ³n â‰¤ umbral tolerado.",
                    ],
                    "exit_rules": [
                        "[ ] Stop Loss estructural activado (ATR / Z-Score).",
                        "[ ] Take Profit / Trailing Stop segÃºn reglas de la estrategia.",
                        "[ ] InvalidaciÃ³n de rÃ©gimen (cambio de Hurst).",
                    ],
                    "max_tolerable_slippage_bps": 12.0,
                    "commission_bps": ingestion.commission_bps,
                }

                col_dl1, col_dl2 = st.columns(2)

                with col_dl1:
                    if st.button("ðŸ“„ Generar Ficha TÃ©cnica Operativa (Markdown)", type="primary", use_container_width=True):
                        with st.spinner("Generando manual sistemÃ¡tico..."):
                            phase4_pkg = generate_phase4_deployment_package(deploy_payload)
                            manual_md = phase4_pkg["operational_manual_md"]
                            st.download_button(
                                label="â¬‡ï¸ Descargar Manual Operativo (.md)",
                                data=manual_md,
                                file_name=f"MANUAL_OPERATIVO_{deploy_payload['name']}.md",
                                mime="text/markdown",
                                use_container_width=True,
                            )
                            with st.expander("Vista previa del Manual (primeros 3000 caracteres)"):
                                st.code(manual_md[:3000] + ("..." if len(manual_md) > 3000 else ""), language="markdown")

                with col_dl2:
                    if st.button("ðŸ“Š Generar Pine Script v5 (TradingView)", type="primary", use_container_width=True):
                        with st.spinner("Generando cÃ³digo Pine Script v5..."):
                            phase4_pkg = generate_phase4_deployment_package(deploy_payload)
                            pine_code = phase4_pkg["pine_script_v5"]
                            st.download_button(
                                label="â¬‡ï¸ Descargar Pine Script v5 (.pine)",
                                data=pine_code,
                                file_name=f"{deploy_payload['name']}_QuantLab.pine",
                                mime="text/plain",
                                use_container_width=True,
                            )
                            with st.expander("Vista previa del Pine Script (primeras 100 lÃ­neas)"):
                                st.code("\n".join(pine_code.splitlines()[:100]) + ("..." if len(pine_code.splitlines()) > 100 else ""), language="text")
            else:
                st.error("ðŸ”´ La estrategia **NO supera** el filtro anti-minerÃ­a de datos (DSR ðŸ”´ DESCARTADA). "
                         "No se genera documentaciÃ³n de despliegue institucional. "
                         "Considere: reducir N (ensayos), mejorar calidad de datos, cambiar de rÃ©gimen o descartar la estrategia.")

            st.markdown("---")
            st.caption("QuantLab Institutional â€“ AuditorÃ­a Cuantitativa Forense | Basado en Pardo (2008), LÃ³pez de Prado (2014, 2018), Aronson (2006), Grossman & Zhou (1993)")



with tab2:
    st.subheader("ðŸ“‚ AuditorÃ­a Forense de Historial Externo (TradingView / MT4 / MT5)")
    st.markdown("Esta secciÃ³n somete operaciones ya exportadas a estrÃ©s real de brÃ³ker, cÃ¡lculo de tolerancia al deslizamiento (BEST) y simulaciÃ³n de rachas.")

    if "resultado_csv_externo" not in st.session_state:
        st.session_state["resultado_csv_externo"] = None

    c1_up, c2_up = st.columns([3, 1])
    with c2_up:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("ðŸ§ª Cargar CSV de Ejemplo (120 trades)", key="btn_csv_demo", use_container_width=True):
            np.random.seed(42)
            pnl_demo = np.random.normal(loc=20.0, scale=110.0, size=120)
            pnl_demo[15], pnl_demo[50] = -400.0, -480.0
            series_demo = pd.Series(pnl_demo)
            res_demo = process_csv_trades(series_demo, broker_display_name, account_capital, broker_slip, broker_comm, broker_tail, "Estrategia de Ejemplo Demo (120 trades)")
            st.session_state["resultado_csv_externo"] = res_demo
            gc.collect()
            st.success("âœ… Â¡CSV de ejemplo (120 trades) cargado y auditado con Ã©xito!")
            st.rerun()

    with st.form("form_auditoria_csv_externo", clear_on_submit=False):
        reglas_csv_texto = st.text_area(
            "ðŸ“ Reglas de la estrategia auditada (Opcional â€” se incluirÃ¡ en tu Informe Forense):",
            placeholder="Ej. Entrada por ruptura de mÃ¡ximo asiÃ¡tico, SL 1.5x ATR, TP 3x ATR...",
            height=80,
            key="reglas_csv_input"
        )
        uploaded_files = st.file_uploader(
            "Arrastra o selecciona uno o mÃºltiples archivos CSV (trades o velas OHLC, hasta 200 MB)",
            type=["csv"],
            accept_multiple_files=True,
            key="uploader_csv_externo"
        )
        iniciar_analisis_csv = st.form_submit_button("ðŸš€ Iniciar AnÃ¡lisis Forense de la Estrategia", type="primary", use_container_width=True)

    if iniciar_analisis_csv:
        with st.spinner("Consolidando archivos con engine='c', liberando RAM y ejecutando auditorÃ­a forense..."):
            try:
                if uploaded_files:
                    dfs = [pd.read_csv(f, engine="c") for f in uploaded_files]
                    if dfs:
                        df_concat = pd.concat(dfs, ignore_index=True)
                        gc.collect()
                        time_cols = [c for c in df_concat.columns if any(x in str(c).lower() for x in ["time", "date", "fecha", "timestamp", "datetime", "hora"])]
                        if time_cols:
                            t_col = time_cols[0]
                            try:
                                df_concat[t_col] = pd.to_datetime(df_concat[t_col], errors="coerce")
                                df_concat = df_concat.sort_values(by=t_col).reset_index(drop=True)
                            except Exception:
                                pass
                        df_concat = df_concat.drop_duplicates().reset_index(drop=True)
                        
                        cols_lower = [str(c).lower() for c in df_concat.columns]
                        has_ohlc = all(col in cols_lower for col in ["open", "high", "low", "close"])
                        has_pnl = any(any(x in c for x in ["pnl", "profit", "gain", "return", "net"]) for c in cols_lower) or (len(df_concat.select_dtypes(include=[np.number]).columns) > 0)

                        reglas_texto_actual = st.session_state.get("reglas_csv_input", "")

                        if has_ohlc:
                            st.info("â„¹ï¸ Detectadas velas de precios (OHLC). Ejecutando regla escrita vÃ­a `custom_rule_strategy`...")
                            if "volume" not in cols_lower:
                                df_concat["volume"] = 1.0
                            bt_res = custom_rule_strategy(
                                df=df_concat,
                                rule_text=reglas_texto_actual if reglas_texto_actual.strip() else "RSI < 30 and Close > SMA(200)",
                                custom_name="Estrategia CSV OHLC",
                                slippage_bps=broker_slip,
                                commission_bps=broker_comm
                            )
                            series_pnl = (bt_res.net_returns * account_capital).dropna()
                        elif has_pnl:
                            col_pnl = next((c for c in df_concat.columns if any(x in str(c).lower() for x in ["pnl", "profit", "gain", "return", "net"])), df_concat.select_dtypes(include=[np.number]).columns[-1])
                            series_pnl = pd.to_numeric(df_concat[col_pnl], errors="coerce").dropna()
                        else:
                            series_pnl = pd.Series([], dtype=float)

                        del df_concat
                        gc.collect()

                        res_audit = process_csv_trades(series_pnl, broker_display_name, account_capital, broker_slip, broker_comm, broker_tail, reglas_texto_actual)
                        st.session_state["resultado_csv_externo"] = res_audit
                        gc.collect()
                        st.success("âœ… AnÃ¡lisis forense completado con Ã©xito.")
                else:
                    st.warning("âš ï¸ Por favor, suba al menos un archivo CSV o cargue el ejemplo de demostraciÃ³n.")
            except Exception as e:
                st.error(f"Error procesando archivos CSV: {e}")

    res_out = st.session_state.get("resultado_csv_externo", None)
    if res_out is not None and isinstance(res_out, dict):
        st.markdown("---")
        if not res_out.get("success", True):
            st.error(f"Dictamen: {res_out.get('dictamen', 'ðŸ”´ MUESTRA INSUFICIENTE (< 30 trades)')}")
            st.markdown(res_out.get("reporte_md", ""))
            st.markdown("---")
            st.download_button(
                "â¬‡ï¸ Descargar Informe Forense en Markdown (.md)",
                data=(res_out.get("reporte_md") or res_out.get("report_md") or res_out.get("forensic_md") or "Informe forense generado."),
                file_name=f"INFORME_FORENSE_{res_out['broker_display_name'].replace(' ', '_')}.md",
                mime="text/markdown",
                use_container_width=True
            )
        else:
            st.subheader("ðŸ“Š Resultados de EstrÃ©s y MÃ©tricas Forenses")
            mc1, mc2, mc3, mc4 = st.columns(4)
            mc1.metric("MÃ©trica BEST", f"{res_out['best_bps']:.2f} bps")
            mc2.metric("Profit Factor", f"{res_out['pf_orig']:.2f} âž” {res_out['pf_stress']:.2f}")
            mc3.metric("Max DD Estresado", f"{res_out['max_dd_s']:.2f}%")
            mc4.metric("SemÃ¡foro", res_out["dictamen"])

            st.markdown("---")
            st.subheader("ðŸ“ˆ Curva de Capital: Original vs. Estresada (Submuestreada â‰¤ 1,000 puntos)")
            eq_orig = res_out["eq_orig"]
            eq_stress = res_out["eq_stress"]
            step = max(1, len(eq_orig) // 1000)
            eq_orig_plot = eq_orig[::step] if isinstance(eq_orig, list) else eq_orig.iloc[::step]
            eq_stress_plot = eq_stress[::step] if isinstance(eq_stress, list) else eq_stress.iloc[::step]
            st.line_chart(pd.DataFrame({"Original": eq_orig_plot, "Estresada": eq_stress_plot}))

            st.markdown("---")
            st.download_button(
                "â¬‡ï¸ Descargar Informe Forense en Markdown (.md)",
                data=(res_out.get("reporte_md") or res_out.get("report_md") or res_out.get("forensic_md") or "Informe forense generado."),
                file_name=f"INFORME_FORENSE_{res_out['broker_display_name'].replace(' ', '_')}.md",
                mime="text/markdown",
                use_container_width=True
            )
    else:
        st.info("â„¹ï¸ Sube uno o varios archivos CSV (o haz clic en **'ðŸ§ª Cargar CSV de Ejemplo (120 trades)'**) y pulsa **'ðŸš€ Iniciar AnÃ¡lisis Forense de la Estrategia'** para ver la auditorÃ­a.")

st.markdown("---")
st.subheader("ðŸŒ‰ Puente de ValidaciÃ³n con MetaTrader 5 (Seguro para Cloud)")
with st.expander("ðŸ”Œ ConexiÃ³n Local y ExportaciÃ³n MQL5 (.mq5 y .set)", expanded=False):
    try:
        import MetaTrader5 as mt5
        if mt5.initialize(): st.success("âœ… Conectado con MT5 local."); mt5.shutdown()
        else: st.info("â„¹ï¸ MT5 no activo.")
    except Exception: st.info("â„¹ï¸ Entorno cloud seguro (MT5 no disponible).")

    c1, c2 = st.columns(2)
    c1.download_button("â¬‡ï¸ Descargar EA MQL5 (.mq5)", f"// EA for {symbol}\n", file_name="EA.mq5", mime="text/plain", use_container_width=True)
    c2.download_button("â¬‡ï¸ Descargar ParÃ¡metros (.set)", f"InpRisk=1.0\n", file_name="Params.set", mime="text/plain", use_container_width=True)

st.markdown("---")
with st.expander("ðŸ“ Encuesta Beta: AyÃºdanos a Mejorar Edge-Validator", expanded=False):
    st.markdown("Â¡Tu opiniÃ³n es vital para pulir Edge-Validator! Por favor, responde este breve formulario:")
    
    if "survey_submitted" not in st.session_state:
        st.session_state["survey_submitted"] = False
    if "survey_data" not in st.session_state:
        st.session_state["survey_data"] = {}

    with st.form("ux_survey_form"):
        rating = st.slider("CalificaciÃ³n de la experiencia (1 al 5)", min_value=1, max_value=5, value=5)
        what_to_improve = st.text_area("Â¿QuÃ© mejorarÃ­as?", placeholder="Ej. Mayor velocidad, nuevas funcionalidades...")
        what_confusing = st.text_area("Â¿QuÃ© te resultÃ³ confuso?", placeholder="Ej. TerminologÃ­a DSR, interfaz...")
        something_failed = st.text_area("Â¿Algo no funcionÃ³ como esperabas?", placeholder="Ej. Error en carga o visualizaciÃ³n...")
        
        submit_survey = st.form_submit_button("Enviar Encuesta Beta", type="primary")
        
        if submit_survey:
            survey_record = {
                "rating": rating,
                "what_to_improve": what_to_improve,
                "what_confusing": what_confusing,
                "something_failed": something_failed,
                "rol": st.session_state.get("rol", "unknown")
            }
            st.session_state["survey_submitted"] = True
            st.session_state["survey_data"] = survey_record
            if "survey_log" not in st.session_state:
                st.session_state["survey_log"] = []
            st.session_state["survey_log"].append(survey_record)
            st.success("Â¡Gracias! Tus respuestas se han guardado en la sesiÃ³n.")

    if st.session_state.get("survey_submitted", False):
        sdata = st.session_state.get("survey_data", {})
        summary_text = f"""[ENCUESTA BETA - EDGE-VALIDATOR / QUANTLAB]
Rol: {sdata.get('rol', 'N/A').upper()}
CalificaciÃ³n: {sdata.get('rating', 5)} / 5
Â¿QuÃ© mejorarÃ­as?: {sdata.get('what_to_improve', 'N/A')}
Â¿QuÃ© resultÃ³ confuso?: {sdata.get('what_confusing', 'N/A')}
Â¿Algo fallÃ³?: {sdata.get('something_failed', 'N/A')}"""
        st.markdown("### ðŸ“‹ Resumen listo para copiar y enviar por DM/correo:")
        st.code(summary_text, language="text")
        st.info("ðŸ’¡ Haz clic en el botÃ³n de copiar de arriba a la derecha del bloque de cÃ³digo para guardarlo o enviarlo por DM/correo sin riesgo de pÃ©rdida si el servidor reinicia.")

st.markdown("---")
st.caption("QuantLab Institutional â€“ AuditorÃ­a Cuantitativa Forense")
