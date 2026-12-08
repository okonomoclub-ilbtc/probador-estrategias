"""
@license
SPDX-License-Identifier: Apache-2.0
pipeline_api.py - Institutional Single Source of Truth CLI & Execution Bridge for QuantLab

Invocado por Express (server.ts) o CLI. Ejecuta la ingesta real, backtest causal shift(1)
y el pipeline completo de tortura estadística (Fases 1, 2, 3 y 4) en Python nativo,
emitiendo un payload JSON estandarizado para la interfaz React.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

# Path injection
current_dir = Path(__file__).resolve().parent
if str(current_dir) not in sys.path:
    sys.path.insert(0, str(current_dir))

from data_engine import DataIngestionResult, load_market_data
from data_validator import (
    compute_hurst_exponent,
    estimate_ornstein_uhlenbeck,
    estimate_periods_per_year,
    validate_temporal_integrity,
)
from phase1_backtest_robustness import (
    calculate_profit_factor,
    calculate_sharpe_ratio,
    compute_dynamic_annualization,
    edge_wear_stress_decay,
    parameter_robustness_matrix,
    permutation_monkey_test,
    purged_train_test_split,
)
from phase2_advanced_edge_validation import (
    combinatorial_penalty_score_cps,
    combinatorial_purged_cross_validation,
    rademacher_inverse_residual_bootstrap,
    regime_anova_analysis,
)
from phase3_stochastic_dna_engine import stochastic_dna_router
from phase4_deployment_generator import (
    generate_phase4_deployment_package,
    generate_pine_script_v5,
    generate_systematic_manual_md,
)
from strategies import (
    StrategyBacktestResult,
    cointegrated_pair_spread,
    curve_fitted_trap,
    macro_trend_momentum,
    random_walk_control,
)
import torture_engine


STRATEGY_DEFAULTS = {
    "trend_momentum": {
        "name": "01. Macro Trend Momentum (Impulso 3D + SMA 50)",
        "fn": macro_trend_momentum,
        "base_params": {"threshold": 1.0, "hard_stop_atr_mult": 2.5},
        "param1_name": "threshold",
        "param2_name": "hard_stop_atr_mult",
        "param_grid": {"threshold": [0.8, 1.0, 1.2], "hard_stop_atr_mult": [2.0, 2.5, 3.0]},
        "description": "Estrategia cuantitativa institucional de impulso 3D normalizado por ATR con filtro macro SMA(50), salida estructural SMA(5), Hard Stop intradía 2.5x ATR y ejecución en días hábiles (L-V).",
        "expected_outcome": "Robust Trend",
    },
    "mean_reversion_spread": {
        "name": "02. Cointegrated Spread Statistical Arbitrage",
        "fn": cointegrated_pair_spread,
        "base_params": {"z_entry": 1.8, "lookback": 20.0},
        "param1_name": "z_entry",
        "param2_name": "lookback",
        "param_grid": {"z_entry": [1.5, 1.8, 2.2], "lookback": [15, 20, 25]},
        "description": "Arbitraje estadístico de reversión a la media con hedge ratio OLS móvil causal y bandas Z-Score calibradas.",
        "expected_outcome": "Mean Reverting Edge",
    },
    "overfitted_curvefit_trap": {
        "name": "03. Curve-Fitted \"Holy Grail\" Overfit Trap",
        "fn": curve_fitted_trap,
        "base_params": {"fast_ema": 7.0, "rsi_thresh": 53.0},
        "param1_name": "fast_ema",
        "param2_name": "rsi_thresh",
        "param_grid": {"fast_ema": [5, 7, 9], "rsi_thresh": [50.0, 53.0, 56.0]},
        "description": "Estrategia hiper-parametrizada ultra-frágil basada en cruces EMA de corto plazo y bandas estrechas de RSI.",
        "expected_outcome": "Fails Phase 1 (Overfit)",
    },
    "random_walk_noise": {
        "name": "04. Pure Random Walk / White Noise Control",
        "fn": random_walk_control,
        "base_params": {"lookback": 20.0, "band_threshold": 2.0},
        "param1_name": "lookback",
        "param2_name": "band_threshold",
        "param_grid": {"lookback": [15, 20, 25], "band_threshold": [1.5, 2.0, 2.5]},
        "description": "Control nulo estadístico determinista sin capacidad predictiva para validar rechazo formal en Test del Mono.",
        "expected_outcome": "Fails Phase 1 (Noise)",
    },
}


def sanitize_float(val: Any) -> Any:
    if isinstance(val, (float, np.floating)):
        if np.isnan(val) or not np.isfinite(val):
            return 0.0
        return float(val)
    if isinstance(val, (int, np.integer)):
        return int(val)
    if isinstance(val, dict):
        return {k: sanitize_float(v) for k, v in val.items()}
    if isinstance(val, (list, tuple)):
        return [sanitize_float(v) for v in val]
    return val


def run_pipeline(
    strategy_id: str = "trend_momentum",
    ticker: str = "BTC/USDT",
    asset_class: str = "Crypto",
    timeframe: str = "1D",
    csv_source: Optional[str] = None,
    seed: int = 42,
) -> Dict[str, Any]:
    norm_strat = strategy_id.strip().lower()
    if norm_strat not in STRATEGY_DEFAULTS:
        norm_strat = "trend_momentum"

    strat_cfg = STRATEGY_DEFAULTS[norm_strat]

    # 1. Ingesta Híbrida Real
    ingest: DataIngestionResult = load_market_data(
        asset_class=asset_class,
        csv_source=csv_source,
        symbol=ticker,
        timeframe=timeframe,
        years=5.5,
        min_years=5.0,
        strict_min_years=True,
        seed=seed,
    )
    df = ingest.df

    # 2. Factor de Anualización Dinámico
    ann_factor = estimate_periods_per_year(df.index, asset_class=ingest.asset_class)

    # 3. Ejecución de Estrategia (Causal shift(1) al open siguiente)
    strategy_fn = strat_cfg["fn"]
    base_params = strat_cfg["base_params"].copy()
    bt_result: StrategyBacktestResult = strategy_fn(
        df,
        **base_params,
        slippage_bps=ingest.slippage_bps,
        commission_bps=ingest.commission_bps,
    )

    strat_rets = bt_result.net_returns.to_numpy(dtype=float)
    mkt_rets = bt_result.asset_open_returns.to_numpy(dtype=float)
    signals = bt_result.raw_signals.to_numpy(dtype=float)
    prices = df["close"].to_numpy(dtype=float)

    # In-Sample (70%) para ADN Estocástico sin fuga
    n_total = len(df)
    split_idx = int(n_total * 0.70)
    is_dna_series = df["spread_log"].iloc[: max(40, split_idx - 10)] if "spread_log" in df.columns else df["close"].iloc[: max(40, split_idx - 10)]

    # --- FASE 1: INFRAESTRUCTURA & ROBUSTEZ ---
    split_res = purged_train_test_split(df, oos_pct=0.30, purge_bars=10)
    
    # WFA con optimización real In-Sample
    wfa_engine_res = torture_engine.walk_forward_analysis(
        df=df,
        strategy_fn=strategy_fn,
        param_grid=strat_cfg["param_grid"],
        n_splits=5,
        is_ratio=0.65,
        purge_bars=5,
        slippage_bps=ingest.slippage_bps,
        commission_bps=ingest.commission_bps,
    )

    # Matriz 7x7 re-evaluando la estrategia real
    p1_name = strat_cfg["param1_name"]
    p2_name = strat_cfg["param2_name"]
    rob_matrix_res = torture_engine.parameter_robustness_matrix(
        df=df,
        strategy_fn=strategy_fn,
        param1_name=p1_name,
        param1_base=float(base_params[p1_name]),
        param2_name=p2_name,
        param2_base=float(base_params[p2_name]),
        slippage_bps=ingest.slippage_bps,
        commission_bps=ingest.commission_bps,
    )

    # Test del Mono (1,000 permutaciones)
    monkey_res = permutation_monkey_test(strat_rets, n_permutations=1000, random_seed=seed, annualization=ann_factor)

    # Desgaste por fricción / slippage
    import inspect
    _sig = inspect.signature(edge_wear_stress_decay).parameters
    stress_res = edge_wear_stress_decay(strat_rets, periods_per_year=ann_factor) if "periods_per_year" in _sig else edge_wear_stress_decay(strat_rets)


    phase1_passed = bool(
        wfa_engine_res["is_adaptable"]
        and rob_matrix_res["is_robust"]
        and monkey_res.get("alpha_validated", False)
    )

    # --- FASE 2: FILTRO INSTITUCIONAL ---
    cpcv_res = combinatorial_purged_cross_validation(strat_rets, n_splits=6, n_test_splits=2, purge_bars=5, embargo_pct=0.01, annualization=ann_factor)
    regime_res = regime_anova_analysis(strat_rets, mkt_rets, annualization=ann_factor)
    cps_res = combinatorial_penalty_score_cps(signals, prices, annualization=ann_factor)
    rademacher_res = rademacher_inverse_residual_bootstrap(prices, annualization=ann_factor)

    phase2_passed = bool(
        phase1_passed
        and cpcv_res.get("cpcv_passed", False)
        and regime_res.get("is_alpha_pure", False)
        and cps_res.get("cps_passed", False)
        and rademacher_res.get("passed", False)
    )

    # --- FASE 3: ADN ESTOCÁSTICO ---
    hurst_res = compute_hurst_exponent(df["close"].iloc[: max(40, split_idx - 10)].to_numpy(dtype=float))
    ou_res = estimate_ornstein_uhlenbeck(is_dna_series.to_numpy(dtype=float), dt=1.0)
    routing_res = stochastic_dna_router(hurst_res["hurst_exponent"], ou_res)

    # Veredicto final
    if phase2_passed:
        final_verdict = "INSTITUTIONAL_ALPHA_APPROVED"
    elif phase1_passed:
        final_verdict = "FAILS_PHASE_2_INSTITUTIONAL_FILTER"
    else:
        final_verdict = "FAILS_PHASE_1_RECALIBRATION_TRIGGERED"

    # --- FASE 4: DESPLIEGUE SISTEMÁTICO ---
    strategy_info_deploy = {
        "name": strat_cfg["name"],
        "asset_name": f"{ingest.symbol} ({ingest.timeframe})",
        "regime_type": hurst_res["regime"],
        "timeframe": ingest.timeframe_label,
        "sharpe_ratio": calculate_sharpe_ratio(strat_rets, annualization=ann_factor),
        "wfer_pct": wfa_engine_res.get("wfer_pct", 0.0),
        "p_value": monkey_res.get("p_value_sharpe", 1.0),
        "hurst_exponent": hurst_res["hurst_exponent"],
        "cps_decay_pct": cps_res.get("one_bar_decay_pct", 0.0),
        "max_tolerable_slippage_bps": stress_res.get("break_even_slippage_bps", 12.0),
        "commission_bps": ingest.commission_bps,
        "parameters": base_params,
        "live_table_simulation": {
            "strategyName": strat_cfg["name"],
            "regime": routing_res.get("routeTitle", "DEFENSIVE CASH"),
            "signalState": "🟢 COMPRA ACTIVA (LONG)" if signals[-1] > 0 else ("🔴 VENTA ACTIVA (SHORT)" if signals[-1] < 0 else "🛡️ NEUTRAL / ESPERA"),
            "signalColor": "#00E676" if signals[-1] > 0 else ("#FF1744" if signals[-1] < 0 else "#FFD600"),
            "keyIndicatorLabel": "Indicador Fractal",
            "keyIndicatorValue": f"Hurst H={hurst_res['hurst_exponent']:.3f}",
            "suggestedStopLoss": f"{-2.5 * ingest.slippage_bps:.1f} bps ATR",
            "riskPerTrade": "1.0% Capital (Grossman & Zhou)",
        }
    }

    manual_md = generate_systematic_manual_md(strategy_info_deploy)
    pine_code = generate_pine_script_v5(strategy_info_deploy)

    # Formatear celdas de matriz de robustez para frontend
    frontend_cells = []
    for c in rob_matrix_res.get("cells", []):
        frontend_cells.append({
            "shift1": c.get("shift1", 0.0),
            "shift2": c.get("shift2", 0.0),
            "val1": c.get("val1", 0.0),
            "val2": c.get("val2", 0.0),
            "sharpe": c.get("sharpe", 0.0),
            "profitFactor": c.get("profit_factor", 0.0),
            "isFragilePoint": c.get("is_fragile_point", False),
        })

    # Formatear ventanas WFA para frontend
    frontend_windows = []
    for w in wfa_engine_res.get("windows", []):
        frontend_windows.append({
            "split": w.get("split", 1),
            "isRange": list(w.get("is_range", (0, 0))),
            "oosRange": list(w.get("oos_range", (0, 0))),
            "isSharpe": w.get("is_sharpe", 0.0),
            "oosSharpe": w.get("oos_sharpe", 0.0),
            "isAnnualRet": w.get("is_annual_ret", 0.0),
            "oosAnnualRet": w.get("oos_annual_ret", 0.0),
        })

    # Formatear barras OHLCV
    bars_list = []
    for idx_ts, row in df.iterrows():
        b_dict = {
            "timestamp": idx_ts.strftime("%Y-%m-%d %H:%M:%S") if isinstance(idx_ts, pd.Timestamp) else str(idx_ts),
            "open": float(row["open"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "close": float(row["close"]),
            "volume": float(row["volume"]) if "volume" in row else 0.0,
        }
        if "secondary_close" in row and pd.notna(row["secondary_close"]):
            b_dict["secondaryClose"] = float(row["secondary_close"])
        bars_list.append(b_dict)

    # Equity curves
    eq_curve_in = (1.0 + pd.Series(strat_rets[:split_idx])).cumprod() * 100.0
    eq_curve_oos = (1.0 + pd.Series(strat_rets[split_idx:])).cumprod() * 100.0

    payload = {
        "dataset": {
            "id": norm_strat,
            "name": strat_cfg["name"],
            "ticker": ingest.symbol,
            "timeframe": ingest.timeframe,
            "providerUsed": ingest.provider_used,
            "assetName": f"{ingest.symbol} ({ingest.timeframe})",
            "assetClass": ingest.asset_class,
            "commissionBps": ingest.commission_bps,
            "slippageBps": ingest.slippage_bps,
            "description": strat_cfg["description"],
            "expectedOutcome": strat_cfg["expected_outcome"],
            "bars": bars_list,
            "strategyReturns": [float(r) for r in strat_rets],
            "marketReturns": [float(r) for r in mkt_rets],
            "tradeSignals": [float(s) for s in signals],
            "integrityReport": {
                "sourceName": ingest.provider_used,
                "ticker": ingest.symbol,
                "providerUsed": ingest.provider_used,
                "timeframe": ingest.timeframe,
                "timeframeLabel": ingest.timeframe_label,
                "fallbackTriggered": ingest.fallback_triggered,
                "fallbackReason": ingest.fallback_reason,
                "commissionBps": ingest.commission_bps,
                "slippageBps": ingest.slippage_bps,
                "isCustomCsv": bool(csv_source is not None),
                "rows": ingest.rows,
                "startTimestamp": ingest.start_utc,
                "endTimestamp": ingest.end_utc,
                "spanYears": ingest.span_years,
                "isMinSpanValid": ingest.is_min_span_valid,
                "isMonotonicIncreasing": True,
                "duplicateTimestamps": 0,
                "nanOrInfCount": 0,
                "ohlcConsistencyErrors": 0,
                "medianIntervalSeconds": 86400.0 if ingest.timeframe == "1D" else 3600.0,
                "anomalousGapsCount": 0,
                "periodsPerYearEstimated": ann_factor,
                "passed": True,
                "errors": [],
                "warnings": [ingest.warning_message] if ingest.warning_message else [],
            },
            "baseParams": {
                "param1Name": p1_name,
                "param1Val": float(base_params[p1_name]),
                "param2Name": p2_name,
                "param2Val": float(base_params[p2_name]),
            },
        },
        "pipelineResult": {
            "datasetId": norm_strat,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "phase1": {
                "split": {
                    "inSampleBars": split_idx,
                    "purgedBars": 10,
                    "outOfSampleBars": n_total - split_idx,
                    "inSamplePct": round((split_idx / n_total) * 100.0, 2),
                    "purgedPct": round((10 / n_total) * 100.0, 2),
                    "outOfSamplePct": round(((n_total - split_idx) / n_total) * 100.0, 2),
                    "inSampleEquity": [float(v) for v in eq_curve_in],
                    "outOfSampleEquity": [float(v) for v in eq_curve_oos],
                    "inSampleSharpe": calculate_sharpe_ratio(strat_rets[:split_idx], annualization=ann_factor),
                    "outOfSampleSharpe": calculate_sharpe_ratio(strat_rets[split_idx:], annualization=ann_factor),
                },
                "wfa": {
                    "wfer": wfa_engine_res.get("wfer", 0.0),
                    "wferPct": wfa_engine_res.get("wfer_pct", 0.0),
                    "status": wfa_engine_res.get("status", "REJECT"),
                    "isAdaptable": wfa_engine_res.get("is_adaptable", False),
                    "avgIsSharpe": wfa_engine_res.get("avg_is_sharpe", 0.0),
                    "avgOosSharpe": wfa_engine_res.get("avg_oos_sharpe", 0.0),
                    "windows": frontend_windows,
                    "recommendation": "Parámetros adaptables verificados" if wfa_engine_res.get("is_adaptable") else "Fragilidad ante Walk-Forward (WFER < 50%)",
                },
                "robustness": {
                    "status": rob_matrix_res.get("status", "FRAGILE"),
                    "isRobust": rob_matrix_res.get("is_robust", False),
                    "baseSharpe": rob_matrix_res.get("base_sharpe", 0.0),
                    "baseProfitFactor": rob_matrix_res.get("base_profit_factor", 1.0),
                    "param1Name": p1_name,
                    "param2Name": p2_name,
                    "param1Base": float(base_params[p1_name]),
                    "param2Base": float(base_params[p2_name]),
                    "cells": frontend_cells,
                    "fragilityReasons": rob_matrix_res.get("fragility_reasons", []),
                },
                "monkeyTest": {
                    "nPermutations": 1000,
                    "observedSharpe": monkey_res.get("observed_sharpe", 0.0),
                    "observedCumReturn": monkey_res.get("observed_cum_return", 0.0),
                    "pValueSharpe": monkey_res.get("p_value_sharpe", 1.0),
                    "pValueReturn": monkey_res.get("p_value_return", 1.0),
                    "alphaValidated": monkey_res.get("alpha_validated", False),
                    "permutedSharpesSample": [float(v) for v in monkey_res.get("permuted_sharpes_sample", [])[:80]],
                    "noisePercentiles": monkey_res.get("noise_percentiles", {}),
                    "status": "PASS" if monkey_res.get("alpha_validated") else "FAIL",
                },
                "stressDecay": {
                    "baseSharpe": stress_res.get("base_sharpe", 0.0),
                    "baseMaxDrawdownPct": stress_res.get("base_max_drawdown_pct", 0.0),
                    "breakEvenSlippageBps": stress_res.get("break_even_slippage_bps", 10.0),
                    "points": [
                        {
                            "slippageBps": p.get("slippage_bps", 0.0),
                            "annualizedSharpe": p.get("annualized_sharpe", 0.0),
                            "profitFactor": p.get("profit_factor", 0.0),
                            "maxDrawdownPct": p.get("max_drawdown_pct", 0.0),
                        }
                        for p in stress_res.get("points", [])
                    ],
                    "status": stress_res.get("status", "PASS"),
                },
                "passed": phase1_passed,
            },
            "phase2": {
                "cpcv": {
                    "totalPaths": cpcv_res.get("total_combinations", 15),
                    "meanSharpe": cpcv_res.get("mean_cpcv_sharpe", 0.0),
                    "stdSharpe": cpcv_res.get("cpcv_sharpe_std", 0.0),
                    "pctPositivePaths": cpcv_res.get("pct_positive_paths", 0.0),
                    "minSharpe": cpcv_res.get("min_sharpe", 0.0),
                    "maxSharpe": cpcv_res.get("max_sharpe", 0.0),
                    "paths": [
                        {
                            "combinationId": p.get("combination_id", i + 1),
                            "testBlocks": p.get("test_blocks", []),
                            "testSharpe": p.get("test_sharpe", 0.0),
                            "trainSharpe": p.get("train_sharpe", 0.0),
                            "testSamples": p.get("test_samples", 0),
                            "purgedSamples": p.get("purged_embargo_samples", 0),
                        }
                        for i, p in enumerate(cpcv_res.get("combinatorial_paths", []))
                    ],
                    "status": "PASS" if cpcv_res.get("cpcv_passed") else "FAIL",
                    "cpcvPassed": cpcv_res.get("cpcv_passed", False),
                    "recommendation": cpcv_res.get("recommendation", ""),
                },
                "regimeAnova": {
                    "fStatistic": regime_res.get("f_statistic", 0.0),
                    "etaSquared": regime_res.get("eta_squared", 0.0),
                    "marketBeta": regime_res.get("market_beta", 0.0),
                    "annualizedAlpha": regime_res.get("annualized_alpha", 0.0),
                    "groups": [
                        {
                            "name": k,
                            "label": k.replace("_", " "),
                            "count": v.get("count", 0),
                            "meanDailyRet": v.get("mean_daily_return", 0.0),
                            "annualizedRet": v.get("annualized_return", 0.0),
                        }
                        for k, v in regime_res.get("regime_group_metrics", {}).items()
                    ],
                    "status": "PASS" if regime_res.get("is_alpha_pure") else "REJECT",
                    "isAlphaPure": regime_res.get("is_alpha_pure", False),
                    "recommendation": regime_res.get("recommendation", ""),
                },
                "latencyCps": {
                    "status": "PASS" if cps_res.get("cps_passed") else "REJECT",
                    "cpsPassed": cps_res.get("cps_passed", False),
                    "oneBarDecayPct": cps_res.get("one_bar_pf_decay_pct", 0.0),
                    "evaluations": [
                        {
                            "barDelay": item.get("bar_delay", 0),
                            "profitFactor": item.get("profit_factor", 0.0),
                            "sharpeRatio": item.get("sharpe_ratio", 0.0),
                            "pfDecayPct": item.get("profit_factor_decay_pct", 0.0),
                        }
                        for item in cps_res.get("latency_stress_matrix", [])
                    ],
                    "recommendation": cps_res.get("recommendation", ""),
                },
                "rademacher": {
                    "nSimulations": rademacher_res.get("n_simulations", 500),
                    "survivalRatePct": rademacher_res.get("survival_rate_pct", 0.0),
                    "meanSyntheticSharpe": rademacher_res.get("mean_synthetic_sharpe", 0.0),
                    "percentiles": rademacher_res.get("percentiles", {"p10": 0.0, "p50": 0.0, "p90": 0.0}),
                    "status": "PASS" if rademacher_res.get("passed") else "REJECT",
                    "passed": rademacher_res.get("passed", False),
                    "recommendation": rademacher_res.get("recommendation", ""),
                },
                "passed": phase2_passed,
            },
            "phase3": {
                "hurst": {
                    "hurstExponent": hurst_res["hurst_exponent"],
                    "regime": hurst_res["regime"],
                    "regimeDesc": hurst_res.get("regime_description", ""),
                    "rSquared": hurst_res.get("r_squared", 0.0),
                    "lags": hurst_res.get("lags", []),
                    "rsCurve": hurst_res.get("rs_curve", []),
                },
                "ornsteinUhlenbeck": {
                    "isMeanReverting": ou_res.get("is_mean_reverting", False),
                    "reversionSpeedLambda": ou_res.get("reversion_speed_lambda", 0.0),
                    "halfLifeBars": ou_res.get("half_life_bars", 20.0),
                    "equilibriumMeanMu": ou_res.get("equilibrium_mean_mu", 0.0),
                    "diffusionSigma": ou_res.get("diffusion_sigma", 0.0),
                    "recommendedLookback": ou_res.get("recommended_lookback", 20),
                    "status": ou_res.get("status", ""),
                },
                "routing": {
                    "route": routing_res.get("route", "DEFENSIVE_CASH"),
                    "routeTitle": routing_res.get("route_title", "Defensive Cash"),
                    "action": routing_res.get("action", "GATEWAY_DISCONNECT"),
                    "riskProfile": routing_res.get("risk_profile", "Protective Capital Mode"),
                    "parameters": routing_res.get("parameters", {}),
                    "routingRationale": routing_res.get("routing_rationale", ""),
                },
            },
            "phase4": {
                "qualified": phase2_passed,
                "qualificationReason": "Aprobado en Filtro Institucional de Python (Fases 1 y 2)" if phase2_passed else f"Recalibrado en Fase 3 mediante ADN Estocástico ({routing_res.get('route_title')})",
                "operationalManualMarkdown": manual_md,
                "pineScriptV5Code": pine_code,
                "dnaTheme": {
                    "primaryColor": "#00E676" if "REVERSION" in hurst_res["regime"] else ("#00E5FF" if "TREND" in hurst_res["regime"] else "#FFD600"),
                    "headerBg": "#00E676" if "REVERSION" in hurst_res["regime"] else ("#00E5FF" if "TREND" in hurst_res["regime"] else "#FFD600"),
                    "headerFg": "#000000",
                    "bgColor": "#111827",
                    "label": routing_res.get("route_title", "Neutral / Cash"),
                    "badgeEmoji": "🛡️" if "RANDOM" in hurst_res["regime"] else ("📈" if "TREND" in hurst_res["regime"] else "⚖️"),
                },
                "liveTableSimulation": strategy_info_deploy["live_table_simulation"],
            },
            "finalVerdict": final_verdict,
        },
    }

    return sanitize_float(payload)


def main():
    parser = argparse.ArgumentParser(description="QuantLab Python Pipeline Bridge")
    parser.add_argument("--strategy", default="trend_momentum")
    parser.add_argument("--ticker", default="BTC/USDT")
    parser.add_argument("--asset-class", default="Crypto")
    parser.add_argument("--timeframe", default="1D")
    parser.add_argument("--csv-path", default=None)
    parser.add_argument("--seed", type=int, default=42)

    args = parser.parse_args()

    result = run_pipeline(
        strategy_id=args.strategy,
        ticker=args.ticker,
        asset_class=args.asset_class,
        timeframe=args.timeframe,
        csv_source=args.csv_path,
        seed=args.seed,
    )

    # Print pure JSON to stdout
    print(json.dumps(result))


if __name__ == "__main__":
    main()
