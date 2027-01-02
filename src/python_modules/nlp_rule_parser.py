"""
nlp_rule_parser.py - Extractor de Bloques en Lenguaje Natural para Edge-Validator.
Traduce redacciones libres de traders (Entrada, Salida, Capital, Apalancamiento, SL y TP)
a primitivas cuantitativas deterministas sin sesgo oculto (Zero Hidden Bias).
"""
import re
import unicodedata
from typing import Dict, Any, List, Tuple
import numpy as np
import pandas as pd


def _strip_accents(text: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFD", text or "")
        if unicodedata.category(ch) != "Mn"
    )


def parse_natural_strategy_block(raw_text: str) -> Dict[str, Any]:
    """
    Analiza un bloque de texto libre del trader y extrae de forma transparente:
      - entrada_resumen / salida_resumen
      - capital_usd, apalancamiento
      - sl_pct, sl_atr_mult
      - tp_pct, rr_ratio
      - condiciones_detectadas (lista legible para mostrar en UI)
      - advertencias (si el trader puso conceptos subjetivos como 'soporte visual' o 'noticias')
    """
    text = raw_text or ""
    low = _strip_accents(text).lower()

    # Separar por secciones si el usuario escribio "Entrada: ... Salida: ..."
    m_ent = re.search(r'(?:entrada|comprar|buy|gatillo)\s*[:\-]\s*(.+?)(?=(?:\n|\.|;|\b(?:salida|cerrar|sell|capital|apalancamiento|stop\s*loss|sl|take\s*profit|tp)\b|$))', low, flags=re.DOTALL)
    m_sal = re.search(r'(?:salida|cerrar|sell|exit)\s*[:\-]\s*(.+?)(?=(?:\n|\.|;|\b(?:capital|apalancamiento|stop\s*loss|sl|take\s*profit|tp)\b|$))', low, flags=re.DOTALL)

    entrada_txt = m_ent.group(1).strip() if m_ent else low
    salida_txt = m_sal.group(1).strip() if m_sal else ""

    m_cap = re.search(r'capital\s*(?:inicial|de|cuenta)?\s*[:\-]?\s*\$?\s*([\d,\.]+)\s*\$?', low)
    capital_usd = float(m_cap.group(1).replace(",", "")) if m_cap else 10000.0

    m_lev = re.search(r'(?:apalancamiento|leverage)\s*(?:de)?\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*x?', low)
    apalancamiento = min(20.0, max(0.1, float(m_lev.group(1)))) if m_lev else 1.0

    m_sl_pct = re.search(r'(?:stop\s*loss|sl|perdida\s*maxima)\s*(?:de)?\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*%', low)
    m_sl_atr = re.search(r'(?:stop\s*loss|sl)\s*(?:de)?\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*atr', low)
    sl_pct = float(m_sl_pct.group(1)) / 100.0 if m_sl_pct else 0.0
    sl_atr = float(m_sl_atr.group(1)) if m_sl_atr else 0.0

    m_tp_pct = re.search(r'(?:take\s*profit|tp|objetivo|ganancia)\s*(?:de)?\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*%', low)
    m_rr = re.search(r'(?:ratio|riesgo\s*beneficio|r:r|rr)\s*(?:de)?\s*[:\-]?\s*1\s*[:/]\s*(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*[:/]\s*1', low)
    tp_pct = float(m_tp_pct.group(1)) / 100.0 if m_tp_pct else 0.0
    rr_ratio = 0.0
    if m_rr:
        rr_ratio = float(m_rr.group(1) or m_rr.group(2))
        if tp_pct == 0.0 and sl_pct > 0.0:
            tp_pct = sl_pct * rr_ratio

    m_hold = re.search(r'(?:salir\s*en|mantener|hold|duracion)\s*(\d+)\s*(?:barras|dias|velas)', low)
    hold_bars = int(m_hold.group(1)) if m_hold else 0

    advertencias: List[str] = []
    subjetivos = ["fibo", "fibonacci", "ondas de elliott", "order block", "fvg", "fair value", "liquidez institucional", "noticia", "sentimiento", "figura chartista", "hombro cabeza"]
    for s_kw in subjetivos:
        if s_kw in low:
            advertencias.append(f"El concepto '{s_kw}' es visual/subjetivo; el motor evaluará únicamente las reglas numéricas objetivas detectadas en tu texto.")

    return {
        "entrada_txt": entrada_txt,
        "salida_txt": salida_txt,
        "capital_usd": capital_usd,
        "apalancamiento": apalancamiento,
        "sl_pct": sl_pct,
        "sl_atr": sl_atr,
        "tp_pct": tp_pct,
        "rr_ratio": rr_ratio,
        "hold_bars": hold_bars,
        "advertencias": advertencias,
    }


def extract_natural_signals(df: pd.DataFrame, raw_text: str) -> Tuple[List[pd.Series], List[str], Dict[str, Any]]:
    """
    Construye series booleanas causales adicionales a partir de expresiones cotidianas
    que el parser tecnico clasico no cubra directamente.
    """
    meta = parse_natural_strategy_block(raw_text)
    low = _strip_accents(raw_text).lower()
    close = df["close"].astype(float)
    open_p = df["open"].astype(float) if "open" in df.columns else close
    high = df["high"].astype(float)
    low_p = df["low"].astype(float)

    conds: List[pd.Series] = []
    detected_labels: List[str] = []

    # 1. Cruce de medias en cualquier redaccion natural (soporta "media movil sma de 50 cruce arriba de media movil sma de 200", etc.)
    for m in re.finditer(
        r'(?:(?:media(?:\s+movil)?\s*)?(?:sma|ema)|media(?:\s+movil)?)\s*(?:de\s*)?\(?(\d+)\)?\s*(?:cruce\s+(?:por\s+)?(?:arriba|encima)|por\s+encima|arriba|sobre|>|mayor\s+(?:que|a)|super[ae]\s*(?:a)?)\s*(?:de\s+|a\s+)?(?:la\s+)?(?:(?:media(?:\s+movil)?\s*)?(?:sma|ema)|media(?:\s+movil)?)?\s*(?:de\s*)?\(?(\d+)\)?',
        low
    ):
        p1, p2 = int(m.group(1)), int(m.group(2))
        is_ema = "ema" in m.group(0)
        s1 = close.ewm(span=p1, min_periods=p1, adjust=False).mean() if is_ema else close.rolling(p1, min_periods=p1).mean()
        s2 = close.ewm(span=p2, min_periods=p2, adjust=False).mean() if is_ema else close.rolling(p2, min_periods=p2).mean()
        conds.append((s1 > s2).fillna(False))
        detected_labels.append(f"{'EMA' if is_ema else 'SMA'}({p1}) > {'EMA' if is_ema else 'SMA'}({p2})")

    # 2. Precio por encima/debajo de media ("precio arriba de media de 50", "cierre sobre ema 20")
    for m in re.finditer(
        r'(?:precio|cierre|close)\s*(?:cierre\s+)?(?:por\s+)?(arriba|encima|sobre|mayor|debajo|bajo|menor)\s*(?:de\s+|a\s+|que\s+)?(?:la\s+)?(?:media(?:\s+movil)?|sma|ema)\s*(?:de\s*)?(\d+)',
        low
    ):
        dir_w, per = m.group(1), int(m.group(2))
        is_ema = "ema" in m.group(0)
        ma = close.ewm(span=per, min_periods=per, adjust=False).mean() if is_ema else close.rolling(per, min_periods=per).mean()
        if dir_w in ("arriba", "encima", "sobre", "mayor"):
            conds.append((close > ma).fillna(False))
            detected_labels.append(f"Cierre > {'EMA' if is_ema else 'SMA'}({per})")
        else:
            conds.append((close < ma).fillna(False))
            detected_labels.append(f"Cierre < {'EMA' if is_ema else 'SMA'}({per})")

    # 3. Ruptura de maximos/minimos en lenguaje natural ("rompa el maximo de 20 dias", "nuevo maximo de 50 velas")
    for m in re.finditer(r'(?:romp[ae]|ruptura|super[ae]|nuevo)\s*(?:el\s+|los\s+)?(?:maximo|alto|techo|resistencia)s?\s*(?:de\s*)?(\d+)', low):
        per = int(m.group(1))
        hh = high.shift(1).rolling(per, min_periods=per).max()
        conds.append((close > hh).fillna(False))
        detected_labels.append(f"Ruptura Máximo({per})")

    # 4. Rebote / Sobreventa RSI en lenguaje natural ("rsi menor a 30", "rsi en sobreventa", "rsi por debajo de 25")
    m_rsi_nat = re.search(r'rsi\s*(?:de\s*)?(\d*)\s*(?:por\s+)?(?:debajo|bajo|menor)\s*(?:de\s+|a\s+|que\s+)?(\d+(?:\.\d+)?)', low)
    if m_rsi_nat:
        ep = int(m_rsi_nat.group(1)) if m_rsi_nat.group(1) else 14
        thr = float(m_rsi_nat.group(2))
        delta = close.diff()
        g = delta.clip(lower=0.0).ewm(alpha=1.0 / ep, min_periods=ep, adjust=False).mean()
        l = (-delta.clip(upper=0.0)).ewm(alpha=1.0 / ep, min_periods=ep, adjust=False).mean()
        rsi = 100.0 - (100.0 / (1.0 + (g / l.replace(0, np.nan))))
        conds.append((rsi < thr).fillna(False))
        detected_labels.append(f"RSI({ep}) < {thr}")
    elif "sobreventa" in low:
        delta = close.diff()
        g = delta.clip(lower=0.0).ewm(alpha=1.0 / 14, min_periods=14, adjust=False).mean()
        l = (-delta.clip(upper=0.0)).ewm(alpha=1.0 / 14, min_periods=14, adjust=False).mean()
        rsi = 100.0 - (100.0 / (1.0 + (g / l.replace(0, np.nan))))
        conds.append((rsi < 30.0).fillna(False))
        detected_labels.append("RSI(14) < 30 (Sobreventa)")

    # 5. Vela alcista / cierre positivo ("vela verde", "vela alcista", "cierre positivo")
    if any(k in low for k in ["vela verde", "vela alcista", "cierre positivo"]):
        conds.append((close > open_p).fillna(False))
        detected_labels.append("Vela Alcista (Cierre > Apertura)")

    meta["condiciones_detectadas"] = detected_labels
    return conds, detected_labels, meta
