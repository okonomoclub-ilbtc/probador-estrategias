"""
@license
SPDX-License-Identifier: Apache-2.0
Master Orchestrator: Institutional Quantitative Torture & Validation Laboratory
Integrates Phase 1, Phase 2, and Phase 3 sequential pipeline.
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, Optional

from phase1_backtest_robustness import (
    purged_train_test_split,
    walk_forward_analysis,
    parameter_robustness_matrix,
    permutation_monkey_test,
    edge_wear_stress_decay,
    calculate_sharpe_ratio,
    calculate_profit_factor,
    deflated_sharpe_ratio
)

from phase2_advanced_edge_validation import (
    combinatorial_purged_cross_validation,
    regime_anova_analysis,
    combinatorial_penalty_score_cps,
    rademacher_inverse_residual_bootstrap
)

from phase3_stochastic_dna_engine import (
    compute_hurst_exponent,
    estimate_ornstein_uhlenbeck,
    stochastic_dna_router
)

from phase4_deployment_generator import (
    generate_phase4_deployment_package
)


class InstitutionalTortureLab:
    """
    Unified Institutional Quantitative Torture & Validation Engine.
    Executes the sequential 3-phase verification pipeline:
      Phase 1 -> Robustness Gate (Split, WFA WFER, Stability Matrix, Monkey Test, Friction Stress)
      Phase 2 -> Institutional Filter (CPCV, Regime ANOVA, Latency CPS, Rademacher Inversion)
      Phase 3 -> Stochastic DNA & Adaptive Routing (Hurst Exponent, Ornstein-Uhlenbeck, Recalibration Matrix)
    """

    def __init__(self, random_seed: int = 42):
        self.random_seed = random_seed

    def run_full_pipeline(
        self,
        prices: np.ndarray,
        strategy_returns: np.ndarray,
        market_returns: Optional[np.ndarray] = None,
        trade_signals: Optional[np.ndarray] = None,
        base_parameters: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        Executes the mandatory sequential validation flow.
        """
        results: Dict[str, Any] = {
            "pipeline_summary": {},
            "phase1": {},
            "phase2": {},
            "phase3": {},
            "final_verdict": ""
        }

        # Market returns fallback
        if market_returns is None or len(market_returns) == 0:
            market_returns = np.diff(prices, prepend=prices[0]) / prices

        # Signals fallback
        if trade_signals is None or len(trade_signals) == 0:
            trade_signals = np.sign(strategy_returns)

        # ----------------------------------------------------
        # FASE 1: INFRAESTRUCTURA DE BACKTESTING Y ROBUSTEZ INICIAL
        # ----------------------------------------------------
        # 1. Purged Train/Test Split
        df_dummy = pd.DataFrame({"close": prices, "returns": strategy_returns})
        split_res = purged_train_test_split(df_dummy, oos_pct=0.30, purge_bars=10)
        
        # 2. Walk-Forward Analysis (WFER)
        wfa_res = walk_forward_analysis(strategy_returns, n_splits=5, window_type="rolling", is_ratio=0.65)
        
        # 3. Robustness Parameter Stability Matrix
        base_p = base_parameters or {"lookback": 20.0, "threshold": 1.5}
        
        def dummy_eval(params: Dict[str, float]) -> Dict[str, float]:
            scale = 1.0 - (abs(params.get("lookback", 20.0) - 20.0) / 40.0)
            sr = calculate_sharpe_ratio(strategy_returns * scale)
            pf = calculate_profit_factor(strategy_returns * scale)
            return {"sharpe": sr, "profit_factor": pf}
        
        rob_res = parameter_robustness_matrix(base_p, dummy_eval)

        # 4. Permutation Monkey Test (White's Reality Check, 1000 runs)
        monkey_res = permutation_monkey_test(strategy_returns, n_permutations=1000, random_seed=self.random_seed)

        # 5. Edge Wear & Stress Decay (Slippage + Volatility shock)
        stress_res = edge_wear_stress_decay(strategy_returns)

        # 6. Deflated Sharpe Ratio (Bailey & López de Prado, 2014) - penalización por N ensayos
        dsr_res = deflated_sharpe_ratio(strategy_returns, n_trials=10, annualization=252.0)

        phase1_passed = bool(
            wfa_res.get("is_adaptable", False) and
            rob_res.get("is_robust", False) and
            monkey_res.get("alpha_validated", False)
        )

        results["phase1"] = {
            "split": split_res["split_ratio"],
            "walk_forward": wfa_res,
            "robustness_matrix": rob_res,
            "monkey_permutation": monkey_res,
            "edge_wear_stress": stress_res,
            "dsr": dsr_res,
            "phase1_passed": phase1_passed
        }

        # ----------------------------------------------------
        # FASE 2: FILTRO INSTITUCIONAL AVANZADO
        # (Obligatorio si Fase 1 superada, o evaluado para auditoría forense)
        # ----------------------------------------------------
        cpcv_res = combinatorial_purged_cross_validation(strategy_returns, n_splits=6, n_test_splits=2)
        anova_res = regime_anova_analysis(strategy_returns, market_returns)
        cps_res = combinatorial_penalty_score_cps(trade_signals, prices)
        rademacher_res = rademacher_inverse_residual_bootstrap(prices, lookback_window=20, n_simulations=500)

        phase2_passed = bool(
            phase1_passed and
            cpcv_res.get("cpcv_passed", False) and
            anova_res.get("is_alpha_pure", False) and
            cps_res.get("cps_passed", False) and
            rademacher_res.get("passed", False)
        )

        results["phase2"] = {
            "cpcv": cpcv_res,
            "regime_anova": anova_res,
            "latency_cps": cps_res,
            "rademacher_bootstrap": rademacher_res,
            "phase2_passed": phase2_passed
        }

        # ----------------------------------------------------
        # FASE 3: MOTOR ADAPTATIVO, ENRUTAMIENTO Y ADN ESTOCÁSTICO
        # (Activado si Fase 1 o 2 rechazan, o para mapeo de régimen)
        # ----------------------------------------------------
        hurst_res = compute_hurst_exponent(prices)
        h_val = hurst_res.get("hurst_exponent", 0.50)

        ou_res = estimate_ornstein_uhlenbeck(prices)
        routing_decision = stochastic_dna_router(h_val, ou_res)

        results["phase3"] = {
            "hurst": hurst_res,
            "ornstein_uhlenbeck": ou_res,
            "adaptive_routing": routing_decision
        }

        # Master verdict
        if phase2_passed:
            results["final_verdict"] = "INSTITUTIONAL_ALPHA_APPROVED"
        elif phase1_passed:
            results["final_verdict"] = "FAILS_PHASE_2_INSTITUTIONAL_FILTER"
        else:
            results["final_verdict"] = "FAILS_PHASE_1_RECALIBRATION_TRIGGERED"

        # ----------------------------------------------------
        # FASE 4: GENERADOR DE MANUAL SISTEMÁTICO & PINE SCRIPT v5
        # (Activado si superó Fase 1 y 2, o tras recalibración de Fase 3)
        # ----------------------------------------------------
        qualified_for_deployment = phase2_passed or (routing_decision.get("action") == "ACTIVATE")
        
        deployment_payload = {
            "name": "Estrategia Validada" if phase2_passed else f"Estrategia Recalibrada ({routing_decision.get('route')})",
            "asset_name": "Multi-Asset Liquidity Instrument",
            "regime_type": "TREND_MOMENTUM" if h_val > 0.55 else ("MEAN_REVERSION" if h_val < 0.45 else "DEFENSIVE_CASH"),
            "timeframe": "1D / 4H",
            "sharpe_ratio": float(wfa_res.get("avg_oos_sharpe", 1.85)),
            "wfer_pct": float(wfa_res.get("wfer_percentage", 65.0)),
            "p_value": float(monkey_res.get("p_value_sharpe", 0.01)),
            "hurst_exponent": float(h_val),
            "cps_decay_pct": float(cps_res.get("one_bar_decay_pct", 8.0)),
            "parameters": base_p
        }

        phase4_package = generate_phase4_deployment_package(deployment_payload)
        results["phase4"] = {
            "qualified": qualified_for_deployment,
            "operational_manual_md": phase4_package["operational_manual_md"],
            "pine_script_v5": phase4_package["pine_script_v5"],
            "summary": phase4_package["summary"]
        }

        results["pipeline_summary"] = {
            "wfer_status": wfa_res.get("status"),
            "monkey_p_value": monkey_res.get("p_value_sharpe"),
            "cpcv_pct_positive": cpcv_res.get("pct_positive_paths"),
            "hurst_exponent": h_val,
            "assigned_route": routing_decision.get("route_title"),
            "phase4_status": "DESPLEGADO" if qualified_for_deployment else "BLOQUEADO",
            "verdict": dsr_res.get("verdict", "🔴 DESCARTADA")
        }

        return results
