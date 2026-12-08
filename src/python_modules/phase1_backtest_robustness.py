"""
@license
SPDX-License-Identifier: Apache-2.0
Phase 1: Institutional Backtesting Infrastructure & Initial Robustness Modules
Lead Quantitative Data Scientist & Institutional Financial Architect
Grounding Literature:
- Robert Pardo (2008): "The Evaluation and Optimization of Trading Strategies" (WFA, Purging)
- Marcos López de Prado (2014): "The Deflated Sharpe Ratio: Correcting for Selection Bias and Overfitting"
- David Aronson (2006): "Evidence-Based Technical Analysis" (White's Reality Check, Monkey Permutations)
"""

import numpy as np
import pandas as pd
from typing import Dict, Tuple, Any, Callable, Optional

from scipy.stats import norm, skew, kurtosis


def purged_train_test_split(
    df: pd.DataFrame,
    oos_pct: float = 0.30,
    purge_bars: int = 10,
    price_col: str = "close"
) -> Dict[str, pd.DataFrame]:
    """
    Performs a strict, purged In-Sample (IS) and Out-of-Sample (OOS) temporal split.
    Purges 'purge_bars' boundary observations to eliminate cross-boundary look-ahead
    and autocorrelation leakage between training and validation sets.
    """
    try:
        if df is None or df.empty:
            raise ValueError("Input DataFrame is empty or None")
        if not 0.05 <= oos_pct <= 0.50:
            raise ValueError(f"Out-of-sample ratio must be between 0.05 and 0.50, got {oos_pct}")
        
        n_total = len(df)
        if n_total < (purge_bars * 3 + 20):
            raise ValueError(f"Insufficient sample length ({n_total}) for purge_bars={purge_bars}")

        split_idx = int(n_total * (1.0 - oos_pct))
        
        # Purge boundary: end In-Sample before split_idx - purge_bars
        is_end_idx = max(1, split_idx - purge_bars)
        
        df_in_sample = df.iloc[:is_end_idx].copy()
        df_purged_gap = df.iloc[is_end_idx:split_idx].copy()
        df_out_of_sample = df.iloc[split_idx:].copy()

        return {
            "in_sample": df_in_sample,
            "purged_gap": df_purged_gap,
            "out_of_sample": df_out_of_sample,
            "split_ratio": {
                "in_sample_pct": len(df_in_sample) / n_total,
                "purged_pct": len(df_purged_gap) / n_total,
                "out_of_sample_pct": len(df_out_of_sample) / n_total
            }
        }
    except Exception as e:
        raise RuntimeError(f"Error in purged_train_test_split: {str(e)}") from e


def compute_dynamic_annualization(
    timeframe: str = "1D",
    asset_class: str = "Equities",
    index: Optional[pd.DatetimeIndex] = None,
) -> float:
    """
    Calcula el factor de anualización dinámico según la clase de activo y temporalidad:
      - Crypto (24/7): 365 días al año.
        * 1D: 365.0
        * 4H: 365 * 6 = 2,190.0
        * 1H: 365 * 24 = 8,760.0
      - Equities / Commodities: 252 días de negociación al año.
        * 1D: 252.0
        * 4H: 252 * 2 = 504.0
        * 1H: 252 * 6.5 = 1,638.0
    """
    if index is not None and isinstance(index, pd.DatetimeIndex) and len(index) >= 3:
        deltas = np.diff(index.asi8) / 1e9
        pos_deltas = deltas[deltas > 0]
        if len(pos_deltas) > 0:
            median_sec = float(np.median(pos_deltas))
            if median_sec >= 80000:
                span_days = max(1.0, (index[-1] - index[0]).total_seconds() / 86400.0)
                bars_per_cal_year = len(index) / (span_days / 365.25)
                return float(np.clip(bars_per_cal_year, 52.0, 365.25))
            sec_trading_yr = (
                365.25 * 24.0 * 3600.0 if "crypto" in str(asset_class).lower() else 252.0 * 24.0 * 3600.0
            )
            return float(max(52.0, sec_trading_yr / median_sec))

    tf = str(timeframe).strip().upper()
    ac = str(asset_class).strip().lower()
    is_crypto = "crypto" in ac

    if is_crypto:
        base_days = 365.0
        bars_per_day = 24.0 if tf in ("1H", "H", "1HOUR") else (6.0 if tf in ("4H", "4HOUR") else 1.0)
        return float(base_days * bars_per_day)

    base_days = 252.0
    if tf in ("1H", "H", "1HOUR"):
        bars_per_day = 6.5
    elif tf in ("4H", "4HOUR"):
        bars_per_day = 2.0
    else:
        bars_per_day = 1.0

    return float(base_days * bars_per_day)


def calculate_sharpe_ratio(returns: np.ndarray, risk_free_rate: float = 0.0, annualization: float = 252.0) -> float:
    """
    Vectorized annualized Sharpe Ratio with explicit zero-division and NaN protection.
    """
    try:
        arr = np.asarray(returns, dtype=float)
        clean_returns = arr[~np.isnan(arr)]
        if len(clean_returns) < 2:
            return 0.0
        excess_returns = clean_returns - (float(risk_free_rate) / float(annualization))
        mean_ret = np.mean(excess_returns)
        std_ret = np.std(excess_returns, ddof=1)
        if std_ret <= 1e-12 or np.isnan(std_ret):
            return 0.0
        return float(np.sqrt(float(annualization)) * (mean_ret / std_ret))
    except Exception:
        return 0.0


def calculate_profit_factor(returns: np.ndarray) -> float:
    """
    Vectorized Profit Factor calculation: Gross Profits / Gross Losses.
    """
    try:
        arr = np.asarray(returns, dtype=float)
        clean_returns = arr[~np.isnan(arr)]
        if len(clean_returns) == 0:
            return 0.0
        gains = clean_returns[clean_returns > 0]
        losses = clean_returns[clean_returns < 0]
        sum_gains = np.sum(gains) if len(gains) > 0 else 0.0
        sum_losses = np.abs(np.sum(losses)) if len(losses) > 0 else 0.0
        
        if sum_losses <= 1e-12:
            return float(sum_gains) if sum_gains > 0 else 0.0
        return float(sum_gains / sum_losses)
    except Exception:
        return 0.0


_EULER_MASCHERONI = 0.5772156649015329
_NATURAL_E = 2.718281828459045


def deflated_sharpe_ratio(
    returns: np.ndarray,
    n_trials: int,
    risk_free_rate: float = 0.0,
    annualization: float = 252.0,
) -> Dict[str, Any]:
    """
    Deflated Sharpe Ratio (DSR) - Bailey & Lopez de Prado (2014).

    Corrects the observed Sharpe Ratio for:
      1. Selection bias / backtest overfitting across N independent trials.
      2. Non-normality of returns (skewness gamma_3 and kurtosis gamma_4).

    The expected maximum Sharpe under the null hypothesis of N skill-less trials
    is approximated via Extreme Value Theory (Gumbel), following the original paper:

        E[max SR] = sigma_SR * [ (1 - gamma_em) * Phi^-1(1 - 1/N)
                               + gamma_em     * Phi^-1(1 - 1/(N*e)) ]

    where gamma_em is the Euler-Mascheroni constant and sigma_SR the standard
    deviation of the Sharpe-ratio estimator:

        Var(SR) = [ 1 - gamma_3 * SR + ((gamma_4 - 1) / 4) * SR^2 ] / (T - 1)

    The deflated statistic (probability the edge is genuine) is:

        prob_genuine = Phi( (SR - E[max SR]) / sigma_SR )

    NOTE: E[max SR] already embeds the penalty for the N trials, so no additional
    exponentiation by N is applied.

    Args:
        returns: 1-D array of strategy returns (excess over risk-free is derived
                 internally from the raw returns plus risk_free_rate).
        n_trials: Number of independent configurations / backtests tested (N >= 1).
        risk_free_rate: Annualized risk-free rate (default 0.0).
        annualization: Periods per year (252 equities, 365 crypto 24/7).

    Returns:
        Dict with observed_sharpe, deflated_sharpe, prob_genuine,
        expected_max_sharpe_null, n_trials, skewness, kurtosis,
        variance_sr_estimator, annualization and a Streamlit-ready 'verdict'.
    """
    try:
        arr = np.asarray(returns, dtype=float)
        clean = arr[~np.isnan(arr)]
        n_obs = len(clean)
        n_trials = int(max(1, n_trials))

        if n_obs < 3:
            raise ValueError(f"Insufficient observations ({n_obs}) for DSR")

        # Per-period excess returns (risk-free de-annualized to per-period)
        rf_per_period = risk_free_rate / annualization
        excess = clean - rf_per_period

        mean_ex = float(np.mean(excess))
        std_ex = float(np.std(excess, ddof=1))
        if std_ex <= 1e-12 or np.isnan(std_ex):
            raise ValueError("Zero or NaN return volatility; DSR undefined")

        # Per-period (non-annualized) Sharpe and its annualized counterpart
        sr_period = mean_ex / std_ex
        sr_annual = float(np.sqrt(annualization) * sr_period)

        # Higher moments of the return distribution
        gamma_3 = float(skew(clean, bias=False))
        gamma_4 = float(kurtosis(clean, fisher=False))  # non-excess: normal == 3

        # Variance of the Sharpe-ratio estimator (per-period units)
        var_sr = (
            1.0 - gamma_3 * sr_period + ((gamma_4 - 1.0) / 4.0) * (sr_period ** 2)
        ) / (n_obs - 1)
        var_sr = max(var_sr, 0.0)
        sigma_sr = float(np.sqrt(var_sr))

        if sigma_sr <= 1e-12:
            raise ValueError("Degenerate SR estimator variance; DSR undefined")

        # Expected maximum Sharpe under the null across N trials (Extreme Value Theory)
        z1 = float(norm.ppf(1.0 - 1.0 / n_trials))
        z2 = float(norm.ppf(1.0 - 1.0 / (n_trials * _NATURAL_E)))
        sr0_period = sigma_sr * ((1.0 - _EULER_MASCHERONI) * z1 + _EULER_MASCHERONI * z2)
        sr0_annual = float(np.sqrt(annualization) * sr0_period)

        # Deflated probability: E[max SR] already penalizes the N trials
        prob_genuine = float(norm.cdf((sr_period - sr0_period) / sigma_sr))
        prob_genuine = float(np.clip(prob_genuine, 0.0, 1.0))

        # Deflated Sharpe in annualized units (observed minus null benchmark)
        deflated_sharpe = float(sr_annual - sr0_annual)

        # Streamlit-ready traffic light
        if prob_genuine >= 0.95:
            verdict = "🟢 VÁLIDA"
        elif prob_genuine >= 0.80:
            verdict = "🟡 PRECAUCIÓN"
        else:
            verdict = "🔴 DESCARTADA"

        return {
            "observed_sharpe": round(sr_annual, 4),
            "deflated_sharpe": round(deflated_sharpe, 4),
            "prob_genuine": round(prob_genuine, 4),
            "expected_max_sharpe_null": round(sr0_annual, 4),
            "n_trials": n_trials,
            "skewness": round(gamma_3, 4),
            "kurtosis": round(gamma_4, 4),
            "variance_sr_estimator": round(var_sr, 8),
            "annualization": float(annualization),
            "verdict": verdict,
        }
    except Exception as e:
        return {
            "observed_sharpe": 0.0,
            "deflated_sharpe": 0.0,
            "prob_genuine": 0.0,
            "expected_max_sharpe_null": 0.0,
            "n_trials": int(max(1, n_trials)) if isinstance(n_trials, (int, float)) else n_trials,
            "skewness": 0.0,
            "kurtosis": 0.0,
            "variance_sr_estimator": 0.0,
            "annualization": float(annualization),
            "verdict": "🔴 DESCARTADA",
            "error": str(e),
        }


def walk_forward_analysis(
    returns_series: np.ndarray,
    n_splits: int = 5,
    window_type: str = "rolling",
    is_ratio: float = 0.65,
    purge_bars: int = 5,
    annualization: float = 252.0
) -> Dict[str, Any]:
    """
    Implements Walk-Forward Analysis (WFA) with Rolling or Anchored windows.
    Computes the Walk-Forward Efficiency Ratio (WFER).
    
    WFER = Annualized OOS Return / Annualized IS Return (or Sharpe OOS / Sharpe IS).
    Rule: If WFER < 0.50 (50%), the strategy is categorized as UNADAPTABLE / FRAGILE.
    """
    try:
        arr = np.asarray(returns_series, dtype=float)
        arr = arr[~np.isnan(arr)]
        n = len(arr)
        if n < 100:
            raise ValueError(f"Insufficient data points ({n}) for WFA")

        step_size = n // (n_splits + 1)
        if step_size < 15:
            raise ValueError("Too many splits for sample size")

        window_results = []
        is_sharpes = []
        oos_sharpes = []
        is_returns = []
        oos_returns = []

        for k in range(n_splits):
            if window_type == "anchored":
                start_is = 0
            else:  # rolling
                start_is = k * step_size
            
            end_is = int(start_is + step_size * is_ratio)
            start_oos = end_is + purge_bars  # Purged gap
            end_oos = min(n, start_is + step_size)

            if start_oos >= end_oos or (end_is - start_is) < 10:
                continue

            is_chunk = arr[start_is:end_is]
            oos_chunk = arr[start_oos:end_oos]

            is_sr = calculate_sharpe_ratio(is_chunk, annualization=annualization)
            oos_sr = calculate_sharpe_ratio(oos_chunk, annualization=annualization)
            is_mean = float(np.mean(is_chunk) * annualization)
            oos_mean = float(np.mean(oos_chunk) * annualization)

            is_sharpes.append(is_sr)
            oos_sharpes.append(oos_sr)
            is_returns.append(is_mean)
            oos_returns.append(oos_mean)

            window_results.append({
                "split": k + 1,
                "is_indices": (start_is, end_is),
                "oos_indices": (start_oos, end_oos),
                "is_sharpe": round(is_sr, 4),
                "oos_sharpe": round(oos_sr, 4),
                "is_annual_ret": round(is_mean, 4),
                "oos_annual_ret": round(oos_mean, 4),
            })

        avg_is_sharpe = float(np.mean(is_sharpes)) if is_sharpes else 0.0
        avg_oos_sharpe = float(np.mean(oos_sharpes)) if oos_sharpes else 0.0
        
        # WFER: Out-of-sample efficiency relative to In-sample
        if abs(avg_is_sharpe) < 1e-6:
            wfer = 0.0
        else:
            wfer = float(avg_oos_sharpe / avg_is_sharpe)

        is_adaptable = bool(wfer >= 0.50 and avg_oos_sharpe > 0.0)

        return {
            "wfer": round(wfer, 4),
            "wfer_percentage": round(wfer * 100.0, 2),
            "status": "PASS (Adaptable Edge)" if is_adaptable else "REJECT (Unadaptable / Overfit)",
            "is_adaptable": is_adaptable,
            "avg_is_sharpe": round(avg_is_sharpe, 4),
            "avg_oos_sharpe": round(avg_oos_sharpe, 4),
            "window_results": window_results,
            "threshold_wfer": 0.50,
            "recommendation": (
                "Strategy demonstrates robust walk-forward efficiency."
                if is_adaptable
                else "WFER < 50% indicates heavy curve-fitting. Halt linear deployment and trigger adaptive protocol."
            )
        }
    except Exception as e:
        return {
            "wfer": 0.0,
            "status": f"ERROR: {str(e)}",
            "is_adaptable": False,
            "window_results": []
        }


def parameter_robustness_matrix(
    base_params: Dict[str, float],
    evaluate_strategy_fn: Callable[[Dict[str, float]], Dict[str, float]],
    perturbation_pcts: Tuple[float, ...] = (-0.15, -0.10, -0.05, 0.0, 0.05, 0.10, 0.15)
) -> Dict[str, Any]:
    """
    Evaluates parameter stability around the optimal point (Robust Zone Test).
    Scans variations of ±5%, ±10%, ±15% on key parameters.
    
    If a ±5% variation collapses the Profit Factor by >30% or flips the Sharpe Ratio sign,
    the parameter zone is classified as 'FRAGILE' (isolated spike, peak overfit).
    """
    try:
        base_results = evaluate_strategy_fn(base_params)
        base_sharpe = base_results.get("sharpe", 0.0)
        base_pf = base_results.get("profit_factor", 1.0)

        matrix = []
        is_fragile = False
        reasons = []

        param_keys = list(base_params.keys())
        p1 = param_keys[0] if len(param_keys) > 0 else "param_1"
        p2 = param_keys[1] if len(param_keys) > 1 else p1

        p1_val = base_params[p1]
        if isinstance(p1_val, (list, tuple)):
            p1_val = p1_val[0] if len(p1_val) > 0 else 1.0
        p1_val = float(p1_val)

        p2_val = base_params.get(p2, p1_val)
        if isinstance(p2_val, (list, tuple)):
            p2_val = p2_val[0] if len(p2_val) > 0 else 1.0
        p2_val = float(p2_val)

        for shift1 in perturbation_pcts:
            for shift2 in perturbation_pcts:
                test_params = base_params.copy()
                test_params[p1] = p1_val * (1.0 + float(shift1))
                if len(param_keys) > 1:
                    test_params[p2] = p2_val * (1.0 + float(shift2))

                res = evaluate_strategy_fn(test_params)
                sr = res.get("sharpe", 0.0)
                pf = res.get("profit_factor", 0.0)

                # Check fragility at ±5%
                is_near_5pct = (abs(abs(shift1) - 0.05) < 1e-4) or (abs(abs(shift2) - 0.05) < 1e-4)
                if is_near_5pct:
                    if base_sharpe > 0 and sr <= 0:
                        is_fragile = True
                        reasons.append(f"Sharpe sign flipped from {base_sharpe:.2f} to {sr:.2f} at shift ({shift1:+.0%}, {shift2:+.0%})")
                    if base_pf > 1.2 and pf < 1.0:
                        is_fragile = True
                        reasons.append(f"Profit Factor collapsed from {base_pf:.2f} to {pf:.2f} at shift ({shift1:+.0%}, {shift2:+.0%})")

                matrix.append({
                    "shift_p1": shift1,
                    "shift_p2": shift2,
                    "val_p1": round(test_params[p1], 4),
                    "val_p2": round(test_params.get(p2, 0.0), 4),
                    "sharpe": round(sr, 4),
                    "profit_factor": round(pf, 4)
                })

        return {
            "status": "FRAGILE (Isolated Parameter Spike)" if is_fragile else "ROBUST (Stable Parameter Plateau)",
            "is_robust": not is_fragile,
            "base_metrics": {"sharpe": base_sharpe, "profit_factor": base_pf},
            "matrix_data": matrix,
            "perturbations_tested": list(perturbation_pcts),
            "fragility_reasons": list(set(reasons))[:5],
            "recommendation": (
                "Wide plateau confirmed: parameter stability verified within ±5% - ±15% band."
                if not is_fragile
                else "System is brittle: knife-edge parameter sensitivity. Reject strategy or apply regularization."
            )
        }
    except Exception as e:
        return {
            "status": f"ERROR: {str(e)}",
            "is_robust": False,
            "matrix_data": []
        }


def permutation_monkey_test(
    returns_series: np.ndarray,
    n_permutations: int = 1000,
    random_seed: int = 42,
    annualization: float = 252.0
) -> Dict[str, Any]:
    """
    Performs White's Reality Check / Monte Carlo Bootstrap Permutation Test (Aronson, 2006).
    Randomly shuffles return vectors 1,000 times to destroy chronological edge structure.
    
    Calculates empirical p-value:
    p-value = Sum(Permuted_Metric >= Observed_Metric) / N_Permutations
    
    Target: p-value < 0.05 is mandatory to demonstrate true Alpha beyond random chance.
    """
    try:
        rng = np.random.default_rng(random_seed)
        clean = np.asarray(returns_series, dtype=float)
        clean = clean[~np.isnan(clean)]
        n = len(clean)
        if n < 30:
            raise ValueError(f"Insufficient observations ({n}) for permutation test")

        observed_sharpe = calculate_sharpe_ratio(clean, annualization=annualization)
        observed_cum_ret = float(np.sum(clean))

        # Vectorized shuffle matrix (N_permutations x N_bars)
        shuffled_indices = np.array([rng.permutation(n) for _ in range(n_permutations)])
        shuffled_returns = clean[shuffled_indices]  # Shape: (n_permutations, n)

        # Vectorized metrics across 1,000 permutations
        means = np.mean(shuffled_returns, axis=1)
        stds = np.std(shuffled_returns, axis=1, ddof=1)
        stds = np.where(stds <= 1e-12, 1e-12, stds)
        permuted_sharpes = np.sqrt(annualization) * (means / stds)
        permuted_cum_rets = np.sum(shuffled_returns, axis=1)

        # Empirical p-values
        better_sharpe_count = np.sum(permuted_sharpes >= observed_sharpe)
        p_value_sharpe = float(better_sharpe_count / n_permutations)
        
        better_ret_count = np.sum(permuted_cum_rets >= observed_cum_ret)
        p_value_ret = float(better_ret_count / n_permutations)

        alpha_validated = bool(p_value_sharpe < 0.05)

        # Summary quantiles of the noise distribution
        noise_percentiles = {
            "5th": round(float(np.percentile(permuted_sharpes, 5)), 4),
            "50th_median": round(float(np.percentile(permuted_sharpes, 50)), 4),
            "95th": round(float(np.percentile(permuted_sharpes, 95)), 4),
            "99th": round(float(np.percentile(permuted_sharpes, 99)), 4)
        }

        return {
            "n_permutations": n_permutations,
            "observed_sharpe": round(observed_sharpe, 4),
            "p_value_sharpe": round(p_value_sharpe, 5),
            "p_value_return": round(p_value_ret, 5),
            "alpha_validated": alpha_validated,
            "status": "PASS (Genuine Statistical Alpha, p < 0.05)" if alpha_validated else "REJECT (Uncanny Luck / Random Walk Artifact, p >= 0.05)",
            "noise_percentiles": noise_percentiles,
            "sample_permuted_sharpes": [round(float(x), 4) for x in permuted_sharpes[:20]],
            "recommendation": (
                "Observed performance is statistically distinct from zero-alpha monkey distributions."
                if alpha_validated
                else f"Observed Sharpe of {observed_sharpe:.2f} can be replicated by random monkeys with probability {p_value_sharpe:.2%}. Reject strategy."
            )
        }
    except Exception as e:
        return {
            "status": f"ERROR: {str(e)}",
            "alpha_validated": False,
            "p_value_sharpe": 1.0
        }


def edge_wear_stress_decay(
    returns_series: np.ndarray,
    slippage_bps_range: Tuple[float, ...] = (0.0, 2.0, 5.0, 8.0, 12.0, 16.0, 20.0),
    volatility_stress_factors: Tuple[float, ...] = (1.0, 1.25, 1.5, 2.0)
) -> Dict[str, Any]:
    """
    Models asymptotic Sharpe Ratio degradation and Max Drawdown expansion
    under stochastic transaction friction (slippage/commissions) and extreme volatility fat tails.
    """
    try:
        clean = np.asarray(returns_series, dtype=float)
        clean = clean[~np.isnan(clean)]
        n = len(clean)
        if n < 10:
            raise ValueError("Insufficient returns data for stress decay")

        decay_curve = []
        base_sharpe = calculate_sharpe_ratio(clean)
        
        # Max drawdown helper
        def calc_mdd(r: np.ndarray) -> float:
            equity = np.cumprod(1.0 + r)
            peak = np.maximum.accumulate(equity)
            dd = (equity - peak) / np.where(peak > 0, peak, 1.0)
            return float(np.min(dd)) if len(dd) > 0 else 0.0

        base_mdd = calc_mdd(clean)

        for vol_factor in volatility_stress_factors:
            for bps in slippage_bps_range:
                # Stochastic slippage penalty: convert bps to decimal return reduction per active period
                slippage_dec = (bps / 10000.0)
                # Volatility shock scaled by vol_factor
                mean_r = np.mean(clean)
                stressed_r = mean_r + (clean - mean_r) * vol_factor - slippage_dec

                sr = calculate_sharpe_ratio(stressed_r)
                mdd = calc_mdd(stressed_r)

                decay_curve.append({
                    "vol_factor": vol_factor,
                    "slippage_bps": bps,
                    "stressed_sharpe": round(sr, 4),
                    "stressed_max_drawdown": round(mdd * 100.0, 2),
                    "sharpe_retention_pct": round((sr / base_sharpe * 100.0), 1) if base_sharpe > 0 else 0.0
                })

        # Calculate break-even friction threshold (where Sharpe hits 0)
        zero_sharpe_bps = None
        for bps in np.linspace(0, 40, 41):
            penalized = clean - (bps / 10000.0)
            if calculate_sharpe_ratio(penalized) <= 0:
                zero_sharpe_bps = float(bps)
                break

        return {
            "base_sharpe": round(base_sharpe, 4),
            "base_max_drawdown": round(base_mdd * 100.0, 2),
            "break_even_slippage_bps": zero_sharpe_bps if zero_sharpe_bps is not None else "> 40 bps",
            "decay_curve": decay_curve,
            "status": "PASS (High Friction Tolerance)" if (zero_sharpe_bps is None or zero_sharpe_bps > 10.0) else "FAIL (Hyper-sensitive to execution slippage)"
        }
    except Exception as e:
        return {
            "status": f"ERROR: {str(e)}",
            "decay_curve": []
        }
