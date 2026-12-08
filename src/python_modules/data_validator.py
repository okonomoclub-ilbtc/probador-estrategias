"""
@license
SPDX-License-Identifier: Apache-2.0
data_validator.py - Real OHLCV Ingestion, Temporal Integrity & Leak-Free Microstructure DNA

Ingiere series históricas reales OHLCV (>= 5 años) desde CSV (estándar o exportado de
MetaTrader 5) o conexión directa a MetaTrader 5, audita integridad temporal estricta,
y calcula dinámicamente el Exponente de Hurst (R/S con R^2 real) y los parámetros del
proceso continuo de Ornstein-Uhlenbeck (con sigma residual empírica) sin fuga de datos.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Tuple

import numpy as np
import pandas as pd


@dataclass
class DataIntegrityReport:
    rows: int
    start_timestamp: str
    end_timestamp: str
    span_years: float
    is_min_span_valid: bool
    is_monotonic_increasing: bool
    duplicate_timestamps: int
    nan_or_inf_count: int
    ohlc_consistency_errors: int
    median_interval_seconds: float
    anomalous_gaps_count: int
    periods_per_year_estimated: float
    passed: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


def _normalize_ohlcv_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Estandariza nombres de columnas OHLCV (incluyendo encabezados MetaTrader 5)."""
    work = df.copy()
    cleaned_cols = [str(c).strip().strip("<>").lower() for c in work.columns]
    work.columns = cleaned_cols

    rename_map: Dict[str, str] = {}
    if "tickvol" in work.columns and "volume" not in work.columns:
        rename_map["tickvol"] = "volume"
    elif "vol" in work.columns and "volume" not in work.columns:
        rename_map["vol"] = "volume"
    elif "real_volume" in work.columns and "volume" not in work.columns:
        rename_map["real_volume"] = "volume"

    if rename_map:
        work = work.rename(columns=rename_map)

    if not isinstance(work.index, pd.DatetimeIndex):
        if "date" in work.columns and "time" in work.columns:
            dt_str = work["date"].astype(str).str.strip() + " " + work["time"].astype(str).str.strip()
            work.index = pd.to_datetime(dt_str, errors="coerce", utc=True)
            work = work.drop(columns=["date", "time"])
        else:
            time_col = next(
                (c for c in ("timestamp", "datetime", "date", "time") if c in work.columns),
                None,
            )
            if time_col is None:
                raise ValueError(
                    "No se encontró columna temporal ('timestamp', 'datetime', 'date' o '<DATE>+<TIME>')."
                )
            work.index = pd.to_datetime(work[time_col], errors="coerce", utc=True)
            work = work.drop(columns=[time_col])

    required = ["open", "high", "low", "close", "volume"]
    missing = [c for c in required if c not in work.columns]
    if missing:
        raise ValueError(f"Columnas OHLCV faltantes tras normalización: {missing}")

    numeric_cols = required + (["secondary_close"] if "secondary_close" in work.columns else [])
    for col in numeric_cols:
        work[col] = pd.to_numeric(work[col], errors="coerce")

    return work[numeric_cols]


def load_ohlcv_from_csv(
    filepath: str,
    min_years: float = 5.0,
    strict: bool = True,
) -> Tuple[pd.DataFrame, DataIntegrityReport]:
    """
    Carga OHLCV histórico desde CSV estándar o exportado de MetaTrader 5 (separado por
    coma, punto y coma o tabulador) y ejecuta la auditoría de integridad temporal.
    """
    df_raw = pd.read_csv(filepath, sep=None, engine="python")
    df = _normalize_ohlcv_dataframe(df_raw)
    report = validate_temporal_integrity(df, min_years=min_years, strict=strict)
    return df, report


def load_ohlcv_from_mt5(
    symbol: str,
    timeframe: str = "D1",
    years: float = 5.5,
    min_years: float = 5.0,
    strict: bool = True,
) -> Tuple[pd.DataFrame, DataIntegrityReport]:
    """
    Ingesta OHLCV histórico directamente desde una terminal local MetaTrader 5.
    No recurre a datos simulados si MT5 no está disponible: lanza error explícito.
    """
    try:
        import MetaTrader5 as mt5  # type: ignore
    except ImportError as exc:
        raise ImportError(
            "El paquete 'MetaTrader5' no está instalado. Instálalo en tu entorno Windows/Wine con: pip install MetaTrader5"
        ) from exc

    tf_map = {
        "M15": mt5.TIMEFRAME_M15,
        "M30": mt5.TIMEFRAME_M30,
        "H1": mt5.TIMEFRAME_H1,
        "H4": mt5.TIMEFRAME_H4,
        "D1": mt5.TIMEFRAME_D1,
        "W1": mt5.TIMEFRAME_W1,
    }
    tf_key = timeframe.upper().strip()
    if tf_key not in tf_map:
        raise ValueError(f"Timeframe no soportado '{timeframe}'. Opciones: {sorted(tf_map.keys())}")

    if not mt5.initialize():
        err = mt5.last_error()
        raise RuntimeError(f"No se pudo inicializar la terminal MetaTrader 5: {err}")

    try:
        utc_to = datetime.now(timezone.utc)
        utc_from = utc_to - timedelta(days=int(np.ceil(years * 365.25)))
        rates = mt5.copy_rates_range(symbol, tf_map[tf_key], utc_from, utc_to)
        if rates is None or len(rates) == 0:
            raise RuntimeError(f"MetaTrader 5 no devolvió velas para {symbol} ({tf_key}). Error: {mt5.last_error()}")

        df_mt5 = pd.DataFrame(rates)
        df_mt5["timestamp"] = pd.to_datetime(df_mt5["time"], unit="s", utc=True)
        df_mt5 = df_mt5.set_index("timestamp")
        vol_col = "real_volume" if "real_volume" in df_mt5.columns and df_mt5["real_volume"].sum() > 0 else "tick_volume"
        df_mt5 = df_mt5.rename(columns={vol_col: "volume"})[["open", "high", "low", "close", "volume"]]
    finally:
        mt5.shutdown()

    report = validate_temporal_integrity(df_mt5, min_years=min_years, strict=strict)
    return df_mt5, report


def estimate_periods_per_year(index: pd.DatetimeIndex, asset_class: str = "Equities") -> float:
    """Estima dinámicamente el factor de anualización según el espaciado temporal mediano y la clase de activo."""
    if len(index) < 3:
        return 365.0 if "crypto" in asset_class.lower() else 252.0

    deltas = np.diff(index.asi8) / 1e9  # segundos
    positive_deltas = deltas[deltas > 0]
    if len(positive_deltas) == 0:
        return 365.0 if "crypto" in asset_class.lower() else 252.0

    median_sec = float(np.median(positive_deltas))
    is_crypto = "crypto" in asset_class.lower()

    if median_sec >= 80000:  # >= ~1 día
        span_days = max(1.0, (index[-1] - index[0]).total_seconds() / 86400.0)
        bars_per_calendar_year = len(index) / (span_days / 365.25)
        base = 365.0 if is_crypto else 252.0
        return float(np.clip(bars_per_calendar_year, 52.0, 366.0))

    # Intradía: detectar velas por hora y multiplicar por días base anuales
    if median_sec <= 3700:  # ~1H
        bars_per_day = 3600.0 / median_sec
        base_days = 365.0 if is_crypto else 252.0
        return float(bars_per_day * base_days)
    if median_sec <= 15000:  # ~4H
        bars_per_day = 14400.0 / median_sec
        base_days = 365.0 if is_crypto else 252.0
        return float(bars_per_day * base_days)

    seconds_per_trading_year = 252.0 * 24.0 * 3600.0
    return float(max(252.0, seconds_per_trading_year / median_sec))


def validate_temporal_integrity(
    df: pd.DataFrame,
    min_years: float = 5.0,
    strict: bool = True,
) -> DataIntegrityReport:
    """
    Auditoría forense de integridad temporal y consistencia OHLCV:
      - Índice DatetimeIndex válido sin NaT
      - Orden estrictamente creciente sin timestamps duplicados
      - Cero NaNs o infinitos en OHLCV
      - Coherencia estructural de velas (High >= max(O,C), Low <= min(O,C), precios > 0)
      - Cobertura histórica mínima (>= min_years, por defecto 5 años)
      - Detección de huecos temporales anómalos (> 5x el intervalo mediano)
    """
    errors: List[str] = []
    warnings: List[str] = []

    if df is None or df.empty:
        raise ValueError("DataFrame vacío; imposible validar integridad temporal.")

    if not isinstance(df.index, pd.DatetimeIndex):
        raise ValueError("El índice del DataFrame debe ser pd.DatetimeIndex.")

    nat_count = int(df.index.isna().sum())
    if nat_count > 0:
        errors.append(f"Se detectaron {nat_count} timestamps inválidos (NaT).")

    is_monotonic = bool(df.index.is_monotonic_increasing)
    if not is_monotonic:
        errors.append("El índice temporal no es monótonamente creciente (posible desorden o fuga temporal).")

    dup_count = int(df.index.duplicated().sum())
    if dup_count > 0:
        errors.append(f"Se detectaron {dup_count} timestamps duplicados.")

    ohlcv_cols = ["open", "high", "low", "close", "volume"]
    vals = df[ohlcv_cols].to_numpy(dtype=float)
    nan_inf_count = int((~np.isfinite(vals)).sum())
    if nan_inf_count > 0:
        errors.append(f"Se detectaron {nan_inf_count} valores NaN o Inf en OHLCV.")

    o, h, l, c, v = (
        df["open"].to_numpy(dtype=float),
        df["high"].to_numpy(dtype=float),
        df["low"].to_numpy(dtype=float),
        df["close"].to_numpy(dtype=float),
        df["volume"].to_numpy(dtype=float),
    )
    bad_ohlc = int(
        np.sum(
            (o <= 0)
            | (c <= 0)
            | (h < np.maximum(o, c) - 1e-12)
            | (l > np.minimum(o, c) + 1e-12)
            | (v < 0)
        )
    )
    if bad_ohlc > 0:
        errors.append(f"Se detectaron {bad_ohlc} velas con inconsistencia lógica OHLCV.")

    valid_idx = df.index[~df.index.isna()]
    if len(valid_idx) >= 2:
        start_ts = valid_idx[0]
        end_ts = valid_idx[-1]
        span_years = float((end_ts - start_ts).total_seconds() / (365.25 * 86400.0))
        deltas = np.diff(valid_idx.asi8) / 1e9
        pos_deltas = deltas[deltas > 0]
        median_dt = float(np.median(pos_deltas)) if len(pos_deltas) > 0 else 86400.0
        # Para velas diarias se toleran fines de semana/festivos (hasta ~5 días)
        gap_threshold = max(median_dt * 5.5, 5.0 * 86400.0) if median_dt >= 80000 else median_dt * 6.0
        anomalous_gaps = int(np.sum(deltas > gap_threshold))
    else:
        start_ts = pd.NaT
        end_ts = pd.NaT
        span_years = 0.0
        median_dt = 0.0
        anomalous_gaps = 0

    is_span_valid = span_years >= float(min_years)
    if not is_span_valid:
        errors.append(
            f"Cobertura histórica insuficiente: {span_years:.2f} años (< mínimo requerido de {min_years:.1f} años)."
        )

    if anomalous_gaps > 0:
        warnings.append(f"Se detectaron {anomalous_gaps} huecos temporales superiores al umbral esperado.")

    periods_yr = estimate_periods_per_year(valid_idx)
    passed = len(errors) == 0

    report = DataIntegrityReport(
        rows=len(df),
        start_timestamp=str(start_ts),
        end_timestamp=str(end_ts),
        span_years=round(span_years, 4),
        is_min_span_valid=is_span_valid,
        is_monotonic_increasing=is_monotonic,
        duplicate_timestamps=dup_count,
        nan_or_inf_count=nan_inf_count,
        ohlc_consistency_errors=bad_ohlc,
        median_interval_seconds=round(median_dt, 2),
        anomalous_gaps_count=anomalous_gaps,
        periods_per_year_estimated=round(periods_yr, 2),
        passed=passed,
        errors=errors,
        warnings=warnings,
    )

    if strict and not passed:
        raise ValueError("Auditoría de integridad temporal fallida: " + " | ".join(errors))

    return report


def anis_lloyd_expected_rs(n: int) -> float:
    """
    Valor esperado teórico E[R/S] para una serie i.i.d. gaussiana bajo la hipótesis nula
    de camino aleatorio puro (Feller 1951, Anis & Lloyd 1976).
    """
    if n <= 340:
        import math
        term1 = math.gamma((n - 1) / 2.0) / (math.sqrt(math.pi) * math.gamma(n / 2.0))
        term2 = sum(math.sqrt((n - r) / r) for r in range(1, n))
        return float(term1 * term2)
    else:
        import math
        return float(math.sqrt(math.pi * n / 2.0))


def compute_hurst_exponent(
    price_series: pd.Series | np.ndarray,
    min_lag: int = 10,
    max_lag: int = 100,
) -> Dict[str, Any]:
    """
    Calcula dinámicamente el Exponente de Hurst (H) institucional mediante un ensamble
    ponderado de dos métodos no sesgados:
      1. Escalamiento de Varianza de Incrementos: Var(log(P_{t+k}) - log(P_t)) ~ k^(2H).
         Elimina el sesgo de pequeña muestra y asegura H ≈ 0.50 en caminos aleatorios puros.
      2. Rescaled Range (R/S) con corrección analítica de sesgo de Anis-Lloyd (1976).
    """
    arr = np.asarray(price_series, dtype=float)
    arr = arr[np.isfinite(arr) & (arr > 0)]
    if len(arr) < max(30, min_lag * 3):
        raise ValueError(f"Serie insuficiente ({len(arr)} muestras) para estimar Hurst R/S.")

    log_p = np.log(arr)
    log_returns = np.diff(log_p)
    n_ret = len(log_returns)

    # 1. Escalamiento de Varianza de Incrementos
    var_lags = np.unique(np.round(np.geomspace(2, min(max_lag, n_ret // 6), num=10)).astype(int))
    v_lags: List[int] = []
    log_vars: List[float] = []
    for lag in var_lags:
        diffs = log_p[lag:] - log_p[:-lag]
        if len(diffs) > 10:
            v = float(np.var(diffs, ddof=1))
            if v > 1e-14 and np.isfinite(v):
                v_lags.append(int(lag))
                log_vars.append(float(np.log(v)))

    if len(v_lags) >= 3:
        x_v = np.log(np.asarray(v_lags, dtype=float))
        y_v = np.asarray(log_vars, dtype=float)
        slope_v, _ = np.polyfit(x_v, y_v, 1)
        h_variance = float(np.clip(slope_v / 2.0, 0.02, 0.98))
    else:
        h_variance = 0.50

    # 2. Rescaled Range R/S con Corrección Anis-Lloyd
    upper_lag = min(int(max_lag), max(min_lag + 4, n_ret // 4))
    candidate_lags = np.unique(np.round(np.geomspace(min_lag, upper_lag, num=10)).astype(int))

    valid_lags: List[int] = []
    rs_values: List[float] = []
    al_expected: List[float] = []

    for lag in candidate_lags:
        n_chunks = n_ret // int(lag)
        if n_chunks < 2:
            continue
        chunks = log_returns[: n_chunks * lag].reshape((n_chunks, lag))
        stds = np.std(chunks, axis=1, ddof=1)
        mask = stds > 1e-12
        if not np.any(mask):
            continue

        valid_chunks = chunks[mask]
        centered = valid_chunks - np.mean(valid_chunks, axis=1, keepdims=True)
        cum_devs = np.cumsum(centered, axis=1)
        ranges = np.max(cum_devs, axis=1) - np.min(cum_devs, axis=1)
        rs_mean = float(np.mean(ranges / stds[mask]))
        if rs_mean > 0 and np.isfinite(rs_mean):
            valid_lags.append(int(lag))
            rs_values.append(rs_mean)
            al_expected.append(anis_lloyd_expected_rs(int(lag)))

    if len(valid_lags) < 3:
        raise ValueError("No hay suficientes ventanas R/S válidas para ajustar regresión log-log.")

    x = np.log(np.asarray(valid_lags, dtype=float))
    y_raw = np.log(np.asarray(rs_values, dtype=float))
    y_exp = np.log(np.asarray(al_expected, dtype=float))

    diff = y_raw - y_exp
    slope_al, _ = np.polyfit(x, diff, 1)
    h_al = float(np.clip(0.50 + slope_al, 0.02, 0.98))

    slope_raw, intercept_raw = np.polyfit(x, y_raw, 1)
    y_hat = slope_raw * x + intercept_raw
    ss_res = float(np.sum((y_raw - y_hat) ** 2))
    ss_tot = float(np.sum((y_raw - np.mean(y_raw)) ** 2))
    r_squared = float(1.0 - (ss_res / ss_tot)) if ss_tot > 1e-12 else 0.0
    r_squared = float(np.clip(r_squared, 0.0, 1.0))

    # Combinación ponderada de precisión analítica
    hurst = float(np.clip(0.50 * h_al + 0.50 * h_variance, 0.05, 0.95))

    if hurst > 0.55:
        regime = "PERSISTENT_TREND"
    elif hurst < 0.45:
        regime = "ANTI_PERSISTENT_MEAN_REVERTING"
    else:
        regime = "RANDOM_WALK_WHITE_NOISE"

    return {
        "hurst_exponent": round(hurst, 4),
        "hurst_variance_scaling": round(h_variance, 4),
        "hurst_anis_lloyd": round(h_al, 4),
        "r_squared": round(r_squared, 4),
        "regime": regime,
        "lags": valid_lags,
        "rs_curve": [round(v, 4) for v in rs_values],
    }


def estimate_ornstein_uhlenbeck(
    series: pd.Series | np.ndarray,
    dt: float = 1.0,
) -> Dict[str, Any]:
    """
    Ajusta por OLS el proceso discreto equivalente de Ornstein-Uhlenbeck:
        ΔX_t = a + b * X_{t-1} + ε_t
    Calculando dinámicamente λ = -b / dt, μ = -a / b, vida media t_{1/2} = ln(2) / λ
    y la volatilidad de difusión residual empírica σ = std(ε_t, ddof=2) / sqrt(dt).
    Elimina por completo constantes hardcoded como sigma=0.0150 o sigma=0.02.
    """
    arr = np.asarray(series, dtype=float)
    arr = arr[np.isfinite(arr)]
    if len(arr) < 20:
        raise ValueError(f"Serie insuficiente ({len(arr)} puntos) para ajuste Ornstein-Uhlenbeck.")
    if dt <= 0:
        raise ValueError("El paso temporal dt debe ser > 0.")

    x_prev = arr[:-1]
    dx = arr[1:] - x_prev

    var_x = float(np.var(x_prev, ddof=1))
    if var_x <= 1e-14:
        sigma_emp = float(np.std(dx, ddof=1) / np.sqrt(dt))
        return {
            "is_mean_reverting": False,
            "reversion_speed_lambda": 0.0,
            "half_life_bars": float("inf"),
            "equilibrium_mean_mu": float(np.mean(arr)),
            "diffusion_sigma": round(sigma_emp, 6),
            "recommended_lookback": 20,
            "status": "DEGENERATE_ZERO_VARIANCE",
        }

    cov_xy = float(np.cov(x_prev, dx, ddof=1)[0, 1])
    b = cov_xy / var_x
    a = float(np.mean(dx) - b * np.mean(x_prev))
    residuals = dx - (a + b * x_prev)
    ddof = 2 if len(residuals) > 2 else 1
    diffusion_sigma = float(np.std(residuals, ddof=ddof) / np.sqrt(dt))

    if b >= 0.0:
        return {
            "is_mean_reverting": False,
            "reversion_speed_lambda": 0.0,
            "half_life_bars": float("inf"),
            "equilibrium_mean_mu": float(np.mean(arr)),
            "diffusion_sigma": round(diffusion_sigma, 6),
            "recommended_lookback": 20,
            "status": "NON_STATIONARY",
        }

    lambda_speed = float(-b / dt)
    half_life = float(np.log(2.0) / max(1e-12, lambda_speed))
    mu = float(-a / b)
    opt_lookback = int(np.clip(np.ceil(1.5 * half_life), 5, 120))

    return {
        "is_mean_reverting": True,
        "reversion_speed_lambda": round(lambda_speed, 6),
        "half_life_bars": round(half_life, 2),
        "equilibrium_mean_mu": round(mu, 4),
        "diffusion_sigma": round(diffusion_sigma, 6),
        "recommended_lookback": opt_lookback,
        "status": "CONFIRMED_MEAN_REVERSION",
    }


def run_no_leakage_microstructure_audit(
    df: pd.DataFrame,
    oos_pct: float = 0.30,
    purge_bars: int = 10,
) -> Dict[str, Any]:
    """
    Calcula Exponente de Hurst y parámetros Ornstein-Uhlenbeck ESTRICTAMENTE sobre el
    segmento In-Sample purgado (antes de split_idx - purge_bars) para garantizar cero
    fuga de datos desde Out-of-Sample hacia la calibración de régimen o lookback.
    """
    if not 0.05 <= oos_pct <= 0.50:
        raise ValueError("oos_pct debe estar entre 0.05 y 0.50.")

    n = len(df)
    split_idx = int(n * (1.0 - oos_pct))
    is_end_idx = max(30, split_idx - int(purge_bars))
    in_sample_df = df.iloc[:is_end_idx]

    close_is = in_sample_df["close"].to_numpy(dtype=float)
    hurst_res = compute_hurst_exponent(close_is)

    # Si hay segundo activo, estimar OU sobre el spread logarítmico In-Sample
    if "secondary_close" in in_sample_df.columns:
        y = np.log(np.maximum(1e-9, close_is))
        x = np.log(np.maximum(1e-9, in_sample_df["secondary_close"].to_numpy(dtype=float)))
        var_x = float(np.var(x, ddof=1))
        beta_is = float(np.cov(y, x, ddof=1)[0, 1] / var_x) if var_x > 1e-12 else 1.0
        ou_input = y - beta_is * x
    else:
        ou_input = np.log(np.maximum(1e-9, close_is))

    ou_res = estimate_ornstein_uhlenbeck(ou_input, dt=1.0)

    return {
        "in_sample_bars_used": len(in_sample_df),
        "purged_gap_bars": int(purge_bars),
        "out_of_sample_excluded_bars": n - split_idx,
        "hurst": hurst_res,
        "ornstein_uhlenbeck": ou_res,
    }
