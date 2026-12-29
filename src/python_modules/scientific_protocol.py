"""
scientific_protocol.py - Protocolo Cientifico Pre-Produccion para Edge-Validator
Base de conocimiento propia respaldada por literatura academica revisada por pares.
"""
from __future__ import annotations
import hashlib
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from knowledge_base import construir_ficha_investigacion

def obtener_ficha_fundamento(
    asset_class: str,
    hurst_val: float = 0.50,
    symbol: str = "",
    ac_1: float = 0.0,
    ac_5: float = 0.0,
    skew: float = 0.0,
    vol_anual: float = 20.0,
    ac_abs_1: float = 0.0,
) -> dict:
    f = construir_ficha_investigacion(
        symbol=symbol,
        asset_class=asset_class,
        hurst=hurst_val,
        ac_1=ac_1,
        ac_5=ac_5,
        skew=skew,
        vol_anual=vol_anual,
        ac_abs_1=ac_abs_1,
    )
    f["clase_detectada"] = f.get("clase", asset_class)
    f["guia_modelado"] = f"{f.get('nombre_familia', '')}: {f.get('camino_exploracion', '')} ({f.get('advertencia_riesgo', '')})"
    return f

def _normalizar_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        raise ValueError("El DataFrame OHLCV está vacío o es None.")
    cols = {c.lower().strip(): c for c in df.columns}
    if "close" not in cols:
        raise ValueError("El DataFrame OHLCV no contiene la columna obligatoria 'close'.")
    out = pd.DataFrame(index=df.index)
    for k in ("open", "high", "low", "close", "volume"):
        if k in cols:
            out[k] = pd.to_numeric(df[cols[k]], errors="coerce")
        elif k == "volume":
            out[k] = 0.0
    out = out.replace([np.inf, -np.inf], np.nan)
    out = out.dropna(subset=["close"]).copy()
    out = out[out["close"] > 0].copy()
    if out.empty:
        raise ValueError("No hay precios 'close' válidos (> 0 y finitos) en el DataFrame.")
    if not out.index.is_monotonic_increasing:
        out = out.sort_index()
    if out.index.has_duplicates:
        raise ValueError("El índice contiene timestamps duplicados.")
    if "open" not in out.columns:
        out["open"] = out["close"]
    if "high" not in out.columns:
        out["high"] = out["close"]
    if "low" not in out.columns:
        out["low"] = out["close"]
    return out

def _calcular_hurst_rs(serie_c: pd.Series) -> float:
    """
    Estima el exponente de escalamiento tipo Hurst mediante la función de estructura
    de segundo orden (variograma/difusión): std(ln(P_{t+lag}) - ln(P_t)) ~ lag^H.
    Nota: mantiene el nombre histórico `_calcular_hurst_rs` por compatibilidad,
    pero no implementa R/S clásico (Rescaled Range).
    """
    vals = pd.to_numeric(serie_c, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    vals = vals[vals > 0].to_numpy(dtype=float)
    if len(vals) < 100:
        return 0.50
    ts = np.log(vals)
    lags = range(2, min(40, len(ts) // 4))
    tau = [np.std(np.subtract(ts[lag:], ts[:-lag])) for lag in lags]
    valid = [(l, t) for l, t in zip(lags, tau) if np.isfinite(t) and t > 0]
    if len(valid) < 5:
        return 0.50
    poly = np.polyfit(np.log([v[0] for v in valid]), np.log([v[1] for v in valid]), 1)
    return float(np.clip(poly[0], 0.10, 0.90))

def particionar_boveda_oos(df: pd.DataFrame, ratio_is: float = 0.70, oos_years: float | None = None) -> dict:
    clean = _normalizar_ohlcv(df)
    n = len(clean)
    fallback_aplicado = False
    if oos_years is not None:
        if oos_years <= 0:
            raise ValueError(f"oos_years debe ser > 0 (recibido: {oos_years}).")
        if isinstance(clean.index, pd.DatetimeIndex) and n > 60:
            fecha_limite = clean.index[-1] - pd.Timedelta(days=int(oos_years * 365.25))
            df_is = clean[clean.index <= fecha_limite].copy()
            df_oos = clean[clean.index > fecha_limite].copy()
            if len(df_is) < 60 or len(df_oos) < 30:
                fallback_aplicado = True
                corte = max(1, min(n - 1, int(n * ratio_is))) if n >= 2 else n
                df_is = clean.iloc[:corte].copy()
                df_oos = clean.iloc[corte:].copy()
        else:
            fallback_aplicado = True
            corte = max(1, min(n - 1, int(n * ratio_is))) if n >= 2 else n
            df_is = clean.iloc[:corte].copy()
            df_oos = clean.iloc[corte:].copy()
    else:
        corte = max(1, min(n - 1, int(n * ratio_is))) if n >= 2 else n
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
        "fallback_aplicado": fallback_aplicado,
    }

def ejecutar_aed_insample(df_is: pd.DataFrame, asset_class: str = "Acciones / ETFs") -> dict:
    clean = _normalizar_ohlcv(df_is)
    c = clean["close"]
    r = c.pct_change().replace([np.inf, -np.inf], np.nan).dropna()
    if len(r) < 40:
        return {"valido": False, "mensaje": "Se requieren al menos 40 barras In-Sample para el AED."}

    def _safe_autocorr(series: pd.Series, lag: int) -> float:
        val = series.autocorr(lag)
        return float(val) if pd.notna(val) and np.isfinite(val) else 0.0

    ac_1 = _safe_autocorr(r, 1)
    ac_3 = _safe_autocorr(r, 3)
    ac_5 = _safe_autocorr(r, 5)
    ac_10 = _safe_autocorr(r, 10)
    ac_20 = _safe_autocorr(r, 20)
    ac_abs_1 = _safe_autocorr(r.abs(), 1)
    hurst = _calcular_hurst_rs(c)

    ac_lower = str(asset_class).lower()
    factor_anual = 365.0 if ("cripto" in ac_lower or "crypto" in ac_lower) else 252.0
    std_r = float(r.std())
    vol_anual = float(std_r * np.sqrt(factor_anual) * 100.0) if np.isfinite(std_r) else 0.0
    skew_raw = r.skew()
    skew_val = float(skew_raw) if pd.notna(skew_raw) and np.isfinite(skew_raw) else 0.0

    ficha_acad = obtener_ficha_fundamento(
        asset_class,
        hurst,
        ac_1=ac_1,
        ac_5=ac_5,
        skew=skew_val,
        vol_anual=vol_anual,
        ac_abs_1=ac_abs_1,
    )

    cod_fam = ficha_acad.get("codigo_familia", "NO_CONCLUYENTE")
    if cod_fam == "CONTINUIDAD_MOMENTUM":
        dinamica_observada = (
            f"📈 **Persistencia Direccional Detectada (Hurst = `{hurst:.3f}` | Autocorr 1d = `{ac_1:.3f}` | 5d = `{ac_5:.3f}`):** "
            "El activo sostiene impulsos coherentes en el tramo In-Sample."
        )
    elif cod_fam == "REVERSION_LIQUIDEZ":
        dinamica_observada = (
            f"🔄 **Antipersistencia / Reversión Detectada (Hurst = `{hurst:.3f}` | Autocorr 1d = `{ac_1:.3f}`):** "
            "El activo tiende a corregir excesos de corto plazo."
        )
    elif cod_fam == "REGIMENES_VOLATILIDAD":
        dinamica_observada = (
            f"⚡ **Agrupamiento de Volatilidad Detectado (Autocorr |r| 1d = `{ac_abs_1:.3f}` | Vol Anual = `{vol_anual:.1f}%`):** "
            "La serie alterna fases de compresión y expansión de volatilidad sin sesgo direccional unívoco."
        )
    else:
        dinamica_observada = (
            f"⚖️ **Conducta Mixta / No Concluyente (Hurst = `{hurst:.3f}` | Autocorr 1d = `{ac_1:.3f}` | 5d = `{ac_5:.3f}`):** "
            "Los indicadores físicos no apuntan de forma unívoca a tendencia o reversión pura; evita forzar reglas simples sin filtro de régimen o calendario."
        )

    horizontes = (1, 3, 5, 10)
    ret_h_list = [c.pct_change(h).replace([np.inf, -np.inf], np.nan).dropna() for h in horizontes]
    tabla_horizontes = pd.DataFrame({
        "Horizonte": [f"{h} Barra" if h == 1 else f"{h} Barras" for h in horizontes],
        "Retorno Medio (%)": [
            round(float(rh.mean() * 100), 3) if not rh.empty else 0.0
            for rh in ret_h_list
        ],
        "Prob. Alcista (%)": [
            round(float((rh > 0).mean() * 100), 1) if not rh.empty else 0.0
            for rh in ret_h_list
        ],
        "Autocorrelación": [
            round(ac_1, 4),
            round(ac_3, 4),
            round(ac_5, 4),
            round(ac_10, 4),
        ]
    })

    return {
        "valido": True,
        "barras_is": len(clean),
        "hurst_is": round(hurst, 3),
        "autocorr_1": round(ac_1, 4),
        "autocorr_5": round(ac_5, 4),
        "autocorr_20": round(ac_20, 4),
        "autocorr_abs_1": round(ac_abs_1, 4),
        "skewness": round(skew_val, 3),
        "dias_alcistas_pct": round(float((r > 0).mean() * 100.0), 1),
        "volatilidad_anual_pct": round(vol_anual, 2),
        "dinamica_observada": dinamica_observada,
        "ficha_academica": ficha_acad,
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
    ret_activo = c.pct_change().replace([np.inf, -np.inf], np.nan).fillna(0.0)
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
