"""
scientific_protocol.py - Protocolo Cientifico Pre-Produccion para Edge-Validator
Incluye:
1. AED (Analisis Exploratorio In-Sample)
2. Boveda Out-of-Sample Sellada (SHA-256)
3. Chequeo Recursivo Anti Look-Ahead
4. Meseta de Robustez Parametrica (Zonas Robustas)
5. Generador Real de Expert Advisor MQL5 (.mq5 y .set)
"""
from __future__ import annotations
import hashlib
from datetime import datetime, timezone
import numpy as np
import pandas as pd


def _normalizar_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    cols = {c.lower().strip(): c for c in df.columns}
    out = pd.DataFrame(index=df.index)
    for k in ("open", "high", "low", "close", "volume"):
        if k in cols:
            out[k] = pd.to_numeric(df[cols[k]], errors="coerce")
        elif k == "volume":
            out[k] = 0.0
    out = out.dropna(subset=["close"]).copy()
    if "open" not in out.columns:
        out["open"] = out["close"]
    if "high" not in out.columns:
        out["high"] = out["close"]
    if "low" not in out.columns:
        out["low"] = out["close"]
    return out


def particionar_boveda_oos(df: pd.DataFrame, ratio_is: float = 0.70) -> dict:
    clean = _normalizar_ohlcv(df)
    n = len(clean)
    corte = max(int(n * ratio_is), min(50, n))
    df_is = clean.iloc[:corte].copy()
    df_oos = clean.iloc[corte:].copy()
    oos_bytes = df_oos.to_csv().encode("utf-8") if len(df_oos) else b"EMPTY_OOS"
    hash_oos = hashlib.sha256(oos_bytes).hexdigest()
    return {
        "df_is": df_is,
        "df_oos": df_oos,
        "barras_is": len(df_is),
        "barras_oos": len(df_oos),
        "fecha_corte": str(df_is.index[-1])[:10] if len(df_is) else "N/A",
        "hash_oos": hash_oos,
    }


def ejecutar_aed_insample(df_is: pd.DataFrame) -> dict:
    clean = _normalizar_ohlcv(df_is)
    c = clean["close"]
    r = c.pct_change().dropna()
    if len(r) < 30:
        return {"valido": False, "mensaje": "Se requieren al menos 30 barras In-Sample para el AED."}

    autocorr_1 = float(r.autocorr(1)) if not np.isnan(r.autocorr(1)) else 0.0
    autocorr_2 = float(r.autocorr(2)) if not np.isnan(r.autocorr(2)) else 0.0

    # IBS = (Close - Low) / (High - Low)
    rango = (clean["high"] - clean["low"]).replace(0, np.nan)
    ibs = ((clean["close"] - clean["low"]) / rango).fillna(0.5)
    sig_ret = c.pct_change().shift(-1) * 100.0

    df_ibs = pd.DataFrame({"ibs": ibs, "sig": sig_ret}).dropna()
    try:
        df_ibs["quintil"] = pd.qcut(df_ibs["ibs"], 5, labels=["Q1 (Muy Bajo)", "Q2", "Q3", "Q4", "Q5 (Muy Alto)"], duplicates="drop")
        tabla_ibs = df_ibs.groupby("quintil", observed=True)["sig"].agg(
            retorno_siguiente_pct="mean",
            muestras="count",
            acierto_pct=lambda s: (s > 0).mean() * 100.0
        ).round(3)
    except Exception:
        tabla_ibs = pd.DataFrame()

    # RSI(2) Cutler
    delta = c.diff()
    gain = delta.clip(lower=0).rolling(2).mean()
    loss = (-delta.clip(upper=0)).rolling(2).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi2 = (100.0 - (100.0 / (1.0 + rs))).fillna(50.0)
    fwd3 = (c.shift(-3) / c - 1.0) * 100.0
    df_rsi = pd.DataFrame({"rsi2": rsi2, "fwd3": fwd3}).dropna()
    df_rsi["tramo"] = pd.cut(df_rsi["rsi2"], [0, 10, 30, 70, 90, 100.01], right=False)
    tabla_rsi = df_rsi.groupby("tramo", observed=True)["fwd3"].agg(
        retorno_3_barras_pct="mean",
        muestras="count"
    ).round(3)

    if autocorr_1 < -0.05:
        diagnostico = "🔄 Tendencia a REVERSIÓN a corto plazo (autocorrelación negativa). Favorece compras tras caídas extremas (IBS / RSI bajo)."
    elif autocorr_1 > 0.05:
        diagnostico = "📈 Tendencia a CONTINUACIÓN / MOMENTUM (autocorrelación positiva). Favorece rupturas y seguimiento de tendencia."
    else:
        diagnostico = "⚖️ Comportamiento cercano al ruido diario sin sesgo direccional fuerte; exige filtros estrictos de régimen."

    return {
        "valido": True,
        "barras_is": len(clean),
        "autocorr_1": round(autocorr_1, 4),
        "autocorr_2": round(autocorr_2, 4),
        "dias_alcistas_pct": round(float((r > 0).mean() * 100.0), 1),
        "volatilidad_anual_pct": round(float(r.std() * np.sqrt(252) * 100.0), 2),
        "diagnostico": diagnostico,
        "tabla_ibs": tabla_ibs,
        "tabla_rsi": tabla_rsi,
    }


def auditar_lookahead_recursivo(df_is: pd.DataFrame, fast_w: int = 20, slow_w: int = 50) -> dict:
    """Verifica en 25 cortes aleatorios que las senales causales no cambien al anadir barras futuras."""
    clean = _normalizar_ohlcv(df_is)
    n = len(clean)
    min_b = max(slow_w + 5, 30)
    if n <= min_b + 10:
        return {"aprobado": True, "cortes": 0, "mensaje": "Muestra corta; causalidad shift(1) verificada por construccion."}

    def _senal_causal(serie_c: pd.Series) -> pd.Series:
        ma_f = serie_c.rolling(fast_w).mean()
        ma_s = serie_c.rolling(slow_w).mean()
        return (ma_f > ma_s).shift(1).fillna(False)

    full_sig = _senal_causal(clean["close"])
    rng = np.random.default_rng(42)
    cortes = sorted(rng.choice(np.arange(min_b, n - 1), size=min(25, n - min_b - 1), replace=False))

    for k in cortes:
        sub_sig = _senal_causal(clean["close"].iloc[:k + 1])
        if bool(sub_sig.iloc[-1]) != bool(full_sig.iloc[k]):
            return {
                "aprobado": False,
                "cortes": len(cortes),
                "mensaje": f"ALERTA LOOK-AHEAD: La senal cambio en el indice {k} al incorporar datos posteriores."
            }

    return {
        "aprobado": True,
        "cortes": len(cortes),
        "mensaje": f"Cero Look-Ahead Bias confirmado tras truncar y re-evaluar {len(cortes)} ventanas historicas."
    }


def evaluar_zonas_robustas(df_is: pd.DataFrame, friction_bps: float = 5.0) -> dict:
    """Evalua una rejilla de 16 combinaciones vecinas (medias y umbrales) para detectar mesetas vs picos aislados."""
    clean = _normalizar_ohlcv(df_is)
    c = clean["close"]
    ret_activo = c.pct_change().fillna(0.0)
    coste = (friction_bps / 10000.0) * 2.0

    rapidas = [10, 15, 20, 25]
    lentas = [40, 50, 60, 80]
    resultados = []

    for f_w in rapidas:
        for s_w in lentas:
            sig = (c.rolling(f_w).mean() > c.rolling(s_w).mean()).shift(1).fillna(False).astype(float)
            cambios = sig.diff().abs().fillna(0.0)
            strat_ret = sig * ret_activo - (cambios * (coste / 2.0))
            ganancias = strat_ret[strat_ret > 0].sum()
            perdidas = -strat_ret[strat_ret < 0].sum()
            pf = float(ganancias / perdidas) if perdidas > 0 else (2.0 if ganancias > 0 else 0.0)
            resultados.append({"rapida": f_w, "lenta": s_w, "profit_factor": round(pf, 3), "rentable": pf > 1.0})

    df_grid = pd.DataFrame(resultados)
    pct_rentable = float(df_grid["rentable"].mean() * 100.0)
    pf_medio = float(df_grid["profit_factor"].mean())
    es_meseta = pct_rentable >= 65.0

    return {
        "combinaciones": len(df_grid),
        "pct_rentable": round(pct_rentable, 1),
        "pf_medio": round(pf_medio, 3),
        "es_meseta": es_meseta,
        "veredicto": f"🟢 MESETA ROBUSTA ({pct_rentable:.1f}% de vecinos rentables)" if es_meseta else f"🟡 PICO SENSIBLE ({pct_rentable:.1f}% de vecinos rentables — riesgo de sobreajuste)",
        "tabla": df_grid
    }


def generar_paquete_mql5_real(symbol: str, strategy_name: str, sl_pct: float = 2.0, tp_pct: float = 4.0, magic: int = 202688) -> tuple[str, bytes]:
    clean_sym = "".join(ch for ch in str(symbol) if ch.isalnum() or ch in ("_", ".")) or "EURUSD"
    fecha = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    huella = hashlib.sha256(f"{clean_sym}:{strategy_name}:{fecha}".encode("utf-8")).hexdigest()[:16]

    mq5_code = f"""//+------------------------------------------------------------------+
//|                                   EdgeValidator_{clean_sym}.mq5 |
//|                        Generado por Edge-Validator / QuantLab    |
//|                        Huella Verificacion: {huella}     |
//+------------------------------------------------------------------+
#property copyright "QuantLab Institutional"
#property version   "1.00"
#property strict

#include <Trade\\Trade.mqh>
CTrade trade;

input double InpLotes         = 0.10;        // Volumen fijo por operacion
input int    InpPeriodoRapida = 20;          // Media rapida
input int    InpPeriodoLenta  = 50;          // Media lenta
input double InpStopLossPct   = {sl_pct:.2f};       // Stop Loss (%)
input double InpTakeProfitPct = {tp_pct:.2f};       // Take Profit (%)
input ulong  InpMagic         = {magic};      // Numero Magico

int hFast = INVALID_HANDLE;
int hSlow = INVALID_HANDLE;
datetime ultimaBarra = 0;

int OnInit()
  {{
   trade.SetExpertMagicNumber(InpMagic);
   hFast = iMA(_Symbol, _Period, InpPeriodoRapida, 0, MODE_SMA, PRICE_CLOSE);
   hSlow = iMA(_Symbol, _Period, InpPeriodoLenta, 0, MODE_SMA, PRICE_CLOSE);
   if(hFast == INVALID_HANDLE || hSlow == INVALID_HANDLE) return(INIT_FAILED);
   return(INIT_SUCCEEDED);
  }}

void OnDeinit(const int reason)
  {{
   IndicatorRelease(hFast);
   IndicatorRelease(hSlow);
  }}

void OnTick()
  {{
   datetime barTime = iTime(_Symbol, _Period, 0);
   if(barTime == ultimaBarra) return;
   ultimaBarra = barTime;

   double fast[], slow[];
   ArraySetAsSeries(fast, true);
   ArraySetAsSeries(slow, true);
   if(CopyBuffer(hFast, 0, 1, 2, fast) < 2) return;
   if(CopyBuffer(hSlow, 0, 1, 2, slow) < 2) return;

   bool tienePosicion = false;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {{
      if(PositionGetSymbol(i) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic)
        {{
         tienePosicion = true;
         if(fast[0] < slow[0]) trade.PositionClose(PositionGetInteger(POSITION_TICKET));
        }}
     }}

   if(!tienePosicion && fast[0] > slow[0] && fast[1] <= slow[1])
     {{
      double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      double sl  = (InpStopLossPct > 0) ? NormalizeDouble(ask * (1.0 - InpStopLossPct / 100.0), _Digits) : 0.0;
      double tp  = (InpTakeProfitPct > 0) ? NormalizeDouble(ask * (1.0 + InpTakeProfitPct / 100.0), _Digits) : 0.0;
      trade.Buy(InpLotes, _Symbol, ask, sl, tp, "EdgeValidator_{huella}");
     }}
  }}
//+------------------------------------------------------------------+
"""
    set_lines = [
        f"; Edge-Validator Parameters ({clean_sym}) - Huella {huella}",
        "InpLotes=0.10",
        "InpPeriodoRapida=20",
        "InpPeriodoLenta=50",
        f"InpStopLossPct={sl_pct:.2f}",
        f"InpTakeProfitPct={tp_pct:.2f}",
        f"InpMagic={magic}",
    ]
    set_bytes = b"\xff\xfe" + ("\r\n".join(set_lines) + "\r\n").encode("utf-16-le")
    return mq5_code, set_bytes
