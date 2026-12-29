from datetime import datetime, timezone
import csv
#!/usr/bin/env python3
"""
app_probador.py - Interfaz No-Code Streamlit para Auditoría Cuantitativa Institucional
Probador de Estrategias con Deflated Sharpe Ratio (DSR), Test del Mono, Análisis de Régimen y Generador Fase 4.
Ejecución: streamlit run app_probador.py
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
            if "indice" in v or "índice" in v or "index" in v:
                return 3.0
    return 5.0

# Añadir src/python_modules al path para importaciones internas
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
from scientific_protocol import (
    particionar_boveda_oos,
    ejecutar_aed_insample,
    obtener_ficha_fundamento,
    auditar_lookahead_recursivo,
    evaluar_zonas_robustas,
    generar_paquete_mql5_real,
)

def generate_forensic_report_md(audit_data: dict, dsr_data: dict, monkey_data: dict, hurst_data: dict, strategy_name: str, symbol: str, broker_name: str, best_val: float = None) -> str:
    verdict = dsr_data.get("verdict", "DESCARTADA")
    sharpe = audit_data.get("sharpe_net", dsr_data.get("observed_sharpe", 0.0))
    pf = audit_data.get("profit_factor", 1.0)
    p_val = monkey_data.get("p_value", 1.0)
    hurst = hurst_data.get("hurst_exponent", 0.5)
    regime = hurst_data.get("regime", "N/A")
    
    report = f"""# INFORME FORENSE DE AUDITORÍA CUANTITATIVA
**Estrategia:** {strategy_name}  
**Activo / Símbolo:** {symbol}  
**Bróker / Pasarela:** {broker_name}  
**Dictamen Institucional:** {verdict}  

---

## 1. RESUMEN EJECUTIVO Y DIAGNÓSTICO
El presente informe detalla la evaluación forense de la estrategia bajo los estándares cuantitativos institucionales (Deflated Sharpe Ratio, Test del Mono de White, Análisis Fractal de Hurst y Pruebas de Estrés por Fricción).

- **Sharpe Neto Anualizado:** `{sharpe:.2f}`
- **Profit Factor:** `{pf:.2f}`
- **Probabilidad Genuina (DSR):** `{dsr_data.get('prob_genuine', 0):.2%}`
- **p-value (Test del Mono):** `{p_val:.5f}` ({'Alpha Validado' if monkey_data.get('alpha_validated') else 'No Validado / Azar'})
- **Exponente de Hurst (H):** `{hurst:.3f}` ({regime})
"""
    if best_val is not None:
        report += f"- **Métrica BEST (Break-Even Slippage Tolerance):** `{best_val:.2f} bps`\n"

    report += f"""
---

## 2. ANÁLISIS DE POR QUÉ PASÓ O FALLÓ LOS FILTROS
1. **Minería de Datos y Deflated Sharpe Ratio (DSR):** Con N = {dsr_data.get('n_trials', 20)} ensayos probados, el Sharpe deflactado de `{dsr_data.get('deflated_sharpe', 0):.2f}` {'confirma solidez estadística' if '🟢' in verdict or '🟡' in verdict else 'revela sobreajuste estocástico o Sharpe espurio'}.
2. **Prueba de Realidad (Test del Mono):** El p-value de `{p_val:.4f}` indica que el rendimiento {'supera estadísticamente' if monkey_data.get('alpha_validated') else 'no logra distinguirse de'} un proceso de paseo aleatorio con 1,000 permutaciones bootstrap.
3. **Alineación de Régimen Fractal:** El activo muestra un régimen de `{regime}` (Hurst = `{hurst:.3f}`). {'La estrategia está correctamente alineada con la persistencia/antipersistencia del subyacente' if ('Trend' in strategy_name and hurst > 0.55) or ('Reversion' in strategy_name and hurst < 0.45) else 'Se detecta un desfase entre la hipótesis operativa de la estrategia y la estructura fractal real del activo'}.

---

## 3. RECOMENDACIONES CONCRETAS DE AJUSTE
- **Fricciones y Slippage:** Validar que el deslizamiento real operado en `{broker_name}` no exceda el umbral crítico de tolerancia.
- **Gestión de Riesgo:** Mantener estrictamente el riesgo por operación en `1.0%` del capital y activar los circuit breakers de drawdown según Grossman & Zhou.
- **Recalibración de Parámetros:** Si el dictamen fue desfavorable, evite la optimización ciega y re-evalúe la tesis de ventaja estadística con ventanas de prueba fuera de muestra (WFA >= 50%).

---
## 4. FICHA DE FUNDAMENTO ECONÓMICO Y PERSISTENCIA
- **1. Hipótesis Económica:** Captura de ineficiencia estructural validada bajo penalización de ensayos (DSR) y permutaciones aleatorias (Test del Mono).
- **2. Fundamento:** Respaldada por la dinámica fractal medida en el subyacente (Exponente de Hurst) y literatura empírica de microestructura/momentum.
- **3. Persistencia del Fundamento:** Protegida por la disciplina de ejecución en rachas adversas, control de drawdowns (Grossman & Zhou) y tolerancia real de comisiones (BEST).
- **4. Condición de Apagado:** Suspender la operativa si el deslizamiento real excede el umbral BEST o si el activo pierde su régimen estructural en ventanas fuera de muestra.

---
*Generado por QuantLab Institutional Audit Engine - 2026*
"""
    return report.strip()

st.set_page_config(
    page_title="QuantLab Institutional - Probador de Estrategias",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- SISTEMA DE ACCESO POR ROLES, GOOGLE OAUTH Y REGISTRO CON CORREO ---
def get_secret_password(key: str, default: str) -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    if key in os.environ:
        return str(os.environ[key])
    return default

def _registrar_usuario_lead(nombre: str, email: str, metodo: str) -> None:
    try:
        data_dir = PROJECT_ROOT / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        csv_path = data_dir / "usuarios_registrados.csv"
        existe = csv_path.exists()
        ya_registrado = False
        if existe:
            contenido = csv_path.read_text(encoding="utf-8")
            if email.lower() in contenido.lower():
                ya_registrado = True
        if not ya_registrado:
            with open(csv_path, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if not existe:
                    writer.writerow(["fecha_utc", "nombre", "email", "metodo_acceso", "estado_trial"])
                writer.writerow([datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), nombre.strip(), email.strip().lower(), metodo, "Trial 7 Dias"])
    except Exception:
        pass

ADMIN_PWD = get_secret_password("ADMIN_PASSWORD", "ADMIN2026")
CLIENT_PWD = get_secret_password("CLIENT_PASSWORD", "QUANT2026")
TRIAL_PWD = get_secret_password("TRIAL_PASSWORD", "BETA7DIAS")

if "rol" not in st.session_state:
    st.session_state["rol"] = None
if "user_email" not in st.session_state:
    st.session_state["user_email"] = ""
if "user_name" not in st.session_state:
    st.session_state["user_name"] = ""
if "cookies_aceptadas" not in st.session_state:
    st.session_state["cookies_aceptadas"] = False

# Verificar si el usuario inicio sesion via Google OAuth nativo (st.login)
try:
    if hasattr(st, "user") and getattr(st.user, "is_logged_in", False):
        g_email = getattr(st.user, "email", "")
        g_name = getattr(st.user, "name", "Trader Google")
        if g_email and st.session_state["rol"] is None:
            st.session_state["rol"] = "trial"
            st.session_state["user_email"] = g_email
            st.session_state["user_name"] = g_name
            _registrar_usuario_lead(g_name, g_email, "Google OAuth")
except Exception:
    pass

if st.session_state["rol"] is None:
    st.title("🛡️ Edge-Validator | Laboratorio Cuantitativo")
    st.markdown("Valida tus estrategias contra datos reales y comisiones antes de arriesgar un solo dólar en tu cuenta real.")

    # Aviso de Cookies Tecnicas
    if not st.session_state["cookies_aceptadas"]:
        c_ck1, c_ck2 = st.columns([4, 1])
        c_ck1.info("🍪 **Aviso de Cookies y Privacidad:** Utilizamos cookies técnicas estrictamente necesarias para mantener tu sesión activa y gestionar tu pase de prueba gratuita de 7 días.")
        if c_ck2.button("Aceptar Cookies", use_container_width=True):
            st.session_state["cookies_aceptadas"] = True
            st.rerun()

    tab_reg, tab_google, tab_key = st.tabs([
        "✉️ Prueba Gratis 7 Días (Con Correo)",
        "🔵 Continuar con Google",
        "🔑 Acceso con Clave Directa"
    ])

    with tab_reg:
        st.markdown("#### Crea tu acceso gratuito por 7 días")
        with st.form("register_email_form"):
            reg_name = st.text_input("Tu Nombre o Alias de Trader", placeholder="Ej. Carlos M.")
            reg_email = st.text_input("Tu Correo Electrónico (para activar tu pase y soporte)", placeholder="tu.correo@ejemplo.com")
            acepta_legal = st.checkbox("Acepto los Términos de Uso, la Política de Privacidad y el Descargo de Riesgo del software.", value=True)
            submit_reg = st.form_submit_button("Activar Prueba Gratuita de 7 Días", type="primary", use_container_width=True)

            if submit_reg:
                if not reg_email or "@" not in reg_email or "." not in reg_email:
                    st.error("❌ Por favor, ingresa un correo electrónico válido.")
                elif not acepta_legal:
                    st.error("❌ Debes aceptar los Términos de Uso y la Política de Privacidad para continuar.")
                else:
                    nombre_final = reg_name.strip() or reg_email.split("@")[0]
                    st.session_state["rol"] = "trial"
                    st.session_state["user_email"] = reg_email.strip().lower()
                    st.session_state["user_name"] = nombre_final
                    st.session_state["cookies_aceptadas"] = True
                    _registrar_usuario_lead(nombre_final, reg_email, "Registro Correo")
                    st.success(f"✅ ¡Bienvenido, {nombre_final}! Pase de prueba de 7 días activado.")
                    st.rerun()

    with tab_google:
        st.markdown("#### Acceso rápido con tu cuenta de Google")
        st.caption("Al continuar con Google, autorizas el uso de tu nombre y correo electrónico exclusivamente para gestionar tu acceso y seguimiento técnico.")
        if hasattr(st, "login"):
            if st.button("🔵 Iniciar Sesión con Google", type="primary", use_container_width=True):
                try:
                    st.login("google")
                except Exception as err:
                    st.error(f"Detalle técnico OAuth: {err}")
        else:
            st.info("ℹ️ Usa la pestaña **Prueba Gratis 7 Días (Con Correo)** para ingresar de inmediato.")

    with tab_key:
        st.markdown("#### Ingreso con Clave de Administrador, Cliente o Pase Beta")
        with st.form("login_form"):
            pwd_input = st.text_input("Contraseña de Acceso", type="password")
            submit_login = st.form_submit_button("Ingresar", type="primary", use_container_width=True)

            if submit_login:
                if pwd_input == ADMIN_PWD:
                    st.session_state["rol"] = "admin"
                    st.session_state["user_name"] = "Administrador"
                    st.rerun()
                elif pwd_input == CLIENT_PWD:
                    st.session_state["rol"] = "cliente"
                    st.session_state["user_name"] = "Cliente Pro"
                    st.rerun()
                elif pwd_input == TRIAL_PWD:
                    st.session_state["rol"] = "trial"
                    st.session_state["user_name"] = "Invitado Beta"
                    st.rerun()
                else:
                    st.error("❌ Contraseña incorrecta. Verifique sus credenciales.")

    st.markdown("---")
    with st.expander("⚖️ Términos de Uso, Política de Privacidad, Cookies y Descargo de Riesgo", expanded=False):
        st.markdown("""
        - **Naturaleza del Software:** Edge-Validator es una herramienta tecnológica de simulación histórica y análisis estadístico. **No constituye asesoría financiera, recomendación de inversión ni gestión de capital.**
        - **Descargo de Riesgo:** Operar en mercados financieros (Forex, Criptomonedas, Índices, Futuros y Acciones) conlleva un alto nivel de riesgo. Los resultados obtenidos en simulaciones históricas o fuera de muestra no garantizan rendimientos futuros.
        - **Privacidad y Cookies:** Solo recopilamos tu nombre y correo electrónico para gestionar tu licencia o período de prueba de 7 días y enviarte soporte técnico relacionado con la herramienta. No vendemos ni cedemos tus datos a terceros. Puedes solicitar la eliminación de tu correo en cualquier momento.
        """)
    st.stop()

# Ocultar barra tecnica si es cliente o trial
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

# Mostrar rol activo, correo y boton de cerrar sesion en el sidebar
st.sidebar.markdown("---")
st.sidebar.caption(f"👤 Usuario: **{st.session_state.get('user_name') or st.session_state['rol'].upper()}**")
if st.session_state.get("user_email"):
    st.sidebar.caption(f"✉️ `{st.session_state['user_email']}`")
if st.session_state["rol"] == "trial":
    st.sidebar.caption("🎟️ Pase de Prueba Gratuita (7 días)")

# Panel exclusivo de Administrador para descargar los correos registrados
if st.session_state["rol"] == "admin":
    csv_leads = PROJECT_ROOT / "data" / "usuarios_registrados.csv"
    if csv_leads.exists():
        st.sidebar.download_button(
            "📥 Descargar Correos Registrados (.csv)",
            csv_leads.read_text(encoding="utf-8"),
            file_name="usuarios_edge_validator.csv",
            mime="text/csv",
            use_container_width=True
        )

if st.sidebar.button("🚪 Cerrar Sesión", use_container_width=True, key="btn_cerrar_sesion_auto_1"):
    st.session_state["rol"] = None
    st.session_state["user_email"] = ""
    st.session_state["user_name"] = ""
    try:
        if hasattr(st, "logout") and hasattr(st, "user") and getattr(st.user, "is_logged_in", False):
            st.logout()
    except Exception:
        pass
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.title("🧪 Configuración de Auditoría")

asset_class_selection = st.sidebar.selectbox(
    "Clase de Activo",
    [
        "Criptomonedas",
        "Índices Bursátiles",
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
    help="Frecuencia de las velas (UTC). Criptomonedas 24/7 usa 365 días/año; el resto 252."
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
    "CL=F (Petróleo WTI)",
    "EURUSD=X (EUR/USD Forex)",
    "✍️ Otro (Escribir ticker manual)",
]

selected_ticker_option = st.sidebar.selectbox(
    "Símbolo / Ticker",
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
    raw_symbol_input = st.sidebar.text_input("Escribe el Símbolo / Ticker manual", value="SPY", help="Ej. AAPL, EURUSD=X, NAS100, XAUUSD, BTC-USD")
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

is_years_cfg = st.sidebar.slider("Tramo In-Sample (mín. 3 años)", 3.0, 8.0, 3.5, 0.5)
oos_years_cfg = st.sidebar.slider("Bóveda Out-of-Sample Sellada (mín. 2 años)", 2.0, 5.0, 2.0, 0.5)
years = round(is_years_cfg + oos_years_cfg, 1)
min_years = st.sidebar.slider("Mínimo años totales requeridos", 5.0, 8.0, 5.0, 0.5)
strict_min = st.sidebar.checkbox("Exigir mínimo estricto (IS >= 3a + OOS >= 2a)", value=True)

st.sidebar.markdown("---")
st.sidebar.subheader("📊 Deflated Sharpe Ratio")
n_trials = st.sidebar.number_input("Nº de ensayos / backtests (N)", min_value=1, max_value=500, value=20, step=1,
    help="Número de configuraciones probadas durante la búsqueda del mejor parámetro. Penaliza el Sharpe observado.")
risk_free = st.sidebar.number_input("Tasa libre de riesgo anual", min_value=0.0, max_value=0.2, value=0.0, step=0.005, format="%.4f")
annualization_default = 365.0 if asset_class_selection == "Criptomonedas" else 252.0
annualization = st.sidebar.number_input("Factor de anualización", min_value=50.0, max_value=10000.0, value=annualization_default, step=1.0,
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
        st.sidebar.markdown("**Parámetros Macro Trend**")
        strategy_kwargs["threshold"] = st.sidebar.number_input("Threshold Impulso 3D (ATR)", 0.1, 5.0, 1.0, 0.1, key="macro_threshold")
        strategy_kwargs["sma_trend_period"] = st.sidebar.number_input("SMA Tendencia (barras)", 10, 200, 50, 1, key="macro_sma_trend")
        strategy_kwargs["sma_exit_period"] = st.sidebar.number_input("SMA Salida (barras)", 2, 30, 5, 1, key="macro_sma_exit")
        strategy_kwargs["hard_stop_atr_mult"] = st.sidebar.number_input("Hard Stop ATR mult", 0.5, 5.0, 2.5, 0.1, key="macro_hard_stop")
    elif strategy_name == "Cointegrated Pair Spread":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Cointegrated Pair Spread", key="pair_name_input")
        st.sidebar.markdown("**Parámetros Pair Spread**")
        strategy_kwargs["z_entry"] = st.sidebar.number_input("Z-Score Entrada", 0.5, 5.0, 1.8, 0.1, key="pair_z_entry")
        strategy_kwargs["lookback"] = st.sidebar.number_input("Lookback Z-Score", 5, 120, 20, 1, key="pair_lookback")
        strategy_kwargs["z_exit"] = st.sidebar.number_input("Z-Score Salida", 0.0, 2.0, 0.0, 0.1, key="pair_z_exit")
        strategy_kwargs["z_stop"] = st.sidebar.number_input("Z-Score Stop", 1.0, 5.0, 3.2, 0.1, key="pair_z_stop")
    elif strategy_name == "Curve-Fitted Trap":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Curve-Fitted Trap", key="trap_name_input")
        st.sidebar.markdown("**Parámetros Curve-Fitted Trap**")
        strategy_kwargs["fast_ema"] = st.sidebar.number_input("EMA Rápida", 2, 30, 7, 1, key="trap_fast_ema")
        strategy_kwargs["rsi_thresh"] = st.sidebar.number_input("RSI Threshold", 30.0, 80.0, 53.0, 0.5, key="trap_rsi_thresh")
        strategy_kwargs["rsi_period"] = st.sidebar.number_input("RSI Period", 2, 20, 5, 1, key="trap_rsi_period")
    elif strategy_name == "Mean Reversion RSI(2) - Larry Connors (Long Only)":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Larry Connors RSI(2)", key="connors_name_input")
        st.sidebar.markdown("**Parámetros Larry Connors RSI(2)**")
        strategy_kwargs["rsi_threshold"] = st.sidebar.number_input("Umbral RSI(2) Sobreventa", 1.0, 30.0, 10.0, 1.0, key="connors_rsi_thresh")
        strategy_kwargs["rsi_period"] = st.sidebar.number_input("Periodo RSI(2)", 1, 10, 2, 1, key="connors_rsi_period")
        strategy_kwargs["sma_trend_period"] = st.sidebar.number_input("SMA Tendencia", 50, 300, 200, 1, key="connors_sma_trend")
        strategy_kwargs["sma_exit_period"] = st.sidebar.number_input("SMA Salida", 2, 20, 5, 1, key="connors_sma_exit")
    elif strategy_name == "Personalizada (Escribir regla)":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia Custom", value="Mi Estrategia Custom", key="custom_name_input")
        custom_rule_text = st.sidebar.text_area("Regla en Lenguaje Natural", value="Close > SMA(50)", key="custom_rule_input")
        strategy_kwargs["rule_text"] = custom_rule_text
        strategy_kwargs["custom_name"] = custom_strategy_name
        strategy_kwargs["rsi_thresh"] = st.sidebar.number_input("RSI Threshold Custom (0 = Desactivado)", min_value=0.0, max_value=50.0, value=0.0, step=1.0, key="custom_rsi_thresh")
        strategy_kwargs["rsi_period"] = st.sidebar.number_input("RSI Period Custom (0 = Desactivado)", min_value=0, max_value=30, value=14, step=1, key="custom_rsi_period")
        strategy_kwargs["sma_trend"] = st.sidebar.number_input("SMA Tendencia Custom (0 = Desactivado)", min_value=0, max_value=300, value=0, step=1, key="custom_sma_trend")
        strategy_kwargs["sma_exit"] = st.sidebar.number_input("SMA Salida Custom (0 = Desactivado)", min_value=0, max_value=50, value=0, step=1, key="custom_sma_exit")
    else:
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Random Walk Control", key="random_name_input")
        st.sidebar.markdown("**Parámetros Control Nulo**")
        strategy_kwargs["lookback"] = st.sidebar.number_input("Lookback Volatilidad", 5, 100, 20, 1, key="control_lookback")
        strategy_kwargs["band_threshold"] = st.sidebar.number_input("Band Threshold", 0.5, 5.0, 2.0, 0.1, key="control_band_thresh")
        strategy_kwargs["seed"] = st.sidebar.number_input("Seed", 1, 10000, 42, 1, key="control_seed")

# Gestión de estado para Re-Testeo y penalización de DSR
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
st.sidebar.subheader("🏛️ Selector de Bróker y Fricción")
broker_options = [
    "Binance Futures (Taker)",
    "IC Markets Raw",
    "Pepperstone Standard",
    "Interactive Brokers (US Equities)",
    "FTMO / Prop Firm CFD",
    "Topstep / Futuros CME",
    "Bybit Perps",
    "✍️ Otro (Escribir bróker)"
]
selected_broker = st.sidebar.selectbox("Bróker / Pasarela", broker_options, index=0)

broker_profiles = {
    "Binance Futures (Taker)": {"slip": 4.0, "comm": 4.0, "tail_mult": 2.5},
    "IC Markets Raw": {"slip": 1.0, "comm": 3.5, "tail_mult": 1.5},
    "Pepperstone Standard": {"slip": 8.0, "comm": 0.0, "tail_mult": 1.8},
    "Interactive Brokers (US Equities)": {"slip": 1.5, "comm": 1.0, "tail_mult": 1.3},
    "FTMO / Prop Firm CFD": {"slip": 5.0, "comm": 3.0, "tail_mult": 2.0},
    "Topstep / Futuros CME": {"slip": 1.0, "comm": 2.0, "tail_mult": 1.8},
    "Bybit Perps": {"slip": 5.0, "comm": 3.5, "tail_mult": 2.5},
}

if selected_broker == "✍️ Otro (Escribir bróker)":
    custom_broker_name = st.sidebar.text_input("Nombre Bróker Custom", value="MiBróker")
    broker_slip = st.sidebar.number_input("Slippage Base (bps)", 0.0, 100.0, 4.0, 0.5)
    broker_comm = st.sidebar.number_input("Comisión Base (bps)", 0.0, 100.0, 5.0, 0.5)
    broker_tail = st.sidebar.number_input("Multiplicador Cola Pesada", 1.0, 5.0, 2.0, 0.1)
    broker_display_name = custom_broker_name
else:
    prof = broker_profiles.get(selected_broker, {"slip": 3.0, "comm": 3.0, "tail_mult": 2.0})
    broker_slip = prof["slip"]
    broker_comm = prof["comm"]
    broker_tail = prof["tail_mult"]
    broker_display_name = selected_broker

st.sidebar.markdown("---")
st.sidebar.subheader("💰 Gestión de Capital y Riesgo")
account_capital = st.sidebar.number_input("Capital de Cuenta (USD)", min_value=1000.0, max_value=10000000.0, value=100000.0, step=1000.0)
risk_pct_trade = st.sidebar.slider("Riesgo por Operación (%)", 0.1, 5.0, 1.0, 0.1, help="Porcentaje de capital arriesgado por trade (Grossman & Zhou).")

st.sidebar.markdown("---")
st.sidebar.subheader("💸 Costos de Transacción (override)")
use_custom_costs = st.sidebar.checkbox("Usar costos personalizados", value=False)
if use_custom_costs:
    custom_slip = st.sidebar.number_input("Slippage (bps/lado)", 0.0, 100.0, 5.0, 0.5)
    custom_comm = st.sidebar.number_input("Comisión (bps/lado)", 0.0, 100.0, 10.0, 0.5)
else:
    custom_slip = None
    custom_comm = None

run_audit = st.sidebar.button("🚀 EJECUTAR AUDITORÍA INSTITUCIONAL", type="primary", use_container_width=True)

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

def process_csv_trades(data_input, broker_display_name, account_capital, broker_slip, broker_comm, broker_tail, rules_text):
    if isinstance(data_input, pd.DataFrame):
        df_clean = data_input.copy()
        df_clean.columns = [str(c).replace('<', '').replace('>', '').strip().lower() for c in df_clean.columns]
        cols_lower = list(df_clean.columns)
        
        has_ohlc = any(col in cols_lower for col in ["open", "high", "low", "close", "price"])
        pnl_cols = [c for c in cols_lower if any(x in c for x in ["pnl", "profit", "gain", "return", "net", "result"])]
        
        # PROHIBICIÓN ESTRICTA: NUNCA tomar precios crudos (velas OHLC) como PnL
        if has_ohlc and not pnl_cols:
            err_dict = "🔴 No Validada (Azar / Sin Edge)"
            rep_md = f"""# 🏛️ INFORME FORENSE INSTITUCIONAL - BLOQUEO DE PRECIOS CRUDOS (CSV)
**Bróker:** {broker_display_name} | **Dictamen:** {err_dict}

## 1. Resumen Ejecutivo y Veredicto del Semáforo
- **Veredicto:** 🔴 **No Validada (Azar / Sin Edge)** (Bloqueo por Precios Crudos)
- **Explicación:** Se ha detectado un archivo CSV que contiene datos de precios de mercado / velas OHLC en lugar de un **historial de operaciones cerradas** (Profit & Loss / PnL). Tomar precios de mercado como ganancias de trading genera falsos Profit Factors (como el falso PF 999.00).

## 2. Reglas Auditadas y Perfil de Fricción del Bróker
- **Reglas Declaradas:** {rules_text if rules_text and rules_text.strip() else "No especificadas."}
- **Fricción:** Comisión: {broker_comm} bps | Slippage: {broker_slip} bps.

## 3. Hoja de Ruta de Mejora (3 Acciones Concretas)
1. **Exportar Historial de Operaciones Cerradas:** Exporta desde TradingView Strategy Tester o MetaTrader 5 Report el CSV con la columna **Profit / PnL** de trades cerrados.
2. **Evitar Uso de Precios como Ganancias:** No utilices precios de mercado (Close/Open) como vector de rendimiento financiero.
3. **Re-Auditar:** Vuelve a cargar el CSV correcto en la Pestaña 2.
"""
            return {
                "success": False, "dictamen": err_dict, "n_trades": 0,
                "pf_orig": 0.0, "pf_stress": 0.0, "max_dd_s": 0.0, "best_bps": 0.0, "p_value": 1.0,
                "observed_sharpe": 0.0, "eq_orig": [account_capital], "eq_stress": [account_capital],
                "report_md": rep_md, "broker_display_name": broker_display_name
            }
        
        if pnl_cols:
            series_pnl = pd.to_numeric(df_clean[pnl_cols[0]], errors="coerce").dropna()
        else:
            num_cols = df_clean.select_dtypes(include=[np.number]).columns
            series_pnl = pd.to_numeric(df_clean[num_cols[-1]], errors="coerce").dropna() if len(num_cols) > 0 else pd.Series([], dtype=float)
    else:
        series_pnl = pd.Series(data_input).dropna()

    n_trades = len(series_pnl)
    if n_trades < 30:
        err_dict = "🔴 No Validada (Azar / Sin Edge)"
        rep_md = f"""# 🏛️ INFORME FORENSE INSTITUCIONAL - MUESTRA INSUFICIENTE (CSV)
**Bróker:** {broker_display_name} | **Trades:** {n_trades} | **Dictamen:** {err_dict}

## 1. Resumen Ejecutivo y Veredicto del Semáforo
- **Veredicto:** 🔴 **No Validada (Azar / Sin Edge)** (Muestra Insuficiente < 30 trades)
- **Explicación:** Se requieren al menos 30 trades independientes para significancia estadística.

## 2. Hoja de Ruta de Mejora
1. Extiende el periodo de backtest.
2. Acumula al menos 50-100 operaciones.
3. Re-audita el historial completo.
"""
        return {
            "success": False, "dictamen": err_dict, "n_trades": n_trades,
            "pf_orig": 0.0, "pf_stress": 0.0, "max_dd_s": 0.0, "best_bps": 0.0, "p_value": 1.0,
            "observed_sharpe": 0.0, "eq_orig": [account_capital], "eq_stress": [account_capital],
            "report_md": rep_md, "broker_display_name": broker_display_name
        }

    eq_orig = [account_capital]
    for p in series_pnl: eq_orig.append(eq_orig[-1] + float(p))
    wins_o = series_pnl[series_pnl > 0]
    loss_o = series_pnl[series_pnl < 0]
    
    # ELIMINAR FALSO PF 999.00: Cap at 99.99 if no losses
    if len(loss_o) == 0 or abs(loss_o.sum()) == 0:
        pf_orig = 99.99 if len(wins_o) > 0 else 0.0
    else:
        pf_orig = float(wins_o.sum()) / float(abs(loss_o.sum()))
    
    s_rate, c_rate, tail = broker_slip / 10000.0, broker_comm / 10000.0, broker_tail
    th_tail = np.percentile(series_pnl, 15) if len(series_pnl) > 10 else 0.0
    pnl_stress = [float(p) - (10000.0 * c_rate) - (10000.0 * s_rate * (tail if p < th_tail else 1.0)) for p in series_pnl]
    eq_stress = [account_capital]
    for p in pnl_stress: eq_stress.append(eq_stress[-1] + p)
    
    wins_s = np.array(pnl_stress)[np.array(pnl_stress) > 0]
    loss_s = np.array(pnl_stress)[np.array(pnl_stress) < 0]
    
    if len(loss_s) == 0 or abs(loss_s.sum()) == 0:
        pf_stress = 99.99 if len(wins_s) > 0 else 0.0
    else:
        pf_stress = float(wins_s.sum()) / float(abs(loss_s.sum()))
    
    arr_s = np.array(eq_stress)
    max_dd_s = abs(float(((arr_s - np.maximum.accumulate(arr_s)) / np.maximum.accumulate(arr_s) * 100.0).min())) if len(arr_s) > 0 else 0.0
    best_bps = (sum(series_pnl) / (len(series_pnl) * account_capital)) * 10000.0 if len(series_pnl) > 0 and account_capital > 0 else 0.0
    
    ev_orig = float(series_pnl.mean()) if len(series_pnl) > 0 else 0.0
    ev_stress = float(np.mean(pnl_stress)) if len(pnl_stress) > 0 else 0.0

    observed_sharpe = (np.mean(series_pnl) / np.std(series_pnl, ddof=1)) * np.sqrt(252) if np.std(series_pnl, ddof=1) > 0 else 0.0
    np.random.seed(42)
    perm_sharpes = []
    for _ in range(1000):
        shuffled = np.random.permutation(series_pnl)
        s_std = np.std(shuffled, ddof=1)
        perm_sharpes.append((np.mean(shuffled) / s_std) * np.sqrt(252) if s_std > 0 else 0.0)
    p_value = float(np.mean(np.array(perm_sharpes) >= observed_sharpe))
    
    # COHERENCIA ESTRICTA ENTRE SEMÁFORO Y TEST DEL MONO / BEST / PF
    if p_value >= 0.05 or pf_stress <= 1.0 or best_bps < 5.0:
        semaforo = "🔴 No Validada (Azar / Sin Edge)"
    elif best_bps >= 15.0:
        semaforo = "🟢 Robusto"
    else:
        semaforo = "🟡 Sensible a Costos"

    rules_doc = rules_text.strip() if rules_text and rules_text.strip() else "No especificadas."
    
    # Mensajes de interpretación extraídos fuera del f-string para evitar backslashes en expresiones
    msg_robusto = 'La estrategia demuestra un borde estadístico genuino ($p < 0.05$) y una sólida tolerancia a los costos de fricción del bróker ($BEST \\ge 15\\text{ bps}$).'
    msg_sensible = 'La estrategia demuestra un borde estadístico genuino ($p < 0.05$), aunque presenta sensibilidad moderada a los costos ($5 \\le BEST < 15\\text{ bps}$).'
    msg_no_valida = 'La estrategia NO supera los filtros de robustez institucional. Presenta un $p$-value del Test del Mono $\\ge 0.05$ (explicable por azar), un Profit Factor estresado $\\le 1.0$, o una tolerancia a fricciones insuficiente ($BEST < 5\\text{ bps}$). Operarla en vivo con dinero real conlleva alto riesgo de ruina por costos de bróker.'
    
    report_md = f"""# 🏛️ INFORME FORENSE INSTITUCIONAL DE HISTORIAL EXTERNO (CSV)

---

## 1. Resumen Ejecutivo y Veredicto del Semáforo
- **Bróker Auditado:** `{broker_display_name}`
- **Total de Operaciones Analizadas:** `{n_trades}`
- **Veredicto del Semáforo:** **{semaforo}**
- **Interpretación Pedagógica:** 
  {msg_robusto if best_bps >= 15.0 and p_value < 0.05 and pf_stress > 1.0 else (msg_sensible if 5.0 <= best_bps < 15.0 and p_value < 0.05 and pf_stress > 1.0 else msg_no_valida)}

---

## 2. Reglas Auditadas y Perfil de Fricción del Bróker
- **Reglas Declaradas de la Estrategia:** 
  > {rules_doc}
- **Parámetros de Fricción Aplicados:**
  - **Capital Inicial de Cuenta:** `${account_capital:,.2f}`
  - **Comisión Fija por Trade:** `{broker_comm:.1f} bps`
  - **Deslizamiento (Slippage Base):** `{broker_slip:.1f} bps`
  - **Multiplicador de Cola Pesada (Tail Risk):** `{broker_tail:.1f}x` (aplicado al percentil 15 de peor desempeño)

---

## 3. Tabla Comparativa de Degradación (Original vs. Estresada)

| Métrica Clave | Backtest Original | Backtest Estresado (Bróker Real) | Impacto / Degradación |
| :--- | :---: | :---: | :--- |
| **Profit Factor (PF)** | `{pf_orig:.2f}` | `{pf_stress:.2f}` | `{(pf_stress - pf_orig):+.2f}` |
| **Esperanza Matemática (EV / Trade)** | `${ev_orig:,.2f}` | `${ev_stress:,.2f}` | `{(ev_stress - ev_orig):+.2f}` |
| **Max Drawdown (Max DD)** | `0.00%` (Ideal) | `{max_dd_s:.2f}%` | `-` |
| **Tolerancia a Deslizamiento (BEST)** | - | `{best_bps:.2f} bps` | Margen de seguridad contra slippage |
| **Test del Mono (p-value, 1,000 sims)** | - | `{p_value:.5f}` | `{'Aceptado (Alpha Genuino)' if p_value < 0.05 else 'Rechazado (Azar)'}` |

---

## 4. Diagnóstico Forense: ¿Por qué falla o dónde está el riesgo?
- **Análisis de Frecuencia y Sobre-operación:** Con `{n_trades}` trades analizados, la estrategia {'mantiene una frecuencia adecuada' if n_trades >= 50 else 'muestra una muestra reducida que incrementa la varianza muestral'}.
- **Margen Bruto vs. Spread del Bróker:** {'El margen por operación supera holgadamente el costo combinado de comisión y deslizamiento.' if best_bps >= 15.0 else 'El margen bruto por operación es estrecho, lo que significa que el spread y las comisiones del bróker consumen una parte crítica de la ventaja matemática.'}
- **Dependencia de Rachas (Tail Risk):** La simulación de colas pesadas (`{broker_tail}x` en el peor 15% de trades) revela cómo el sistema soporta eventos de alta volatilidad o deslizamiento extremo en aperturas de sesión y noticias macroeconómicas.

---

## 5. Hoja de Ruta de Mejora (3 Acciones Concretas)
1. **Filtrado de Régimen de Mercado:** Incorporar un filtro de volatilidad o tendencia (ej. Exponente de Hurst $H > 0.55$ o SMA de 200 periodos) para evitar operar en mercados laterales o ruidosos donde las comisiones erosionan la ganancia.
2. **Optimización de la Relación Riesgo:Beneficio (R:R):** Ampliar el objetivo de Take Profit o ajustar el Stop Loss dinámico para elevar la esperanza matemática por trade por encima de los costos de fricción de `{broker_comm + broker_slip:.1f} bps`.
3. **Reducción de Frecuencia Operativa:** Eliminar las entradas marginales de menor convicción para disminuir la exposición acumulada a comisiones de bróker, priorizando calidad sobre cantidad de operaciones.

---
*Generado por QuantLab Institutional Forensic Engine - 2026*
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


tab1, tab2 = st.tabs(["🔬 Laboratorio de Reglas y Backtest", "📂 Auditar CSV Externo (TradingView / MT5)"])

with tab1:
    st.title("🧪 QuantLab Institutional – Probador de Estrategias No-Code")
    st.caption("Auditoría forense con Deflated Sharpe Ratio, Test del Mono, Análisis de Régimen (Hurst/OU) y Generador Fase 4.")

    with st.expander("📘 Guía Rápida: Cómo Auditar tu Estrategia Paso a Paso", expanded=False):
        st.markdown(r"""
        ### 🎛️ Cómo Rellenar la Barra Lateral Paso a Paso (Si es tu Primera Vez)

        Si nunca has usado una herramienta de auditoría cuantitativa, sigue esta guía rápida para saber **qué tocar y qué dejar intacto**:

        * **1. 🧪 Configuración de Auditoría (Mercado y Temporalidad):**
          * **Clase de Activo y Símbolo:** Elige el mercado (*Criptomonedas, Índices, Acciones, Forex*) y el activo que operas (ej. `BTC-USD`, `EURUSD=X`, `QQQ`).
          * **Temporalidad:** Usa **`1D` (Diario)** o **`1H` / `4H`** para análisis directo desde internet. *Nota importante:* Si operas en **5 minutos (`5m`) o 1 minuto (`1m`)**, los servidores gratuitos limitan el historial intradía; en ese caso, exporta tu archivo desde TradingView o MetaTrader 5 y súbelo en la segunda pestaña (**`📂 Auditar CSV Externo`**).
          * **Tramo In-Sample (`>= 3 años`) y Bóveda OOS Sellada (`>= 2 años`):** Tú eliges cuánto historial usar respetando siempre esos mínimos de seguridad (por defecto `3.5` años para entrenar/ajustar y `2.0` años sellados en bóveda ciega).

        * **2. 📊 Deflated Sharpe Ratio (Qué dejar intacto):**
          * **Nº de ensayos (`N`):** Si es la **primera vez** que pruebas esta idea, cámbialo a **`1`** (o déjalo en `5`). Solo súbelo a `20` o `50` si ya estuviste probando muchas variantes antes.
          * **Tasa libre de riesgo anual (`0,0000`) y Factor de anualización:** **¡Déjalos intactos!** El sistema los ajusta automáticamente (`365` para Cripto y `252` para Bolsa/Forex).

        * **3. 🧠 Estrategia a Auditar (Cómo Escribir tu Regla Manual):**
          * En **Estrategia a auditar**, selecciona **`Regla Personalizada (No-Code / Lenguaje Natural)`** (o `Custom Rule`) para escribir tu propia estrategia en español sin saber programar.
          * **¿Cómo dejar un parámetro desactivado o en `0`?** Si tu estrategia **no usa** Stop Loss fijo, Take Profit fijo o límite de tiempo, pon **`0`** en ese campo y el motor usará únicamente tu regla de salida en el gráfico.

        * **4. 🏛️ Selector de Bróker, Capital y 💸 Costos:**
          * **Bróker / Pasarela:** Elige el más parecido al tuyo para que el sistema descuente automáticamente las comisiones y el spread reales.
          * **Capital y Riesgo por Operación:** Por defecto viene en `$100,000` y `1.00%` de riesgo por operación (estándar de cuentas de fondeo). Puedes ajustarlo a tu cuenta real.
          * **💸 Costos de Transacción (override):** **Déjalo desmarcado** a menos que conozcas exactamente cuánto pagas en comisiones por lote y quieras escribirlo tú mismo.

        ---

        ### 📘 Guía Rápida: Cómo Auditar tu Estrategia Paso a Paso

        1. **Cómo Elegir Activo y Clase de Activo:**
           - En el panel lateral, selecciona la clase de activo (*Criptomonedas, Índices Bursátiles, Acciones / ETFs, Commodities, Forex*) y el símbolo o ticker (o ingresa un símbolo manual). Esto asegura una ingesta de datos limpios y la correcta aplicación de fricciones.

        2. **Qué Significa el Número de Ensayos (`n_trials`) para Evitar Data Mining:**
           - El parámetro `n_trials` ($N$) indica cuántas configuraciones o backtests probaste antes de decidir la estrategia. Cuanto mayor es $N$, mayor es la probabilidad de sobreajuste (*overfitting*). El **Deflated Sharpe Ratio (DSR)** penaliza automáticamente el Sharpe observado para descontar la suerte estadística.

        3. **Cómo Leer el Semáforo DSR, Test del Mono y Exponente de Hurst:**
           - **Semáforo DSR:** 🟢 Aprobada (rendimiento genuino), 🟡 Marginal (precaución) o 🔴 Descartada (explicable por azar).
           - **Test del Mono (White's Reality Check):** Evalúa si la estrategia supera a 1,000 permutaciones aleatorias (p-value < 0.05).
           - **Exponente de Hurst ($H$):** Mide la estructura fractal del activo (tendencial $H > 0.55$, reversión a la media $H < 0.45$, o ruido $H \approx 0.50$).
           - **WFER (Walk-Forward Efficiency Ratio):** Mide si la ventaja estadística se mantiene fuera de muestra (se exige >= 50%).
           - **CPCV (Combinatorial Purged Cross-Validation):** Valida la consistencia en múltiples particiones cruzadas sin filtración de datos futuros (look-ahead bias).

        4. **Cómo Usar el Re-Testeo y Descargar el Código Pine Script / Manual:**
           - Utiliza el **Diagnóstico de Rescate y Re-Testeo** para aplicar ajustes guiados anti-overfitting y re-evaluar con penalización de ensayos.
           - Si la estrategia supera los filtros (🟢 o 🟡), genera y descarga la **Ficha Técnica Operativa (.md)** y el **Código Pine Script v5 (.pine)** para TradingView.

        0. **🧭 Protocolo Anti-Overfitting en 3 Intentos + Radiografía Neutral del Activo (AED In-Sample):**
           - **Intento 1 (Sin Fricción):** Escribe tu regla y ejecútala directamente sobre el tramo *In-Sample* (`>= 3 años`), mientras la **Bóveda OOS (`>= 2 años`)** permanece sellada con firma SHA-256.
           - **Si el Intento 1 Falla (Intentos 2 y 3):** Abre el desplegable **Radiografía Neutral del Activo (AED In-Sample)**. Mide la física pura del precio (*Hurst*, autocorrelación a 1, 5 y 20 barras, volatilidad) sin sesgar con indicadores previos y te entrega un **Catálogo Acotado de Hipótesis Plausibles** para reescribir tus reglas en *In-Sample*.
           - **Límite de 3 Intentos:** Tienes hasta **3 intentos** en *In-Sample* para validar una mejora real; si tras 3 intentos no aprueba los filtros forenses, el sistema te recomienda cambiar de línea de estrategia o de activo para evitar minería de datos (*data snooping*).

        5. **📂 Cómo Usar la Auditoría de CSV Externo y Leer la Métrica BEST:**
           - **Qué puedes esperar:** Sube 1 o varios CSVs (hasta 200 MB, tanto de operaciones cerradas de TradingView/MT5 como de velas OHLCV con reglas escritas) y pulsa el botón manual de inicio.
           - **Qué significa BEST (Break-Even Slippage Tolerance):** Los *basis points* (bps) máximos de deslizamiento y spread extra que soporta la estrategia antes de que su esperanza matemática caiga a cero (🟢 > 15 bps robusto, 🟡 5–15 bps sensible, 🔴 < 5 bps frágil).
        """)

    if not run_audit:
        st.info("Configure los parámetros en la barra lateral y pulse **EJECUTAR AUDITORÍA INSTITUCIONAL**.")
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
                    st.error(f"❌ Error en ingesta de datos: {e}")
                    st.stop()

            with st.expander("📋 Ficha de Trazabilidad de Datos", expanded=True):
                ingestion.print_banner()
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Proveedor", ingestion.provider_used)
                col2.metric("Velas cerradas", f"{ingestion.rows:,}")
                col3.metric("Rango temporal", f"{ingestion.span_years:.2f} años")
                col4.metric("≥ 5 años", "✅ VERIFICADO" if ingestion.is_min_span_valid else "⚠️ INSUFICIENTE")
                st.caption(f"UTC: {ingestion.start_utc} → {ingestion.end_utc} | Costos: {ingestion.commission_bps:.1f} bps comm + {ingestion.slippage_bps:.1f} bps slip")

            # --- LABORATORIO CIENTIFICO INTEGRADO (AED CON FUNDAMENTO ACADEMICO PROPIO + 1 REINTENTO FUNDAMENTADO) ---
            if "intentos_is_por_activo" not in st.session_state:
                st.session_state["intentos_is_por_activo"] = {}
            clave_activo = f"{symbol}_{timeframe}"
            if run_audit:
                st.session_state["intentos_is_por_activo"][clave_activo] = st.session_state["intentos_is_por_activo"].get(clave_activo, 0) + 1
            intento_actual = st.session_state["intentos_is_por_activo"].get(clave_activo, 1)

            oos_yr_val = oos_years_cfg if "oos_years_cfg" in locals() else 2.0
            boveda_info = particionar_boveda_oos(df, ratio_is=0.70, oos_years=oos_yr_val)
            aed_res = ejecutar_aed_insample(boveda_info["df_is"], asset_class=asset_class)
            la_res = auditar_lookahead_recursivo(boveda_info["df_is"])
            zr_res = evaluar_zonas_robustas(boveda_info["df_is"], friction_bps=_resolve_friction_bps(asset_class))

            if intento_actual > 2:
                st.error(
                    f"🛑 **Protocolo Anti-Data Mining (Reintento Fundamentado Agotado en `{symbol}`):** "
                    "Ya realizaste tu prueba inicial y 1 reintento guiado por fundamento económico sobre el tramo In-Sample. "
                    "Seguir ajustando reglas sobre los mismos datos inflaría artificialmente los resultados (McLean & Pontiff, 2016). "
                    "**Recomendación:** Cambia de activo o de familia de estrategia antes de abrir la Bóveda OOS."
                )
            elif intento_actual == 2:
                st.warning(f"🧭 **Reintento Fundamentado Único (Prueba 2 de 2) en `{symbol}`:** Esta es tu única oportunidad guiada para validar la hipótesis económica antes de decidir si avanzas a la Bóveda OOS o cambias de activo.")
            else:
                st.info(f"🧭 **Prueba Inicial en In-Sample (1 de 2) en `{symbol}`:** Si tu regla inicial falla, dispondrás de **1 reintento fundamentado** basado en la física medida del activo (Bóveda OOS de `{oos_yr_val:.1f}` años sellada).")

            with st.expander("🔭 Radiografía del Activo (AED In-Sample) & Ficha de Fundamento Económico", expanded=True):
                st.caption("Diagnóstico objetivo sobre el tramo In-Sample vinculado a literatura académica por clase de activo, manteniendo sellada la Bóveda OOS.")
                b1, b2, b3, b4 = st.columns(4)
                b1.metric("Tramo In-Sample", f"{boveda_info['barras_is']} barras", f"Hasta {boveda_info['fecha_corte']}")
                b2.metric("Bóveda OOS Sellada", f"{boveda_info['barras_oos']} barras", "🔒 Sellada" if not st.session_state.get("boveda_oos_abierta") else "🔓 Abierta")
                b3.metric("Anti Look-Ahead", "OK (0 sesgos)" if la_res["aprobado"] else "ALERTA", f"{la_res['cortes']} cortes")
                b4.metric("Meseta Paramétrica", f"{zr_res['pct_rentable']}% vecinos", "Sólida" if zr_res["es_meseta"] else "Sensible")

                if aed_res.get("valido"):
                    st.markdown(aed_res["dinamica_observada"])
                    fa = aed_res["ficha_academica"]
                    st.markdown(f"""
                    #### 📑 Ficha de Fundamento Económico ({fa['clase_detectada']})
                    - **1. Hipótesis Económica:** {fa['hipotesis_economica']}
                    - **2. Fundamento:** {fa['fundamento']} *(Ref: {fa['referencia']})*
                    - **3. Persistencia del Fundamento:** {fa['persistencia']}
                    - **4. Condición de Apagado:** {fa['condicion_apagado']}
                    - **🧭 Guía para tu Reintento Único:** {fa['guia_modelado']}
                    """)

                sub_aed, sub_zr, sub_oos = st.tabs([
                    "📊 Física del Precio (AED Neutral IS)",
                    "🏔️ Rejilla de Zonas Robustas",
                    "🔐 Bóveda Out-of-Sample (Ciega)"
                ])

                with sub_aed:
                    if aed_res.get("valido"):
                        m1, m2, m3, m4 = st.columns(4)
                        m1.metric("Hurst In-Sample", f"{aed_res['hurst_is']}")
                        m2.metric("Autocorrelación 1d", f"{aed_res['autocorr_1']}")
                        m3.metric("Autocorrelación 5d", f"{aed_res['autocorr_5']}")
                        m4.metric("Volatilidad Anual", f"{aed_res['volatilidad_anual_pct']}%")
                        st.dataframe(aed_res["tabla_horizontes"], use_container_width=True)

                with sub_zr:
                    st.markdown(f"**Estabilidad Paramétrica:** {zr_res['veredicto']} (PF medio vecinos: `{zr_res['pf_medio']}`)")
                    st.dataframe(zr_res["tabla"], use_container_width=True, height=200)

                with sub_oos:
                    if not st.session_state.get("boveda_oos_abierta", False):
                        st.warning(f"🔒 Bóveda OOS sellada (SHA-256: `{boveda_info['hash_oos'][:16]}...`). Verifica primero tu regla en In-Sample (prueba inicial o reintento fundamentado) antes de abrir los datos ciegos.")
                        if st.button("🔓 Autorizar Apertura de Bóveda Out-of-Sample", key="btn_abrir_oos_tab1"):
                            st.session_state["boveda_oos_abierta"] = True
                            st.rerun()
                    else:
                        st.success("🔓 Bóveda Out-of-Sample abierta bajo autorización explícita del usuario.")
                        oos_aed = ejecutar_aed_insample(boveda_info["df_oos"], asset_class=asset_class)
                        if oos_aed.get("valido"):
                            oa1, oa2, oa3 = st.columns(3)
                            oa1.metric("Barras Ciegas OOS", f"{oos_aed['barras_is']}")
                            oa2.metric("Hurst OOS", f"{oos_aed['hurst_is']}")
                            oa3.metric("Volatilidad Anual OOS", f"{oos_aed['volatilidad_anual_pct']}%")
from datetime import datetime, timezone
import csv
#!/usr/bin/env python3
"""
app_probador.py - Interfaz No-Code Streamlit para Auditoría Cuantitativa Institucional
Probador de Estrategias con Deflated Sharpe Ratio (DSR), Test del Mono, Análisis de Régimen y Generador Fase 4.
Ejecución: streamlit run app_probador.py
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
            if "indice" in v or "índice" in v or "index" in v:
                return 3.0
    return 5.0

# Añadir src/python_modules al path para importaciones internas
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
from scientific_protocol import (
    particionar_boveda_oos,
    ejecutar_aed_insample,
    obtener_ficha_fundamento,
    auditar_lookahead_recursivo,
    evaluar_zonas_robustas,
    generar_paquete_mql5_real,
)

def generate_forensic_report_md(audit_data: dict, dsr_data: dict, monkey_data: dict, hurst_data: dict, strategy_name: str, symbol: str, broker_name: str, best_val: float = None) -> str:
    verdict = dsr_data.get("verdict", "DESCARTADA")
    sharpe = audit_data.get("sharpe_net", dsr_data.get("observed_sharpe", 0.0))
    pf = audit_data.get("profit_factor", 1.0)
    p_val = monkey_data.get("p_value", 1.0)
    hurst = hurst_data.get("hurst_exponent", 0.5)
    regime = hurst_data.get("regime", "N/A")
    
    report = f"""# INFORME FORENSE DE AUDITORÍA CUANTITATIVA
**Estrategia:** {strategy_name}  
**Activo / Símbolo:** {symbol}  
**Bróker / Pasarela:** {broker_name}  
**Dictamen Institucional:** {verdict}  

---

## 1. RESUMEN EJECUTIVO Y DIAGNÓSTICO
El presente informe detalla la evaluación forense de la estrategia bajo los estándares cuantitativos institucionales (Deflated Sharpe Ratio, Test del Mono de White, Análisis Fractal de Hurst y Pruebas de Estrés por Fricción).

- **Sharpe Neto Anualizado:** `{sharpe:.2f}`
- **Profit Factor:** `{pf:.2f}`
- **Probabilidad Genuina (DSR):** `{dsr_data.get('prob_genuine', 0):.2%}`
- **p-value (Test del Mono):** `{p_val:.5f}` ({'Alpha Validado' if monkey_data.get('alpha_validated') else 'No Validado / Azar'})
- **Exponente de Hurst (H):** `{hurst:.3f}` ({regime})
"""
    if best_val is not None:
        report += f"- **Métrica BEST (Break-Even Slippage Tolerance):** `{best_val:.2f} bps`\n"

    report += f"""
---

## 2. ANÁLISIS DE POR QUÉ PASÓ O FALLÓ LOS FILTROS
1. **Minería de Datos y Deflated Sharpe Ratio (DSR):** Con N = {dsr_data.get('n_trials', 20)} ensayos probados, el Sharpe deflactado de `{dsr_data.get('deflated_sharpe', 0):.2f}` {'confirma solidez estadística' if '🟢' in verdict or '🟡' in verdict else 'revela sobreajuste estocástico o Sharpe espurio'}.
2. **Prueba de Realidad (Test del Mono):** El p-value de `{p_val:.4f}` indica que el rendimiento {'supera estadísticamente' if monkey_data.get('alpha_validated') else 'no logra distinguirse de'} un proceso de paseo aleatorio con 1,000 permutaciones bootstrap.
3. **Alineación de Régimen Fractal:** El activo muestra un régimen de `{regime}` (Hurst = `{hurst:.3f}`). {'La estrategia está correctamente alineada con la persistencia/antipersistencia del subyacente' if ('Trend' in strategy_name and hurst > 0.55) or ('Reversion' in strategy_name and hurst < 0.45) else 'Se detecta un desfase entre la hipótesis operativa de la estrategia y la estructura fractal real del activo'}.

---

## 3. RECOMENDACIONES CONCRETAS DE AJUSTE
- **Fricciones y Slippage:** Validar que el deslizamiento real operado en `{broker_name}` no exceda el umbral crítico de tolerancia.
- **Gestión de Riesgo:** Mantener estrictamente el riesgo por operación en `1.0%` del capital y activar los circuit breakers de drawdown según Grossman & Zhou.
- **Recalibración de Parámetros:** Si el dictamen fue desfavorable, evite la optimización ciega y re-evalúe la tesis de ventaja estadística con ventanas de prueba fuera de muestra (WFA >= 50%).

---
## 4. FICHA DE FUNDAMENTO ECONÓMICO Y PERSISTENCIA
- **1. Hipótesis Económica:** Captura de ineficiencia estructural validada bajo penalización de ensayos (DSR) y permutaciones aleatorias (Test del Mono).
- **2. Fundamento:** Respaldada por la dinámica fractal medida en el subyacente (Exponente de Hurst) y literatura empírica de microestructura/momentum.
- **3. Persistencia del Fundamento:** Protegida por la disciplina de ejecución en rachas adversas, control de drawdowns (Grossman & Zhou) y tolerancia real de comisiones (BEST).
- **4. Condición de Apagado:** Suspender la operativa si el deslizamiento real excede el umbral BEST o si el activo pierde su régimen estructural en ventanas fuera de muestra.

---
*Generado por QuantLab Institutional Audit Engine - 2026*
"""
    return report.strip()

st.set_page_config(
    page_title="QuantLab Institutional - Probador de Estrategias",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- SISTEMA DE ACCESO POR ROLES, GOOGLE OAUTH Y REGISTRO CON CORREO ---
def get_secret_password(key: str, default: str) -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    if key in os.environ:
        return str(os.environ[key])
    return default

def _registrar_usuario_lead(nombre: str, email: str, metodo: str) -> None:
    try:
        data_dir = PROJECT_ROOT / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        csv_path = data_dir / "usuarios_registrados.csv"
        existe = csv_path.exists()
        ya_registrado = False
        if existe:
            contenido = csv_path.read_text(encoding="utf-8")
            if email.lower() in contenido.lower():
                ya_registrado = True
        if not ya_registrado:
            with open(csv_path, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if not existe:
                    writer.writerow(["fecha_utc", "nombre", "email", "metodo_acceso", "estado_trial"])
                writer.writerow([datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), nombre.strip(), email.strip().lower(), metodo, "Trial 7 Dias"])
    except Exception:
        pass

ADMIN_PWD = get_secret_password("ADMIN_PASSWORD", "ADMIN2026")
CLIENT_PWD = get_secret_password("CLIENT_PASSWORD", "QUANT2026")
TRIAL_PWD = get_secret_password("TRIAL_PASSWORD", "BETA7DIAS")

if "rol" not in st.session_state:
    st.session_state["rol"] = None
if "user_email" not in st.session_state:
    st.session_state["user_email"] = ""
if "user_name" not in st.session_state:
    st.session_state["user_name"] = ""
if "cookies_aceptadas" not in st.session_state:
    st.session_state["cookies_aceptadas"] = False

# Verificar si el usuario inicio sesion via Google OAuth nativo (st.login)
try:
    if hasattr(st, "user") and getattr(st.user, "is_logged_in", False):
        g_email = getattr(st.user, "email", "")
        g_name = getattr(st.user, "name", "Trader Google")
        if g_email and st.session_state["rol"] is None:
            st.session_state["rol"] = "trial"
            st.session_state["user_email"] = g_email
            st.session_state["user_name"] = g_name
            _registrar_usuario_lead(g_name, g_email, "Google OAuth")
except Exception:
    pass

if st.session_state["rol"] is None:
    st.title("🛡️ Edge-Validator | Laboratorio Cuantitativo")
    st.markdown("Valida tus estrategias contra datos reales y comisiones antes de arriesgar un solo dólar en tu cuenta real.")

    # Aviso de Cookies Tecnicas
    if not st.session_state["cookies_aceptadas"]:
        c_ck1, c_ck2 = st.columns([4, 1])
        c_ck1.info("🍪 **Aviso de Cookies y Privacidad:** Utilizamos cookies técnicas estrictamente necesarias para mantener tu sesión activa y gestionar tu pase de prueba gratuita de 7 días.")
        if c_ck2.button("Aceptar Cookies", use_container_width=True):
            st.session_state["cookies_aceptadas"] = True
            st.rerun()

    tab_reg, tab_google, tab_key = st.tabs([
        "✉️ Prueba Gratis 7 Días (Con Correo)",
        "🔵 Continuar con Google",
        "🔑 Acceso con Clave Directa"
    ])

    with tab_reg:
        st.markdown("#### Crea tu acceso gratuito por 7 días")
        with st.form("register_email_form"):
            reg_name = st.text_input("Tu Nombre o Alias de Trader", placeholder="Ej. Carlos M.")
            reg_email = st.text_input("Tu Correo Electrónico (para activar tu pase y soporte)", placeholder="tu.correo@ejemplo.com")
            acepta_legal = st.checkbox("Acepto los Términos de Uso, la Política de Privacidad y el Descargo de Riesgo del software.", value=True)
            submit_reg = st.form_submit_button("Activar Prueba Gratuita de 7 Días", type="primary", use_container_width=True)

            if submit_reg:
                if not reg_email or "@" not in reg_email or "." not in reg_email:
                    st.error("❌ Por favor, ingresa un correo electrónico válido.")
                elif not acepta_legal:
                    st.error("❌ Debes aceptar los Términos de Uso y la Política de Privacidad para continuar.")
                else:
                    nombre_final = reg_name.strip() or reg_email.split("@")[0]
                    st.session_state["rol"] = "trial"
                    st.session_state["user_email"] = reg_email.strip().lower()
                    st.session_state["user_name"] = nombre_final
                    st.session_state["cookies_aceptadas"] = True
                    _registrar_usuario_lead(nombre_final, reg_email, "Registro Correo")
                    st.success(f"✅ ¡Bienvenido, {nombre_final}! Pase de prueba de 7 días activado.")
                    st.rerun()

    with tab_google:
        st.markdown("#### Acceso rápido con tu cuenta de Google")
        st.caption("Al continuar con Google, autorizas el uso de tu nombre y correo electrónico exclusivamente para gestionar tu acceso y seguimiento técnico.")
        if hasattr(st, "login"):
            if st.button("🔵 Iniciar Sesión con Google", type="primary", use_container_width=True):
                try:
                    st.login("google")
                except Exception as err:
                    st.error(f"Detalle técnico OAuth: {err}")
        else:
            st.info("ℹ️ Usa la pestaña **Prueba Gratis 7 Días (Con Correo)** para ingresar de inmediato.")

    with tab_key:
        st.markdown("#### Ingreso con Clave de Administrador, Cliente o Pase Beta")
        with st.form("login_form"):
            pwd_input = st.text_input("Contraseña de Acceso", type="password")
            submit_login = st.form_submit_button("Ingresar", type="primary", use_container_width=True)

            if submit_login:
                if pwd_input == ADMIN_PWD:
                    st.session_state["rol"] = "admin"
                    st.session_state["user_name"] = "Administrador"
                    st.rerun()
                elif pwd_input == CLIENT_PWD:
                    st.session_state["rol"] = "cliente"
                    st.session_state["user_name"] = "Cliente Pro"
                    st.rerun()
                elif pwd_input == TRIAL_PWD:
                    st.session_state["rol"] = "trial"
                    st.session_state["user_name"] = "Invitado Beta"
                    st.rerun()
                else:
                    st.error("❌ Contraseña incorrecta. Verifique sus credenciales.")

    st.markdown("---")
    with st.expander("⚖️ Términos de Uso, Política de Privacidad, Cookies y Descargo de Riesgo", expanded=False):
        st.markdown("""
        - **Naturaleza del Software:** Edge-Validator es una herramienta tecnológica de simulación histórica y análisis estadístico. **No constituye asesoría financiera, recomendación de inversión ni gestión de capital.**
        - **Descargo de Riesgo:** Operar en mercados financieros (Forex, Criptomonedas, Índices, Futuros y Acciones) conlleva un alto nivel de riesgo. Los resultados obtenidos en simulaciones históricas o fuera de muestra no garantizan rendimientos futuros.
        - **Privacidad y Cookies:** Solo recopilamos tu nombre y correo electrónico para gestionar tu licencia o período de prueba de 7 días y enviarte soporte técnico relacionado con la herramienta. No vendemos ni cedemos tus datos a terceros. Puedes solicitar la eliminación de tu correo en cualquier momento.
        """)
    st.stop()

# Ocultar barra tecnica si es cliente o trial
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

# Mostrar rol activo, correo y boton de cerrar sesion en el sidebar
st.sidebar.markdown("---")
st.sidebar.caption(f"👤 Usuario: **{st.session_state.get('user_name') or st.session_state['rol'].upper()}**")
if st.session_state.get("user_email"):
    st.sidebar.caption(f"✉️ `{st.session_state['user_email']}`")
if st.session_state["rol"] == "trial":
    st.sidebar.caption("🎟️ Pase de Prueba Gratuita (7 días)")

# Panel exclusivo de Administrador para descargar los correos registrados
if st.session_state["rol"] == "admin":
    csv_leads = PROJECT_ROOT / "data" / "usuarios_registrados.csv"
    if csv_leads.exists():
        st.sidebar.download_button(
            "📥 Descargar Correos Registrados (.csv)",
            csv_leads.read_text(encoding="utf-8"),
            file_name="usuarios_edge_validator.csv",
            mime="text/csv",
            use_container_width=True
        )

if st.sidebar.button("🚪 Cerrar Sesión", use_container_width=True, key="btn_cerrar_sesion_auto_2"):
    st.session_state["rol"] = None
    st.session_state["user_email"] = ""
    st.session_state["user_name"] = ""
    try:
        if hasattr(st, "logout") and hasattr(st, "user") and getattr(st.user, "is_logged_in", False):
            st.logout()
    except Exception:
        pass
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.title("🧪 Configuración de Auditoría")

asset_class_selection = st.sidebar.selectbox(
    "Clase de Activo",
    [
        "Criptomonedas",
        "Índices Bursátiles",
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
    help="Frecuencia de las velas (UTC). Criptomonedas 24/7 usa 365 días/año; el resto 252."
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
    "CL=F (Petróleo WTI)",
    "EURUSD=X (EUR/USD Forex)",
    "✍️ Otro (Escribir ticker manual)",
]

selected_ticker_option = st.sidebar.selectbox(
    "Símbolo / Ticker",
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
    raw_symbol_input = st.sidebar.text_input("Escribe el Símbolo / Ticker manual", value="SPY", help="Ej. AAPL, EURUSD=X, NAS100, XAUUSD, BTC-USD")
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

is_years_cfg = st.sidebar.slider("Tramo In-Sample (mín. 3 años)", 3.0, 8.0, 3.5, 0.5)
oos_years_cfg = st.sidebar.slider("Bóveda Out-of-Sample Sellada (mín. 2 años)", 2.0, 5.0, 2.0, 0.5)
years = round(is_years_cfg + oos_years_cfg, 1)
min_years = st.sidebar.slider("Mínimo años totales requeridos", 5.0, 8.0, 5.0, 0.5)
strict_min = st.sidebar.checkbox("Exigir mínimo estricto (IS >= 3a + OOS >= 2a)", value=True)

st.sidebar.markdown("---")
st.sidebar.subheader("📊 Deflated Sharpe Ratio")
n_trials = st.sidebar.number_input("Nº de ensayos / backtests (N)", min_value=1, max_value=500, value=20, step=1,
    help="Número de configuraciones probadas durante la búsqueda del mejor parámetro. Penaliza el Sharpe observado.")
risk_free = st.sidebar.number_input("Tasa libre de riesgo anual", min_value=0.0, max_value=0.2, value=0.0, step=0.005, format="%.4f")
annualization_default = 365.0 if asset_class_selection == "Criptomonedas" else 252.0
annualization = st.sidebar.number_input("Factor de anualización", min_value=50.0, max_value=10000.0, value=annualization_default, step=1.0,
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
        st.sidebar.markdown("**Parámetros Macro Trend**")
        strategy_kwargs["threshold"] = st.sidebar.number_input("Threshold Impulso 3D (ATR)", 0.1, 5.0, 1.0, 0.1, key="macro_threshold")
        strategy_kwargs["sma_trend_period"] = st.sidebar.number_input("SMA Tendencia (barras)", 10, 200, 50, 1, key="macro_sma_trend")
        strategy_kwargs["sma_exit_period"] = st.sidebar.number_input("SMA Salida (barras)", 2, 30, 5, 1, key="macro_sma_exit")
        strategy_kwargs["hard_stop_atr_mult"] = st.sidebar.number_input("Hard Stop ATR mult", 0.5, 5.0, 2.5, 0.1, key="macro_hard_stop")
    elif strategy_name == "Cointegrated Pair Spread":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Cointegrated Pair Spread", key="pair_name_input")
        st.sidebar.markdown("**Parámetros Pair Spread**")
        strategy_kwargs["z_entry"] = st.sidebar.number_input("Z-Score Entrada", 0.5, 5.0, 1.8, 0.1, key="pair_z_entry")
        strategy_kwargs["lookback"] = st.sidebar.number_input("Lookback Z-Score", 5, 120, 20, 1, key="pair_lookback")
        strategy_kwargs["z_exit"] = st.sidebar.number_input("Z-Score Salida", 0.0, 2.0, 0.0, 0.1, key="pair_z_exit")
        strategy_kwargs["z_stop"] = st.sidebar.number_input("Z-Score Stop", 1.0, 5.0, 3.2, 0.1, key="pair_z_stop")
    elif strategy_name == "Curve-Fitted Trap":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Curve-Fitted Trap", key="trap_name_input")
        st.sidebar.markdown("**Parámetros Curve-Fitted Trap**")
        strategy_kwargs["fast_ema"] = st.sidebar.number_input("EMA Rápida", 2, 30, 7, 1, key="trap_fast_ema")
        strategy_kwargs["rsi_thresh"] = st.sidebar.number_input("RSI Threshold", 30.0, 80.0, 53.0, 0.5, key="trap_rsi_thresh")
        strategy_kwargs["rsi_period"] = st.sidebar.number_input("RSI Period", 2, 20, 5, 1, key="trap_rsi_period")
    elif strategy_name == "Mean Reversion RSI(2) - Larry Connors (Long Only)":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Larry Connors RSI(2)", key="connors_name_input")
        st.sidebar.markdown("**Parámetros Larry Connors RSI(2)**")
        strategy_kwargs["rsi_threshold"] = st.sidebar.number_input("Umbral RSI(2) Sobreventa", 1.0, 30.0, 10.0, 1.0, key="connors_rsi_thresh")
        strategy_kwargs["rsi_period"] = st.sidebar.number_input("Periodo RSI(2)", 1, 10, 2, 1, key="connors_rsi_period")
        strategy_kwargs["sma_trend_period"] = st.sidebar.number_input("SMA Tendencia", 50, 300, 200, 1, key="connors_sma_trend")
        strategy_kwargs["sma_exit_period"] = st.sidebar.number_input("SMA Salida", 2, 20, 5, 1, key="connors_sma_exit")
    elif strategy_name == "Personalizada (Escribir regla)":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia Custom", value="Mi Estrategia Custom", key="custom_name_input")
        custom_rule_text = st.sidebar.text_area("Regla en Lenguaje Natural", value="Close > SMA(50)", key="custom_rule_input")
        strategy_kwargs["rule_text"] = custom_rule_text
        strategy_kwargs["custom_name"] = custom_strategy_name
        strategy_kwargs["rsi_thresh"] = st.sidebar.number_input("RSI Threshold Custom (0 = Desactivado)", min_value=0.0, max_value=50.0, value=0.0, step=1.0, key="custom_rsi_thresh")
        strategy_kwargs["rsi_period"] = st.sidebar.number_input("RSI Period Custom (0 = Desactivado)", min_value=0, max_value=30, value=14, step=1, key="custom_rsi_period")
        strategy_kwargs["sma_trend"] = st.sidebar.number_input("SMA Tendencia Custom (0 = Desactivado)", min_value=0, max_value=300, value=0, step=1, key="custom_sma_trend")
        strategy_kwargs["sma_exit"] = st.sidebar.number_input("SMA Salida Custom (0 = Desactivado)", min_value=0, max_value=50, value=0, step=1, key="custom_sma_exit")
    else:
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Random Walk Control", key="random_name_input")
        st.sidebar.markdown("**Parámetros Control Nulo**")
        strategy_kwargs["lookback"] = st.sidebar.number_input("Lookback Volatilidad", 5, 100, 20, 1, key="control_lookback")
        strategy_kwargs["band_threshold"] = st.sidebar.number_input("Band Threshold", 0.5, 5.0, 2.0, 0.1, key="control_band_thresh")
        strategy_kwargs["seed"] = st.sidebar.number_input("Seed", 1, 10000, 42, 1, key="control_seed")

# Gestión de estado para Re-Testeo y penalización de DSR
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
st.sidebar.subheader("🏛️ Selector de Bróker y Fricción")
broker_options = [
    "Binance Futures (Taker)",
    "IC Markets Raw",
    "Pepperstone Standard",
    "Interactive Brokers (US Equities)",
    "FTMO / Prop Firm CFD",
    "Topstep / Futuros CME",
    "Bybit Perps",
    "✍️ Otro (Escribir bróker)"
]
selected_broker = st.sidebar.selectbox("Bróker / Pasarela", broker_options, index=0)

broker_profiles = {
    "Binance Futures (Taker)": {"slip": 4.0, "comm": 4.0, "tail_mult": 2.5},
    "IC Markets Raw": {"slip": 1.0, "comm": 3.5, "tail_mult": 1.5},
    "Pepperstone Standard": {"slip": 8.0, "comm": 0.0, "tail_mult": 1.8},
    "Interactive Brokers (US Equities)": {"slip": 1.5, "comm": 1.0, "tail_mult": 1.3},
    "FTMO / Prop Firm CFD": {"slip": 5.0, "comm": 3.0, "tail_mult": 2.0},
    "Topstep / Futuros CME": {"slip": 1.0, "comm": 2.0, "tail_mult": 1.8},
    "Bybit Perps": {"slip": 5.0, "comm": 3.5, "tail_mult": 2.5},
}

if selected_broker == "✍️ Otro (Escribir bróker)":
    custom_broker_name = st.sidebar.text_input("Nombre Bróker Custom", value="MiBróker")
    broker_slip = st.sidebar.number_input("Slippage Base (bps)", 0.0, 100.0, 4.0, 0.5)
    broker_comm = st.sidebar.number_input("Comisión Base (bps)", 0.0, 100.0, 5.0, 0.5)
    broker_tail = st.sidebar.number_input("Multiplicador Cola Pesada", 1.0, 5.0, 2.0, 0.1)
    broker_display_name = custom_broker_name
else:
    prof = broker_profiles.get(selected_broker, {"slip": 3.0, "comm": 3.0, "tail_mult": 2.0})
    broker_slip = prof["slip"]
    broker_comm = prof["comm"]
    broker_tail = prof["tail_mult"]
    broker_display_name = selected_broker

st.sidebar.markdown("---")
st.sidebar.subheader("💰 Gestión de Capital y Riesgo")
account_capital = st.sidebar.number_input("Capital de Cuenta (USD)", min_value=1000.0, max_value=10000000.0, value=100000.0, step=1000.0)
risk_pct_trade = st.sidebar.slider("Riesgo por Operación (%)", 0.1, 5.0, 1.0, 0.1, help="Porcentaje de capital arriesgado por trade (Grossman & Zhou).")

st.sidebar.markdown("---")
st.sidebar.subheader("💸 Costos de Transacción (override)")
use_custom_costs = st.sidebar.checkbox("Usar costos personalizados", value=False)
if use_custom_costs:
    custom_slip = st.sidebar.number_input("Slippage (bps/lado)", 0.0, 100.0, 5.0, 0.5)
    custom_comm = st.sidebar.number_input("Comisión (bps/lado)", 0.0, 100.0, 10.0, 0.5)
else:
    custom_slip = None
    custom_comm = None

run_audit = st.sidebar.button("🚀 EJECUTAR AUDITORÍA INSTITUCIONAL", type="primary", use_container_width=True, key="sb_btn_4811002339125472966_2")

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

def process_csv_trades(data_input, broker_display_name, account_capital, broker_slip, broker_comm, broker_tail, rules_text):
    if isinstance(data_input, pd.DataFrame):
        df_clean = data_input.copy()
        df_clean.columns = [str(c).replace('<', '').replace('>', '').strip().lower() for c in df_clean.columns]
        cols_lower = list(df_clean.columns)
        
        has_ohlc = any(col in cols_lower for col in ["open", "high", "low", "close", "price"])
        pnl_cols = [c for c in cols_lower if any(x in c for x in ["pnl", "profit", "gain", "return", "net", "result"])]
        
        # PROHIBICIÓN ESTRICTA: NUNCA tomar precios crudos (velas OHLC) como PnL
        if has_ohlc and not pnl_cols:
            err_dict = "🔴 No Validada (Azar / Sin Edge)"
            rep_md = f"""# 🏛️ INFORME FORENSE INSTITUCIONAL - BLOQUEO DE PRECIOS CRUDOS (CSV)
**Bróker:** {broker_display_name} | **Dictamen:** {err_dict}

## 1. Resumen Ejecutivo y Veredicto del Semáforo
- **Veredicto:** 🔴 **No Validada (Azar / Sin Edge)** (Bloqueo por Precios Crudos)
- **Explicación:** Se ha detectado un archivo CSV que contiene datos de precios de mercado / velas OHLC en lugar de un **historial de operaciones cerradas** (Profit & Loss / PnL). Tomar precios de mercado como ganancias de trading genera falsos Profit Factors (como el falso PF 999.00).

## 2. Reglas Auditadas y Perfil de Fricción del Bróker
- **Reglas Declaradas:** {rules_text if rules_text and rules_text.strip() else "No especificadas."}
- **Fricción:** Comisión: {broker_comm} bps | Slippage: {broker_slip} bps.

## 3. Hoja de Ruta de Mejora (3 Acciones Concretas)
1. **Exportar Historial de Operaciones Cerradas:** Exporta desde TradingView Strategy Tester o MetaTrader 5 Report el CSV con la columna **Profit / PnL** de trades cerrados.
2. **Evitar Uso de Precios como Ganancias:** No utilices precios de mercado (Close/Open) como vector de rendimiento financiero.
3. **Re-Auditar:** Vuelve a cargar el CSV correcto en la Pestaña 2.
"""
            return {
                "success": False, "dictamen": err_dict, "n_trades": 0,
                "pf_orig": 0.0, "pf_stress": 0.0, "max_dd_s": 0.0, "best_bps": 0.0, "p_value": 1.0,
                "observed_sharpe": 0.0, "eq_orig": [account_capital], "eq_stress": [account_capital],
                "report_md": rep_md, "broker_display_name": broker_display_name
            }
        
        if pnl_cols:
            series_pnl = pd.to_numeric(df_clean[pnl_cols[0]], errors="coerce").dropna()
        else:
            num_cols = df_clean.select_dtypes(include=[np.number]).columns
            series_pnl = pd.to_numeric(df_clean[num_cols[-1]], errors="coerce").dropna() if len(num_cols) > 0 else pd.Series([], dtype=float)
    else:
        series_pnl = pd.Series(data_input).dropna()

    n_trades = len(series_pnl)
    if n_trades < 30:
        err_dict = "🔴 No Validada (Azar / Sin Edge)"
        rep_md = f"""# 🏛️ INFORME FORENSE INSTITUCIONAL - MUESTRA INSUFICIENTE (CSV)
**Bróker:** {broker_display_name} | **Trades:** {n_trades} | **Dictamen:** {err_dict}

## 1. Resumen Ejecutivo y Veredicto del Semáforo
- **Veredicto:** 🔴 **No Validada (Azar / Sin Edge)** (Muestra Insuficiente < 30 trades)
- **Explicación:** Se requieren al menos 30 trades independientes para significancia estadística.

## 2. Hoja de Ruta de Mejora
1. Extiende el periodo de backtest.
2. Acumula al menos 50-100 operaciones.
3. Re-audita el historial completo.
"""
        return {
            "success": False, "dictamen": err_dict, "n_trades": n_trades,
            "pf_orig": 0.0, "pf_stress": 0.0, "max_dd_s": 0.0, "best_bps": 0.0, "p_value": 1.0,
            "observed_sharpe": 0.0, "eq_orig": [account_capital], "eq_stress": [account_capital],
            "report_md": rep_md, "broker_display_name": broker_display_name
        }

    eq_orig = [account_capital]
    for p in series_pnl: eq_orig.append(eq_orig[-1] + float(p))
    wins_o = series_pnl[series_pnl > 0]
    loss_o = series_pnl[series_pnl < 0]
    
    # ELIMINAR FALSO PF 999.00: Cap at 99.99 if no losses
    if len(loss_o) == 0 or abs(loss_o.sum()) == 0:
        pf_orig = 99.99 if len(wins_o) > 0 else 0.0
    else:
        pf_orig = float(wins_o.sum()) / float(abs(loss_o.sum()))
    
    s_rate, c_rate, tail = broker_slip / 10000.0, broker_comm / 10000.0, broker_tail
    th_tail = np.percentile(series_pnl, 15) if len(series_pnl) > 10 else 0.0
    pnl_stress = [float(p) - (10000.0 * c_rate) - (10000.0 * s_rate * (tail if p < th_tail else 1.0)) for p in series_pnl]
    eq_stress = [account_capital]
    for p in pnl_stress: eq_stress.append(eq_stress[-1] + p)
    
    wins_s = np.array(pnl_stress)[np.array(pnl_stress) > 0]
    loss_s = np.array(pnl_stress)[np.array(pnl_stress) < 0]
    
    if len(loss_s) == 0 or abs(loss_s.sum()) == 0:
        pf_stress = 99.99 if len(wins_s) > 0 else 0.0
    else:
        pf_stress = float(wins_s.sum()) / float(abs(loss_s.sum()))
    
    arr_s = np.array(eq_stress)
    max_dd_s = abs(float(((arr_s - np.maximum.accumulate(arr_s)) / np.maximum.accumulate(arr_s) * 100.0).min())) if len(arr_s) > 0 else 0.0
    best_bps = (sum(series_pnl) / (len(series_pnl) * account_capital)) * 10000.0 if len(series_pnl) > 0 and account_capital > 0 else 0.0
    
    ev_orig = float(series_pnl.mean()) if len(series_pnl) > 0 else 0.0
    ev_stress = float(np.mean(pnl_stress)) if len(pnl_stress) > 0 else 0.0

    observed_sharpe = (np.mean(series_pnl) / np.std(series_pnl, ddof=1)) * np.sqrt(252) if np.std(series_pnl, ddof=1) > 0 else 0.0
    np.random.seed(42)
    perm_sharpes = []
    for _ in range(1000):
        shuffled = np.random.permutation(series_pnl)
        s_std = np.std(shuffled, ddof=1)
        perm_sharpes.append((np.mean(shuffled) / s_std) * np.sqrt(252) if s_std > 0 else 0.0)
    p_value = float(np.mean(np.array(perm_sharpes) >= observed_sharpe))
    
    # COHERENCIA ESTRICTA ENTRE SEMÁFORO Y TEST DEL MONO / BEST / PF
    if p_value >= 0.05 or pf_stress <= 1.0 or best_bps < 5.0:
        semaforo = "🔴 No Validada (Azar / Sin Edge)"
    elif best_bps >= 15.0:
        semaforo = "🟢 Robusto"
    else:
        semaforo = "🟡 Sensible a Costos"

    rules_doc = rules_text.strip() if rules_text and rules_text.strip() else "No especificadas."
    
    # Mensajes de interpretación extraídos fuera del f-string para evitar backslashes en expresiones
    msg_robusto = 'La estrategia demuestra un borde estadístico genuino ($p < 0.05$) y una sólida tolerancia a los costos de fricción del bróker ($BEST \\ge 15\\text{ bps}$).'
    msg_sensible = 'La estrategia demuestra un borde estadístico genuino ($p < 0.05$), aunque presenta sensibilidad moderada a los costos ($5 \\le BEST < 15\\text{ bps}$).'
    msg_no_valida = 'La estrategia NO supera los filtros de robustez institucional. Presenta un $p$-value del Test del Mono $\\ge 0.05$ (explicable por azar), un Profit Factor estresado $\\le 1.0$, o una tolerancia a fricciones insuficiente ($BEST < 5\\text{ bps}$). Operarla en vivo con dinero real conlleva alto riesgo de ruina por costos de bróker.'
    
    report_md = f"""# 🏛️ INFORME FORENSE INSTITUCIONAL DE HISTORIAL EXTERNO (CSV)

---

## 1. Resumen Ejecutivo y Veredicto del Semáforo
- **Bróker Auditado:** `{broker_display_name}`
- **Total de Operaciones Analizadas:** `{n_trades}`
- **Veredicto del Semáforo:** **{semaforo}**
- **Interpretación Pedagógica:** 
  {msg_robusto if best_bps >= 15.0 and p_value < 0.05 and pf_stress > 1.0 else (msg_sensible if 5.0 <= best_bps < 15.0 and p_value < 0.05 and pf_stress > 1.0 else msg_no_valida)}

---

## 2. Reglas Auditadas y Perfil de Fricción del Bróker
- **Reglas Declaradas de la Estrategia:** 
  > {rules_doc}
- **Parámetros de Fricción Aplicados:**
  - **Capital Inicial de Cuenta:** `${account_capital:,.2f}`
  - **Comisión Fija por Trade:** `{broker_comm:.1f} bps`
  - **Deslizamiento (Slippage Base):** `{broker_slip:.1f} bps`
  - **Multiplicador de Cola Pesada (Tail Risk):** `{broker_tail:.1f}x` (aplicado al percentil 15 de peor desempeño)

---

## 3. Tabla Comparativa de Degradación (Original vs. Estresada)

| Métrica Clave | Backtest Original | Backtest Estresado (Bróker Real) | Impacto / Degradación |
| :--- | :---: | :---: | :--- |
| **Profit Factor (PF)** | `{pf_orig:.2f}` | `{pf_stress:.2f}` | `{(pf_stress - pf_orig):+.2f}` |
| **Esperanza Matemática (EV / Trade)** | `${ev_orig:,.2f}` | `${ev_stress:,.2f}` | `{(ev_stress - ev_orig):+.2f}` |
| **Max Drawdown (Max DD)** | `0.00%` (Ideal) | `{max_dd_s:.2f}%` | `-` |
| **Tolerancia a Deslizamiento (BEST)** | - | `{best_bps:.2f} bps` | Margen de seguridad contra slippage |
| **Test del Mono (p-value, 1,000 sims)** | - | `{p_value:.5f}` | `{'Aceptado (Alpha Genuino)' if p_value < 0.05 else 'Rechazado (Azar)'}` |

---

## 4. Diagnóstico Forense: ¿Por qué falla o dónde está el riesgo?
- **Análisis de Frecuencia y Sobre-operación:** Con `{n_trades}` trades analizados, la estrategia {'mantiene una frecuencia adecuada' if n_trades >= 50 else 'muestra una muestra reducida que incrementa la varianza muestral'}.
- **Margen Bruto vs. Spread del Bróker:** {'El margen por operación supera holgadamente el costo combinado de comisión y deslizamiento.' if best_bps >= 15.0 else 'El margen bruto por operación es estrecho, lo que significa que el spread y las comisiones del bróker consumen una parte crítica de la ventaja matemática.'}
- **Dependencia de Rachas (Tail Risk):** La simulación de colas pesadas (`{broker_tail}x` en el peor 15% de trades) revela cómo el sistema soporta eventos de alta volatilidad o deslizamiento extremo en aperturas de sesión y noticias macroeconómicas.

---

## 5. Hoja de Ruta de Mejora (3 Acciones Concretas)
1. **Filtrado de Régimen de Mercado:** Incorporar un filtro de volatilidad o tendencia (ej. Exponente de Hurst $H > 0.55$ o SMA de 200 periodos) para evitar operar en mercados laterales o ruidosos donde las comisiones erosionan la ganancia.
2. **Optimización de la Relación Riesgo:Beneficio (R:R):** Ampliar el objetivo de Take Profit o ajustar el Stop Loss dinámico para elevar la esperanza matemática por trade por encima de los costos de fricción de `{broker_comm + broker_slip:.1f} bps`.
3. **Reducción de Frecuencia Operativa:** Eliminar las entradas marginales de menor convicción para disminuir la exposición acumulada a comisiones de bróker, priorizando calidad sobre cantidad de operaciones.

---
*Generado por QuantLab Institutional Forensic Engine - 2026*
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


tab1, tab2 = st.tabs(["🔬 Laboratorio de Reglas y Backtest", "📂 Auditar CSV Externo (TradingView / MT5)"])

with tab1:
    st.title("🧪 QuantLab Institutional – Probador de Estrategias No-Code")
    st.caption("Auditoría forense con Deflated Sharpe Ratio, Test del Mono, Análisis de Régimen (Hurst/OU) y Generador Fase 4.")

    with st.expander("📘 Guía Rápida: Cómo Auditar tu Estrategia Paso a Paso", expanded=False):
        st.markdown(r"""
        ### 🎛️ Cómo Rellenar la Barra Lateral Paso a Paso (Si es tu Primera Vez)

        Si nunca has usado una herramienta de auditoría cuantitativa, sigue esta guía rápida para saber **qué tocar y qué dejar intacto**:

        * **1. 🧪 Configuración de Auditoría (Mercado y Temporalidad):**
          * **Clase de Activo y Símbolo:** Elige el mercado (*Criptomonedas, Índices, Acciones, Forex*) y el activo que operas (ej. `BTC-USD`, `EURUSD=X`, `QQQ`).
          * **Temporalidad:** Usa **`1D` (Diario)** o **`1H` / `4H`** para análisis directo desde internet. *Nota importante:* Si operas en **5 minutos (`5m`) o 1 minuto (`1m`)**, los servidores gratuitos limitan el historial intradía; en ese caso, exporta tu archivo desde TradingView o MetaTrader 5 y súbelo en la segunda pestaña (**`📂 Auditar CSV Externo`**).
          * **Tramo In-Sample (`>= 3 años`) y Bóveda OOS Sellada (`>= 2 años`):** Tú eliges cuánto historial usar respetando siempre esos mínimos de seguridad (por defecto `3.5` años para entrenar/ajustar y `2.0` años sellados en bóveda ciega).

        * **2. 📊 Deflated Sharpe Ratio (Qué dejar intacto):**
          * **Nº de ensayos (`N`):** Si es la **primera vez** que pruebas esta idea, cámbialo a **`1`** (o déjalo en `5`). Solo súbelo a `20` o `50` si ya estuviste probando muchas variantes antes.
          * **Tasa libre de riesgo anual (`0,0000`) y Factor de anualización:** **¡Déjalos intactos!** El sistema los ajusta automáticamente (`365` para Cripto y `252` para Bolsa/Forex).

        * **3. 🧠 Estrategia a Auditar (Cómo Escribir tu Regla Manual):**
          * En **Estrategia a auditar**, selecciona **`Regla Personalizada (No-Code / Lenguaje Natural)`** (o `Custom Rule`) para escribir tu propia estrategia en español sin saber programar.
          * **¿Cómo dejar un parámetro desactivado o en `0`?** Si tu estrategia **no usa** Stop Loss fijo, Take Profit fijo o límite de tiempo, pon **`0`** en ese campo y el motor usará únicamente tu regla de salida en el gráfico.

        * **4. 🏛️ Selector de Bróker, Capital y 💸 Costos:**
          * **Bróker / Pasarela:** Elige el más parecido al tuyo para que el sistema descuente automáticamente las comisiones y el spread reales.
          * **Capital y Riesgo por Operación:** Por defecto viene en `$100,000` y `1.00%` de riesgo por operación (estándar de cuentas de fondeo). Puedes ajustarlo a tu cuenta real.
          * **💸 Costos de Transacción (override):** **Déjalo desmarcado** a menos que conozcas exactamente cuánto pagas en comisiones por lote y quieras escribirlo tú mismo.

        ---

        ### 📘 Guía Rápida: Cómo Auditar tu Estrategia Paso a Paso

        1. **Cómo Elegir Activo y Clase de Activo:**
           - En el panel lateral, selecciona la clase de activo (*Criptomonedas, Índices Bursátiles, Acciones / ETFs, Commodities, Forex*) y el símbolo o ticker (o ingresa un símbolo manual). Esto asegura una ingesta de datos limpios y la correcta aplicación de fricciones.

        2. **Qué Significa el Número de Ensayos (`n_trials`) para Evitar Data Mining:**
           - El parámetro `n_trials` ($N$) indica cuántas configuraciones o backtests probaste antes de decidir la estrategia. Cuanto mayor es $N$, mayor es la probabilidad de sobreajuste (*overfitting*). El **Deflated Sharpe Ratio (DSR)** penaliza automáticamente el Sharpe observado para descontar la suerte estadística.

        3. **Cómo Leer el Semáforo DSR, Test del Mono y Exponente de Hurst:**
           - **Semáforo DSR:** 🟢 Aprobada (rendimiento genuino), 🟡 Marginal (precaución) o 🔴 Descartada (explicable por azar).
           - **Test del Mono (White's Reality Check):** Evalúa si la estrategia supera a 1,000 permutaciones aleatorias (p-value < 0.05).
           - **Exponente de Hurst ($H$):** Mide la estructura fractal del activo (tendencial $H > 0.55$, reversión a la media $H < 0.45$, o ruido $H \approx 0.50$).
           - **WFER (Walk-Forward Efficiency Ratio):** Mide si la ventaja estadística se mantiene fuera de muestra (se exige >= 50%).
           - **CPCV (Combinatorial Purged Cross-Validation):** Valida la consistencia en múltiples particiones cruzadas sin filtración de datos futuros (look-ahead bias).

        4. **Cómo Usar el Re-Testeo y Descargar el Código Pine Script / Manual:**
           - Utiliza el **Diagnóstico de Rescate y Re-Testeo** para aplicar ajustes guiados anti-overfitting y re-evaluar con penalización de ensayos.
           - Si la estrategia supera los filtros (🟢 o 🟡), genera y descarga la **Ficha Técnica Operativa (.md)** y el **Código Pine Script v5 (.pine)** para TradingView.

        0. **🧭 Protocolo Anti-Overfitting en 3 Intentos + Radiografía Neutral del Activo (AED In-Sample):**
           - **Intento 1 (Sin Fricción):** Escribe tu regla y ejecútala directamente sobre el tramo *In-Sample* (`>= 3 años`), mientras la **Bóveda OOS (`>= 2 años`)** permanece sellada con firma SHA-256.
           - **Si el Intento 1 Falla (Intentos 2 y 3):** Abre el desplegable **Radiografía Neutral del Activo (AED In-Sample)**. Mide la física pura del precio (*Hurst*, autocorrelación a 1, 5 y 20 barras, volatilidad) sin sesgar con indicadores previos y te entrega un **Catálogo Acotado de Hipótesis Plausibles** para reescribir tus reglas en *In-Sample*.
           - **Límite de 3 Intentos:** Tienes hasta **3 intentos** en *In-Sample* para validar una mejora real; si tras 3 intentos no aprueba los filtros forenses, el sistema te recomienda cambiar de línea de estrategia o de activo para evitar minería de datos (*data snooping*).

        5. **📂 Cómo Usar la Auditoría de CSV Externo y Leer la Métrica BEST:**
           - **Qué puedes esperar:** Sube 1 o varios CSVs (hasta 200 MB, tanto de operaciones cerradas de TradingView/MT5 como de velas OHLCV con reglas escritas) y pulsa el botón manual de inicio.
           - **Qué significa BEST (Break-Even Slippage Tolerance):** Los *basis points* (bps) máximos de deslizamiento y spread extra que soporta la estrategia antes de que su esperanza matemática caiga a cero (🟢 > 15 bps robusto, 🟡 5–15 bps sensible, 🔴 < 5 bps frágil).
        """)

    if not run_audit:
        st.info("Configure los parámetros en la barra lateral y pulse **EJECUTAR AUDITORÍA INSTITUCIONAL**.")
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
                    st.error(f"❌ Error en ingesta de datos: {e}")
                    st.stop()

            with st.expander("📋 Ficha de Trazabilidad de Datos", expanded=True):
                ingestion.print_banner()
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Proveedor", ingestion.provider_used)
                col2.metric("Velas cerradas", f"{ingestion.rows:,}")
                col3.metric("Rango temporal", f"{ingestion.span_years:.2f} años")
                col4.metric("≥ 5 años", "✅ VERIFICADO" if ingestion.is_min_span_valid else "⚠️ INSUFICIENTE")
                st.caption(f"UTC: {ingestion.start_utc} → {ingestion.end_utc} | Costos: {ingestion.commission_bps:.1f} bps comm + {ingestion.slippage_bps:.1f} bps slip")

            # --- LABORATORIO CIENTIFICO INTEGRADO (IS >= 3a · BOVEDA OOS >= 2a · AED NEUTRAL · LIMITE 3 INTENTOS) ---
            if "intentos_is_por_activo" not in st.session_state:
                st.session_state["intentos_is_por_activo"] = {}
            clave_activo = f"{symbol}_{timeframe}"
            if run_audit:
                st.session_state["intentos_is_por_activo"][clave_activo] = st.session_state["intentos_is_por_activo"].get(clave_activo, 0) + 1
            intento_actual = st.session_state["intentos_is_por_activo"].get(clave_activo, 1)

            oos_yr_val = oos_years_cfg if "oos_years_cfg" in locals() else 2.0
            boveda_info = particionar_boveda_oos(df, ratio_is=0.70, oos_years=oos_yr_val)
            aed_res = ejecutar_aed_insample(boveda_info["df_is"])
            la_res = auditar_lookahead_recursivo(boveda_info["df_is"])
            zr_res = evaluar_zonas_robustas(boveda_info["df_is"], friction_bps=_resolve_friction_bps(asset_class))

            if intento_actual > 3:
                st.error(
                    f"🛑 **Protocolo Anti-Overfitting (Límite de 3 Intentos Alcanzado en `{symbol}`):** "
                    "Ya realizaste 3 pruebas sobre el tramo In-Sample de este activo. Seguir ajustando reglas sobre los mismos datos "
                    "produce sobreajuste (data mining). **Recomendación:** Cambia de activo o de familia de estrategia antes de continuar."
                )
            else:
                st.info(f"🧭 **Control de Rigor In-Sample:** Intento **{intento_actual} de 3** en `{symbol}` (Bóveda OOS de `{oos_yr_val:.1f}` años sellada con SHA-256).")

            with st.expander("🔭 Radiografía Neutral del Activo (AED In-Sample) & Catálogo de Hipótesis Plausibles", expanded=True):
                st.caption("Si tu estrategia inicial no supera los filtros, revisa aquí la física objetiva del activo (solo en In-Sample) y las familias de reglas plausibles para tu siguiente intento sin contaminar la Bóveda OOS.")
                b1, b2, b3, b4 = st.columns(4)
                b1.metric("Tramo In-Sample", f"{boveda_info['barras_is']} barras", f"Hasta {boveda_info['fecha_corte']}")
                b2.metric("Bóveda OOS Sellada", f"{boveda_info['barras_oos']} barras", "🔒 Sellada" if not st.session_state.get("boveda_oos_abierta") else "🔓 Abierta")
                b3.metric("Anti Look-Ahead", "OK (0 sesgos)" if la_res["aprobado"] else "ALERTA", f"{la_res['cortes']} cortes")
                b4.metric("Meseta Paramétrica", f"{zr_res['pct_rentable']}% vecinos", "Sólida" if zr_res["es_meseta"] else "Sensible")

                if aed_res.get("valido"):
                    st.markdown(aed_res["diagnostico"])
                    st.markdown("**🧩 Catálogo Acotado de Hipótesis Plausibles (Para Probar en In-Sample, No Garantías):**")
                    for hp in aed_res.get("hipotesis_plausibles", []):
                        st.markdown(f"- {hp}")

                sub_aed, sub_zr, sub_oos = st.tabs([
                    "📊 Física del Precio (AED Neutral IS)",
                    "🏔️ Rejilla de Zonas Robustas",
                    "🔐 Bóveda Out-of-Sample (Ciega)"
                ])

                with sub_aed:
                    if aed_res.get("valido"):
                        m1, m2, m3, m4 = st.columns(4)
                        m1.metric("Hurst In-Sample", f"{aed_res['hurst_is']}")
                        m2.metric("Autocorrelación 1d", f"{aed_res['autocorr_1']}")
                        m3.metric("Autocorrelación 5d", f"{aed_res['autocorr_5']}")
                        m4.metric("Volatilidad Anual", f"{aed_res['volatilidad_anual_pct']}%")
                        st.dataframe(aed_res["tabla_horizontes"], use_container_width=True)

                with sub_zr:
                    st.markdown(f"**Estabilidad Paramétrica:** {zr_res['veredicto']} (PF medio vecinos: `{zr_res['pf_medio']}`)")
                    st.dataframe(zr_res["tabla"], use_container_width=True, height=200)

                with sub_oos:
                    if not st.session_state.get("boveda_oos_abierta", False):
                        st.warning(f"🔒 Bóveda OOS sellada (SHA-256: `{boveda_info['hash_oos'][:16]}...`). Asegúrate de aprobar primero los filtros forenses en In-Sample dentro de tus 3 intentos antes de abrir los datos ciegos.")
                        if st.button("🔓 Autorizar Apertura de Bóveda Out-of-Sample", key="btn_abrir_oos_tab1"):
                            st.session_state["boveda_oos_abierta"] = True
                            st.rerun()
                    else:
                        st.success("🔓 Bóveda Out-of-Sample abierta bajo autorización explícita del usuario.")
                        oos_aed = ejecutar_aed_insample(boveda_info["df_oos"])
                        if oos_aed.get("valido"):
                            oa1, oa2, oa3 = st.columns(3)
                            oa1.metric("Barras Ciegas OOS", f"{oos_aed['barras_is']}")
                            oa2.metric("Hurst OOS", f"{oos_aed['hurst_is']}")
                            oa3.metric("Volatilidad Anual OOS", f"{oos_aed['volatilidad_anual_pct']}%")
from datetime import datetime, timezone
import csv
#!/usr/bin/env python3
"""
app_probador.py - Interfaz No-Code Streamlit para Auditoría Cuantitativa Institucional
Probador de Estrategias con Deflated Sharpe Ratio (DSR), Test del Mono, Análisis de Régimen y Generador Fase 4.
Ejecución: streamlit run app_probador.py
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
            if "indice" in v or "índice" in v or "index" in v:
                return 3.0
    return 5.0

# Añadir src/python_modules al path para importaciones internas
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
from scientific_protocol import (
    particionar_boveda_oos,
    ejecutar_aed_insample,
    obtener_ficha_fundamento,
    auditar_lookahead_recursivo,
    evaluar_zonas_robustas,
    generar_paquete_mql5_real,
)

def generate_forensic_report_md(audit_data: dict, dsr_data: dict, monkey_data: dict, hurst_data: dict, strategy_name: str, symbol: str, broker_name: str, best_val: float = None) -> str:
    verdict = dsr_data.get("verdict", "DESCARTADA")
    sharpe = audit_data.get("sharpe_net", dsr_data.get("observed_sharpe", 0.0))
    pf = audit_data.get("profit_factor", 1.0)
    p_val = monkey_data.get("p_value", 1.0)
    hurst = hurst_data.get("hurst_exponent", 0.5)
    regime = hurst_data.get("regime", "N/A")
    
    report = f"""# INFORME FORENSE DE AUDITORÍA CUANTITATIVA
**Estrategia:** {strategy_name}  
**Activo / Símbolo:** {symbol}  
**Bróker / Pasarela:** {broker_name}  
**Dictamen Institucional:** {verdict}  

---

## 1. RESUMEN EJECUTIVO Y DIAGNÓSTICO
El presente informe detalla la evaluación forense de la estrategia bajo los estándares cuantitativos institucionales (Deflated Sharpe Ratio, Test del Mono de White, Análisis Fractal de Hurst y Pruebas de Estrés por Fricción).

- **Sharpe Neto Anualizado:** `{sharpe:.2f}`
- **Profit Factor:** `{pf:.2f}`
- **Probabilidad Genuina (DSR):** `{dsr_data.get('prob_genuine', 0):.2%}`
- **p-value (Test del Mono):** `{p_val:.5f}` ({'Alpha Validado' if monkey_data.get('alpha_validated') else 'No Validado / Azar'})
- **Exponente de Hurst (H):** `{hurst:.3f}` ({regime})
"""
    if best_val is not None:
        report += f"- **Métrica BEST (Break-Even Slippage Tolerance):** `{best_val:.2f} bps`\n"

    report += f"""
---

## 2. ANÁLISIS DE POR QUÉ PASÓ O FALLÓ LOS FILTROS
1. **Minería de Datos y Deflated Sharpe Ratio (DSR):** Con N = {dsr_data.get('n_trials', 20)} ensayos probados, el Sharpe deflactado de `{dsr_data.get('deflated_sharpe', 0):.2f}` {'confirma solidez estadística' if '🟢' in verdict or '🟡' in verdict else 'revela sobreajuste estocástico o Sharpe espurio'}.
2. **Prueba de Realidad (Test del Mono):** El p-value de `{p_val:.4f}` indica que el rendimiento {'supera estadísticamente' if monkey_data.get('alpha_validated') else 'no logra distinguirse de'} un proceso de paseo aleatorio con 1,000 permutaciones bootstrap.
3. **Alineación de Régimen Fractal:** El activo muestra un régimen de `{regime}` (Hurst = `{hurst:.3f}`). {'La estrategia está correctamente alineada con la persistencia/antipersistencia del subyacente' if ('Trend' in strategy_name and hurst > 0.55) or ('Reversion' in strategy_name and hurst < 0.45) else 'Se detecta un desfase entre la hipótesis operativa de la estrategia y la estructura fractal real del activo'}.

---

## 3. RECOMENDACIONES CONCRETAS DE AJUSTE
- **Fricciones y Slippage:** Validar que el deslizamiento real operado en `{broker_name}` no exceda el umbral crítico de tolerancia.
- **Gestión de Riesgo:** Mantener estrictamente el riesgo por operación en `1.0%` del capital y activar los circuit breakers de drawdown según Grossman & Zhou.
- **Recalibración de Parámetros:** Si el dictamen fue desfavorable, evite la optimización ciega y re-evalúe la tesis de ventaja estadística con ventanas de prueba fuera de muestra (WFA >= 50%).

---
*Generado por QuantLab Institutional Audit Engine - 2026*
"""
    return report.strip()

st.set_page_config(
    page_title="QuantLab Institutional - Probador de Estrategias",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- SISTEMA DE ACCESO POR ROLES, GOOGLE OAUTH Y REGISTRO CON CORREO ---
def get_secret_password(key: str, default: str) -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    if key in os.environ:
        return str(os.environ[key])
    return default

def _registrar_usuario_lead(nombre: str, email: str, metodo: str) -> None:
    try:
        data_dir = PROJECT_ROOT / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        csv_path = data_dir / "usuarios_registrados.csv"
        existe = csv_path.exists()
        ya_registrado = False
        if existe:
            contenido = csv_path.read_text(encoding="utf-8")
            if email.lower() in contenido.lower():
                ya_registrado = True
        if not ya_registrado:
            with open(csv_path, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if not existe:
                    writer.writerow(["fecha_utc", "nombre", "email", "metodo_acceso", "estado_trial"])
                writer.writerow([datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), nombre.strip(), email.strip().lower(), metodo, "Trial 7 Dias"])
    except Exception:
        pass

ADMIN_PWD = get_secret_password("ADMIN_PASSWORD", "ADMIN2026")
CLIENT_PWD = get_secret_password("CLIENT_PASSWORD", "QUANT2026")
TRIAL_PWD = get_secret_password("TRIAL_PASSWORD", "BETA7DIAS")

if "rol" not in st.session_state:
    st.session_state["rol"] = None
if "user_email" not in st.session_state:
    st.session_state["user_email"] = ""
if "user_name" not in st.session_state:
    st.session_state["user_name"] = ""
if "cookies_aceptadas" not in st.session_state:
    st.session_state["cookies_aceptadas"] = False

# Verificar si el usuario inicio sesion via Google OAuth nativo (st.login)
try:
    if hasattr(st, "user") and getattr(st.user, "is_logged_in", False):
        g_email = getattr(st.user, "email", "")
        g_name = getattr(st.user, "name", "Trader Google")
        if g_email and st.session_state["rol"] is None:
            st.session_state["rol"] = "trial"
            st.session_state["user_email"] = g_email
            st.session_state["user_name"] = g_name
            _registrar_usuario_lead(g_name, g_email, "Google OAuth")
except Exception:
    pass

if st.session_state["rol"] is None:
    st.title("🛡️ Edge-Validator | Laboratorio Cuantitativo")
    st.markdown("Valida tus estrategias contra datos reales y comisiones antes de arriesgar un solo dólar en tu cuenta real.")

    # Aviso de Cookies Tecnicas
    if not st.session_state["cookies_aceptadas"]:
        c_ck1, c_ck2 = st.columns([4, 1])
        c_ck1.info("🍪 **Aviso de Cookies y Privacidad:** Utilizamos cookies técnicas estrictamente necesarias para mantener tu sesión activa y gestionar tu pase de prueba gratuita de 7 días.")
        if c_ck2.button("Aceptar Cookies", use_container_width=True):
            st.session_state["cookies_aceptadas"] = True
            st.rerun()

    tab_reg, tab_google, tab_key = st.tabs([
        "✉️ Prueba Gratis 7 Días (Con Correo)",
        "🔵 Continuar con Google",
        "🔑 Acceso con Clave Directa"
    ])

    with tab_reg:
        st.markdown("#### Crea tu acceso gratuito por 7 días")
        with st.form("register_email_form"):
            reg_name = st.text_input("Tu Nombre o Alias de Trader", placeholder="Ej. Carlos M.")
            reg_email = st.text_input("Tu Correo Electrónico (para activar tu pase y soporte)", placeholder="tu.correo@ejemplo.com")
            acepta_legal = st.checkbox("Acepto los Términos de Uso, la Política de Privacidad y el Descargo de Riesgo del software.", value=True)
            submit_reg = st.form_submit_button("Activar Prueba Gratuita de 7 Días", type="primary", use_container_width=True)

            if submit_reg:
                if not reg_email or "@" not in reg_email or "." not in reg_email:
                    st.error("❌ Por favor, ingresa un correo electrónico válido.")
                elif not acepta_legal:
                    st.error("❌ Debes aceptar los Términos de Uso y la Política de Privacidad para continuar.")
                else:
                    nombre_final = reg_name.strip() or reg_email.split("@")[0]
                    st.session_state["rol"] = "trial"
                    st.session_state["user_email"] = reg_email.strip().lower()
                    st.session_state["user_name"] = nombre_final
                    st.session_state["cookies_aceptadas"] = True
                    _registrar_usuario_lead(nombre_final, reg_email, "Registro Correo")
                    st.success(f"✅ ¡Bienvenido, {nombre_final}! Pase de prueba de 7 días activado.")
                    st.rerun()

    with tab_google:
        st.markdown("#### Acceso rápido con tu cuenta de Google")
        st.caption("Al continuar con Google, autorizas el uso de tu nombre y correo electrónico exclusivamente para gestionar tu acceso y seguimiento técnico.")
        if hasattr(st, "login"):
            if st.button("🔵 Iniciar Sesión con Google", type="primary", use_container_width=True):
                try:
                    st.login("google")
                except Exception as err:
                    st.error(f"Detalle técnico OAuth: {err}")
        else:
            st.info("ℹ️ Usa la pestaña **Prueba Gratis 7 Días (Con Correo)** para ingresar de inmediato.")

    with tab_key:
        st.markdown("#### Ingreso con Clave de Administrador, Cliente o Pase Beta")
        with st.form("login_form"):
            pwd_input = st.text_input("Contraseña de Acceso", type="password")
            submit_login = st.form_submit_button("Ingresar", type="primary", use_container_width=True)

            if submit_login:
                if pwd_input == ADMIN_PWD:
                    st.session_state["rol"] = "admin"
                    st.session_state["user_name"] = "Administrador"
                    st.rerun()
                elif pwd_input == CLIENT_PWD:
                    st.session_state["rol"] = "cliente"
                    st.session_state["user_name"] = "Cliente Pro"
                    st.rerun()
                elif pwd_input == TRIAL_PWD:
                    st.session_state["rol"] = "trial"
                    st.session_state["user_name"] = "Invitado Beta"
                    st.rerun()
                else:
                    st.error("❌ Contraseña incorrecta. Verifique sus credenciales.")

    st.markdown("---")
    with st.expander("⚖️ Términos de Uso, Política de Privacidad, Cookies y Descargo de Riesgo", expanded=False):
        st.markdown("""
        - **Naturaleza del Software:** Edge-Validator es una herramienta tecnológica de simulación histórica y análisis estadístico. **No constituye asesoría financiera, recomendación de inversión ni gestión de capital.**
        - **Descargo de Riesgo:** Operar en mercados financieros (Forex, Criptomonedas, Índices, Futuros y Acciones) conlleva un alto nivel de riesgo. Los resultados obtenidos en simulaciones históricas o fuera de muestra no garantizan rendimientos futuros.
        - **Privacidad y Cookies:** Solo recopilamos tu nombre y correo electrónico para gestionar tu licencia o período de prueba de 7 días y enviarte soporte técnico relacionado con la herramienta. No vendemos ni cedemos tus datos a terceros. Puedes solicitar la eliminación de tu correo en cualquier momento.
        """)
    st.stop()

# Ocultar barra tecnica si es cliente o trial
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

# Mostrar rol activo, correo y boton de cerrar sesion en el sidebar
st.sidebar.markdown("---")
st.sidebar.caption(f"👤 Usuario: **{st.session_state.get('user_name') or st.session_state['rol'].upper()}**")
if st.session_state.get("user_email"):
    st.sidebar.caption(f"✉️ `{st.session_state['user_email']}`")
if st.session_state["rol"] == "trial":
    st.sidebar.caption("🎟️ Pase de Prueba Gratuita (7 días)")

# Panel exclusivo de Administrador para descargar los correos registrados
if st.session_state["rol"] == "admin":
    csv_leads = PROJECT_ROOT / "data" / "usuarios_registrados.csv"
    if csv_leads.exists():
        st.sidebar.download_button(
            "📥 Descargar Correos Registrados (.csv)",
            csv_leads.read_text(encoding="utf-8"),
            file_name="usuarios_edge_validator.csv",
            mime="text/csv",
            use_container_width=True
        )

if st.sidebar.button("🚪 Cerrar Sesión", use_container_width=True, key="btn_cerrar_sesion_auto_3"):
    st.session_state["rol"] = None
    st.session_state["user_email"] = ""
    st.session_state["user_name"] = ""
    try:
        if hasattr(st, "logout") and hasattr(st, "user") and getattr(st.user, "is_logged_in", False):
            st.logout()
    except Exception:
        pass
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.title("🧪 Configuración de Auditoría")

asset_class_selection = st.sidebar.selectbox(
    "Clase de Activo",
    [
        "Criptomonedas",
        "Índices Bursátiles",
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
    help="Frecuencia de las velas (UTC). Criptomonedas 24/7 usa 365 días/año; el resto 252."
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
    "CL=F (Petróleo WTI)",
    "EURUSD=X (EUR/USD Forex)",
    "✍️ Otro (Escribir ticker manual)",
]

selected_ticker_option = st.sidebar.selectbox(
    "Símbolo / Ticker",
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
    raw_symbol_input = st.sidebar.text_input("Escribe el Símbolo / Ticker manual", value="SPY", help="Ej. AAPL, EURUSD=X, NAS100, XAUUSD, BTC-USD")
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

is_years_cfg = st.sidebar.slider("Tramo In-Sample (mín. 3 años)", 3.0, 8.0, 3.5, 0.5)
oos_years_cfg = st.sidebar.slider("Bóveda Out-of-Sample Sellada (mín. 2 años)", 2.0, 5.0, 2.0, 0.5)
years = round(is_years_cfg + oos_years_cfg, 1)
min_years = st.sidebar.slider("Mínimo años totales requeridos", 5.0, 8.0, 5.0, 0.5)
strict_min = st.sidebar.checkbox("Exigir mínimo estricto (IS >= 3a + OOS >= 2a)", value=True)

st.sidebar.markdown("---")
st.sidebar.subheader("📊 Deflated Sharpe Ratio")
n_trials = st.sidebar.number_input("Nº de ensayos / backtests (N)", min_value=1, max_value=500, value=20, step=1,
    help="Número de configuraciones probadas durante la búsqueda del mejor parámetro. Penaliza el Sharpe observado.")
risk_free = st.sidebar.number_input("Tasa libre de riesgo anual", min_value=0.0, max_value=0.2, value=0.0, step=0.005, format="%.4f")
annualization_default = 365.0 if asset_class_selection == "Criptomonedas" else 252.0
annualization = st.sidebar.number_input("Factor de anualización", min_value=50.0, max_value=10000.0, value=annualization_default, step=1.0,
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
        st.sidebar.markdown("**Parámetros Macro Trend**")
        strategy_kwargs["threshold"] = st.sidebar.number_input("Threshold Impulso 3D (ATR)", 0.1, 5.0, 1.0, 0.1, key="macro_threshold")
        strategy_kwargs["sma_trend_period"] = st.sidebar.number_input("SMA Tendencia (barras)", 10, 200, 50, 1, key="macro_sma_trend")
        strategy_kwargs["sma_exit_period"] = st.sidebar.number_input("SMA Salida (barras)", 2, 30, 5, 1, key="macro_sma_exit")
        strategy_kwargs["hard_stop_atr_mult"] = st.sidebar.number_input("Hard Stop ATR mult", 0.5, 5.0, 2.5, 0.1, key="macro_hard_stop")
    elif strategy_name == "Cointegrated Pair Spread":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Cointegrated Pair Spread", key="pair_name_input")
        st.sidebar.markdown("**Parámetros Pair Spread**")
        strategy_kwargs["z_entry"] = st.sidebar.number_input("Z-Score Entrada", 0.5, 5.0, 1.8, 0.1, key="pair_z_entry")
        strategy_kwargs["lookback"] = st.sidebar.number_input("Lookback Z-Score", 5, 120, 20, 1, key="pair_lookback")
        strategy_kwargs["z_exit"] = st.sidebar.number_input("Z-Score Salida", 0.0, 2.0, 0.0, 0.1, key="pair_z_exit")
        strategy_kwargs["z_stop"] = st.sidebar.number_input("Z-Score Stop", 1.0, 5.0, 3.2, 0.1, key="pair_z_stop")
    elif strategy_name == "Curve-Fitted Trap":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Curve-Fitted Trap", key="trap_name_input")
        st.sidebar.markdown("**Parámetros Curve-Fitted Trap**")
        strategy_kwargs["fast_ema"] = st.sidebar.number_input("EMA Rápida", 2, 30, 7, 1, key="trap_fast_ema")
        strategy_kwargs["rsi_thresh"] = st.sidebar.number_input("RSI Threshold", 30.0, 80.0, 53.0, 0.5, key="trap_rsi_thresh")
        strategy_kwargs["rsi_period"] = st.sidebar.number_input("RSI Period", 2, 20, 5, 1, key="trap_rsi_period")
    elif strategy_name == "Mean Reversion RSI(2) - Larry Connors (Long Only)":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Larry Connors RSI(2)", key="connors_name_input")
        st.sidebar.markdown("**Parámetros Larry Connors RSI(2)**")
        strategy_kwargs["rsi_threshold"] = st.sidebar.number_input("Umbral RSI(2) Sobreventa", 1.0, 30.0, 10.0, 1.0, key="connors_rsi_thresh")
        strategy_kwargs["rsi_period"] = st.sidebar.number_input("Periodo RSI(2)", 1, 10, 2, 1, key="connors_rsi_period")
        strategy_kwargs["sma_trend_period"] = st.sidebar.number_input("SMA Tendencia", 50, 300, 200, 1, key="connors_sma_trend")
        strategy_kwargs["sma_exit_period"] = st.sidebar.number_input("SMA Salida", 2, 20, 5, 1, key="connors_sma_exit")
    elif strategy_name == "Personalizada (Escribir regla)":
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia Custom", value="Mi Estrategia Custom", key="custom_name_input")
        custom_rule_text = st.sidebar.text_area("Regla en Lenguaje Natural", value="Close > SMA(50)", key="custom_rule_input")
        strategy_kwargs["rule_text"] = custom_rule_text
        strategy_kwargs["custom_name"] = custom_strategy_name
        strategy_kwargs["rsi_thresh"] = st.sidebar.number_input("RSI Threshold Custom (0 = Desactivado)", min_value=0.0, max_value=50.0, value=0.0, step=1.0, key="custom_rsi_thresh")
        strategy_kwargs["rsi_period"] = st.sidebar.number_input("RSI Period Custom (0 = Desactivado)", min_value=0, max_value=30, value=14, step=1, key="custom_rsi_period")
        strategy_kwargs["sma_trend"] = st.sidebar.number_input("SMA Tendencia Custom (0 = Desactivado)", min_value=0, max_value=300, value=0, step=1, key="custom_sma_trend")
        strategy_kwargs["sma_exit"] = st.sidebar.number_input("SMA Salida Custom (0 = Desactivado)", min_value=0, max_value=50, value=0, step=1, key="custom_sma_exit")
    else:
        custom_strategy_name = st.sidebar.text_input("Nombre de la Estrategia", value="Random Walk Control", key="random_name_input")
        st.sidebar.markdown("**Parámetros Control Nulo**")
        strategy_kwargs["lookback"] = st.sidebar.number_input("Lookback Volatilidad", 5, 100, 20, 1, key="control_lookback")
        strategy_kwargs["band_threshold"] = st.sidebar.number_input("Band Threshold", 0.5, 5.0, 2.0, 0.1, key="control_band_thresh")
        strategy_kwargs["seed"] = st.sidebar.number_input("Seed", 1, 10000, 42, 1, key="control_seed")

# Gestión de estado para Re-Testeo y penalización de DSR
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
st.sidebar.subheader("🏛️ Selector de Bróker y Fricción")
broker_options = [
    "Binance Futures (Taker)",
    "IC Markets Raw",
    "Pepperstone Standard",
    "Interactive Brokers (US Equities)",
    "FTMO / Prop Firm CFD",
    "Topstep / Futuros CME",
    "Bybit Perps",
    "✍️ Otro (Escribir bróker)"
]
selected_broker = st.sidebar.selectbox("Bróker / Pasarela", broker_options, index=0)

broker_profiles = {
    "Binance Futures (Taker)": {"slip": 4.0, "comm": 4.0, "tail_mult": 2.5},
    "IC Markets Raw": {"slip": 1.0, "comm": 3.5, "tail_mult": 1.5},
    "Pepperstone Standard": {"slip": 8.0, "comm": 0.0, "tail_mult": 1.8},
    "Interactive Brokers (US Equities)": {"slip": 1.5, "comm": 1.0, "tail_mult": 1.3},
    "FTMO / Prop Firm CFD": {"slip": 5.0, "comm": 3.0, "tail_mult": 2.0},
    "Topstep / Futuros CME": {"slip": 1.0, "comm": 2.0, "tail_mult": 1.8},
    "Bybit Perps": {"slip": 5.0, "comm": 3.5, "tail_mult": 2.5},
}

if selected_broker == "✍️ Otro (Escribir bróker)":
    custom_broker_name = st.sidebar.text_input("Nombre Bróker Custom", value="MiBróker")
    broker_slip = st.sidebar.number_input("Slippage Base (bps)", 0.0, 100.0, 4.0, 0.5)
    broker_comm = st.sidebar.number_input("Comisión Base (bps)", 0.0, 100.0, 5.0, 0.5)
    broker_tail = st.sidebar.number_input("Multiplicador Cola Pesada", 1.0, 5.0, 2.0, 0.1)
    broker_display_name = custom_broker_name
else:
    prof = broker_profiles.get(selected_broker, {"slip": 3.0, "comm": 3.0, "tail_mult": 2.0})
    broker_slip = prof["slip"]
    broker_comm = prof["comm"]
    broker_tail = prof["tail_mult"]
    broker_display_name = selected_broker

st.sidebar.markdown("---")
st.sidebar.subheader("💰 Gestión de Capital y Riesgo")
account_capital = st.sidebar.number_input("Capital de Cuenta (USD)", min_value=1000.0, max_value=10000000.0, value=100000.0, step=1000.0)
risk_pct_trade = st.sidebar.slider("Riesgo por Operación (%)", 0.1, 5.0, 1.0, 0.1, help="Porcentaje de capital arriesgado por trade (Grossman & Zhou).")

st.sidebar.markdown("---")
st.sidebar.subheader("💸 Costos de Transacción (override)")
use_custom_costs = st.sidebar.checkbox("Usar costos personalizados", value=False)
if use_custom_costs:
    custom_slip = st.sidebar.number_input("Slippage (bps/lado)", 0.0, 100.0, 5.0, 0.5)
    custom_comm = st.sidebar.number_input("Comisión (bps/lado)", 0.0, 100.0, 10.0, 0.5)
else:
    custom_slip = None
    custom_comm = None

run_audit = st.sidebar.button("🚀 EJECUTAR AUDITORÍA INSTITUCIONAL", type="primary", use_container_width=True, key="sb_btn_4811002339125472966_3")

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

def process_csv_trades(data_input, broker_display_name, account_capital, broker_slip, broker_comm, broker_tail, rules_text):
    if isinstance(data_input, pd.DataFrame):
        df_clean = data_input.copy()
        df_clean.columns = [str(c).replace('<', '').replace('>', '').strip().lower() for c in df_clean.columns]
        cols_lower = list(df_clean.columns)
        
        has_ohlc = any(col in cols_lower for col in ["open", "high", "low", "close", "price"])
        pnl_cols = [c for c in cols_lower if any(x in c for x in ["pnl", "profit", "gain", "return", "net", "result"])]
        
        # PROHIBICIÓN ESTRICTA: NUNCA tomar precios crudos (velas OHLC) como PnL
        if has_ohlc and not pnl_cols:
            err_dict = "🔴 No Validada (Azar / Sin Edge)"
            rep_md = f"""# 🏛️ INFORME FORENSE INSTITUCIONAL - BLOQUEO DE PRECIOS CRUDOS (CSV)
**Bróker:** {broker_display_name} | **Dictamen:** {err_dict}

## 1. Resumen Ejecutivo y Veredicto del Semáforo
- **Veredicto:** 🔴 **No Validada (Azar / Sin Edge)** (Bloqueo por Precios Crudos)
- **Explicación:** Se ha detectado un archivo CSV que contiene datos de precios de mercado / velas OHLC en lugar de un **historial de operaciones cerradas** (Profit & Loss / PnL). Tomar precios de mercado como ganancias de trading genera falsos Profit Factors (como el falso PF 999.00).

## 2. Reglas Auditadas y Perfil de Fricción del Bróker
- **Reglas Declaradas:** {rules_text if rules_text and rules_text.strip() else "No especificadas."}
- **Fricción:** Comisión: {broker_comm} bps | Slippage: {broker_slip} bps.

## 3. Hoja de Ruta de Mejora (3 Acciones Concretas)
1. **Exportar Historial de Operaciones Cerradas:** Exporta desde TradingView Strategy Tester o MetaTrader 5 Report el CSV con la columna **Profit / PnL** de trades cerrados.
2. **Evitar Uso de Precios como Ganancias:** No utilices precios de mercado (Close/Open) como vector de rendimiento financiero.
3. **Re-Auditar:** Vuelve a cargar el CSV correcto en la Pestaña 2.
"""
            return {
                "success": False, "dictamen": err_dict, "n_trades": 0,
                "pf_orig": 0.0, "pf_stress": 0.0, "max_dd_s": 0.0, "best_bps": 0.0, "p_value": 1.0,
                "observed_sharpe": 0.0, "eq_orig": [account_capital], "eq_stress": [account_capital],
                "report_md": rep_md, "broker_display_name": broker_display_name
            }
        
        if pnl_cols:
            series_pnl = pd.to_numeric(df_clean[pnl_cols[0]], errors="coerce").dropna()
        else:
            num_cols = df_clean.select_dtypes(include=[np.number]).columns
            series_pnl = pd.to_numeric(df_clean[num_cols[-1]], errors="coerce").dropna() if len(num_cols) > 0 else pd.Series([], dtype=float)
    else:
        series_pnl = pd.Series(data_input).dropna()

    n_trades = len(series_pnl)
    if n_trades < 30:
        err_dict = "🔴 No Validada (Azar / Sin Edge)"
        rep_md = f"""# 🏛️ INFORME FORENSE INSTITUCIONAL - MUESTRA INSUFICIENTE (CSV)
**Bróker:** {broker_display_name} | **Trades:** {n_trades} | **Dictamen:** {err_dict}

## 1. Resumen Ejecutivo y Veredicto del Semáforo
- **Veredicto:** 🔴 **No Validada (Azar / Sin Edge)** (Muestra Insuficiente < 30 trades)
- **Explicación:** Se requieren al menos 30 trades independientes para significancia estadística.

## 2. Hoja de Ruta de Mejora
1. Extiende el periodo de backtest.
2. Acumula al menos 50-100 operaciones.
3. Re-audita el historial completo.
"""
        return {
            "success": False, "dictamen": err_dict, "n_trades": n_trades,
            "pf_orig": 0.0, "pf_stress": 0.0, "max_dd_s": 0.0, "best_bps": 0.0, "p_value": 1.0,
            "observed_sharpe": 0.0, "eq_orig": [account_capital], "eq_stress": [account_capital],
            "report_md": rep_md, "broker_display_name": broker_display_name
        }

    eq_orig = [account_capital]
    for p in series_pnl: eq_orig.append(eq_orig[-1] + float(p))
    wins_o = series_pnl[series_pnl > 0]
    loss_o = series_pnl[series_pnl < 0]
    
    # ELIMINAR FALSO PF 999.00: Cap at 99.99 if no losses
    if len(loss_o) == 0 or abs(loss_o.sum()) == 0:
        pf_orig = 99.99 if len(wins_o) > 0 else 0.0
    else:
        pf_orig = float(wins_o.sum()) / float(abs(loss_o.sum()))
    
    s_rate, c_rate, tail = broker_slip / 10000.0, broker_comm / 10000.0, broker_tail
    th_tail = np.percentile(series_pnl, 15) if len(series_pnl) > 10 else 0.0
    pnl_stress = [float(p) - (10000.0 * c_rate) - (10000.0 * s_rate * (tail if p < th_tail else 1.0)) for p in series_pnl]
    eq_stress = [account_capital]
    for p in pnl_stress: eq_stress.append(eq_stress[-1] + p)
    
    wins_s = np.array(pnl_stress)[np.array(pnl_stress) > 0]
    loss_s = np.array(pnl_stress)[np.array(pnl_stress) < 0]
    
    if len(loss_s) == 0 or abs(loss_s.sum()) == 0:
        pf_stress = 99.99 if len(wins_s) > 0 else 0.0
    else:
        pf_stress = float(wins_s.sum()) / float(abs(loss_s.sum()))
    
    arr_s = np.array(eq_stress)
    max_dd_s = abs(float(((arr_s - np.maximum.accumulate(arr_s)) / np.maximum.accumulate(arr_s) * 100.0).min())) if len(arr_s) > 0 else 0.0
    best_bps = (sum(series_pnl) / (len(series_pnl) * account_capital)) * 10000.0 if len(series_pnl) > 0 and account_capital > 0 else 0.0
    
    ev_orig = float(series_pnl.mean()) if len(series_pnl) > 0 else 0.0
    ev_stress = float(np.mean(pnl_stress)) if len(pnl_stress) > 0 else 0.0

    observed_sharpe = (np.mean(series_pnl) / np.std(series_pnl, ddof=1)) * np.sqrt(252) if np.std(series_pnl, ddof=1) > 0 else 0.0
    np.random.seed(42)
    perm_sharpes = []
    for _ in range(1000):
        shuffled = np.random.permutation(series_pnl)
        s_std = np.std(shuffled, ddof=1)
        perm_sharpes.append((np.mean(shuffled) / s_std) * np.sqrt(252) if s_std > 0 else 0.0)
    p_value = float(np.mean(np.array(perm_sharpes) >= observed_sharpe))
    
    # COHERENCIA ESTRICTA ENTRE SEMÁFORO Y TEST DEL MONO / BEST / PF
    if p_value >= 0.05 or pf_stress <= 1.0 or best_bps < 5.0:
        semaforo = "🔴 No Validada (Azar / Sin Edge)"
    elif best_bps >= 15.0:
        semaforo = "🟢 Robusto"
    else:
        semaforo = "🟡 Sensible a Costos"

    rules_doc = rules_text.strip() if rules_text and rules_text.strip() else "No especificadas."
    
    # Mensajes de interpretación extraídos fuera del f-string para evitar backslashes en expresiones
    msg_robusto = 'La estrategia demuestra un borde estadístico genuino ($p < 0.05$) y una sólida tolerancia a los costos de fricción del bróker ($BEST \\ge 15\\text{ bps}$).'
    msg_sensible = 'La estrategia demuestra un borde estadístico genuino ($p < 0.05$), aunque presenta sensibilidad moderada a los costos ($5 \\le BEST < 15\\text{ bps}$).'
    msg_no_valida = 'La estrategia NO supera los filtros de robustez institucional. Presenta un $p$-value del Test del Mono $\\ge 0.05$ (explicable por azar), un Profit Factor estresado $\\le 1.0$, o una tolerancia a fricciones insuficiente ($BEST < 5\\text{ bps}$). Operarla en vivo con dinero real conlleva alto riesgo de ruina por costos de bróker.'
    
    report_md = f"""# 🏛️ INFORME FORENSE INSTITUCIONAL DE HISTORIAL EXTERNO (CSV)

---

## 1. Resumen Ejecutivo y Veredicto del Semáforo
- **Bróker Auditado:** `{broker_display_name}`
- **Total de Operaciones Analizadas:** `{n_trades}`
- **Veredicto del Semáforo:** **{semaforo}**
- **Interpretación Pedagógica:** 
  {msg_robusto if best_bps >= 15.0 and p_value < 0.05 and pf_stress > 1.0 else (msg_sensible if 5.0 <= best_bps < 15.0 and p_value < 0.05 and pf_stress > 1.0 else msg_no_valida)}

---

## 2. Reglas Auditadas y Perfil de Fricción del Bróker
- **Reglas Declaradas de la Estrategia:** 
  > {rules_doc}
- **Parámetros de Fricción Aplicados:**
  - **Capital Inicial de Cuenta:** `${account_capital:,.2f}`
  - **Comisión Fija por Trade:** `{broker_comm:.1f} bps`
  - **Deslizamiento (Slippage Base):** `{broker_slip:.1f} bps`
  - **Multiplicador de Cola Pesada (Tail Risk):** `{broker_tail:.1f}x` (aplicado al percentil 15 de peor desempeño)

---

## 3. Tabla Comparativa de Degradación (Original vs. Estresada)

| Métrica Clave | Backtest Original | Backtest Estresado (Bróker Real) | Impacto / Degradación |
| :--- | :---: | :---: | :--- |
| **Profit Factor (PF)** | `{pf_orig:.2f}` | `{pf_stress:.2f}` | `{(pf_stress - pf_orig):+.2f}` |
| **Esperanza Matemática (EV / Trade)** | `${ev_orig:,.2f}` | `${ev_stress:,.2f}` | `{(ev_stress - ev_orig):+.2f}` |
| **Max Drawdown (Max DD)** | `0.00%` (Ideal) | `{max_dd_s:.2f}%` | `-` |
| **Tolerancia a Deslizamiento (BEST)** | - | `{best_bps:.2f} bps` | Margen de seguridad contra slippage |
| **Test del Mono (p-value, 1,000 sims)** | - | `{p_value:.5f}` | `{'Aceptado (Alpha Genuino)' if p_value < 0.05 else 'Rechazado (Azar)'}` |

---

## 4. Diagnóstico Forense: ¿Por qué falla o dónde está el riesgo?
- **Análisis de Frecuencia y Sobre-operación:** Con `{n_trades}` trades analizados, la estrategia {'mantiene una frecuencia adecuada' if n_trades >= 50 else 'muestra una muestra reducida que incrementa la varianza muestral'}.
- **Margen Bruto vs. Spread del Bróker:** {'El margen por operación supera holgadamente el costo combinado de comisión y deslizamiento.' if best_bps >= 15.0 else 'El margen bruto por operación es estrecho, lo que significa que el spread y las comisiones del bróker consumen una parte crítica de la ventaja matemática.'}
- **Dependencia de Rachas (Tail Risk):** La simulación de colas pesadas (`{broker_tail}x` en el peor 15% de trades) revela cómo el sistema soporta eventos de alta volatilidad o deslizamiento extremo en aperturas de sesión y noticias macroeconómicas.

---

## 5. Hoja de Ruta de Mejora (3 Acciones Concretas)
1. **Filtrado de Régimen de Mercado:** Incorporar un filtro de volatilidad o tendencia (ej. Exponente de Hurst $H > 0.55$ o SMA de 200 periodos) para evitar operar en mercados laterales o ruidosos donde las comisiones erosionan la ganancia.
2. **Optimización de la Relación Riesgo:Beneficio (R:R):** Ampliar el objetivo de Take Profit o ajustar el Stop Loss dinámico para elevar la esperanza matemática por trade por encima de los costos de fricción de `{broker_comm + broker_slip:.1f} bps`.
3. **Reducción de Frecuencia Operativa:** Eliminar las entradas marginales de menor convicción para disminuir la exposición acumulada a comisiones de bróker, priorizando calidad sobre cantidad de operaciones.

---
*Generado por QuantLab Institutional Forensic Engine - 2026*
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


tab1, tab2 = st.tabs(["🔬 Laboratorio de Reglas y Backtest", "📂 Auditar CSV Externo (TradingView / MT5)"])

with tab1:
    st.title("🧪 QuantLab Institutional – Probador de Estrategias No-Code")
    st.caption("Auditoría forense con Deflated Sharpe Ratio, Test del Mono, Análisis de Régimen (Hurst/OU) y Generador Fase 4.")

    with st.expander("📘 Guía Rápida: Cómo Auditar tu Estrategia Paso a Paso", expanded=False):
        st.markdown(r"""
        ### 🎛️ Cómo Rellenar la Barra Lateral Paso a Paso (Si es tu Primera Vez)

        Si nunca has usado una herramienta de auditoría cuantitativa, sigue esta guía rápida para saber **qué tocar y qué dejar intacto**:

        * **1. 🧪 Configuración de Auditoría (Mercado y Temporalidad):**
          * **Clase de Activo y Símbolo:** Elige el mercado (*Criptomonedas, Índices, Acciones, Forex*) y el activo que operas (ej. `BTC-USD`, `EURUSD=X`, `QQQ`).
          * **Temporalidad:** Usa **`1D` (Diario)** o **`1H` / `4H`** para análisis directo desde internet. *Nota importante:* Si operas en **5 minutos (`5m`) o 1 minuto (`1m`)**, los servidores gratuitos limitan el historial intradía; en ese caso, exporta tu archivo desde TradingView o MetaTrader 5 y súbelo en la segunda pestaña (**`📂 Auditar CSV Externo`**).
          * **Historial y Mínimo de años:** Déjalos en sus valores por defecto (`5.50` y `5.00`) para asegurar que haya suficientes ciclos de mercado.

        * **2. 📊 Deflated Sharpe Ratio (Qué dejar intacto):**
          * **Nº de ensayos (`N`):** Si es la **primera vez** que pruebas esta idea, cámbialo a **`1`** (o déjalo en `5`). Solo súbelo a `20` o `50` si ya estuviste probando muchas variantes antes.
          * **Tasa libre de riesgo anual (`0,0000`) y Factor de anualización:** **¡Déjalos intactos!** El sistema los ajusta automáticamente (`365` para Cripto y `252` para Bolsa/Forex).

        * **3. 🧠 Estrategia a Auditar (Cómo Escribir tu Regla Manual):**
          * En **Estrategia a auditar**, selecciona **`Regla Personalizada (No-Code / Lenguaje Natural)`** (o `Custom Rule`) para escribir tu propia estrategia en español sin saber programar.
          * **¿Cómo dejar un parámetro desactivado o en `0`?** Si tu estrategia **no usa** Stop Loss fijo, Take Profit fijo o límite de tiempo, pon **`0`** en ese campo y el motor usará únicamente tu regla de salida en el gráfico.

        * **4. 🏛️ Selector de Bróker, Capital y 💸 Costos:**
          * **Bróker / Pasarela:** Elige el más parecido al tuyo para que el sistema descuente automáticamente las comisiones y el spread reales.
          * **Capital y Riesgo por Operación:** Por defecto viene en `$100,000` y `1.00%` de riesgo por operación (estándar de cuentas de fondeo). Puedes ajustarlo a tu cuenta real.
          * **💸 Costos de Transacción (override):** **Déjalo desmarcado** a menos que conozcas exactamente cuánto pagas en comisiones por lote y quieras escribirlo tú mismo.

        ---

        ### 📘 Guía Rápida: Cómo Auditar tu Estrategia Paso a Paso

        1. **Cómo Elegir Activo y Clase de Activo:**
           - En el panel lateral, selecciona la clase de activo (*Criptomonedas, Índices Bursátiles, Acciones / ETFs, Commodities, Forex*) y el símbolo o ticker (o ingresa un símbolo manual). Esto asegura una ingesta de datos limpios y la correcta aplicación de fricciones.

        2. **Qué Significa el Número de Ensayos (`n_trials`) para Evitar Data Mining:**
           - El parámetro `n_trials` ($N$) indica cuántas configuraciones o backtests probaste antes de decidir la estrategia. Cuanto mayor es $N$, mayor es la probabilidad de sobreajuste (*overfitting*). El **Deflated Sharpe Ratio (DSR)** penaliza automáticamente el Sharpe observado para descontar la suerte estadística.

        3. **Cómo Leer el Semáforo DSR, Test del Mono y Exponente de Hurst:**
           - **Semáforo DSR:** 🟢 Aprobada (rendimiento genuino), 🟡 Marginal (precaución) o 🔴 Descartada (explicable por azar).
           - **Test del Mono (White's Reality Check):** Evalúa si la estrategia supera a 1,000 permutaciones aleatorias (p-value < 0.05).
           - **Exponente de Hurst ($H$):** Mide la estructura fractal del activo (tendencial $H > 0.55$, reversión a la media $H < 0.45$, o ruido $H \approx 0.50$).
           - **WFER (Walk-Forward Efficiency Ratio):** Mide si la ventaja estadística se mantiene fuera de muestra (se exige >= 50%).
           - **CPCV (Combinatorial Purged Cross-Validation):** Valida la consistencia en múltiples particiones cruzadas sin filtración de datos futuros (look-ahead bias).

        4. **Cómo Usar el Re-Testeo y Descargar el Código Pine Script / Manual:**
           - Utiliza el **Diagnóstico de Rescate y Re-Testeo** para aplicar ajustes guiados anti-overfitting y re-evaluar con penalización de ensayos.
           - Si la estrategia supera los filtros (🟢 o 🟡), genera y descarga la **Ficha Técnica Operativa (.md)** y el **Código Pine Script v5 (.pine)** para TradingView.

        0. **🔭 Paso Previo Recomendado — Radiografía Estadística del Activo (AED In-Sample):**
           - Antes de optimizar reglas, revisa la **Radiografía Previa del Activo (70% In-Sample)**: mide la autocorrelación diaria, el retorno tras cierres extremos (**IBS**) y **RSI(2)** para saber si el mercado favorece **reversión a la media** o **continuación de tendencia**, manteniendo sellado el **30% Out-of-Sample** en la bóveda.

        5. **📂 Cómo Usar la Auditoría de CSV Externo y Leer la Métrica BEST:**
           - **Qué puedes esperar:** Sube 1 o varios CSVs (hasta 200 MB, tanto de operaciones cerradas de TradingView/MT5 como de velas OHLCV con reglas escritas) y pulsa el botón manual de inicio.
           - **Qué significa BEST (Break-Even Slippage Tolerance):** Los *basis points* (bps) máximos de deslizamiento y spread extra que soporta la estrategia antes de que su esperanza matemática caiga a cero (🟢 > 15 bps robusto, 🟡 5–15 bps sensible, 🔴 < 5 bps frágil).
        """)

    if not run_audit:
        st.info("Configure los parámetros en la barra lateral y pulse **EJECUTAR AUDITORÍA INSTITUCIONAL**.")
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
                    st.error(f"❌ Error en ingesta de datos: {e}")
                    st.stop()

            with st.expander("📋 Ficha de Trazabilidad de Datos", expanded=True):
                ingestion.print_banner()
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Proveedor", ingestion.provider_used)
                col2.metric("Velas cerradas", f"{ingestion.rows:,}")
                col3.metric("Rango temporal", f"{ingestion.span_years:.2f} años")
                col4.metric("≥ 5 años", "✅ VERIFICADO" if ingestion.is_min_span_valid else "⚠️ INSUFICIENTE")
                st.caption(f"UTC: {ingestion.start_utc} → {ingestion.end_utc} | Costos: {ingestion.commission_bps:.1f} bps comm + {ingestion.slippage_bps:.1f} bps slip")

            # --- LABORATORIO CIENTIFICO INTEGRADO (AED IN-SAMPLE · BOVEDA OOS · ANTI LOOK-AHEAD · MESETA) ---
            boveda_info = particionar_boveda_oos(df, ratio_is=0.70)
            aed_res = ejecutar_aed_insample(boveda_info["df_is"])
            la_res = auditar_lookahead_recursivo(boveda_info["df_is"])
            zr_res = evaluar_zonas_robustas(boveda_info["df_is"], friction_bps=_resolve_friction_bps(asset_class))

            with st.expander("🔭 Radiografía Previa del Activo (AED In-Sample) & Bóveda OOS Sellada", expanded=True):
                st.caption("Diagnóstico previo sobre el 70% inicial (In-Sample) para verificar si la lógica de tu estrategia encaja con la naturaleza del activo antes de abrir el 30% Out-of-Sample.")
                b1, b2, b3, b4 = st.columns(4)
                b1.metric("Tramo In-Sample (70%)", f"{boveda_info['barras_is']} barras", f"Hasta {boveda_info['fecha_corte']}")
                b2.metric("Bóveda OOS (30%)", f"{boveda_info['barras_oos']} barras", "🔒 Sellada" if not st.session_state.get("boveda_oos_abierta") else "🔓 Abierta")
                b3.metric("Chequeo Anti Look-Ahead", "OK (0 sesgos)" if la_res["aprobado"] else "ALERTA", f"{la_res['cortes']} cortes verificados")
                b4.metric("Meseta de Robustez", f"{zr_res['pct_rentable']}% vecinos", "Sólida" if zr_res["es_meseta"] else "Sensible")

                if aed_res.get("valido"):
                    st.info(f"**Personalidad del Activo (In-Sample):** {aed_res['diagnostico']} (Autocorrelación retardo 1: `{aed_res['autocorr_1']}` · Días alcistas: `{aed_res['dias_alcistas_pct']}%`)")

                sub_aed, sub_zr, sub_oos = st.tabs([
                    "📊 Tablas AED (IBS y RSI2 en IS)",
                    "🏔️ Rejilla de Zonas Robustas",
                    "🔐 Bóveda Out-of-Sample (30% Ciego)"
                ])

                with sub_aed:
                    if aed_res.get("valido"):
                        ca1, ca2 = st.columns(2)
                        with ca1:
                            st.markdown("**Retorno Siguiente Vela por Quintil IBS (In-Sample)**")
                            if not aed_res["tabla_ibs"].empty:
                                st.dataframe(aed_res["tabla_ibs"], use_container_width=True)
                        with ca2:
                            st.markdown("**Retorno a 3 Velas por Tramo RSI(2) (In-Sample)**")
                            st.dataframe(aed_res["tabla_rsi"], use_container_width=True)

                with sub_zr:
                    st.markdown(f"**Estabilidad Paramétrica:** {zr_res['veredicto']} (PF medio vecinos: `{zr_res['pf_medio']}`)")
                    st.dataframe(zr_res["tabla"], use_container_width=True, height=200)

                with sub_oos:
                    if not st.session_state.get("boveda_oos_abierta", False):
                        st.warning(f"🔒 Bóveda OOS sellada (SHA-256: `{boveda_info['hash_oos'][:16]}...`). Revisa primero los resultados In-Sample y la auditoría forense inferior antes de abrir los datos ciegos.")
                        if st.button("🔓 Autorizar Apertura de Bóveda Out-of-Sample", key="btn_abrir_oos_tab1"):
                            st.session_state["boveda_oos_abierta"] = True
                            st.rerun()
                    else:
                        st.success("🔓 Bóveda Out-of-Sample abierta bajo autorización explícita del usuario.")
                        oos_aed = ejecutar_aed_insample(boveda_info["df_oos"])
                        if oos_aed.get("valido"):
                            oa1, oa2, oa3 = st.columns(3)
                            oa1.metric("Barras Ciegas OOS", f"{oos_aed['barras_is']}")
                            oa2.metric("Autocorrelación OOS", f"{oos_aed['autocorr_1']}")
                            oa3.metric("Volatilidad Anual OOS", f"{oos_aed['volatilidad_anual_pct']}%")

            if strategy_name == "Personalizada (Escribir regla)":
                strategy_fn = custom_rule_strategy
            else:
                strategy_fn = STRATEGY_MAP.get(strategy_name, macro_trend_momentum)

            param_items = [item for item in strategy_kwargs.items() if not isinstance(item[1], (str, bool)) and item[0] not in ("rule_text", "custom_name", "seed")]
            robust_param1 = param_items[0] if param_items else ("rsi_thresh", 30.0)
            robust_param2 = param_items[1] if len(param_items) > 1 else robust_param1
            param_grid = build_param_grid(strategy_kwargs)

            with st.spinner("Ejecutando batería de tortura estadística (WFA, Robustez, Mono, CPCV, CPS, Hurst, OU, DSR)..."):
                try:
                    audit_result = run_institutional_audit(
                        ingestion=ingestion,
                        strategy_fn=strategy_fn,
                        strategy_kwargs=effective_strategy_kwargs,
                        param_grid=param_grid,
                        robust_param1=robust_param1,
                        robust_param2=robust_param2,
                    )
                except ValueError as ve:
                    st.error(
                        f"⚠️ **Regla o datos inválidos:** {ve}\n\n"
                        "**Ejemplos de sintaxis soportada en Estrategia Personalizada:**\n"
                        "- **Calendario:** `fin de mes`, `inicio de mes`, `lunes`, `viernes` *(requiere DatetimeIndex)*\n"
                        "- **Acción del precio y velas:** `cierre > apertura`, `inside bar`, `outside bar`, `ibs < 0.25`, `orb`\n"
                        "- **Rupturas y rachas:** `ruptura de 20`, `donchian(20)`, `barrido 20`, `3 dias rojos`, `racha bajista 3`\n"
                        "- **Retornos y volatilidad:** `momentum(10) > 2%`, `zscore(20) < -2`, `squeeze`, `expansion atr`, `fade gap`\n"
                        "- **Indicadores explícitos:** `close > sma(50)`, `cierre > ema(20)`, `sma(20) > sma(50)`, `rsi(14) < 30`\n"
                        "- **Salida opcional por tiempo:** añade `salir en 3 barras` o `mantener 5 dias`"
                    )
                    st.stop()
                except Exception as e:
                    tb_str = traceback.format_exc()
                    st.error(f"❌ Error en auditoría: {e}\n```python\n{tb_str}\n```")
                    st.stop()

            # Cálculo de Max Drawdown y recalibración de DSR con ensayos efectivos (penalizados si hubo retest)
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

            # Extracción segura de Profit Factor (pf) con cálculo de respaldo si no está presente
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
            with st.expander("🧩 Core Logic Estructurado que Ejecutó el Backtest", expanded=True):
                core_logic_display = {
                    "Estrategia Seleccionada": strategy_name,
                    "Nombre Asignado": custom_strategy_name,
                    "Regla / Lógica en Lenguaje Natural": custom_rule_text if strategy_name == "Personalizada (Escribir regla)" else f"Preset Institucional: {strategy_name}",
                    "Parámetros Configurados": strategy_kwargs,
                    "Modelo Temporal": "Cero Look-Ahead Bias: Generación al cierre (t), ejecución en apertura siguiente (t+1)",
                    "Gestión de Riesgo": f"Capital: ${account_capital:,.2f} | Riesgo por trade: {risk_pct_trade}% | Fricciones: Comisión y Slippage reales"
                }
                st.json(core_logic_display)

            st.markdown("---")
            st.header("📈 Dictamen de Auditoría Institucional")

            def style_verdict(verdict: str) -> str:
                if "🟢" in verdict:
                    return f'<span style="color:#00E676;font-weight:700;font-size:1.2rem;">{verdict}</span>'
                if "🟡" in verdict:
                    return f'<span style="color:#FFB300;font-weight:700;font-size:1.2rem;">{verdict}</span>'
                return f'<span style="color:#FF1744;font-weight:700;font-size:1.2rem;">{verdict}</span>'

            col_verdict, col_prob, col_sharpe = st.columns([2, 1, 1])
            with col_verdict:
                st.markdown("### Semáforo DSR (Anti-Minería de Datos)")
                st.markdown(style_verdict(dsr.get("verdict", "🔴 DESCARTADA")), unsafe_allow_html=True)
                st.caption(f"Probabilidad genuina (p): **{dsr.get('prob_genuine', 0):.2%}**  \n"
                           f"Sharpe observado: **{dsr.get('observed_sharpe', 0):.2f}**  \n"
                           f"Sharpe deflactado: **{dsr.get('deflated_sharpe', 0):.2f}**  \n"
                           f"E[max SR|null] (N={dsr.get('n_trials', '?')}): **{dsr.get('expected_max_sharpe_null', 0):.2f}**")

            with col_prob:
                st.metric("Prob. Genuina (p)", f"{dsr.get('prob_genuine', 0):.2%}",
                          "Probabilidad de que el Sharpe observado no sea producto de sesgada selección.")
                st.metric("Asimetría (γ₃)", f"{dsr.get('skewness', 0):.3f}", "Asimetría de retornos.")
                st.metric("Curtosis (γ₄)", f"{dsr.get('kurtosis', 0):.3f}", "Curtosis (normal = 3.0).")

            with col_sharpe:
                st.metric("Sharpe Neto (anual.)", f"{sharpe_net:.2f}", "Sharpe neto de costos.")
                st.metric("Profit Factor", f"{pf:.2f}", "Ganancias brutas / |Pérdidas brutas|.")

            st.markdown("---")
            st.subheader("🐒 Test del Mono / White's Reality Check (1,000 permutaciones)")
            col_m1, col_m2, col_m3 = st.columns(3)
            col_m1.metric("p-value Sharpe", f"{monkey.get('p_value', 1.0):.5f}", "Proporción de permutaciones que igualan o superan el Sharpe observado.")
            col_m2.metric("Alpha Validado", "✅ SÍ" if monkey.get("alpha_validated") else "❌ NO", "p < 0.05 y Sharpe > 0 ⇒ Alpha genuino.")
            col_m3.metric("Sharpe Observado", f"{monkey.get('observed_sharpe', 0):.2f}", "Sharpe anualizado vs distribución nula.")
            with st.expander("Detalles de la distribución nula (percentiles)"):
                st.json(monkey.get("percentiles", {}))

            st.subheader("🧬 Análisis de Régimen Estocástico (ADN del Activo)")
            col_h1, col_h2, col_h3, col_h4 = st.columns(4)
            col_h1.metric("Exponente Hurst (H)", f"{hurst.get('hurst_exponent', 0):.3f}", "H > 0.55 ⇒ Tendencia | H < 0.45 ⇒ Reversión | H ≈ 0.50 ⇒ Ruido.")
            col_h2.metric("R² Ajuste Log-Log", f"{hurst.get('r_squared', 0):.3f}", "Calidad del escalamiento.")
            col_h3.metric("Régimen", hurst.get('regime', 'N/A'), "Clasificación automática fractal.")
            col_h4.metric("Vida Media OU (velas)", f"{ou.get('half_life_bars', float('inf')):.1f}", "Tiempo medio de reversión (Ornstein-Uhlenbeck).")
            with st.expander("Parámetros OU completos"):
                st.json({k: (v if not isinstance(v, float) or not (v == float('inf') or v != v) else "inf") for k, v in ou.items()})

            st.subheader("📋 Resumen de Validación por Fases")
            phase_cols = st.columns(4)
            phase_cols[0].metric("Fase 1 (WFA + Robustez + Mono)", "✅ PASS" if all([wfa.get("is_adaptable"), robust.get("is_robust"), monkey.get("alpha_validated")]) else "❌ FAIL")
            phase_cols[1].metric("WFER (Pardo)", f"{wfa.get('wfer_pct', 0):.1f}%", "Walk-Forward Efficiency Ratio ≥ 50%")
            phase_cols[2].metric("Robustez ±5%", robust.get("status", "N/A"), "Estabilidad de parámetros")
            phase_cols[3].metric("CPS Latencia (1 vela)", f"{cps.get('one_bar_decay_pct', 0):.1f}% caída PF", "Penalización por retardo ≤ 25%")

            phase_cols2 = st.columns(4)
            phase_cols2[0].metric("CPCV (Prado)", f"{cpcv.get('pct_positive_paths', 0):.0f}% paths > 0", "Combinatorial Purged CV")
            phase_cols2[1].metric("Estado CPCV", cpcv.get("status", "N/A"))
            phase_cols2[2].metric("Dictamen Final", verdict, "Veredicto global")
            phase_cols2[3].metric("Fase 4 Despliegue", "🟢 LISTO" if verdict == "INSTITUTIONAL_ALPHA_APPROVED" else "🔴 BLOQUEADO", "Genera manual y Pine Script solo si aprueba Fase 1 y 2.")

            st.markdown("---")
            st.header("🛠️ Diagnóstico de Rescate y Re-Testeo (Anti-Overfitting)")

            # 1. Diagnóstico Inteligente de Fallos
            st.subheader("1. 🧠 Diagnóstico Inteligente de Fallos")

            h_val = hurst.get('hurst_exponent', 0.5)
            monkey_p = monkey.get('p_value', 1.0)
            alpha_ok = monkey.get('alpha_validated', False)
            dsr_prob = dsr.get('prob_genuine', 0.0)
            dsr_verd = dsr.get('verdict', '🔴 DESCARTADA')

            diagnostic_reasons = []

            if "Trend" in strategy_name or "Momentum" in strategy_name:
                if h_val < 0.48:
                    diagnostic_reasons.append(f"• **Conflicto de Régimen Fractal**: El activo presenta reversión a la media (Hurst H = {h_val:.3f} < 0.48), mientras que la estrategia es de tendencia.")
                elif 0.48 <= h_val <= 0.53:
                    diagnostic_reasons.append(f"• **Régimen de Ruido Aleatorio**: El Hurst H = {h_val:.3f} indica ausencia de memoria estadística clara.")
            elif "Mean Reversion" in strategy_name or "Connors" in strategy_name or "Pair Spread" in strategy_name or "Trap" in strategy_name:
                if h_val > 0.55:
                    diagnostic_reasons.append(f"• **Conflicto de Régimen Fractal**: El activo es fuertemente tendencial (Hurst H = {h_val:.3f} > 0.55), haciendo riesgoso operar reversión a la media.")

            if pf < 1.0:
                diagnostic_reasons.append(f"• **Deficiencia de Expectativa Matemática**: Profit Factor = {pf:.2f} (< 1.0).")
            elif pf < 1.15:
                diagnostic_reasons.append(f"• **Margen de Fricción Insuficiente**: Profit Factor ({pf:.2f}) vulnerable a costos reales.")

            if max_dd_val > 15.0:
                diagnostic_reasons.append(f"• **Exceso de Drawdown**: Max Drawdown de {max_dd_val:.1f}% supera el límite institucional (< 15%).")

            if not alpha_ok:
                diagnostic_reasons.append(f"• **Fallo en el Test del Mono (p = {monkey_p:.4f})**: Indistinguible de un proceso aleatorio.")

            if "🟢" not in dsr_verd and "🟡" not in dsr_verd:
                diagnostic_reasons.append(f"• **Penalización por Data Mining (DSR)**: {dsr_verd} (Prob. Genuina {dsr_prob:.2%}), reflejando sobreajuste por N = {effective_n_trials} ensayos.")

            if not diagnostic_reasons:
                diagnostic_reasons.append("• La estrategia cumple con los estándares cuantitativos básicos.")

            for reason in diagnostic_reasons:
                st.markdown(reason)

            # 2. Propuestas Concretas de Ajuste (Anti-Overfitting)
            st.subheader("2. 💡 Propuestas Concretas de Ajuste (Anti-Overfitting)")

            proposals = []
            if "Connors" in strategy_name or "RSI(2)" in strategy_name:
                proposals = [
                    {"id": 1, "title": "Bajar umbral RSI(2) a 5.0", "param_key": "rsi_threshold", "new_val": 5.0, "desc": "Filtra entradas prematuras exigiendo mayor sobreventa extrema."},
                    {"id": 2, "title": "Ajustar SMA de tendencia a 100", "param_key": "sma_trend_period", "new_val": 100, "desc": "Facilita participación en correcciones intermedias."},
                    {"id": 3, "title": "Ampliar SMA de salida a 10", "param_key": "sma_exit_period", "new_val": 10, "desc": "Incrementa permanencia para capturar rebotes y mejorar ratio R:R."},
                ]
            elif "Macro Trend" in strategy_name:
                proposals = [
                    {"id": 1, "title": "Aumentar Threshold a 1.5 ATR", "param_key": "threshold", "new_val": 1.5, "desc": "Reduce falsas rupturas en mercados laterales."},
                    {"id": 2, "title": "Ajustar SMA Tendencia a 100", "param_key": "sma_trend_period", "new_val": 100, "desc": "Adapta el filtro a ciclos ágiles."},
                    {"id": 3, "title": "Ajustar SMA Salida a 8", "param_key": "sma_exit_period", "new_val": 8, "desc": "Optimiza velocidad de salida."},
                ]
            elif "Pair Spread" in strategy_name:
                proposals = [
                    {"id": 1, "title": "Elevar Z-Score Entrada a 2.2", "param_key": "z_entry", "new_val": 2.2, "desc": "Exige mayor divergencia estadística."},
                    {"id": 2, "title": "Ampliar Lookback Z-Score a 40", "param_key": "lookback", "new_val": 40, "desc": "Estabiliza media de cointegración."},
                    {"id": 3, "title": "Ajustar Z-Score Stop a 2.5", "param_key": "z_stop", "new_val": 2.5, "desc": "Corta pérdidas rápidamente."},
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
                    {"id": 2, "title": f"Ajustar {p2_key} a 50", "param_key": p2_key, "new_val": 50, "desc": "Suaviza señal temporal."},
                    {"id": 3, "title": f"Optimizar {p3_key} a 10", "param_key": p3_key, "new_val": 10, "desc": "Mejora captura de beneficios."},
                ]

            for p in proposals:
                st.markdown(f"**Opción {p['id']}: {p['title']}**  \n* {p['desc']}")

            if not alpha_ok:
                st.warning("⚠️ **Advertencia Anti-Overfitting (Test del Mono Fallido)**: El Test del Mono no superó p < 0.05. La teoría cuantitativa institucional advierte que **esta estrategia no debe rescatarse por parámetros**, ya que el resultado será sobreajuste puro.")

            # 3. Botón Interactivo de Re-Testeo
            st.subheader("3. 🧪 Botón Interactivo de Re-Testeo")

            proposal_labels = [f"Opción {p['id']}: {p['title']}" for p in proposals]
            selected_proposal_label = st.selectbox("Selecciona la propuesta a probar:", proposal_labels, key="rescue_proposal_selectbox")

            col_bt1, col_bt2 = st.columns(2)
            with col_bt1:
                if st.button("🧪 Re-Testear con Nuevos Parámetros", type="primary", use_container_width=True, key="btn_execute_retest"):
                    chosen_p = next((p for p in proposals if f"Opción {p['id']}" in selected_proposal_label), proposals[0])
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
                    st.success(f"✅ Parámetro '{target_param}' actualizado a {target_val}. Ensayos N incrementados en +1 (Penalización DSR aplicada). Re-ejecutando...")
                    st.rerun()

            with col_bt2:
                if st.button("🔄 Restaurar Parámetros Originales", use_container_width=True, key="btn_reset_retest"):
                    st.session_state["retest_performed"] = False
                    st.session_state["retest_trials_added"] = 0
                    if "active_rescue_kwargs" in st.session_state:
                        del st.session_state["active_rescue_kwargs"]
                    if "previous_audit_metrics" in st.session_state:
                        del st.session_state["previous_audit_metrics"]
                    st.info("🔄 Parámetros restaurados al estado original.")
                    st.rerun()

            if st.session_state.get("retest_performed", False) and "previous_audit_metrics" in st.session_state:
                st.markdown("---")
                st.markdown("### 📊 Comparativa: Antes vs. Después del Re-Testeo")
                prev = st.session_state["previous_audit_metrics"]
                comp_cols = st.columns(4)
                comp_cols[0].metric("Sharpe Neto", f"{sharpe_net:.2f}", delta=f"{sharpe_net - prev['sharpe']:.2f}")
                comp_cols[1].metric("Profit Factor", f"{pf:.2f}", delta=f"{pf - prev['pf']:.2f}")
                comp_cols[2].metric("DSR Deflat.", f"{dsr.get('deflated_sharpe', 0):.2f}", delta=f"{dsr.get('deflated_sharpe', 0) - prev['dsr']:.2f}")
                comp_cols[3].metric("Ensayos N (DSR)", f"{effective_n_trials}", delta=f"+1 (Penalizado)")
                st.info(f"Dictamen Antes: **{prev['verdict']}** ➔ Dictamen Después: **{verdict}**")

            st.markdown("---")
            dsr_verdict = dsr.get("verdict", "🔴 DESCARTADA")
            can_deploy = ("🟢" in dsr_verdict) or ("🟡" in dsr_verdict)

            if can_deploy:
                st.success("✅ La estrategia supera el filtro anti-minería (DSR 🟢/🟡). Se puede generar la documentación de despliegue.")
                st.subheader("📦 Generador de Paquete de Despliegue (Fase 4)")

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
                        f"[ ] Filtro Régimen: Hurst H {'> 0.55' if regime_type == 'TREND_MOMENTUM' else '< 0.45'} confirmado.",
                        f"[ ] Gatillo: {strategy_name} señales causales validadas.",
                        "[ ] Costos: Slippage + Comisión ≤ umbral tolerado.",
                    ],
                    "exit_rules": [
                        "[ ] Stop Loss estructural activado (ATR / Z-Score).",
                        "[ ] Take Profit / Trailing Stop según reglas de la estrategia.",
                        "[ ] Invalidación de régimen (cambio de Hurst).",
                    ],
                    "max_tolerable_slippage_bps": 12.0,
                    "commission_bps": ingestion.commission_bps,
                }

                col_dl1, col_dl2 = st.columns(2)

                with col_dl1:
                    if st.button("📄 Generar Ficha Técnica Operativa (Markdown)", type="primary", use_container_width=True):
                        with st.spinner("Generando manual sistemático..."):
                            phase4_pkg = generate_phase4_deployment_package(deploy_payload)
                            manual_md = phase4_pkg["operational_manual_md"]
                            st.download_button(
                                label="⬇️ Descargar Manual Operativo (.md)",
                                data=manual_md,
                                file_name=f"MANUAL_OPERATIVO_{deploy_payload['name']}.md",
                                mime="text/markdown",
                                use_container_width=True,
                            )
                            with st.expander("Vista previa del Manual (primeros 3000 caracteres)"):
                                st.code(manual_md[:3000] + ("..." if len(manual_md) > 3000 else ""), language="markdown")

                with col_dl2:
                    if st.button("📊 Generar Pine Script v5 (TradingView)", type="primary", use_container_width=True):
                        with st.spinner("Generando código Pine Script v5..."):
                            phase4_pkg = generate_phase4_deployment_package(deploy_payload)
                            pine_code = phase4_pkg["pine_script_v5"]
                            st.download_button(
                                label="⬇️ Descargar Pine Script v5 (.pine)",
                                data=pine_code,
                                file_name=f"{deploy_payload['name']}_QuantLab.pine",
                                mime="text/plain",
                                use_container_width=True,
                            )
                            with st.expander("Vista previa del Pine Script (primeras 100 líneas)"):
                                st.code("\n".join(pine_code.splitlines()[:100]) + ("..." if len(pine_code.splitlines()) > 100 else ""), language="text")
            else:
                st.error("🔴 La estrategia **NO supera** el filtro anti-minería de datos (DSR 🔴 DESCARTADA). "
                         "No se genera documentación de despliegue institucional. "
                         "Considere: reducir N (ensayos), mejorar calidad de datos, cambiar de régimen o descartar la estrategia.")

            st.markdown("---")
            st.caption("QuantLab Institutional – Auditoría Cuantitativa Forense | Basado en Pardo (2008), López de Prado (2014, 2018), Aronson (2006), Grossman & Zhou (1993)")



with tab2:
    st.subheader("📂 Auditoría Forense de Historial Externo (TradingView / MT4 / MT5)")
    st.markdown("Esta sección somete operaciones ya exportadas a estrés real de bróker, cálculo de tolerancia al deslizamiento (BEST) y simulación de rachas.")

    if "resultado_csv_externo" not in st.session_state:
        st.session_state["resultado_csv_externo"] = None

    c1_up, c2_up = st.columns([3, 1])
    with c2_up:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🧪 Cargar CSV de Ejemplo (120 trades)", key="btn_csv_demo", use_container_width=True):
            np.random.seed(42)
            pnl_demo = np.random.normal(loc=20.0, scale=110.0, size=120)
            pnl_demo[15], pnl_demo[50] = -400.0, -480.0
            series_demo = pd.Series(pnl_demo)
            res_demo = process_csv_trades(series_demo, broker_display_name, account_capital, broker_slip, broker_comm, broker_tail, "Estrategia de Ejemplo Demo (120 trades)")
            st.session_state["resultado_csv_externo"] = res_demo
            gc.collect()
            st.success("✅ ¡CSV de ejemplo (120 trades) cargado y auditado con éxito!")
            st.rerun()

    with st.form("form_auditoria_csv_externo", clear_on_submit=False):
        reglas_csv_texto = st.text_area(
            "📝 Reglas de la estrategia auditada (Opcional — se incluirá en tu Informe Forense):",
            placeholder="Ej. Entrada por ruptura de máximo asiático, SL 1.5x ATR, TP 3x ATR...",
            height=80,
            key="reglas_csv_input"
        )
        uploaded_files = st.file_uploader(
            "Arrastra o selecciona uno o múltiples archivos CSV (trades o velas OHLC, hasta 200 MB)",
            type=["csv"],
            accept_multiple_files=True,
            key="uploader_csv_externo"
        )
        iniciar_analisis_csv = st.form_submit_button("🚀 Iniciar Análisis Forense de la Estrategia", type="primary", use_container_width=True)

    if iniciar_analisis_csv:
        st.session_state["resultado_csv_externo"] = None
        with st.spinner("Consolidando archivos con lector universal (sep=None, engine='python'), liberando RAM y ejecutando auditoría forense..."):
            try:
                if uploaded_files:
                    dfs = []
                    for f in uploaded_files:
                        try:
                            f.seek(0)
                            df_temp = pd.read_csv(f, sep=None, engine="python")
                            dfs.append(df_temp)
                        except Exception:
                            try:
                                f.seek(0)
                                df_temp = pd.read_csv(f, sep=",")
                                dfs.append(df_temp)
                            except Exception:
                                try:
                                    f.seek(0)
                                    df_temp = pd.read_csv(f, sep=";")
                                    dfs.append(df_temp)
                                except Exception:
                                    pass
                    if dfs:
                        df_concat = pd.concat(dfs, ignore_index=True)
                        gc.collect()
                        df_concat.columns = [str(c).replace('<', '').replace('>', '').strip().lower() for c in df_concat.columns]
                        time_cols = [c for c in df_concat.columns if any(x in str(c).lower() for x in ["time", "date", "fecha", "timestamp", "datetime", "hora"])]
                        if time_cols:
                            t_col = time_cols[0]
                            try:
                                df_concat[t_col] = pd.to_datetime(df_concat[t_col], errors="coerce")
                                df_concat = df_concat.sort_values(by=t_col).reset_index(drop=True)
                            except Exception:
                                pass
                        df_concat = df_concat.drop_duplicates().reset_index(drop=True)
                        reglas_texto_actual = st.session_state.get("reglas_csv_input", "")

                        res_audit = process_csv_trades(df_concat, broker_display_name, account_capital, broker_slip, broker_comm, broker_tail, reglas_texto_actual)
                        st.session_state["resultado_csv_externo"] = res_audit
                        del df_concat
                        gc.collect()
                        if res_audit.get("success", True):
                            st.success("✅ Análisis forense completado con éxito.")
                        else:
                            st.warning(res_audit.get("dictamen", "⚠️ Advertencia en auditoría."))
                else:
                    st.warning("⚠️ Por favor, suba al menos un archivo CSV o cargue el ejemplo de demostración.")
            except Exception as e:
                st.error(f"Error procesando archivos CSV: {e}")

    res_out = st.session_state.get("resultado_csv_externo", None)
    if res_out is not None and isinstance(res_out, dict):
        st.markdown("---")
        if not res_out.get("success", True):
            st.error(f"Dictamen: {res_out.get('dictamen', '🔴 MUESTRA INSUFICIENTE (< 30 trades)')}")
            st.markdown(res_out.get("report_md", ""))
            st.markdown("---")
            st.download_button(
                "⬇️ Descargar Informe Forense en Markdown (.md)",
                data=res_out.get("report_md", ""),
                file_name="Informe_Forense_EdgeValidator.md",
                mime="text/markdown",
                use_container_width=True
            )
        else:
            st.subheader("📊 Resultados de Estrés y Métricas Forenses")
            full_semaforo = res_out["dictamen"]
            if "🟢" in full_semaforo:
                short_semaforo = "🟢 Robusto"
                semaforo_box = st.success
            elif "🟡" in full_semaforo:
                short_semaforo = "🟡 Sensible"
                semaforo_box = st.info
            else:
                short_semaforo = "🔴 Frágil"
                semaforo_box = st.error

            mc1, mc2, mc3, mc4 = st.columns(4)
            mc1.metric("Métrica BEST", f"{res_out['best_bps']:.2f} bps")
            mc2.metric("Profit Factor", f"{res_out['pf_orig']:.2f} ➔ {res_out['pf_stress']:.2f}")
            mc3.metric("Max DD Estresado", f"{res_out['max_dd_s']:.2f}%")
            mc4.metric("Semáforo", short_semaforo)

            semaforo_box(f"**Evaluación de Semáforo:** {full_semaforo} (Trades analizados: {res_out['n_trades']}, p-value Mono: {res_out['p_value']:.4f})")

            st.markdown("---")
            st.subheader("📈 Curva de Capital: Original vs. Estresada (Submuestreada ≤ 1,000 puntos)")
            eq_orig = res_out["eq_orig"]
            eq_stress = res_out["eq_stress"]
            step = max(1, len(eq_orig) // 1000)
            eq_orig_plot = eq_orig[::step] if isinstance(eq_orig, list) else eq_orig.iloc[::step]
            eq_stress_plot = eq_stress[::step] if isinstance(eq_stress, list) else eq_stress.iloc[::step]
            st.line_chart(pd.DataFrame({"Original": eq_orig_plot, "Estresada": eq_stress_plot}))

            st.markdown("---")
            st.download_button(
                "⬇️ Descargar Informe Forense en Markdown (.md)",
                data=res_out.get("report_md", ""),
                file_name="Informe_Forense_EdgeValidator.md",
                mime="text/markdown",
                use_container_width=True
            )
    else:
        st.info("ℹ️ Sube uno o varios archivos CSV (o haz clic en **'🧪 Cargar CSV de Ejemplo (120 trades)'**) y pulsa **'🚀 Iniciar Análisis Forense de la Estrategia'** para ver la auditoría.")

st.markdown("---")
st.subheader("🌉 Puente de Validación con MetaTrader 5 (Seguro para Cloud)")
with st.expander("🔌 Conexión Local y Exportación MQL5 (.mq5 y .set)", expanded=False):
    try:
        import MetaTrader5 as mt5
        if mt5.initialize(): st.success("✅ Conectado con MT5 local."); mt5.shutdown()
        else: st.info("ℹ️ MT5 no activo.")
    except Exception: st.info("ℹ️ Entorno cloud seguro (MT5 no disponible).")

    c1, c2 = st.columns(2)
    mq5_str, set_bytes = generar_paquete_mql5_real(symbol if "symbol" in locals() else "EURUSD", strategy_name if "strategy_name" in locals() else "EdgeValidatorStrategy")
    c1.download_button("⬇️ Descargar EA MQL5 Compilable (.mq5)", mq5_str, file_name=f"EdgeValidator_{symbol if 'symbol' in locals() else 'EA'}.mq5", mime="text/plain", use_container_width=True)
    c2.download_button("⬇️ Descargar Parámetros MT5 (.set UTF-16)", set_bytes, file_name=f"EdgeValidator_{symbol if 'symbol' in locals() else 'EA'}.set", mime="application/octet-stream", use_container_width=True)

st.markdown("---")
with st.expander("📝 Encuesta Beta: Ayúdanos a Mejorar Edge-Validator", expanded=False):
    st.markdown("¡Tu opinión es vital para pulir Edge-Validator! Por favor, responde este breve formulario:")
    
    if "survey_submitted" not in st.session_state:
        st.session_state["survey_submitted"] = False
    if "survey_data" not in st.session_state:
        st.session_state["survey_data"] = {}

    with st.form("ux_survey_form"):
        rating = st.slider("Calificación de la experiencia (1 al 5)", min_value=1, max_value=5, value=5)
        what_to_improve = st.text_area("¿Qué mejorarías?", placeholder="Ej. Mayor velocidad, nuevas funcionalidades...")
        what_confusing = st.text_area("¿Qué te resultó confuso?", placeholder="Ej. Terminología DSR, interfaz...")
        something_failed = st.text_area("¿Algo no funcionó como esperabas?", placeholder="Ej. Error en carga o visualización...")
        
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
            st.success("¡Gracias! Tus respuestas se han guardado en la sesión.")

    if st.session_state.get("survey_submitted", False):
        sdata = st.session_state.get("survey_data", {})
        summary_text = f"""[ENCUESTA BETA - EDGE-VALIDATOR / QUANTLAB]
Rol: {sdata.get('rol', 'N/A').upper()}
Calificación: {sdata.get('rating', 5)} / 5
¿Qué mejorarías?: {sdata.get('what_to_improve', 'N/A')}
¿Qué resultó confuso?: {sdata.get('what_confusing', 'N/A')}
¿Algo falló?: {sdata.get('something_failed', 'N/A')}"""
        st.markdown("### 📋 Resumen listo para copiar y enviar por DM/correo:")
        st.code(summary_text, language="text")
        st.info("💡 Haz clic en el botón de copiar de arriba a la derecha del bloque de código para guardarlo o enviarlo por DM/correo sin riesgo de pérdida si el servidor reinicia.")

st.markdown("---")
st.caption("QuantLab Institutional – Auditoría Cuantitativa Forense")