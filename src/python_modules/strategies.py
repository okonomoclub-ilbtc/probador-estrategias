"""
@license
SPDX-License-Identifier: Apache-2.0
strategies.py - Vectorized Institutional Strategy Library (Zero Look-Ahead Bias)

Todas las estrategias generan señales causales al cierre de la barra t utilizando
exclusivamente información disponible hasta t (inclusive), y ejecutan estrictamente
en la apertura de la barra siguiente (t + 1) mediante shift(1) sobre la posición.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Dict, Any

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class StrategyBacktestResult:
    """Contenedor tipado para resultados dinámicos de backtest sin sesgo de anticipación."""
    strategy_name: str
    raw_signals: pd.Series
    executed_positions: pd.Series
    asset_open_returns: pd.Series
    gross_returns: pd.Series
    net_returns: pd.Series
    transaction_costs: pd.Series
    equity_curve: pd.Series
    params: Dict[str, Any]


def _validate_ohlcv_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza y valida columnas OHLCV requeridas sin mutar el DataFrame original."""
    if df is None or df.empty:
        raise ValueError("El DataFrame OHLCV está vacío o es None.")

    normalized = df.copy()
    normalized.columns = [str(c).strip().lower() for c in normalized.columns]

    required = {"open", "high", "low", "close", "volume"}
    missing = required - set(normalized.columns)
    if missing:
        raise ValueError(f"Faltan columnas OHLCV obligatorias: {sorted(missing)}")

    if not normalized.index.is_monotonic_increasing:
        normalized = normalized.sort_index()
    if normalized.index.has_duplicates:
        raise ValueError("El índice contiene timestamps duplicados.")

    return normalized.copy()


def _safe_float(val: Any, default: float) -> float:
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


def _safe_int(val: Any, default: int) -> int:
    if val is None:
        return default
    if isinstance(val, (list, tuple)):
        val = val[0] if len(val) > 0 else default
    if isinstance(val, str) or isinstance(val, bool):
        return default
    if not isinstance(val, (int, float, np.number)):
        return default
    try:
        return int(round(float(val)))
    except Exception:
        return default



def _resolve_friction_bps(
    df: Optional[pd.DataFrame] = None,
    slippage_bps: Optional[float] = None,
    commission_bps: Optional[float] = None,
) -> tuple[float, float]:
    """
    Resuelve slippage y comisiones en basis points (bps) con soporte para DataFrame y valores por defecto institucionales.
    Retorna (eff_slippage, eff_commission).
    """
    slip = 5.0
    comm = 10.0

    if slippage_bps is not None:
        try:
            slip = float(slippage_bps)
        except Exception:
            pass
    elif df is not None and hasattr(df, "columns"):
        for col in ["slippage_bps", "slippage", "slip"]:
            if col in df.columns:
                s_val = df[col].dropna()
                if not s_val.empty:
                    try:
                        slip = float(s_val.iloc[0])
                        break
                    except Exception:
                        pass

    if commission_bps is not None:
        try:
            comm = float(commission_bps)
        except Exception:
            pass
    elif df is not None and hasattr(df, "columns"):
        for col in ["commission_bps", "commission", "comm"]:
            if col in df.columns:
                c_val = df[col].dropna()
                if not c_val.empty:
                    try:
                        comm = float(c_val.iloc[0])
                        break
                    except Exception:
                        pass

    return slip, comm


def backtest_next_open(
    df: pd.DataFrame,
    raw_signals: pd.Series,
    strategy_name: str,
    params: Dict[str, Any],
    slippage_bps: Optional[float] = None,
    commission_bps: Optional[float] = None,
    extra_latency_bars: int = 0,
    already_shifted: bool = False,
) -> StrategyBacktestResult:
    """
    Motor de ejecución vectorizado en la APERTURA de la barra siguiente (shift(1)).

    Flujo temporal estricto (cero look-ahead bias):
      1. Al cierre de la barra t, el algoritmo produce raw_signals[t] ∈ {-1, 0, +1}.
      2. La orden se ejecuta al precio de apertura de la barra t + 1 + extra_latency_bars
         (cuando already_shifted=False). Si already_shifted=True, se asume que las señales
         ya fueron desplazadas causalmente.
      3. Una posición mantenida durante la barra k (entrada en open[k]) captura el
         retorno open-to-open: (open[k+1] - open[k]) / open[k].
      4. En la última barra disponible (donde open[N] no existe), el retorno abierto
         se marca a mercado contra el cierre final (close[-1] - open[-1]) / open[-1]
         cuando hay posición activa, evitando inventar datos futuros.
    """
    data = _validate_ohlcv_columns(df).copy()
    if extra_latency_bars < 0:
        raise ValueError("extra_latency_bars debe ser >= 0.")

    eff_slippage, eff_commission = _resolve_friction_bps(data, slippage_bps, commission_bps)
    signals = pd.Series(raw_signals, index=data.index, dtype=float, copy=True).fillna(0.0).clip(-1.0, 1.0)

    # Desplazamiento obligatorio de ejecución a la apertura siguiente: shift(1 + latencia) si no viene desplazado
    if already_shifted:
        executed_positions = signals.fillna(0.0).copy()
    else:
        total_shift = 1 + int(extra_latency_bars)
        executed_positions = signals.shift(total_shift).fillna(0.0).copy()

    opens = data["open"].astype(float).copy()
    closes = data["close"].astype(float).copy()

    # Retorno realizable entrando en open[t] hasta open[t+1]
    next_opens = opens.shift(-1)
    open_to_open_ret = (next_opens - opens) / opens.replace(0.0, np.nan)
    # Última barra: mark-to-market intrabarra open[-1] -> close[-1] (sin futuro)
    if len(open_to_open_ret) > 0:
        last_open = opens.iloc[-1]
        open_to_open_ret.iloc[-1] = (
            (closes.iloc[-1] - last_open) / last_open if last_open > 0 else 0.0
        )
    open_to_open_ret = open_to_open_ret.replace([np.inf, -np.inf], 0.0).fillna(0.0)

    # Costos por rotación de posición (slippage + comisiones por lado)
    cost_rate = (eff_slippage + eff_commission) / 10000.0
    turnover = executed_positions.diff().abs()
    turnover.iloc[0] = abs(executed_positions.iloc[0])
    transaction_costs = turnover * cost_rate

    gross_returns = executed_positions * open_to_open_ret
    net_returns = gross_returns - transaction_costs
    equity_curve = (1.0 + net_returns).cumprod() * 100.0

    return StrategyBacktestResult(
        strategy_name=strategy_name,
        raw_signals=signals,
        executed_positions=executed_positions,
        asset_open_returns=open_to_open_ret,
        gross_returns=gross_returns,
        net_returns=net_returns,
        transaction_costs=transaction_costs,
        equity_curve=equity_curve,
        params=params,
    )


def macro_trend_momentum(
    df: pd.DataFrame,
    threshold: float = 1.0,
    sma_trend_period: int = 50,
    sma_exit_period: int = 5,
    hard_stop_atr_mult: float = 2.5,
    atr_period: int = 14,
    solo_habiles: bool = True,
    slippage_bps: Optional[float] = None,
    commission_bps: Optional[float] = None,
    extra_latency_bars: int = 0,
) -> StrategyBacktestResult:
    """
    01. Macro Trend Momentum (Impulso 3D + Filtro Macro SMA 50 + Salida SMA 5 + Hard Stop ATR).
    Arquitectura Ganadora Validada (Variante C):
      - Gatillo de entrada: Impulso 3D normalizado por ATR >= threshold (1.00 ATR)
      - Filtro de régimen macro causal: Close(t-1) > SMA(50)(t-1)
      - Filtro institucional: Días hábiles (Lunes a Viernes) post-ETF
      - Salida estructural: Cierre diario < SMA(5) o Hard Stop intradía en 2.5 * ATR(14)
      - Ejecución causal estricta con shift(1 + extra_latency_bars)
      - Fricción realista: 30 bps roundtrip (15 bps por lado)
      - Sizing prudente: Spot 1.0x sin apalancamiento
    """
    data = _validate_ohlcv_columns(df).copy()
    eff_slippage, eff_commission = _resolve_friction_bps(data, slippage_bps, commission_bps)
    # Si no vienen en el DataFrame y no se sobreescriben, fijar 10 bps comm y 5 bps slip (30 bps RT)
    if slippage_bps is None and ("slippage_bps" not in data.columns or data["slippage_bps"].dropna().empty):
        eff_slippage = 5.0
    if commission_bps is None and ("commission_bps" not in data.columns or data["commission_bps"].dropna().empty):
        eff_commission = 10.0
    cost_per_side = (eff_slippage + eff_commission) / 10000.0

    shift_bars = 1 + max(0, int(extra_latency_bars))
    atr_p = max(3, _safe_int(atr_period, 14))
    trend_p = max(10, _safe_int(sma_trend_period, 50))
    exit_p = max(2, _safe_int(sma_exit_period, 5))
    th = _safe_float(threshold, 1.0)
    hard_stop_mult = _safe_float(hard_stop_atr_mult, 2.5)

    high = data["high"].astype(float).copy()
    low = data["low"].astype(float).copy()
    close = data["close"].astype(float).copy()
    open_p = data["open"].astype(float).copy()

    prev_close = close.shift(1)
    tr = pd.concat([
        high - low,
        (high - prev_close).abs(),
        (low - prev_close).abs(),
    ], axis=1).max(axis=1)
    atr = tr.rolling(atr_p, min_periods=atr_p).mean()
    atr_pct = (atr / close.replace(0.0, np.nan)) * 100.0

    ret_3d_pct = close.pct_change(3) * 100.0
    impulso_norm = ret_3d_pct / atr_pct.replace(0.0, np.nan)
    sma_trend = close.rolling(trend_p, min_periods=trend_p).mean()
    sma_exit = close.rolling(exit_p, min_periods=exit_p).mean()

    dow = (data.index.day_of_week if isinstance(data.index, pd.DatetimeIndex) else pd.Series(0, index=data.index, copy=True)).copy()

    # Señales evaluadas estrictamente al cierre de la barra t (sin shift interno previo)
    cond_imp = (impulso_norm >= th).fillna(False)
    cond_cal = (dow.lt(5) if isinstance(dow, pd.Series) else pd.Series(dow, index=data.index, copy=True).lt(5)) if solo_habiles else pd.Series(True, index=data.index, copy=True)
    cond_macro = (close > sma_trend).fillna(False)

    raw_signals_series = pd.Series(0.0, index=data.index, dtype=float, copy=True)
    raw_signals_series[cond_imp & cond_cal & cond_macro] = 1.0

    executed_positions_series = raw_signals_series.shift(shift_bars).fillna(0.0).copy()

    n = len(data)
    opens_arr = open_p.to_numpy(dtype=float, copy=True)
    highs_arr = high.to_numpy(dtype=float, copy=True)
    lows_arr = low.to_numpy(dtype=float, copy=True)
    closes_arr = close.to_numpy(dtype=float, copy=True)
    sma_exit_arr = sma_exit.to_numpy(dtype=float, copy=True)
    atr_arr = atr.to_numpy(dtype=float, copy=True)
    exec_pos_arr = executed_positions_series.to_numpy(dtype=float, copy=True)

    daily_gross = np.zeros(n, dtype=float)
    daily_net = np.zeros(n, dtype=float)
    daily_costs = np.zeros(n, dtype=float)
    positions = np.zeros(n, dtype=float)
    trade_pnls: List[float] = []

    in_pos = False
    pos_weight = 0.0
    entry_price = 0.0
    stop_price = 0.0
    trade_entry_equity = 1.0
    equity = 1.0

    for i in range(n):
        if not in_pos:
            if exec_pos_arr[i] > 0.0:
                entry_price = opens_arr[i]
                atr_val = max(atr_arr[i], 1e-6) if not np.isnan(atr_arr[i]) else max(entry_price * 0.02, 1e-6)

                # Spot 1.0x sin apalancamiento (1% riesgo por ATR capado a 1.0x)
                pos_weight = min((0.01 * entry_price) / atr_val, 1.0) if atr_val > 0 else 1.0
                stop_price = entry_price - hard_stop_mult * atr_val
                trade_entry_equity = equity

                entry_cost = pos_weight * cost_per_side
                positions[i] = pos_weight

                # Verificar Hard Stop intradía en la misma vela de entrada
                if lows_arr[i] <= stop_price:
                    exit_p = min(opens_arr[i], stop_price)
                    gross_r = pos_weight * ((exit_p - entry_price) / entry_price) if entry_price > 0 else 0.0
                    exit_cost = pos_weight * cost_per_side
                    net_r = gross_r - entry_cost - exit_cost
                    daily_gross[i] = gross_r
                    daily_costs[i] = entry_cost + exit_cost
                    daily_net[i] = net_r
                    equity *= (1.0 + net_r)
                    trade_pnls.append(equity / trade_entry_equity - 1.0)
                    in_pos = False
                else:
                    gross_r = pos_weight * ((closes_arr[i] - entry_price) / entry_price) if entry_price > 0 else 0.0
                    exit_struct = closes_arr[i] < sma_exit_arr[i] if not np.isnan(sma_exit_arr[i]) else False
                    exit_cost = (pos_weight * cost_per_side) if exit_struct else 0.0
                    net_r = gross_r - entry_cost - exit_cost
                    daily_gross[i] = gross_r
                    daily_costs[i] = entry_cost + exit_cost
                    daily_net[i] = net_r
                    equity *= (1.0 + net_r)
                    if exit_struct:
                        trade_pnls.append(equity / trade_entry_equity - 1.0)
                        in_pos = False
                    else:
                        in_pos = True
        else:
            prev_close_val = closes_arr[i - 1] if i > 0 else entry_price
            positions[i] = pos_weight

            # Hard Stop catastrófico intradía
            if lows_arr[i] <= stop_price:
                exit_p = min(opens_arr[i], stop_price)
                gross_r = pos_weight * ((exit_p - prev_close_val) / prev_close_val) if prev_close_val > 0 else 0.0
                exit_cost = pos_weight * cost_per_side
                net_r = gross_r - exit_cost
                daily_gross[i] = gross_r
                daily_costs[i] = exit_cost
                daily_net[i] = net_r
                equity *= (1.0 + net_r)
                trade_pnls.append(equity / trade_entry_equity - 1.0)
                in_pos = False
            else:
                gross_r = pos_weight * ((closes_arr[i] - prev_close_val) / prev_close_val) if prev_close_val > 0 else 0.0
                exit_struct = closes_arr[i] < sma_exit_arr[i] if not np.isnan(sma_exit_arr[i]) else False
                exit_cost = (pos_weight * cost_per_side) if (exit_struct or i == n - 1) else 0.0
                net_r = gross_r - exit_cost
                daily_gross[i] = gross_r
                daily_costs[i] = exit_cost
                daily_net[i] = net_r
                equity *= (1.0 + net_r)
                if exit_struct or i == n - 1:
                    trade_pnls.append(equity / trade_entry_equity - 1.0)
                    in_pos = False

    idx = data.index
    net_s = pd.Series(daily_net, index=idx)
    eq_curve = 100.0 * (1.0 + net_s).cumprod()
    open_rets = close.pct_change().fillna(0.0)

    return StrategyBacktestResult(
        strategy_name="Macro Trend Momentum",
        raw_signals=raw_signals_series,
        executed_positions=executed_positions_series,
        asset_open_returns=open_rets,
        gross_returns=pd.Series(daily_gross, index=idx),
        net_returns=net_s,
        transaction_costs=pd.Series(daily_costs, index=idx),
        equity_curve=eq_curve,
        params={
            "threshold": th,
            "sma_trend_period": trend_p,
            "sma_exit_period": exit_p,
            "hard_stop_atr_mult": hard_stop_mult,
            "trade_pnls": trade_pnls,
        },
    )


def cointegrated_pair_spread(
    df: pd.DataFrame,
    z_entry: float = 1.8,
    lookback: int = 20,
    z_exit: float = 0.0,
    z_stop: float = 3.2,
    beta_window: int = 60,
    secondary_col: str = "secondary_close",
    slippage_bps: Optional[float] = None,
    commission_bps: Optional[float] = None,
    extra_latency_bars: int = 0,
) -> StrategyBacktestResult:
    """
    02. Cointegrated Pair Spread (Arbitraje Estadístico / Reversión a la Media Z-Score).

    Lógica causal:
      - Si existe columna `secondary_close` (segundo activo del par), calcula un hedge
        ratio OLS móvil estrictamente causal sobre `beta_window` barras previas:
        spread_t = ln(P1_t) - beta_t * ln(P2_t).
      - Si solo se ingresa un activo OHLCV, construye el spread estacionario como
        residuo logarítmico respecto a su media móvil lenta causal.
      - Normaliza Z-Score sobre `lookback` barras y opera reversión entre +/- z_entry
        con salida en equilibrio (z_exit) y stop estructural en +/- z_stop.
      - Ejecución estricta en apertura siguiente vía backtest_next_open (shift(1)).
    """
    data = _validate_ohlcv_columns(df).copy()
    lb = max(5, _safe_int(lookback, 20))
    bw = max(lb + 5, _safe_int(beta_window, 60))
    entry_z = max(0.5, _safe_float(z_entry, 1.8))
    exit_z = _safe_float(z_exit, 0.0)
    stop_z = max(entry_z + 0.5, _safe_float(z_stop, 3.2))

    log_p1 = np.log(data["close"].astype(float).clip(lower=1e-9)).copy()

    if secondary_col.lower() in data.columns:
        sec_close = data[secondary_col.lower()].astype(float).clip(lower=1e-9).copy()
        log_p2 = np.log(sec_close)
        cov_xy = log_p1.rolling(bw, min_periods=bw).cov(log_p2)
        var_x = log_p2.rolling(bw, min_periods=bw).var(ddof=1)
        rolling_beta = (cov_xy / var_x.replace(0.0, np.nan)).clip(lower=0.1, upper=5.0).fillna(1.0)
        spread = log_p1 - rolling_beta * log_p2
    else:
        sec_close = None
        rolling_beta = None
        slow_eq = log_p1.rolling(bw, min_periods=lb).mean()
        spread = log_p1 - slow_eq

    spread_mean = spread.rolling(lb, min_periods=lb).mean()
    spread_std = spread.rolling(lb, min_periods=lb).std(ddof=1).replace(0.0, np.nan)
    z_score = ((spread - spread_mean) / spread_std).to_numpy(copy=True)

    n = len(z_score)
    raw_sig = np.zeros(n, dtype=float)
    pos = 0.0

    for t in range(n):
        z_t = z_score[t]
        if np.isnan(z_t):
            raw_sig[t] = 0.0
            continue

        if pos == 1.0:
            if z_t >= -float(z_exit) or z_t <= -stop_z:
                pos = 0.0
        elif pos == -1.0:
            if z_t <= float(z_exit) or z_t >= stop_z:
                pos = 0.0
        else:
            if -stop_z < z_t <= -entry_z:
                pos = 1.0
            elif entry_z <= z_t < stop_z:
                pos = -1.0

        raw_sig[t] = pos

    signals = pd.Series(raw_sig, index=data.index, name="cointegrated_spread_signal")
    bt = backtest_next_open(
        df=data,
        raw_signals=signals,
        strategy_name="Cointegrated Pair Spread",
        params={"z_entry": entry_z, "lookback": lb, "z_exit": z_exit, "z_stop": stop_z},
        slippage_bps=slippage_bps,
        commission_bps=commission_bps,
        extra_latency_bars=extra_latency_bars,
    )
    if sec_close is not None and rolling_beta is not None:
        # Retorno neto cubierto del par (P1 - beta_t-1 * P2) sincronizado estrictamente open-to-open
        if "secondary_open" in data.columns and not data["secondary_open"].isna().all():
            sec_open = data["secondary_open"].astype(float)
            next_sec_open = sec_open.shift(-1)
            r2 = (next_sec_open - sec_open) / sec_open.replace(0.0, np.nan)
            r2 = r2.replace([np.inf, -np.inf], 0.0).fillna(0.0)
        else:
            next_sec_c = sec_close.shift(-1)
            r2 = (next_sec_c - sec_close) / sec_close.replace(0.0, np.nan)
            r2 = r2.replace([np.inf, -np.inf], 0.0).fillna(0.0)
        beta_exec = rolling_beta.shift(1 + int(extra_latency_bars)).fillna(1.0)
        hedged_asset_ret = (bt.asset_open_returns - beta_exec * r2) / (1.0 + beta_exec.abs())
        gross = bt.executed_positions * hedged_asset_ret
        net = gross - bt.transaction_costs
        return StrategyBacktestResult(
            strategy_name=bt.strategy_name,
            raw_signals=bt.raw_signals,
            executed_positions=bt.executed_positions,
            asset_open_returns=hedged_asset_ret,
            gross_returns=gross,
            net_returns=net,
            transaction_costs=bt.transaction_costs,
            equity_curve=(1.0 + net).cumprod() * 100.0,
            params=bt.params,
        )
    return bt


def curve_fitted_trap(
    df: pd.DataFrame,
    fast_ema: float = 7.0,
    rsi_thresh: float = 53.0,
    rsi_period: int = 5,
    slippage_bps: Optional[float] = None,
    commission_bps: Optional[float] = None,
    extra_latency_bars: int = 0,
) -> StrategyBacktestResult:
    """
    03. Curve-Fitted Trap (Estrategia Hiper-Parametrizada de Alta Rotación).

    Traduce fielmente la lógica de una estrategia sobre-parametrizada de corto plazo:
      - Cruce de EMAs ultracortas (`fast_ema` vs `fast_ema + 3`)
      - Ventana estrecha y frágil de RSI(5) alrededor de `rsi_thresh`
      - Filtro microestructural de cuerpo de vela y momentum de 2 barras
    No contiene ningún hardcode de retornos ni bifurcación In-Sample/OOS artificial:
    opera estrictamente con shift(1) en apertura siguiente, exhibiendo de forma natural
    alta rotación y sensibilidad extrema ante perturbaciones de +/-5% o cambio de régimen.
    """
    data = _validate_ohlcv_columns(df).copy()
    f_len = max(2, _safe_int(fast_ema, 7))
    s_len = f_len + 3
    r_len = max(3, _safe_int(rsi_period, 5))
    r_cut = _safe_float(rsi_thresh, 53.0)

    close = data["close"].astype(float).copy()
    open_p = data["open"].astype(float).copy()
    high = data["high"].astype(float).copy()
    low = data["low"].astype(float).copy()

    ema_fast = close.ewm(span=f_len, adjust=False).mean()
    ema_slow = close.ewm(span=s_len, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0.0).ewm(alpha=1.0 / r_len, adjust=False).mean()
    loss = (-delta.clip(upper=0.0)).ewm(alpha=1.0 / r_len, adjust=False).mean()
    rs = gain / loss.replace(0.0, np.nan)
    rsi = (100.0 - (100.0 / (1.0 + rs))).fillna(50.0)

    bar_range = (high - low).replace(0.0, np.nan)
    body_ratio = ((close - open_p) / bar_range).fillna(0.0)
    ret_2 = close.pct_change(2).fillna(0.0)

    long_cond = (
        (ema_fast > ema_slow)
        & (rsi >= r_cut)
        & (rsi <= min(95.0, r_cut + 9.0))
        & (body_ratio > 0.12)
        & (ret_2 > 0.0)
    ).astype(bool)
    short_cond = (
        (ema_fast < ema_slow)
        & (rsi <= (100.0 - r_cut))
        & (rsi >= max(5.0, (100.0 - r_cut) - 9.0))
        & (body_ratio < -0.12)
        & (ret_2 < 0.0)
    ).astype(bool)

    signals = pd.Series(0.0, index=data.index, name="curve_fitted_trap_signal")
    signals = signals.where(~long_cond, 1.0)
    signals = signals.where(~short_cond, -1.0)
    signals.iloc[: max(s_len, r_len) + 1] = 0.0

    # Extraer Stop Loss %, Take Profit % y Apalancamiento si fueron declarados en lenguaje natural
    m_sl_pct = re.search(r'(?:stop\s*loss|sl)\s*(?:de|:)?\s*(\d+(?:\.\d+)?)\s*%', rule_lower)
    m_tp_pct = re.search(r'(?:take\s*profit|tp|objetivo)\s*(?:de|:)?\s*(\d+(?:\.\d+)?)\s*%', rule_lower)
    m_lev = re.search(r'(?:apalancamiento|leverage)\s*(?:de|:)?\s*(\d+(?:\.\d+)?)\s*x?', rule_lower)
    sl_pct_val = float(m_sl_pct.group(1)) / 100.0 if m_sl_pct else 0.0
    tp_pct_val = float(m_tp_pct.group(1)) / 100.0 if m_tp_pct else 0.0
    lev_val = min(10.0, max(0.1, float(m_lev.group(1)))) if m_lev else 1.0

    if sl_pct_val > 0 or tp_pct_val > 0:
        sig_arr = signals.to_numpy(copy=True)
        c_arr = close.to_numpy(copy=True)
        h_arr = high.to_numpy(copy=True)
        l_arr = low.to_numpy(copy=True)
        in_tr = False
        entry_px = 0.0
        for i in range(len(sig_arr)):
            if not in_tr:
                if sig_arr[i] > 0:
                    in_tr = True
                    entry_px = c_arr[i]
            else:
                hit_sl = (sl_pct_val > 0) and (l_arr[i] <= entry_px * (1.0 - sl_pct_val))
                hit_tp = (tp_pct_val > 0) and (h_arr[i] >= entry_px * (1.0 + tp_pct_val))
                if hit_sl or hit_tp or sig_arr[i] <= 0:
                    sig_arr[i] = 0.0
                    in_tr = False
                else:
                    sig_arr[i] = 1.0
        signals = pd.Series(sig_arr, index=data.index, dtype=float, copy=True)

    if lev_val != 1.0:
        signals = signals * lev_val

    return backtest_next_open(
        df=data,
        raw_signals=signals,
        strategy_name="Curve-Fitted Trap",
        params={"fast_ema": f_len, "rsi_thresh": r_cut, "rsi_period": r_len},
        slippage_bps=slippage_bps,
        commission_bps=commission_bps,
        extra_latency_bars=extra_latency_bars,
    )


def random_walk_control(
    df: pd.DataFrame,
    lookback: int = 20,
    band_threshold: float = 2.0,
    seed: int = 42,
    slippage_bps: Optional[float] = None,
    commission_bps: Optional[float] = None,
    extra_latency_bars: int = 0,
) -> StrategyBacktestResult:
    """
    04. Random Walk Control (Benchmark Nulo de Control Sin Capacidad Predictiva).

    Mantiene una frecuencia de muestreo equivalente usando señales aleatorias
    deterministas (0, +1, -1) activadas por eventos de volatilidad sin sesgo direccional,
    ejecutadas estrictamente al open siguiente con shift(1). Sirve como control
    negativo obligatorio frente al Test del Mono y métricas de costos reales.
    """
    data = _validate_ohlcv_columns(df).copy()
    lb = max(5, _safe_int(lookback, 20))
    thresh = max(0.5, _safe_float(band_threshold, 2.0))
    seed_val = _safe_int(seed, 42)

    close = data["close"].astype(float).copy()
    ret = close.pct_change().fillna(0.0).copy()
    vol = ret.rolling(lb, min_periods=lb).std(ddof=1).replace(0.0, np.nan)
    norm_move = (ret.abs() / vol).fillna(0.0).to_numpy(copy=True)

    rng = np.random.default_rng(int(seed))
    directions = rng.choice([-1.0, 1.0], size=len(data))

    raw_sig = np.zeros(len(data), dtype=float)
    hold_counter = 0
    current_dir = 0.0
    hold_len = max(2, lb // 4)

    for t in range(lb, len(data)):
        if hold_counter > 0:
            raw_sig[t] = current_dir
            hold_counter -= 1
        elif norm_move[t] > (thresh * 0.45):
            current_dir = float(directions[t])
            raw_sig[t] = current_dir
            hold_counter = hold_len

    signals = pd.Series(raw_sig, index=data.index, name="random_walk_control_signal", copy=True)
    return backtest_next_open(
        df=data,
        raw_signals=signals,
        strategy_name="Random Walk Control",
        params={"lookback": lb, "band_threshold": thresh, "seed": seed},
        slippage_bps=slippage_bps,
        commission_bps=commission_bps,
        extra_latency_bars=extra_latency_bars,
    )


def mean_reversion_rsi2_connors(
    df: pd.DataFrame,
    rsi_threshold: float = 10.0,
    rsi_period: int = 2,
    sma_trend_period: int = 200,
    sma_exit_period: int = 5,
    hard_stop_atr_mult: float = 2.5,
    slippage_bps: Optional[float] = None,
    commission_bps: Optional[float] = None,
    extra_latency_bars: int = 0,
) -> StrategyBacktestResult:
    """Mean Reversion RSI(2) - Larry Connors (Long Only)."""
    data = _validate_ohlcv_columns(df).copy()
    
    close = data["close"].astype(float).copy()
    high = data["high"].astype(float).copy()
    low = data["low"].astype(float).copy()

    rsi_th = _safe_float(rsi_threshold, 10.0)
    rsi_p = _safe_int(rsi_period, 2)
    sma_tr = _safe_int(sma_trend_period, 200)
    sma_ex = _safe_int(sma_exit_period, 5)

    delta = close.diff()
    gain = delta.clip(lower=0.0).ewm(alpha=1.0 / rsi_p, adjust=False).mean()
    loss = (-delta.clip(upper=0.0)).ewm(alpha=1.0 / rsi_p, adjust=False).mean()
    rs = gain / loss.replace(0.0, np.nan)
    rsi = (100.0 - (100.0 / (1.0 + rs))).fillna(50.0)

    sma_trend = close.rolling(sma_tr, min_periods=sma_tr).mean()
    sma_exit = close.rolling(sma_ex, min_periods=sma_ex).mean()

    long_cond = ((rsi < rsi_th) & (close > sma_trend)).astype(bool)

    signals = pd.Series(0.0, index=data.index, dtype=float)
    signals[long_cond] = 1.0

    return backtest_next_open(
        df=data,
        raw_signals=signals,
        strategy_name="Mean Reversion RSI(2) - Larry Connors (Long Only)",
        params={"rsi_threshold": rsi_threshold, "rsi_period": rsi_period, "sma_trend_period": sma_trend_period, "sma_exit_period": sma_exit_period},
        slippage_bps=slippage_bps,
        commission_bps=commission_bps,
        extra_latency_bars=extra_latency_bars,
        already_shifted=False,
    )



def custom_rule_strategy(
    df: pd.DataFrame,
    rule_text: str = "Close > SMA(50)",
    custom_name: str = "Estrategia Custom",
    rsi_thresh: float = 0.0,
    rsi_period: int = 14,
    sma_trend: int = 0,
    sma_exit: int = 0,
    text_param: float = 0.0,
    slippage_bps: Optional[float] = None,
    commission_bps: Optional[float] = None,
    extra_latency_bars: int = 0,
) -> StrategyBacktestResult:
    """
    Motor No-Code Universal basado en el Compendio de Estrategias Cuantitativas (Zero Hidden Bias).
    Soporta primitivas puras de Calendario, Accion del Precio, Rangos, Volatilidad, Gaps e Indicadores Explicitos.
    Jamas inyecta medias moviles ni filtros ocultos no solicitados por el usuario.
    """
    import re
    data = _validate_ohlcv_columns(df).copy()
    close = data["close"].astype(float).copy()
    open_p = data["open"].astype(float).copy() if "open" in data.columns else close.copy()
    high = data["high"].astype(float).copy()
    low = data["low"].astype(float).copy()
    volume = data["volume"].astype(float).copy() if "volume" in data.columns else pd.Series(1.0, index=data.index, copy=True)

    rule_eff = rule_text or ""
    tp_val = _safe_float(text_param, 0.0)
    if tp_val > 0 and rule_eff:
        rule_eff = re.sub(r'(?<!\d)(\d+)(?!\d)', lambda m: str(max(1, int(round(tp_val)))), rule_eff, count=1)
    rule_lower = rule_eff.lower().strip()
    try:
        from nlp_rule_parser import extract_natural_signals
        _nat_conds, _, _ = extract_natural_signals(data, rule_eff)
        if _nat_conds:
            long_conditions.extend(_nat_conds)
    except Exception:
        pass
    long_conditions = []
    es_regla_puntual_1barra = False
    hold_bars = 0

    def _safe_pos_int(raw_val: str, label: str) -> int:
        val = int(raw_val)
        if val < 1:
            raise ValueError(f"El periodo para '{label}' debe ser >= 1 (recibido: {val}).")
        return val

    # --- DOMINIO 5: CALENDARIO Y ESTACIONALIDAD (Sin Look-Ahead) ---
    dias_map = {
        "lunes": 0, "monday": 0,
        "martes": 1, "tuesday": 1,
        "miercoles": 2, "miércoles": 2, "wednesday": 2,
        "jueves": 3, "thursday": 3,
        "viernes": 4, "friday": 4,
        "sabado": 5, "sábado": 5, "saturday": 5,
        "domingo": 6, "sunday": 6,
    }
    pide_calendario = (
        any(re.search(rf"\b{nombre}\b", rule_lower) for nombre in dias_map)
        or any(k in rule_lower for k in ["fin de mes", "final de mes", "end of month", "cierre de mes", "turn of the month"])
        or any(k in rule_lower for k in ["inicio de mes", "principio de mes", "start of month", "primeros dias del mes"])
    )
    if isinstance(data.index, pd.DatetimeIndex):
        dias_detectados = [num for nombre, num in dias_map.items() if re.search(rf"\b{nombre}\b", rule_lower)]
        if dias_detectados:
            long_conditions.append(pd.Series(data.index.dayofweek.isin(dias_detectados), index=data.index))
            es_regla_puntual_1barra = True

        # Turn-of-the-Month (TOM): ultimos dias del mes calendario (calendario puro sin mirar filas futuras)
        if any(k in rule_lower for k in ["fin de mes", "final de mes", "end of month", "cierre de mes", "turn of the month"]):
            days_in_m = data.index.days_in_month
            cond_eom = pd.Series(data.index.day >= (days_in_m - 3), index=data.index)
            long_conditions.append(cond_eom)
            es_regla_puntual_1barra = True

        if any(k in rule_lower for k in ["inicio de mes", "principio de mes", "start of month", "primeros dias del mes"]):
            cond_bom = pd.Series(data.index.day <= 3, index=data.index)
            long_conditions.append(cond_bom)
            es_regla_puntual_1barra = True
    elif pide_calendario:
        raise ValueError(
            f"La regla de calendario {rule_text!r} requiere un DatetimeIndex en el DataFrame."
        )

    # --- DOMINIO 3 Y 6: ACCION DEL PRECIO PURA, VELAS, RANGOS Y GAPS ---
    if any(k in rule_lower for k in ["cierre > apertura", "close > open", "vela alcista"]):
        long_conditions.append(close > open_p)

    if any(k in rule_lower for k in ["cierre > cierre anterior", "close > close[1]", "continuidad del impulso", "impulso alcista"]):
        long_conditions.append(close > close.shift(1))

    # Inside Bar / Outside Bar (Crabel, 1990)
    if "inside bar" in rule_lower or "barra interior" in rule_lower:
        is_inside = (high < high.shift(1)) & (low > low.shift(1))
        long_conditions.append(is_inside)

    if "outside bar" in rule_lower or "barra envolvente" in rule_lower:
        is_outside = (high > high.shift(1)) & (low < low.shift(1)) & (close > open_p)
        long_conditions.append(is_outside)

    # Opening Range Breakout (ORB) / Primera hora (sin filtro IBS oculto)
    if any(k in rule_lower for k in ["primera hora", "opening range", "rango inicial", "orb"]):
        long_conditions.append(close > high.shift(1))
        es_regla_puntual_1barra = True

    # Internal Bar Strength (IBS)
    ibs_match = re.search(r'\bibs\s*(<=|>=|<|>)\s*(\d+(?:\.\d+)?)', rule_lower)
    if ibs_match:
        op_i, val_i = ibs_match.group(1), float(ibs_match.group(2))
        rango_s = (high - low).replace(0, np.nan)
        ibs_s = (close - low) / rango_s
        if op_i == "<":
            long_conditions.append((ibs_s < val_i).fillna(False))
        elif op_i == "<=":
            long_conditions.append((ibs_s <= val_i).fillna(False))
        elif op_i == ">":
            long_conditions.append((ibs_s > val_i).fillna(False))
        else:
            long_conditions.append((ibs_s >= val_i).fillna(False))

    # Ruptura de Canales / Donchian / 52-Week High (Brock et al., 1992; George & Hwang, 2004)
    breakout_match = re.search(r'(?:max|highest|maximo|máximo|ruptura|donchian)\s*(?:de\s*)?\(?\s*(\d+)\s*\)?', rule_lower)
    if breakout_match:
        n_days = _safe_pos_int(breakout_match.group(1), "ruptura/donchian")
        rolling_max = high.shift(1).rolling(n_days, min_periods=n_days).max().copy()
        long_conditions.append((close > rolling_max).fillna(False))

    # Falla de Ruptura / Barrido de Liquidez / Turtle Soup
    # Nota: Osler (2005, JIMF) documenta cascadas de stop-loss en FX (continuacion), no reversion Turtle Soup.
    sweep_match = re.search(r'(?:trampa|sweep|barrido|turtle soup|falla ruptura)\s*(?:de\s*)?\(?\s*(\d*)\s*\)?', rule_lower)
    if sweep_match:
        n_sw = _safe_pos_int(sweep_match.group(1), "sweep/barrido") if sweep_match.group(1) else 20
        prev_min = low.shift(1).rolling(n_sw, min_periods=n_sw).min()
        long_conditions.append(((low < prev_min) & (close > prev_min)).fillna(False))

    # Gaps de Apertura (microestructura apertura-cierre; Amihud & Mendelson, 1987 estudia ajuste parcial en subastas)
    prev_close_safe = close.shift(1).replace(0.0, np.nan)
    gap_pct = (open_p / prev_close_safe) - 1.0
    if any(k in rule_lower for k in ["fade gap", "reversion gap", "reversión gap", "gap bajista"]):
        long_conditions.append(((gap_pct < -0.005) & (gap_pct > -0.05)).fillna(False))
        es_regla_puntual_1barra = True
    elif any(k in rule_lower for k in ["gap alcista", "gap & go", "continuacion gap"]):
        long_conditions.append((gap_pct > 0.005).fillna(False))

    # Rachas consecutivas bajistas (acepta "racha bajista 3" y "3 dias rojos")
    streak_down_match = re.search(r'(?:racha bajista|cierres bajistas|dias rojos|días rojos|streak down)\s*\(?\s*(\d+)\s*\)?', rule_lower)
    streak_down_prefix = re.search(r'\b(\d+)\s*(?:dias rojos|días rojos|cierres bajistas|velas rojas|velas bajistas)\b', rule_lower)
    if streak_down_match or streak_down_prefix:
        raw_k = streak_down_match.group(1) if streak_down_match else streak_down_prefix.group(1)
        k_st = _safe_pos_int(raw_k, "racha bajista")
        is_red = (close < close.shift(1)).astype(int)
        red_sum = is_red.rolling(k_st, min_periods=k_st).sum()
        long_conditions.append((red_sum == k_st).fillna(False))

    # --- DOMINIO 2 Y 4: RETORNOS, VOLATILIDAD Y ESTADISTICA ---
    mom_n_match = re.search(r'(?:momentum|mom|retorno|return)\s*\(\s*(\d+)\s*\)\s*(<=|>=|<|>)\s*(-?\d+(?:\.\d+)?)\s*(%?)', rule_lower)
    if mom_n_match:
        n_per = _safe_pos_int(mom_n_match.group(1), "momentum")
        op_m = mom_n_match.group(2)
        v_thr = float(mom_n_match.group(3))
        if mom_n_match.group(4) == '%':
            v_thr = v_thr / 100.0
        serie_mom = close.pct_change(n_per).replace([np.inf, -np.inf], np.nan)
        if op_m == ">":
            long_conditions.append((serie_mom > v_thr).fillna(False))
        elif op_m == ">=":
            long_conditions.append((serie_mom >= v_thr).fillna(False))
        elif op_m == "<":
            long_conditions.append((serie_mom < v_thr).fillna(False))
        else:
            long_conditions.append((serie_mom <= v_thr).fillna(False))

    # Z-Score temporal
    z_match = re.search(r'zscore\s*\(\s*(\d+)\s*\)\s*(<=|>=|<|>)\s*(-?\d+(?:\.\d+)?)', rule_lower)
    if z_match:
        n_z = _safe_pos_int(z_match.group(1), "zscore")
        op_z, thr_z = z_match.group(2), float(z_match.group(3))
        z_ser = (close - close.rolling(n_z, min_periods=n_z).mean()) / close.rolling(n_z, min_periods=n_z).std().replace(0, np.nan)
        if op_z == "<":
            long_conditions.append((z_ser < thr_z).fillna(False))
        elif op_z == "<=":
            long_conditions.append((z_ser <= thr_z).fillna(False))
        elif op_z == ">":
            long_conditions.append((z_ser > thr_z).fillna(False))
        else:
            long_conditions.append((z_ser >= thr_z).fillna(False))

    # Compresion de Volatilidad / Squeeze puro (sin SMA(20) direccional oculto)
    if any(k in rule_lower for k in ["squeeze", "compresion volatilidad", "compresión volatilidad", "baja volatilidad"]):
        std20 = close.rolling(20, min_periods=20).std()
        pct_vol = std20.rolling(120, min_periods=120).rank(pct=True)
        long_conditions.append((pct_vol < 0.15).fillna(False))

    # Expansion ATR (Wilder, 1978)
    if any(k in rule_lower for k in ["expansion atr", "expansión atr", "atr breakout"]):
        tr = pd.concat([(high - low), (high - close.shift(1)).abs(), (low - close.shift(1)).abs()], axis=1).max(axis=1)
        atr14 = tr.rolling(14, min_periods=14).mean()
        long_conditions.append((close > (close.shift(1) + 1.5 * atr14)).fillna(False))

    # --- TRADUCTOR DE LENGUAJE NATURAL COTIDIANO (Frases completas en espanol) ---
    # 1. Cruce dorado o medias en lenguaje normal: "media (movil) de 50 cruce arriba/encima/mayor de (la de) 200"
    m_nat_cross = re.search(
        r'(?:media(?:\s+m[oó]vil)?|sma|ema)\s*(?:de\s*)?(\d+)\s*(?:cruce\s+(?:por\s+)?(?:arriba|encima)|>|mayor\s+(?:que|a)|super[ae]\s+(?:a)?)\s*(?:de\s+|a\s+)?(?:la\s+)?(?:media(?:\s+m[oó]vil)?\s*)?(?:de\s*)?(?:sma|ema)?\s*\(?(\d+)\)?',
        rule_lower
    )
    if m_nat_cross and not re.search(r'(sma|ema)\s*\(\s*\d+\s*\)\s*(<=|>=|<|>)\s*(sma|ema)\s*\(\s*\d+\s*\)', rule_lower):
        p1_nat = _safe_pos_int(m_nat_cross.group(1), "media rapida")
        p2_nat = _safe_pos_int(m_nat_cross.group(2), "media lenta")
        is_ema = "ema" in m_nat_cross.group(0)
        s1_nat = close.ewm(span=p1_nat, min_periods=p1_nat, adjust=False).mean() if is_ema else close.rolling(p1_nat, min_periods=p1_nat).mean()
        s2_nat = close.ewm(span=p2_nat, min_periods=p2_nat, adjust=False).mean() if is_ema else close.rolling(p2_nat, min_periods=p2_nat).mean()
        long_conditions.append((s1_nat > s2_nat).fillna(False))
    elif any(k in rule_lower for k in ["cruce dorado", "golden cross"]):
        s50 = close.rolling(50, min_periods=50).mean()
        s200 = close.rolling(200, min_periods=200).mean()
        long_conditions.append((s50 > s200).fillna(False))

    # 2. Precio por encima de media movil en lenguaje natural: "precio/cierre arriba/encima/mayor de media de 50"
    m_nat_price_ma = re.search(
        r'(?:precio|cierre|close)\s*(?:cierre\s+)?(?:por\s+)?(?:arriba|encima|mayor|sobre)\s*(?:de\s+|a\s+)?(?:la\s+)?(?:media(?:\s+m[oó]vil)?|sma|ema)\s*(?:de\s*)?(\d+)',
        rule_lower
    )
    if m_nat_price_ma and not re.search(r'(?:close|precio|cierre)\s*(<=|>=|<|>)\s*(?:sma|ema)\s*\(', rule_lower):
        p_ma = _safe_pos_int(m_nat_price_ma.group(1), "media movil")
        ma_ser = close.ewm(span=p_ma, min_periods=p_ma, adjust=False).mean() if "ema" in m_nat_price_ma.group(0) else close.rolling(p_ma, min_periods=p_ma).mean()
        long_conditions.append((close > ma_ser).fillna(False))

    # 3. RSI en lenguaje natural: "rsi (de 14) menor/debajo/bajo 30"
    m_nat_rsi = re.search(
        r'rsi\s*(?:de\s*)?(\d*)\s*(?:por\s+)?(?:debajo|bajo|menor)\s*(?:de\s+|a\s+|que\s+)?(\d+(?:\.\d+)?)',
        rule_lower
    )
    if m_nat_rsi and not re.search(r'\brsi\s*\(?\s*\d*\s*\)?\s*(<=|>=|<|>)\s*\d+', rule_lower):
        ep_r = _safe_pos_int(m_nat_rsi.group(1), "rsi") if m_nat_rsi.group(1) else 14
        thr_r = float(m_nat_rsi.group(2))
        delta_r = close.diff()
        g_r = delta_r.clip(lower=0.0).ewm(alpha=1.0 / ep_r, min_periods=ep_r, adjust=False).mean()
        l_r = (-delta_r.clip(upper=0.0)).ewm(alpha=1.0 / ep_r, min_periods=ep_r, adjust=False).mean()
        rsi_nat = 100.0 - (100.0 / (1.0 + (g_r / l_r.replace(0, np.nan))))
        long_conditions.append((rsi_nat < thr_r).fillna(False))

    # --- INDICADORES EXPLICITOS (Solo cuando el usuario los escribe o activa) ---
    for m_sma in re.finditer(r'(?:close|precio|cierre)\s*(<=|>=|<|>)\s*sma\s*\(\s*(\d+)\s*\)', rule_lower):
        op_s, per_s = m_sma.group(1), _safe_pos_int(m_sma.group(2), "sma")
        sma_s = close.rolling(per_s, min_periods=per_s).mean()
        if op_s == ">":
            long_conditions.append((close > sma_s).fillna(False))
        elif op_s == ">=":
            long_conditions.append((close >= sma_s).fillna(False))
        elif op_s == "<":
            long_conditions.append((close < sma_s).fillna(False))
        else:
            long_conditions.append((close <= sma_s).fillna(False))

    for m_ema in re.finditer(r'(?:close|precio|cierre)\s*(<=|>=|<|>)\s*ema\s*\(\s*(\d+)\s*\)', rule_lower):
        op_e, per_e = m_ema.group(1), _safe_pos_int(m_ema.group(2), "ema")
        ema_e = close.ewm(span=per_e, min_periods=per_e, adjust=False).mean()
        if op_e == ">":
            long_conditions.append((close > ema_e).fillna(False))
        elif op_e == ">=":
            long_conditions.append((close >= ema_e).fillna(False))
        elif op_e == "<":
            long_conditions.append((close < ema_e).fillna(False))
        else:
            long_conditions.append((close <= ema_e).fillna(False))

    for m_cross in re.finditer(r'(sma|ema)\s*\(\s*(\d+)\s*\)\s*(<=|>=|<|>)\s*(sma|ema)\s*\(\s*(\d+)\s*\)', rule_lower):
        t1, p1, op_c, t2, p2 = (
            m_cross.group(1),
            _safe_pos_int(m_cross.group(2), m_cross.group(1)),
            m_cross.group(3),
            m_cross.group(4),
            _safe_pos_int(m_cross.group(5), m_cross.group(4)),
        )
        s1 = close.rolling(p1, min_periods=p1).mean() if t1 == "sma" else close.ewm(span=p1, min_periods=p1, adjust=False).mean()
        s2 = close.rolling(p2, min_periods=p2).mean() if t2 == "sma" else close.ewm(span=p2, min_periods=p2, adjust=False).mean()
        if op_c == ">":
            long_conditions.append((s1 > s2).fillna(False))
        elif op_c == ">=":
            long_conditions.append((s1 >= s2).fillna(False))
        elif op_c == "<":
            long_conditions.append((s1 < s2).fillna(False))
        else:
            long_conditions.append((s1 <= s2).fillna(False))

    sma_tr = _safe_int(sma_trend, 0)
    if (
        sma_tr > 0
        and not re.search(r'\bsma\s*\(', rule_lower)
        and not re.search(r'\bema\s*\(', rule_lower)
    ):
        sma_val = close.rolling(sma_tr, min_periods=sma_tr).mean()
        long_conditions.append((close > sma_val).fillna(False))

    rsi_t = _safe_float(rsi_thresh, 0.0)
    rsi_p = _safe_int(rsi_period, 14)
    rsi_match = re.search(r'\brsi\s*\(?\s*(\d*)\s*\)?\s*(<=|>=|<|>)\s*(\d+(?:\.\d+)?)', rule_lower)
    if rsi_match or (bool(re.search(r'\brsi\b', rule_lower)) and rsi_t > 0):
        eff_p = _safe_pos_int(rsi_match.group(1), "rsi") if (rsi_match and rsi_match.group(1)) else (rsi_p if rsi_p > 0 else 14)
        delta = close.diff()
        gain = delta.clip(lower=0.0).ewm(alpha=1.0 / eff_p, min_periods=eff_p, adjust=False).mean()
        loss = (-delta.clip(upper=0.0)).ewm(alpha=1.0 / eff_p, min_periods=eff_p, adjust=False).mean()
        rsi = pd.Series(np.nan, index=data.index, dtype=float)
        mask_valid = gain.notna() & loss.notna()
        rsi[mask_valid & (loss == 0.0) & (gain > 0.0)] = 100.0
        rsi[mask_valid & (loss == 0.0) & (gain == 0.0)] = 50.0
        mask_ratio = mask_valid & (loss > 0.0)
        rsi[mask_ratio] = 100.0 - (100.0 / (1.0 + (gain[mask_ratio] / loss[mask_ratio])))
        if rsi_match:
            op_r, val_r = rsi_match.group(2), float(rsi_match.group(3))
            if op_r == "<": long_conditions.append((rsi < val_r).fillna(False))
            elif op_r == ">": long_conditions.append((rsi > val_r).fillna(False))
            elif op_r == "<=": long_conditions.append((rsi <= val_r).fillna(False))
            elif op_r == ">=": long_conditions.append((rsi >= val_r).fillna(False))
        else:
            long_conditions.append((rsi < (rsi_t if rsi_t > 0 else 30.0)).fillna(False))

    if re.search(r'\b(?:volume|volumen)\b', rule_lower) and not re.search(r'\b(?:volume|volumen)\s*<', rule_lower):
        vol_sma = volume.rolling(20, min_periods=20).mean()
        long_conditions.append((volume > vol_sma).fillna(False))

    # Salida por tiempo explicita (ej. "salir en 3 barras" o "mantener 5 dias")
    hold_match = re.search(r'(?:salir en|mantener|hold)\s*(\d+)\s*(?:barras|dias|días|velas)', rule_lower)
    if hold_match:
        hold_bars = _safe_pos_int(hold_match.group(1), "hold/mantener")

    if not long_conditions:
        raise ValueError(
            f"No se pudo interpretar ninguna condición válida desde rule_text={rule_text!r} "
            "(o falta DatetimeIndex para reglas de calendario)."
        )

    long_cond = long_conditions[0]
    for cond in long_conditions[1:]:
        long_cond = long_cond & cond
    long_cond = long_cond.astype(bool).copy()

    signals = pd.Series(0.0, index=data.index, dtype=float, copy=True)
    signals[long_cond] = 1.0

    sma_ex = _safe_int(sma_exit, 0)
    if hold_bars > 0:
        sig_arr = signals.to_numpy(copy=True)
        out_arr = np.zeros_like(sig_arr)
        rem = 0
        for i in range(len(sig_arr)):
            if sig_arr[i] > 0 and rem == 0:
                rem = hold_bars
            if rem > 0:
                out_arr[i] = 1.0
                rem -= 1
        signals = pd.Series(out_arr, index=data.index, dtype=float, copy=True)
    elif sma_ex > 0 and not es_regla_puntual_1barra:
        sma_exit_val = close.rolling(sma_ex, min_periods=sma_ex).mean().copy()
        in_pos = False
        sig_arr = signals.to_numpy(copy=True)
        close_arr = close.to_numpy(copy=True)
        sma_ex_arr = sma_exit_val.to_numpy(copy=True)
        for i in range(len(sig_arr)):
            if not in_pos:
                if sig_arr[i] > 0:
                    in_pos = True
            else:
                if not np.isnan(sma_ex_arr[i]) and close_arr[i] < sma_ex_arr[i]:
                    sig_arr[i] = 0.0
                    in_pos = False
                else:
                    sig_arr[i] = 1.0
        signals = pd.Series(sig_arr, index=data.index, dtype=float, copy=True)

    return backtest_next_open(
        df=data,
        raw_signals=signals,
        strategy_name=custom_name,
        params={"rule_text": rule_text, "rsi_thresh": rsi_t, "rsi_period": rsi_p, "sma_trend": sma_tr, "sma_exit": sma_ex},
        slippage_bps=slippage_bps,
        commission_bps=commission_bps,
        extra_latency_bars=extra_latency_bars,
        already_shifted=False,
    )
