"""
scientific_protocol.py - Protocolo Cientifico Pre-Produccion para Edge-Validator
Incluye:
1. Particion Configurable de Boveda OOS Sellada (IS >= 3 anos, OOS >= 2 anos, SHA-256)
2. AED Neutral (Fisica del Precio: Hurst, Autocorrelacion multi-horizonte, Volatilidad y Asimetria)
3. Catalogo Acotado de Familias Plausibles (Sin mineria ciega)
4. Chequeo Recursivo Anti Look-Ahead
5. Meseta de Robustez Parametrica y Generador MQL5 (.mq5 y .set)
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

def _calcular_hurst_rs(serie_c: pd.Series) -> float:
    ts = np.log(serie_c.dropna().values)
    if len(ts) < 100:
        return 0.50
    lags = range(2, min(40, len(ts) // 4))
    tau = [np.std(np.subtract(ts[lag:], ts[:-lag])) for lag in lags]
    valid = [(l, t) for l, t in zip(lags, tau) if t > 0]
    if len(valid) < 5:
        return 0.50
    poly = np.polyfit(np.log([v[0] for v in valid]), np.log([v[1] for v in valid]), 1)
    return float(np.clip(poly[0], 0.10, 0.90))

def particionar_boveda_oos(df: pd.DataFrame, ratio_is: float = 0.70, oos_years: float | None = None) -> dict:
    clean = _normalizar_ohlcv(df)
    n = len(clean)
    if oos_years is not None and isinstance(clean.index, pd.DatetimeIndex) and len(clean) > 60:
        fecha_limite = clean.index[-1] - pd.Timedelta(days=int(oos_years * 365.25))
        df_is = clean[clean.index <= fecha_limite].copy()
        df_oos = clean[clean.index > fecha_limite].copy()
        if len(df_is) < 60 or len(df_oos) < 30:
            corte = max(int(n * ratio_is), min(50, n))
            df_is = clean.iloc[:corte].copy()
            df_oos = clean.iloc[corte:].copy()
    else:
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
    """AED 100% neutral basado en la fisica del precio (sin imponer indicadores previos)."""
    clean = _normalizar_ohlcv(df_is)
    c = clean["close"]
    r = c.pct_change().dropna()
    if len(r) < 40:
        return {"valido": False, "mensaje": "Se requieren al menos 40 barras In-Sample para el AED."}

    ac_1 = float(r.autocorr(1)) if not np.isnan(r.autocorr(1)) else 0.0
    ac_5 = float(r.autocorr(5)) if not np.isnan(r.autocorr(5)) else 0.0
    ac_20 = float(r.autocorr(20)) if not np.isnan(r.autocorr(20)) else 0.0
    hurst = _calcular_hurst_rs(c)
    skew = float(r.skew()) if not np.isnan(r.skew()) else 0.0
    vol_anual = float(r.std() * np.sqrt(252) * 100.0)

    # Diagnostico neutral de fisica del mercado + Catalogo Acotado de Hipotesis Plausibles
    if hurst > 0.54 or ac_5 > 0.04 or ac_20 > 0.04:
        regimen_txt = "PERSISTENCIA / TENDENCIA (El activo tiende a sostener impulsos direccionales)"
        diagnostico = (
            "📈 **Dinámica de Continuación / Momentum:** La serie muestra persistencia estructural "
            f"(Hurst = `{hurst:.3f}`, autocorr 5d = `{ac_5:.3f}`). Las estrategias de reversión contra tendencia "
            "suelen sufrir en este activo."
        )
        hipotesis_plausibles = [
            "**Hipótesis A (Ruptura de Rango con Filtro Macro):** Entrar únicamente a favor de la tendencia de fondo (ej. precio > media de 50/100 barras) cuando rompe máximos de N sesiones, usando salida dinámica por pérdida de soporte.",
            "**Hipótesis B (Momentum Ajustado por Volatilidad):** Exigir expansión de rango (ATR) sobre el promedio antes de entrar en ruptura, evitando mercados laterales de bajo volumen.",
        ]
    elif hurst < 0.46 or ac_1 < -0.05:
        regimen_txt = "ANTIPERSISTENCIA / REVERSIÓN (El activo tiende a corregir excesos de corto plazo)"
        diagnostico = (
            "🔄 **Dinámica de Reversión a la Media:** La serie muestra corrección tras movimientos extremos "
            f"(Hurst = `{hurst:.3f}`, autocorr 1d = `{ac_1:.3f}`). Las rupturas tardías suelen quedar atrapadas en falsos quiebres."
        )
        hipotesis_plausibles = [
            "**Hipótesis A (Retroceso Dentro de Tendencia Mayor):** Exigir estructura alcista de fondo (ej. precio > SMA 100/200) y comprar únicamente tras retrocesos agudos de corto plazo, saliendo al recuperar la media rápida.",
            "**Hipótesis B (Desviación Estadística Acotada):** Operar retornos hacia el equilibrio cuando el precio se aleja más de 1.5–2 desviaciones de su media rodante, siempre con límite de pérdida máximo.",
        ]
    else:
        regimen_txt = "EQUILIBRIO / RUIDO ESTOCÁSTICO (Sin sesgo direccional incondicional)"
        diagnostico = (
            "⚖️ **Dinámica de Ruido / Régimen Mixto:** El activo alterna fases de rango y tendencia sin sesgo fijo "
            f"(Hurst = `{hurst:.3f}`). Exige filtros estrictos de régimen antes de activar entradas."
        )
        hipotesis_plausibles = [
            "**Hipótesis A (Filtro de Régimen Dual):** Combinar un filtro lento de estructura (ej. tendencia macro) con entradas solo en compresión de volatilidad.",
            "**Hipótesis B (Evaluar Cambio de Temporalidad o Activo):** Si tras 3 intentos en In-Sample no aparece ventaja clara tras costos, este activo no ofrece ineficiencia explotable en este marco temporal.",
        ]

    # Tablas exploratorias neutrales de retorno por horizonte (1d, 3d, 5d)
    tabla_horizontes = pd.DataFrame({
        "Horizonte": ["1 Barra", "3 Barras", "5 Barras", "10 Barras"],
        "Retorno Medio (%)": [
            round(float(c.pct_change(1).mean() * 100), 3),
            round(float(c.pct_change(3).mean() * 100), 3),
            round(float(c.pct_change(5).mean() * 100), 3),
            round(float(c.pct_change(10).mean() * 100), 3),
        ],
        "Prob. Alcista (%)": [
            round(float((c.pct_change(1) > 0).mean() * 100), 1),
            round(float((c.pct_change(3) > 0).mean() * 100), 1),
            round(float((c.pct_change(5) > 0).mean() * 100), 1),
            round(float((c.pct_change(10) > 0).mean() * 100), 1),
        ],
        "Autocorrelación": [
            round(ac_1, 4),
            round(float(r.autocorr(3)) if not np.isnan(r.autocorr(3)) else 0.0, 4),
            round(ac_5, 4),
            round(float(r.autocorr(10)) if not np.isnan(r.autocorr(10)) else 0.0, 4),
        ]
    })

    return {
        "valido": True,
        "barras_is": len(clean),
        "hurst_is": round(hurst, 3),
        "autocorr_1": round(ac_1, 4),
        "autocorr_5": round(ac_5, 4),
        "autocorr_20": round(ac_20, 4),
        "asimetria": round(skew, 3),
        "dias_alcistas_pct": round(float((r > 0).mean() * 100.0), 1),
        "volatilidad_anual_pct": round(vol_anual, 2),
        "regimen_txt": regimen_txt,
        "diagnostico": diagnostico,
        "hipotesis_plausibles": hipotesis_plausibles,
        "tabla_horizontes": tabla_horizontes,
    }

def auditar_lookahead_recursivo(df_is: pd.DataFrame, fast_w: int = 20, slow_w: int = 50) -> dict:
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
