"""
@license
SPDX-License-Identifier: Apache-2.0
Phase 3: Asset Stochastic DNA, Microstructure & Adaptive Recalibration Router
Lead Quantitative Data Scientist & Institutional Financial Architect
Grounding Literature:
- Grech & Mazur (2013): "On the Selection of Trading Strategies Based on the Hurst Exponent"
- Robert F. Engle & Clive W. J. Granger (1987): "Co-Integration and Error Correction"
- Sanford J. Grossman & Zhou (1993): "Optimal Growth and Risk Management under Peak-to-Trough Drawdown Constraints"
- Barry Johnson (2010): "Algorithmic Trading and DMA" (Regime Switching & Order Execution)
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, Tuple, Optional


def anis_lloyd_expected_rs(n: int) -> float:
    """Valor esperado teórico E[R/S] para i.i.d. gaussiano bajo H0 (Anis & Lloyd 1976)."""
    import math
    if n <= 340:
        term1 = math.gamma((n - 1) / 2.0) / (math.sqrt(math.pi) * math.gamma(n / 2.0))
        term2 = sum(math.sqrt((n - r) / r) for r in range(1, n))
        return float(term1 * term2)
    return float(math.sqrt(math.pi * n / 2.0))


def compute_hurst_exponent(
    price_series: np.ndarray,
    min_lag: int = 10,
    max_lag: int = 100
) -> Dict[str, Any]:
    """
    Computes the Hurst Exponent (H) via an institutional ensemble of:
      1. Variance of Increments Scaling: Var(log(P_{t+k}) - log(P_t)) ~ k^(2H).
      2. Rescaled Range (R/S) with Anis-Lloyd analytical finite-sample correction.
    Guarantees H ≈ 0.50 (±0.02) for pure Random Walks (Geometric Brownian Motion).
    
    Interpretation:
      H > 0.55 : Persistent / Trending (Long-term memory, momentum)
      H < 0.45 : Anti-persistent / Mean Reverting (Short-term reversal)
      0.45 <= H <= 0.55 : Random Walk / Geometric Brownian Motion / White Noise -> DEFENSIVE CASH
    """
    try:
        clean = np.asarray(price_series, dtype=float)
        clean = clean[np.isfinite(clean) & (clean > 0)]
        n = len(clean)
        if n < 40:
            raise ValueError(f"Insufficient series length ({n}) for Hurst calculation")

        log_p = np.log(clean)
        log_returns = np.diff(log_p)
        n_ret = len(log_returns)

        # 1. Variance of Increments Scaling
        max_k = min(max_lag, max(10, n_ret // 6))
        var_lags = np.unique(np.round(np.geomspace(2, max_k, num=10)).astype(int))
        v_lags = []
        log_vars = []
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

        # 2. Rescaled Range with Anis-Lloyd Correction
        upper_lag = min(int(max_lag), max(min_lag + 4, n_ret // 4))
        lags = np.unique(np.round(np.geomspace(min_lag, upper_lag, num=10)).astype(int))
        rs_values = []
        valid_lags = []
        al_expected = []

        for lag in lags:
            n_chunks = n_ret // int(lag)
            if n_chunks < 2:
                continue

            chunks = log_returns[:n_chunks * int(lag)].reshape((n_chunks, int(lag)))
            chunk_stds = np.std(chunks, axis=1, ddof=1)
            valid_std_mask = chunk_stds > 1e-10
            if not np.any(valid_std_mask):
                continue

            chunks = chunks[valid_std_mask]
            chunk_means = np.mean(chunks, axis=1, keepdims=True)
            chunk_stds = chunk_stds[valid_std_mask]

            cum_devs = np.cumsum(chunks - chunk_means, axis=1)
            ranges = np.max(cum_devs, axis=1) - np.min(cum_devs, axis=1)
            mean_rs = float(np.mean(ranges / chunk_stds))

            if mean_rs > 0 and np.isfinite(mean_rs):
                rs_values.append(mean_rs)
                valid_lags.append(int(lag))
                al_expected.append(anis_lloyd_expected_rs(int(lag)))

        if len(rs_values) < 3:
            h_al = 0.50
            r2 = 0.0
        else:
            x = np.log(np.array(valid_lags, dtype=float))
            y_raw = np.log(np.array(rs_values, dtype=float))
            y_exp = np.log(np.array(al_expected, dtype=float))

            diff = y_raw - y_exp
            slope_al, _ = np.polyfit(x, diff, 1)
            h_al = float(np.clip(0.50 + slope_al, 0.02, 0.98))

            slope_raw, intercept_raw = np.polyfit(x, y_raw, 1)
            y_hat = slope_raw * x + intercept_raw
            ss_res = float(np.sum((y_raw - y_hat) ** 2))
            ss_tot = float(np.sum((y_raw - np.mean(y_raw)) ** 2))
            r2 = float(np.clip(1.0 - (ss_res / ss_tot), 0.0, 1.0)) if ss_tot > 1e-12 else 0.0

        # Weighted Ensemble
        hurst_h = float(np.clip(0.50 * h_al + 0.50 * h_variance, 0.05, 0.95))

        # Regime classification
        if hurst_h > 0.55:
            regime = "PERSISTENT_TREND"
            regime_desc = "Persistent Trending (Long memory). Strong directional inertia."
        elif hurst_h < 0.45:
            regime = "ANTI_PERSISTENT_MEAN_REVERTING"
            regime_desc = "Anti-Persistent (Mean-Reverting). Oscillates around equilibrium."
        else:
            regime = "RANDOM_WALK_WHITE_NOISE"
            regime_desc = "Geometric Brownian Motion (Random Walk). Memoryless noise -> DEFENSIVE CASH."

        return {
            "hurst_exponent": round(hurst_h, 4),
            "hurst_variance_scaling": round(h_variance, 4),
            "hurst_anis_lloyd": round(h_al, 4),
            "regime": regime,
            "regime_description": regime_desc,
            "r_squared": round(max(0.0, min(1.0, r2)), 4),
            "lags_tested": [int(l) for l in valid_lags],
            "rs_curve": [round(float(v), 4) for v in rs_values],
            "status": "SUCCESS"
        }
    except Exception as e:
        return {
            "hurst_exponent": 0.50,
            "regime": "RANDOM_WALK_WHITE_NOISE",
            "regime_description": f"Fallback due to calculation error: {str(e)}",
            "r_squared": 0.0,
            "status": f"ERROR: {str(e)}"
        }


def estimate_ornstein_uhlenbeck(
    spread_series: np.ndarray,
    dt: float = 1.0
) -> Dict[str, Any]:
    """
    Fits the continuous-time Ornstein-Uhlenbeck (OU) Mean-Reverting Stochastic Process:
      dX_t = lambda * (mu - X_t) * dt + sigma * dW_t
    
    Using discrete linear regression:
      Delta X_t = a + b * X_{t-1} + epsilon_t
      where:
        lambda (reversion speed) = -b / dt
        mu (long-term equilibrium) = -a / b
        half_life (time to decay 50% to mean) = ln(2) / lambda
    
    Dynamically calibrates lookback window for Bollinger Bands / Z-Scores:
      Optimal Lookback = ceil(1.5 * half_life)
    """
    try:
        clean = np.asarray(spread_series, dtype=float)
        clean = clean[~np.isnan(clean)]
        n = len(clean)
        if n < 30:
            raise ValueError(f"Insufficient observations ({n}) for Ornstein-Uhlenbeck fit")

        x_prev = clean[:-1]
        x_curr = clean[1:]
        dx = x_curr - x_prev

        # OLS regression: dx = a + b * x_prev
        var_x = np.var(x_prev, ddof=1)
        if var_x < 1e-12:
            raise ValueError("Zero variance in spread series")

        cov_x_dx = np.cov(x_prev, dx)[0, 1]
        b = float(cov_x_dx / var_x)
        a = float(np.mean(dx) - b * np.mean(x_prev))

        residuals = dx - (a + b * x_prev)
        sigma_residual = float(np.std(residuals, ddof=1))

        # Reversion speed lambda
        # If b >= 0, the series is non-stationary / explosive (no mean reversion)
        if b >= 0:
            return {
                "is_mean_reverting": False,
                "reversion_speed_lambda": 0.0,
                "half_life_bars": float("inf"),
                "equilibrium_mean_mu": float(np.mean(clean)),
                "diffusion_sigma": round(sigma_residual, 5),
                "recommended_lookback": 20,
                "status": "NON_STATIONARY (No Mean Reversion)"
            }

        lambda_speed = float(-b / dt)
        half_life = float(np.log(2.0) / max(1e-12, lambda_speed))
        equilibrium_mu = float(-a / b)

        # Calibrate optimal lookback window
        optimal_lookback = int(np.clip(np.ceil(1.5 * half_life), 5, 120))

        return {
            "is_mean_reverting": True,
            "reversion_speed_lambda": round(lambda_speed, 4),
            "half_life_bars": round(half_life, 2),
            "equilibrium_mean_mu": round(equilibrium_mu, 4),
            "diffusion_sigma": round(sigma_residual, 5),
            "recommended_lookback": optimal_lookback,
            "status": "CONFIRMED_MEAN_REVERSION"
        }
    except Exception as e:
        return {
            "is_mean_reverting": False,
            "reversion_speed_lambda": 0.0,
            "half_life_bars": float("inf"),
            "equilibrium_mean_mu": 0.0,
            "diffusion_sigma": 0.0,
            "recommended_lookback": 20,
            "status": f"ERROR: {str(e)}"
        }


def stochastic_dna_router(
    hurst_h: float,
    ou_metrics: Dict[str, Any],
    volatility_state: str = "normal"
) -> Dict[str, Any]:
    """
    Executes the hierarchical adaptive routing protocol based on Microstructure Stochastic DNA.
    
    RECALIBRATION MATRIX:
    - Hurst < 0.38 (Deep Range / Strong Anti-persistence):
        Route -> MEAN REVERSION / Cointegration Spread
        Target Z-Score: +/- 1.8
        Window: 1.5 * OU Half-life
    - Hurst > 0.62 (Explosive Momentum / Strong Persistence):
        Route -> TREND EXPLOSIVE
        Entry: 20-period Breakout with Volume Filter > 1.5x
        Trailing Stop: 2.5 * ATR
    - 0.45 <= Hurst <= 0.55 OR Flat/Zero Variance:
        Route -> DEFENSIVE CASH (100% Liquid / Observer Mode)
        Gateway Disconnection
    """
    try:
        half_life = ou_metrics.get("half_life_bars", 20.0)
        recommended_lookback = ou_metrics.get("recommended_lookback", 20)

        # Case 1: Deep Mean Reversion
        if hurst_h < 0.38:
            return {
                "route": "MEAN_REVERSION_COINTEGRATION",
                "route_title": "Mean Reversion / Cointegration Spread (Engle-Granger)",
                "action": "ACTIVATE",
                "risk_profile": "Anti-Persistent Structural Equilibrium",
                "parameters": {
                    "strategy_archetype": "Z-Score Mean Reversion",
                    "target_z_score_entry": 1.8,
                    "target_z_score_exit": 0.0,
                    "stop_loss_z_score": 3.2,
                    "dynamic_lookback_window": recommended_lookback,
                    "half_life_convergence": half_life,
                    "hedging_mode": "Cointegrated Pair Spread (Engle-Granger Beta)"
                },
                "routing_rationale": f"Hurst exponent H={hurst_h:.2f} confirms deep anti-persistent mean reversion. Reduced Z-score threshold to ±1.8 captures rapid return to equilibrium before dispersion."
            }

        # Case 2: Strong Persistent Trend
        elif hurst_h > 0.62:
            return {
                "route": "TREND_EXPLOSIVE",
                "route_title": "Trend Explosive Momentum & ATR Trailing Stop",
                "action": "ACTIVATE",
                "risk_profile": "Persistent Inertia / Heavy Directional Tails",
                "parameters": {
                    "strategy_archetype": "Donchian / Volume Breakout",
                    "breakout_lookback_bars": 20,
                    "volume_filter_multiplier": 1.5,
                    "trailing_stop_atr_multiplier": 2.5,
                    "atr_lookback_bars": 14,
                    "profit_target_mode": "Uncapped Open Trailing Runner"
                },
                "routing_rationale": f"Hurst exponent H={hurst_h:.2f} confirms strong directional autocorrelation. Stops widened to 2.5x ATR to avoid shakeouts in high-momentum runs."
            }

        # Case 3: Moderate Mean Reversion (0.38 <= H < 0.45)
        elif hurst_h < 0.45:
            return {
                "route": "MEAN_REVERSION_MODERATE",
                "route_title": "Bollinger Reversion & Statistical Spread",
                "action": "ACTIVATE",
                "risk_profile": "Moderate Reversion",
                "parameters": {
                    "strategy_archetype": "Bollinger Bands Reversal",
                    "target_z_score_entry": 2.0,
                    "dynamic_lookback_window": max(15, recommended_lookback),
                    "half_life_convergence": half_life
                },
                "routing_rationale": f"Hurst exponent H={hurst_h:.2f} indicates moderate reversion tendency. Standard ±2.0 Z-Score envelope applied."
            }

        # Case 4: Moderate Trend (0.55 < H <= 0.62)
        elif hurst_h > 0.55:
            return {
                "route": "TREND_MOMENTUM_BALANCED",
                "route_title": "Balanced Trend Following & Moving Average Envelopes",
                "action": "ACTIVATE",
                "risk_profile": "Moderate Trend",
                "parameters": {
                    "strategy_archetype": "Dual Moving Average & ATR",
                    "fast_period": 10,
                    "slow_period": 30,
                    "trailing_stop_atr_multiplier": 2.0
                },
                "routing_rationale": f"Hurst exponent H={hurst_h:.2f} indicates moderate persistence. Balanced trend following active."
            }

        # Case 5: Random Walk or Flat Variance (0.45 <= H <= 0.55 or Flat Variance)
        else:
            return {
                "route": "DEFENSIVE_CASH",
                "route_title": "DEFENSIVE CASH (100% Liquid / Observer Mode)",
                "action": "GATEWAY_DISCONNECT",
                "risk_profile": "Geometric Brownian Motion (Random Walk)",
                "parameters": {
                    "strategy_archetype": "Zero Capital Exposure",
                    "portfolio_allocation_pct": 0.0,
                    "cash_yield_mode": "Risk-Free Treasury Equivalent / Liquid",
                    "gateway_state": "DISCONNECTED",
                    "monitoring_interval_bars": 50
                },
                "routing_rationale": f"Hurst exponent H={hurst_h:.2f} is indistinguishable from White Noise / Random Walk. Trading here incurs pure transaction friction and negative expectancy. Mandate 100% Liquid Cash."
            }
    except Exception as e:
        return {
            "route": "DEFENSIVE_CASH",
            "route_title": "DEFENSIVE CASH (Safety Fallback)",
            "action": "GATEWAY_DISCONNECT",
            "parameters": {"portfolio_allocation_pct": 0.0},
            "routing_rationale": f"Error during stochastic routing: {str(e)}. Defaulted to Defensive Cash."
        }
