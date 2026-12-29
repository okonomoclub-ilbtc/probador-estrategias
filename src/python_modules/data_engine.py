"""
@license
SPDX-License-Identifier: Apache-2.0
data_engine.py - Arquitectura de Ingesta Híbrida Automática con Delimitación por Ticker y Temporalidad

Fuentes soportadas por clase de activo (sin datos simulados hardcoded):
  - CSV Manual: Acepta un pd.DataFrame cargado por el usuario, ruta de archivo o buffer.
  - Crypto: Primario ccxt (KuCoin, sin restricciones de EE. UU.) con paginación
    automática y respaldo automático a yfinance ('<BASE>-USD') si falla la red.
  - Commodities / Spread (ej. 'BZ=F / CL=F', 'GC=F / SI=F'): Descarga ambas patas
    vía yfinance, realiza alineación temporal estricta (inner join en UTC) y calcula
    el spread logarítmico cointegrado causal (ln(P1) - beta_t * ln(P2)).
  - Equities / FX: Descarga vía yfinance (ej. 'SPY', 'QQQ', 'EURUSD=X').
  - Synthetic Noise: Movimiento Browniano Geométrico puro (Hurst teórico = 0.50)
    con semilla determinista para pruebas de control negativo.

Normalización obligatoria en todas las fuentes:
  1. Conversión estricta de índice temporal a UTC y temporalidad explícita (1D, 4H, 1H).
  2. Eliminación de la vela actual en curso si no ha cerrado.
  3. Verificación explícita de historial mínimo >= 5.0 años y consistencia OHLCV.
  4. Inyección de columnas realistas de comisiones y slippage (bps) por clase de activo.
  5. Ficha de Trazabilidad completa (Ticker, Proveedor, Temporalidad, Inicio/Fin UTC, Velas).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import io
from typing import Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd


ASSET_CLASS_FRICTION_BPS: Dict[str, Dict[str, float]] = {
    "Crypto": {"commission_bps": 10.0, "slippage_bps": 5.0},
    "Commodities / Spread": {"commission_bps": 2.5, "slippage_bps": 3.0},
    "Equities": {"commission_bps": 1.0, "slippage_bps": 1.5},
    "Synthetic Noise": {"commission_bps": 2.5, "slippage_bps": 2.0},
    "CSV": {"commission_bps": 2.5, "slippage_bps": 2.0},
}

VALID_TIMEFRAMES: Tuple[str, ...] = ("1D", "4H", "1H")


def normalize_timeframe(timeframe: str) -> str:
    """Normaliza la temporalidad a '1D', '4H' o '1H'."""
    tf = timeframe.strip().upper()
    aliases = {
        "1D": "1D",
        "D": "1D",
        "1DAY": "1D",
        "4H": "4H",
        "4HOUR": "4H",
        "1H": "1H",
        "H": "1H",
        "1HOUR": "1H",
    }
    if tf not in aliases:
        raise ValueError(f"Temporalidad no soportada '{timeframe}'. Usa: '1D', '4H' o '1H'.")
    return aliases[tf]


def _infer_timeframe_from_index(index: pd.DatetimeIndex) -> str:
    """Infiere '1D', '4H' o '1H' a partir de la mediana entre velas cuando proviene de CSV."""
    if len(index) < 2:
        return "1D"
    deltas = index.to_series().diff().dropna().dt.total_seconds()
    deltas = deltas[deltas > 0]
    if deltas.empty:
        return "1D"
    med = float(deltas.median())
    if med <= 5400.0:
        return "1H"
    if med <= 21600.0:
        return "4H"
    return "1D"


@dataclass(frozen=True)
class DataIngestionResult:
    """Resultado normalizado de ingesta híbrida con Ficha de Trazabilidad completa."""

    df: pd.DataFrame
    asset_class: str
    symbol: str
    timeframe: str
    timeframe_label: str
    provider_used: str
    fallback_triggered: bool
    fallback_reason: Optional[str]
    rows: int
    start_utc: str
    end_utc: str
    span_years: float
    is_min_span_valid: bool
    dropped_open_bar: bool
    commission_bps: float
    slippage_bps: float
    warning_message: Optional[str] = None

    def print_banner(self) -> None:
        """Muestra en pantalla la Ficha de Trazabilidad y auditoría de normalización."""
        span_tag = "VERIFICADO >= 5.0 años" if self.is_min_span_valid else "COBERTURA PARCIAL"
        print("=" * 76)
        print(f"[FICHA TRAZABILIDAD] Ticker Evaluado    : {self.symbol} ({self.asset_class})")
        print(f"[FICHA TRAZABILIDAD] Proveedor de Datos : {self.provider_used}")
        print(f"[FICHA TRAZABILIDAD] Temporalidad       : {self.timeframe_label}")
        print(f"[FICHA TRAZABILIDAD] Inicio UTC         : {self.start_utc}")
        print(f"[FICHA TRAZABILIDAD] Fin UTC            : {self.end_utc}")
        print(
            f"[FICHA TRAZABILIDAD] Total Velas / Span : {self.rows:,} velas cerradas | "
            f"{self.span_years:.2f} años [{span_tag}]"
        )
        if self.warning_message:
            print(f"[DATA ENGINE][AVISO COBERTURA]       : {self.warning_message}")
        if self.fallback_triggered:
            print(f"[DATA ENGINE] Fallback activado        : SÍ ({self.fallback_reason})")
        else:
            print("[DATA ENGINE] Fallback activado        : NO (Fuente primaria OK)")
        print(
            f"[DATA ENGINE] Vela en curso eliminada  : {'SÍ' if self.dropped_open_bar else 'NO'}"
        )
        print(
            f"[DATA ENGINE] Costos aplicados (bps)   : Comisión={self.commission_bps:.1f} bps | "
            f"Slippage={self.slippage_bps:.1f} bps | Total/lado="
            f"{self.commission_bps + self.slippage_bps:.1f} bps"
        )
        print("=" * 76)


def _flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Aplana MultiIndex de yfinance (>= 0.2.40) y normaliza nombres OHLCV a minúsculas."""
    out = df.copy()
    if isinstance(out.columns, pd.MultiIndex):
        flat_cols: List[str] = []
        for col in out.columns:
            parts = [str(p).strip() for p in col if str(p).strip() != ""]
            flat_cols.append(parts[0] if parts else "")
        out.columns = flat_cols

    rename_map: Dict[str, str] = {}
    for col in out.columns:
        clean = str(col).strip().lower().replace("<", "").replace(">", "")
        if clean in ("o", "open"):
            rename_map[col] = "open"
        elif clean in ("h", "high"):
            rename_map[col] = "high"
        elif clean in ("l", "low"):
            rename_map[col] = "low"
        elif clean in ("c", "close", "adj close", "adj_close"):
            if "close" not in rename_map.values():
                rename_map[col] = "close"
        elif clean in ("v", "vol", "volume", "tickvol", "real_volume"):
            if "volume" not in rename_map.values():
                rename_map[col] = "volume"
        elif clean in ("date", "datetime", "timestamp", "time"):
            rename_map[col] = clean
        elif clean == "secondary_close":
            rename_map[col] = "secondary_close"
        elif clean == "spread_log":
            rename_map[col] = "spread_log"

    return out.rename(columns=rename_map)


def _ensure_utc_datetime_index(df: pd.DataFrame) -> pd.DataFrame:
    """Convierte columnas fecha/hora o índice existente en DatetimeIndex estricto en UTC."""
    out = df.copy()

    if isinstance(out.index, pd.DatetimeIndex):
        idx = out.index
    elif "date" in out.columns and "time" in out.columns:
        dt_str = out["date"].astype(str).str.strip() + " " + out["time"].astype(str).str.strip()
        idx = pd.DatetimeIndex(pd.to_datetime(dt_str, utc=True, errors="coerce"))
        out = out.drop(columns=["date", "time"])
    else:
        ts_col = next(
            (c for c in ("timestamp", "datetime", "date", "time") if c in out.columns),
            None,
        )
        if ts_col is None:
            raise ValueError(
                "El DataFrame no posee DatetimeIndex ni columna temporal (timestamp/datetime/date)."
            )
        idx = pd.DatetimeIndex(pd.to_datetime(out[ts_col], utc=True, errors="coerce"))
        out = out.drop(columns=[ts_col])

    if idx.tz is None:
        idx = idx.tz_localize("UTC")
    else:
        idx = idx.tz_convert("UTC")

    out.index = idx
    out.index.name = "timestamp_utc"
    out = out[~out.index.isna()]
    out = out[~out.index.duplicated(keep="last")].sort_index()
    return out


def _drop_incomplete_current_bar(df: pd.DataFrame, timeframe: str) -> Tuple[pd.DataFrame, bool]:
    """
    Elimina la vela más reciente si corresponde al período actual aún abierto en UTC.
    """
    if df.empty:
        return df, False

    now_utc = pd.Timestamp.now(tz="UTC")
    tf = normalize_timeframe(timeframe)
    if tf == "1D":
        bar_duration = pd.Timedelta(days=1)
    elif tf == "4H":
        bar_duration = pd.Timedelta(hours=4)
    else:
        bar_duration = pd.Timedelta(hours=1)

    last_ts = df.index[-1]
    if tf == "1D":
        is_open = last_ts.normalize() >= now_utc.normalize()
    else:
        is_open = (last_ts + bar_duration) > now_utc

    if is_open:
        return df.iloc[:-1].copy(), True
    return df, False


def _normalize_and_audit_ohlcv(
    raw_df: pd.DataFrame,
    asset_class: str,
    symbol: str,
    timeframe: str,
    provider_used: str,
    fallback_triggered: bool = False,
    fallback_reason: Optional[str] = None,
    min_years: float = 5.0,
    strict_min_years: bool = True,
    commission_bps: Optional[float] = None,
    slippage_bps: Optional[float] = None,
) -> DataIngestionResult:
    """Normalización institucional obligatoria: UTC, cierre de vela, >= 5 años y costos."""
    tf = normalize_timeframe(timeframe)
    df = _flatten_columns(raw_df)
    df = _ensure_utc_datetime_index(df)

    required = ["open", "high", "low", "close"]
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"Faltan columnas OHLC obligatorias tras normalización: {missing}")

    if "volume" not in df.columns:
        df["volume"] = 0.0

    numeric_cols = ["open", "high", "low", "close", "volume"]
    for extra_col in ("secondary_close", "spread_log"):
        if extra_col in df.columns:
            numeric_cols.append(extra_col)

    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.replace([np.inf, -np.inf], np.nan).dropna(subset=["open", "high", "low", "close"])
    df["volume"] = df["volume"].fillna(0.0).clip(lower=0.0)

    df = df[(df["open"] > 0) & (df["high"] > 0) & (df["low"] > 0) & (df["close"] > 0)].copy()
    df["high"] = np.maximum(df["high"], np.maximum(df["open"], df["close"]))
    df["low"] = np.minimum(df["low"], np.minimum(df["open"], df["close"]))

    df, dropped_open_bar = _drop_incomplete_current_bar(df, tf)
    if len(df) < 120:
        raise ValueError(f"Serie insuficiente tras limpiar velas cerradas: {len(df)} filas.")

    span_seconds = (df.index[-1] - df.index[0]).total_seconds()
    span_years = span_seconds / (365.25 * 86400.0)
    is_min_span_valid = bool(span_years >= float(min_years))

    # Gestión inteligente del límite de Yahoo Finance en temporalidades intradía (1H/4H)
    # Yahoo Finance restringe la descarga histórica intradía a un máximo de ~730 días (2 años).
    warning_message: Optional[str] = None
    is_yahoo_intraday_limited = (
        tf in ("1H", "4H")
        and ("Yahoo Finance" in provider_used)
        and (span_years >= 1.5)
    )

    if is_yahoo_intraday_limited and not is_min_span_valid:
        warning_message = "Cobertura parcial Yahoo: 2 años - Se recomienda CSV o MetaTrader 5 para > 5 años"
        print(f"[DATA ENGINE][AVISO COBERTURA] {warning_message}")
    elif strict_min_years and not is_min_span_valid:
        raise ValueError(
            f"Historial insuficiente para {symbol} {tf} ({span_years:.2f} años). "
            f"Se exigen mínimo {min_years:.1f} años de velas cerradas en UTC."
        )

    friction = ASSET_CLASS_FRICTION_BPS.get(asset_class, ASSET_CLASS_FRICTION_BPS["CSV"])
    comm = float(friction["commission_bps"] if commission_bps is None else commission_bps)
    slip = float(friction["slippage_bps"] if slippage_bps is None else slippage_bps)

    df["commission_bps"] = comm
    df["slippage_bps"] = slip
    df["total_cost_bps"] = comm + slip
    df["ticker"] = symbol
    df["timeframe"] = tf
    df["asset_class"] = asset_class
    df["data_provider"] = provider_used

    return DataIngestionResult(
        df=df,
        asset_class=asset_class,
        symbol=symbol,
        timeframe=tf,
        timeframe_label=f"{tf} - Cierre UTC",
        provider_used=provider_used,
        fallback_triggered=fallback_triggered,
        fallback_reason=fallback_reason,
        rows=len(df),
        start_utc=df.index[0].strftime("%Y-%m-%d %H:%M UTC"),
        end_utc=df.index[-1].strftime("%Y-%m-%d %H:%M UTC"),
        span_years=round(float(span_years), 3),
        is_min_span_valid=is_min_span_valid,
        dropped_open_bar=dropped_open_bar,
        commission_bps=comm,
        slippage_bps=slip,
        warning_message=warning_message,
    )


def load_from_csv(
    csv_source: Union[pd.DataFrame, str, io.StringIO],
    asset_class: str = "CSV",
    symbol: str = "CUSTOM_CSV",
    timeframe: Optional[str] = None,
    min_years: float = 5.0,
    strict_min_years: bool = True,
    commission_bps: Optional[float] = None,
    slippage_bps: Optional[float] = None,
) -> DataIngestionResult:
    """Ingesta desde DataFrame ya parseado, ruta CSV/MT5 local o buffer en memoria."""
    if isinstance(csv_source, pd.DataFrame):
        raw_df = csv_source.copy()
        source_label = "CSV Local (DataFrame)"
    elif isinstance(csv_source, (str, io.StringIO)):
        raw_df = pd.read_csv(csv_source, sep=None, engine="python")
        source_label = f"CSV Local ({csv_source})" if isinstance(csv_source, str) else "CSV Local (Buffer)"
    else:
        raise TypeError("csv_source debe ser un pd.DataFrame, ruta str o io.StringIO.")

    detected_tf = timeframe or _infer_timeframe_from_index(_ensure_utc_datetime_index(_flatten_columns(raw_df)).index)
    res = _normalize_and_audit_ohlcv(
        raw_df=raw_df,
        asset_class=asset_class,
        symbol=symbol,
        timeframe=detected_tf,
        provider_used=source_label,
        min_years=min_years,
        strict_min_years=strict_min_years,
        commission_bps=commission_bps,
        slippage_bps=slippage_bps,
    )
    res.print_banner()
    return res


def _fetch_yfinance_ohlcv(
    ticker: str,
    timeframe: str = "1D",
    years: float = 5.5,
) -> pd.DataFrame:
    """Descarga histórica OHLCV vía yfinance para 1D, 4H (resample desde 1H) o 1H."""
    try:
        import yfinance as yf
    except ImportError as exc:
        raise ImportError(
            "La librería 'yfinance' no está instalada. Ejecuta: pip install yfinance"
        ) from exc

    tf = normalize_timeframe(timeframe)
    end_dt = datetime.now(timezone.utc)

    if tf == "1D":
        start_dt = end_dt - timedelta(days=int(np.ceil(years * 365.25)) + 15)
        yf_interval = "1d"
    else:
        # Yahoo Finance restringe velas horarias (1h) a los últimos 730 días
        lookback_days = min(725, int(np.ceil(years * 365.25)))
        start_dt = end_dt - timedelta(days=lookback_days)
        yf_interval = "1h"

    try:
        df = yf.download(
            tickers=ticker,
            start=start_dt.strftime("%Y-%m-%d"),
            end=end_dt.strftime("%Y-%m-%d"),
            interval=yf_interval,
            auto_adjust=True,
            progress=False,
            threads=False,
        )
    except Exception as exc:
        raise ConnectionError(f"Error de red al consultar yfinance ({ticker} {tf}): {exc}") from exc

    if df is None or df.empty:
        raise ValueError(f"yfinance devolvió un DataFrame vacío para '{ticker}' ({tf}).")

    if tf == "4H":
        flat = _ensure_utc_datetime_index(_flatten_columns(df))
        agg_dict: Dict[str, str] = {
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
        }
        if "volume" in flat.columns:
            agg_dict["volume"] = "sum"
        df = flat.resample("4h", label="left", closed="left").agg(agg_dict).dropna(subset=["open", "close"])

    return df


def _fetch_kucoin_ccxt_ohlcv(
    symbol: str = "BTC/USDT",
    timeframe: str = "1D",
    years: float = 5.5,
) -> pd.DataFrame:
    """
    Descarga velas desde KuCoin usando ccxt (sin restricciones de EE. UU.).
    Soporta 1D ('1d'), 4H ('4h') y 1H ('1h') paginando > 5 años completos.
    """
    try:
        import ccxt
    except ImportError as exc:
        raise ImportError(
            "La librería 'ccxt' no está instalada. Ejecuta: pip install ccxt"
        ) from exc

    tf = normalize_timeframe(timeframe)
    ccxt_tf = {"1D": "1d", "4H": "4h", "1H": "1h"}[tf]
    step_ms = {"1D": 86_400_000, "4H": 14_400_000, "1H": 3_600_000}[tf]

    exchange = ccxt.kucoin({"enableRateLimit": True, "timeout": 15000})
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    since_ms = int(
        (datetime.now(timezone.utc) - timedelta(days=int(np.ceil(years * 365.25)) + 15)).timestamp()
        * 1000
    )

    expected_bars = int(((now_ms - since_ms) / step_ms) + 1)
    max_requests = max(12, int(np.ceil(expected_bars / 1400)) + 5)

    all_rows: List[List[float]] = []
    cursor = since_ms

    for _ in range(max_requests):
        if cursor >= now_ms:
            break
        batch = exchange.fetch_ohlcv(symbol, timeframe=ccxt_tf, since=cursor, limit=1500)
        if not batch:
            break
        all_rows.extend(batch)
        last_ts = int(batch[-1][0])
        if last_ts <= cursor:
            break
        cursor = last_ts + step_ms
        if len(batch) < 2:
            break

    if not all_rows:
        raise ValueError(f"KuCoin (ccxt) no devolvió velas para '{symbol}' ({tf}).")

    df = pd.DataFrame(all_rows, columns=["timestamp", "open", "high", "low", "close", "volume"])
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    df = df.set_index("timestamp")
    return df


def _to_yahoo_crypto_symbol(symbol_ccxt: str) -> str:
    """Convierte 'SOL/USDT' o 'SOL-USDT' en 'SOL-USD' para fallback yfinance."""
    clean = symbol_ccxt.strip().upper()
    if "/" in clean:
        base = clean.split("/")[0].strip()
        return f"{base}-USD"
    if clean.endswith("-USDT"):
        return f"{clean[:-5]}-USD"
    return clean


def fetch_crypto_hybrid(
    symbol_ccxt: str = "BTC/USDT",
    symbol_yf: Optional[str] = None,
    timeframe: str = "1D",
    years: float = 5.5,
    min_years: float = 5.0,
    strict_min_years: bool = True,
) -> DataIngestionResult:
    """
    Ingesta híbrida para Crypto por ticker explícito y temporalidad:
      1. Intenta ccxt (KuCoin).
      2. Si falla conexión o rate-limit, conmuta a yfinance ('<BASE>-USD').
    """
    tf = normalize_timeframe(timeframe)
    yf_sym = symbol_yf or _to_yahoo_crypto_symbol(symbol_ccxt)
    fallback_reason: Optional[str] = None

    # Fuente primaria directa Yahoo Finance (estable globalmente y en Streamlit Cloud sin bloqueos geo/IP)
    try:
        raw_yf = _fetch_yfinance_ohlcv(ticker=yf_sym, timeframe=tf, years=years)
        res = _normalize_and_audit_ohlcv(
            raw_df=raw_yf,
            asset_class="Crypto",
            symbol=symbol_ccxt.upper(),
            timeframe=tf,
            provider_used=f"Yahoo Finance Spot ({yf_sym})",
            fallback_triggered=False,
            min_years=min_years,
            strict_min_years=strict_min_years,
        )
        res.print_banner()
        return res
    except Exception as exc_yf:
        fallback_reason = f"Conmutando a KuCoin/ccxt tras aviso en Yahoo ({yf_sym}): {exc_yf}"
        ccxt_pair = symbol_ccxt.replace("-USD", "/USDT") if "-USD" in symbol_ccxt else symbol_ccxt
        raw_ccxt = _fetch_kucoin_ccxt_ohlcv(symbol=ccxt_pair, timeframe=tf, years=years)
        res = _normalize_and_audit_ohlcv(
            raw_df=raw_ccxt,
            asset_class="Crypto",
            symbol=symbol_ccxt.upper(),
            timeframe=tf,
            provider_used=f"KuCoin API Fallback ({ccxt_pair})",
            fallback_triggered=True,
            fallback_reason=fallback_reason,
            min_years=min_years,
            strict_min_years=strict_min_years,
        )
        res.print_banner()
        return res


def fetch_commodities_spread(
    primary_ticker: str = "BZ=F",
    secondary_ticker: str = "CL=F",
    timeframe: str = "1D",
    years: float = 5.5,
    min_years: float = 5.0,
    strict_min_years: bool = True,
    beta_window: int = 60,
) -> DataIngestionResult:
    """
    Descarga ambas patas del spread vía Yahoo Finance, realiza alineación temporal
    estricta mediante inner join en UTC y calcula el spread logarítmico cointegrado causal.
    """
    tf = normalize_timeframe(timeframe)
    raw_p1 = _flatten_columns(_fetch_yfinance_ohlcv(ticker=primary_ticker, timeframe=tf, years=years))
    raw_p2 = _flatten_columns(_fetch_yfinance_ohlcv(ticker=secondary_ticker, timeframe=tf, years=years))

    p1_df = _ensure_utc_datetime_index(raw_p1)
    p2_df = _ensure_utc_datetime_index(raw_p2)

    if tf == "1D":
        p1_df.index = p1_df.index.normalize()
        p2_df.index = p2_df.index.normalize()
        p1_df = p1_df[~p1_df.index.duplicated(keep="last")]
        p2_df = p2_df[~p2_df.index.duplicated(keep="last")]

    p2_cols = ["close"]
    p2_ren = {"close": "secondary_close"}
    if "open" in p2_df.columns:
        p2_cols.append("open")
        p2_ren["open"] = "secondary_open"
    p2_aligned = p2_df[p2_cols].rename(columns=p2_ren)
    joined = p1_df.join(p2_aligned, how="inner").sort_index()
    if joined.empty:
        raise ValueError(
            f"El inner join UTC entre {primary_ticker} y {secondary_ticker} ({tf}) no produjo intersección válida."
        )

    log_p1 = np.log(joined["close"].astype(float).clip(lower=1e-9))
    log_p2 = np.log(joined["secondary_close"].astype(float).clip(lower=1e-9))
    cov_xy = log_p1.rolling(beta_window, min_periods=beta_window).cov(log_p2)
    var_x = log_p2.rolling(beta_window, min_periods=beta_window).var(ddof=1)
    rolling_beta = (cov_xy / var_x.replace(0.0, np.nan)).clip(lower=0.1, upper=5.0).fillna(1.0)
    joined["spread_log"] = log_p1 - rolling_beta * log_p2

    pair_label = f"{primary_ticker} / {secondary_ticker}"
    res = _normalize_and_audit_ohlcv(
        raw_df=joined,
        asset_class="Commodities / Spread",
        symbol=pair_label,
        timeframe=tf,
        provider_used=f"Yahoo Finance Inner-Join UTC ({primary_ticker} + {secondary_ticker})",
        min_years=min_years,
        strict_min_years=strict_min_years,
    )
    res.print_banner()
    return res


def fetch_equities(
    symbol: str = "SPY",
    timeframe: str = "1D",
    years: float = 5.5,
    min_years: float = 5.0,
    strict_min_years: bool = True,
) -> DataIngestionResult:
    """Descarga Equities / ETFs / FX (ej. 'SPY', 'QQQ', 'EURUSD=X') vía Yahoo Finance en UTC."""
    tf = normalize_timeframe(timeframe)
    raw_df = _fetch_yfinance_ohlcv(ticker=symbol, timeframe=tf, years=years)
    res = _normalize_and_audit_ohlcv(
        raw_df=raw_df,
        asset_class="Equities",
        symbol=symbol.upper(),
        timeframe=tf,
        provider_used=f"Yahoo Finance ({symbol.upper()})",
        min_years=min_years,
        strict_min_years=strict_min_years,
    )
    res.print_banner()
    return res


def generate_synthetic_gbm(
    symbol: str = "GBM-SEED-42",
    timeframe: str = "1D",
    years: float = 5.5,
    annual_vol: float = 0.18,
    initial_price: float = 100.0,
    seed: int = 42,
    min_years: float = 5.0,
    strict_min_years: bool = True,
) -> DataIngestionResult:
    """
    Genera un Movimiento Browniano Geométrico puro (mu = 0, Hurst teórico = 0.50)
    con semilla controlada para pruebas de control nulo (Random Walk).
    """
    tf = normalize_timeframe(timeframe)
    rng = np.random.default_rng(int(seed))

    if tf == "1D":
        n_bars = max(int(np.ceil(years * 252)) + 20, 1400)
        dt = 1.0 / 252.0
        end_date = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
        dates = pd.bdate_range(end=end_date, periods=n_bars, tz="UTC")
    elif tf == "4H":
        n_bars = max(int(np.ceil(years * 365 * 6)) + 30, 11500)
        dt = 1.0 / (365.0 * 6.0)
        end_dt = (datetime.now(timezone.utc) - timedelta(hours=4)).replace(minute=0, second=0, microsecond=0)
        dates = pd.date_range(end=end_dt, periods=n_bars, freq="4h", tz="UTC")
    else:
        n_bars = max(int(np.ceil(years * 365 * 24)) + 50, 46000)
        dt = 1.0 / (365.0 * 24.0)
        end_dt = (datetime.now(timezone.utc) - timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
        dates = pd.date_range(end=end_dt, periods=n_bars, freq="1h", tz="UTC")

    z = rng.standard_normal(n_bars)
    log_rets = (-0.5 * (annual_vol ** 2) * dt) + (annual_vol * np.sqrt(dt) * z)
    closes = initial_price * np.exp(np.cumsum(log_rets))
    opens = np.roll(closes, 1)
    opens[0] = initial_price

    bar_scale = np.sqrt(dt) * annual_vol * 0.45
    intrabar_vol = np.abs(rng.normal(bar_scale, bar_scale * 0.45, size=n_bars))
    highs = np.maximum(opens, closes) * (1.0 + intrabar_vol)
    lows = np.minimum(opens, closes) * (1.0 - intrabar_vol)
    volumes = 1_000_000.0 * (1.0 + np.abs(z) * 0.45)

    gbm_df = pd.DataFrame(
        {
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volumes,
        },
        index=dates,
    )

    res = _normalize_and_audit_ohlcv(
        raw_df=gbm_df,
        asset_class="Synthetic Noise",
        symbol=symbol.upper(),
        timeframe=tf,
        provider_used=f"GBM Determinista (H=0.50, seed={seed})",
        min_years=min_years,
        strict_min_years=strict_min_years,
    )
    res.print_banner()
    return res


def _parse_spread_pair(symbol: Optional[str]) -> Tuple[str, str]:
    """Extrae las dos patas de un spread tipo 'BZ=F / CL=F' o 'GC=F vs SI=F'."""
    if not symbol:
        return "BZ=F", "CL=F"
    raw = symbol.strip().upper()
    if "/" in raw:
        parts = [p.strip() for p in raw.split("/") if p.strip()]
    elif " VS " in raw:
        parts = [p.strip() for p in raw.split(" VS ") if p.strip()]
    elif "," in raw:
        parts = [p.strip() for p in raw.split(",") if p.strip()]
    else:
        parts = [raw]
    if len(parts) >= 2:
        return parts[0], parts[1]
    return parts[0], "CL=F"


def load_market_data(
    asset_class: str = "Equities",
    csv_source: Optional[Union[pd.DataFrame, str, io.StringIO]] = None,
    symbol: Optional[str] = None,
    timeframe: str = "1D",
    years: float = 5.5,
    min_years: float = 5.0,
    strict_min_years: bool = True,
    seed: int = 42,
) -> DataIngestionResult:
    """
    Enrutador híbrido unificado con delimitación explícita de ticker y temporalidad:
      - 'Crypto' -> KuCoin API (ccxt) con fallback automático a Yahoo Finance
      - 'Commodities / Spread' -> Yahoo Finance (inner join UTC entre ambas patas)
      - 'Equities' -> Yahoo Finance ('SPY', 'QQQ', 'EURUSD=X' o ticker personalizado)
      - 'Synthetic Noise' -> Movimiento Browniano Geométrico puro (H=0.50)
    """
    if csv_source is not None:
        return load_from_csv(
            csv_source=csv_source,
            asset_class=asset_class if asset_class in ASSET_CLASS_FRICTION_BPS else "CSV",
            symbol=symbol or "CSV_LOCAL",
            timeframe=timeframe,
            min_years=min_years,
            strict_min_years=strict_min_years,
        )

    tf = normalize_timeframe(timeframe)
    normalized = asset_class.strip().lower()
    if normalized == "crypto":
        sym = symbol or "BTC/USDT"
        return fetch_crypto_hybrid(
            symbol_ccxt=sym,
            timeframe=tf,
            years=years,
            min_years=min_years,
            strict_min_years=strict_min_years,
        )
    if normalized in ("commodities", "commodities / spread", "spread"):
        p1, p2 = _parse_spread_pair(symbol)
        return fetch_commodities_spread(
            primary_ticker=p1,
            secondary_ticker=p2,
            timeframe=tf,
            years=years,
            min_years=min_years,
            strict_min_years=strict_min_years,
        )
    if normalized in ("equities", "equity", "fx"):
        return fetch_equities(
            symbol=symbol or "SPY",
            timeframe=tf,
            years=years,
            min_years=min_years,
            strict_min_years=strict_min_years,
        )
    if normalized in ("synthetic", "synthetic noise", "gbm", "noise"):
        effective_seed = seed
        sym = symbol or f"GBM-SEED-{seed}"
        if sym.upper().startswith("GBM-SEED-"):
            try:
                effective_seed = int(sym.upper().replace("GBM-SEED-", ""))
            except ValueError:
                effective_seed = seed
        return generate_synthetic_gbm(
            symbol=sym,
            timeframe=tf,
            years=years,
            min_years=min_years,
            strict_min_years=strict_min_years,
            seed=effective_seed,
        )

    raise ValueError(
        f"Clase de activo desconocida '{asset_class}'. Usa: 'Crypto', "
        "'Commodities / Spread', 'Equities', 'Synthetic Noise' o pasa csv_source."
    )
