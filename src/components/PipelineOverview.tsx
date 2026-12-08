/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React from 'react';
import {
  BatchTickerAuditRow,
  FullTorturePipelineResult,
  StrategyDataset
} from '../quant_engine/types';
import {
  ShieldAlert,
  ShieldCheck,
  ArrowRight,
  Cpu,
  FileCheck2,
  Layers
} from 'lucide-react';

interface PipelineOverviewProps {
  result: FullTorturePipelineResult;
  dataset: StrategyDataset;
  batchResults?: BatchTickerAuditRow[];
  batchErrors?: Array<{ ticker: string; error: string }>;
  onInspectBatchRow?: (row: BatchTickerAuditRow) => void;
  onNavigateTab: (tab: string) => void;
}

export const PipelineOverview: React.FC<PipelineOverviewProps> = ({
  result,
  dataset,
  batchResults = [],
  batchErrors = [],
  onInspectBatchRow,
  onNavigateTab
}) => {
  const phase1 = result?.phase1;
  const phase2 = result?.phase2;
  const phase3 = result?.phase3;
  const finalVerdict = result?.finalVerdict;

  const isApproved = finalVerdict === 'INSTITUTIONAL_ALPHA_APPROVED';
  const failsPhase1 = finalVerdict === 'FAILS_PHASE_1_RECALIBRATION_TRIGGERED';

  const rep = dataset?.integrityReport;
  const bars = dataset?.bars || [];
  const startUtc = rep?.startTimestamp ?? bars[0]?.timestamp ?? 'N/A';
  const endUtc = rep?.endTimestamp ?? bars[bars.length - 1]?.timestamp ?? 'N/A';
  const totalBars = rep?.rows ?? bars.length;
  const spanYears = rep?.spanYears ?? 0;
  const tfLabel = rep?.timeframeLabel ?? `${dataset?.timeframe || '1D'} - Cierre UTC`;
  const isFiveYearsPlus = spanYears >= 5.0;

  return (
    <div className="space-y-6">
      {/* Institutional Verdict Hero Banner + Ficha de Trazabilidad */}
      <div className={`p-6 rounded-xl border space-y-5 ${
        isApproved
          ? 'bg-emerald-950/20 border-emerald-800/40 text-emerald-200'
          : failsPhase1
          ? 'bg-rose-950/25 border-rose-800/40 text-rose-200'
          : 'bg-amber-950/20 border-amber-800/40 text-amber-200'
      }`}>
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              {isApproved ? (
                <ShieldCheck className="w-5 h-5 text-emerald-400" />
              ) : (
                <ShieldAlert className="w-5 h-5 text-rose-400" />
              )}
              <span className="text-xs font-semibold tracking-wider uppercase text-slate-400">
                Dictamen del Laboratorio de Tortura Estadística · {dataset?.ticker || 'N/A'}
              </span>
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-white">
              {isApproved && 'ALFA INSTITUCIONAL APROBADO: EDGE ROBUSTO Y VERIFICADO'}
              {finalVerdict === 'FAILS_PHASE_2_INSTITUTIONAL_FILTER' && 'RECHAZADO EN FILTRO AVANZADO: VULNERABILIDAD COMBINATORIA / BETA-DRIVEN'}
              {failsPhase1 && 'RECHAZADO EN FASE 1: FRAGILIDAD PARAMÉTRICA / SOBREAJUSTE DETECTADO'}
            </h2>
            <p className="text-sm text-slate-300 max-w-3xl leading-relaxed">
              {isApproved && 'La estrategia superó el test de ventanas deslizantes WFA (WFER >= 50%), la matriz de estabilidad paramétrica, el test del mono (p < 0.05), el CPCV con purging y la descomposición ANOVA. Puede desplegarse en producción institucional.'}
              {finalVerdict === 'FAILS_PHASE_2_INSTITUTIONAL_FILTER' && 'Superó los filtros de robustez inicial pero falló las pruebas institucionales de López de Prado (CPCV), la latencia CPS o la ortogonalidad respecto al Beta de mercado. Se ha disparado el protocolo de recalibración adaptativa en la Fase 3.'}
              {failsPhase1 && 'La estrategia exhibe sobreajuste severo o inadaptabilidad fuera de muestra (WFER < 50%, fragilidad ante variación ±5% o p >= 0.05). El flujo lineal se ha detenido de forma mandatoria y se ha activado la reingeniería estocástica en la Fase 3.'}
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5 shrink-0">
            <button
              onClick={() => onNavigateTab('phase3')}
              className="px-3.5 py-2 text-xs font-semibold tracking-wide text-slate-300 hover:text-white bg-slate-800 hover:bg-slate-700 rounded-lg border border-slate-700 transition-colors whitespace-nowrap cursor-pointer flex items-center justify-center gap-2"
            >
              <span>Ver ADN Fase 3</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => onNavigateTab('phase4')}
              className="px-4 py-2 text-xs font-bold tracking-wide text-white bg-cyan-600 hover:bg-cyan-500 rounded-lg shadow-sm transition-all whitespace-nowrap cursor-pointer flex items-center justify-center gap-2"
            >
              <span>Fase 4: Manual &amp; Pine Script</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* Ficha de Trazabilidad Obligatoria */}
        <div className="p-3.5 rounded-lg bg-[#090d16]/90 border border-slate-800/90 space-y-2">
          <div className="flex items-center gap-2 text-[11px] font-mono uppercase tracking-wider text-cyan-400 font-semibold">
            <FileCheck2 className="w-3.5 h-3.5" />
            <span>Ficha de Trazabilidad del Activo Auditado</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 font-mono text-xs">
            <div className="p-2.5 rounded bg-[#0f1626] border border-slate-800/80">
              <span className="text-[10px] text-slate-400 block">Ticker Exacto Evaluado</span>
              <span className="text-white font-bold">{dataset?.ticker || 'N/A'}</span>
              <span className="text-[10px] text-slate-500 block">{dataset?.assetClass || 'N/A'}</span>
            </div>
            <div className="p-2.5 rounded bg-[#0f1626] border border-slate-800/80">
              <span className="text-[10px] text-slate-400 block">Proveedor de Datos</span>
              <span className="text-cyan-300 font-semibold break-words">{dataset?.providerUsed || 'N/A'}</span>
              <span className="text-[10px] text-slate-500 block">
                Fricción: {(dataset?.commissionBps ?? 0).toFixed(1)} + {(dataset?.slippageBps ?? 0).toFixed(1)} bps
              </span>
            </div>
            <div className="p-2.5 rounded bg-[#0f1626] border border-slate-800/80">
              <span className="text-[10px] text-slate-400 block">Temporalidad de Velas</span>
              <span className="text-white font-semibold">{tfLabel}</span>
              <span className="text-[10px] text-slate-500 block">Ejecución causal shift(1)</span>
            </div>
            <div className="p-2.5 rounded bg-[#0f1626] border border-slate-800/80">
              <span className="text-[10px] text-slate-400 block">Rango UTC &amp; Velas (&gt;5 Años)</span>
              <span className="text-slate-200 font-semibold tabular-nums">
                {(startUtc || 'N/A').slice(0, 10)} → {(endUtc || 'N/A').slice(0, 10)}
              </span>
              <span className={`text-[10px] block font-semibold tabular-nums ${isFiveYearsPlus ? 'text-emerald-400' : 'text-rose-400'}`}>
                {totalBars.toLocaleString()} velas ({spanYears.toFixed(2)} años · {isFiveYearsPlus ? '> 5A VERIFICADO' : '< 5A INSUFICIENTE'})
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Independent Multi-Ticker Comparative Table */}
      {(batchResults.length > 0 || batchErrors.length > 0) && (
        <div className="p-5 rounded-xl border border-slate-800 bg-[#111827] space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
                <Layers className="w-4 h-4 text-emerald-400" />
                <span>Tabla Comparativa Independiente por Activo ({dataset.name})</span>
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Cada activo ejecutó de forma aislada el pipeline completo (Fases 1, 2 y 3) sin mezclar retornos ni métricas entre tickers.
              </p>
            </div>
          </div>

          {batchErrors.length > 0 && (
            <div className="p-3 rounded-lg bg-rose-950/30 border border-rose-800/50 text-xs font-mono text-rose-200 space-y-1">
              {batchErrors.map((err) => (
                <div key={err.ticker}>
                  [{err.ticker}] Error de ingesta: {err.error}
                </div>
              ))}
            </div>
          )}

          {batchResults.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs border-collapse">
                <thead>
                  <tr className="border-b border-slate-800 text-[11px] text-slate-400 uppercase">
                    <th className="py-2 pr-3">Ticker</th>
                    <th className="py-2 px-2">Proveedor</th>
                    <th className="py-2 px-2">Rango UTC / Velas</th>
                    <th className="py-2 px-2 text-right">Sharpe</th>
                    <th className="py-2 px-2 text-right">WFER</th>
                    <th className="py-2 px-2 text-center">Robustez</th>
                    <th className="py-2 px-2 text-right">Mono (p)</th>
                    <th className="py-2 px-2 text-right">CPCV +</th>
                    <th className="py-2 px-2 text-right">CPS +1V</th>
                    <th className="py-2 px-2 text-right">Hurst H</th>
                    <th className="py-2 px-2">Dictamen</th>
                    <th className="py-2 pl-2 text-right">Detalle</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {batchResults.map((row) => {
                    const isCurrent = row.ticker === dataset.ticker && row.timeframe === dataset.timeframe;
                    const rowApproved = row.finalVerdict === 'INSTITUTIONAL_ALPHA_APPROVED';
                    return (
                      <tr
                        key={`${row.ticker}-${row.timeframe}`}
                        className={isCurrent ? 'bg-cyan-950/25' : 'hover:bg-slate-900/50'}
                      >
                        <td className="py-2.5 pr-3 font-bold text-white whitespace-nowrap">
                          {row.ticker}
                          <span className="block text-[10px] font-normal text-slate-400">
                            {row.timeframe} - Cierre UTC
                          </span>
                        </td>
                        <td className="py-2.5 px-2 text-cyan-300 text-[11px]">
                          {row.providerUsed}
                        </td>
                        <td className="py-2.5 px-2 text-[11px] text-slate-300 whitespace-nowrap tabular-nums">
                          {(row?.startTimestamp || 'N/A').slice(0, 10)} → {(row?.endTimestamp || 'N/A').slice(0, 10)}
                          <span className={`block text-[10px] ${row?.isMinSpanValid ? 'text-emerald-400' : 'text-rose-400'}`}>
                            {(row?.rows ?? 0).toLocaleString()} velas ({(row?.spanYears ?? 0).toFixed(2)}A)
                          </span>
                        </td>
                        <td className={`py-2.5 px-2 text-right font-semibold tabular-nums ${(row?.sharpeNet ?? 0) > 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {(row?.sharpeNet ?? 0).toFixed(2)}
                        </td>
                        <td className={`py-2.5 px-2 text-right tabular-nums ${row?.wfaPassed ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {(row?.wferPct ?? 0).toFixed(1)}%
                        </td>
                        <td className={`py-2.5 px-2 text-center font-semibold ${row?.robustnessStatus === 'ROBUST' ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {row?.robustnessStatus || 'N/A'}
                        </td>
                        <td className={`py-2.5 px-2 text-right tabular-nums ${row?.monkeyPassed ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {(row?.monkeyPValue ?? 1).toFixed(4)}
                        </td>
                        <td className={`py-2.5 px-2 text-right tabular-nums ${row?.cpcvPassed ? 'text-emerald-400' : 'text-amber-400'}`}>
                          {(row?.cpcvPctPositive ?? 0).toFixed(0)}%
                        </td>
                        <td className={`py-2.5 px-2 text-right tabular-nums ${row?.cpsPassed ? 'text-emerald-400' : 'text-rose-400'}`}>
                          -{(row?.cpsOneBarDecayPct ?? 0).toFixed(1)}%
                        </td>
                        <td className="py-2.5 px-2 text-right text-cyan-300 tabular-nums">
                          {(row?.hurstExponent ?? 0.5).toFixed(3)}
                        </td>
                        <td className="py-2.5 px-2">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold whitespace-nowrap ${
                            rowApproved
                              ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                              : row.finalVerdict === 'FAILS_PHASE_2_INSTITUTIONAL_FILTER'
                              ? 'bg-amber-950 text-amber-300 border border-amber-800'
                              : 'bg-rose-950 text-rose-300 border border-rose-800'
                          }`}>
                            {rowApproved ? 'APROBADO' : row.finalVerdict === 'FAILS_PHASE_2_INSTITUTIONAL_FILTER' ? 'FILTRO FASE 2' : 'RECHAZADO F1'}
                          </span>
                        </td>
                        <td className="py-2.5 pl-2 text-right">
                          {onInspectBatchRow && (
                            <button
                              onClick={() => onInspectBatchRow(row)}
                              className="px-2.5 py-1 text-[11px] font-semibold text-white bg-slate-800 hover:bg-cyan-700 border border-slate-700 rounded transition-colors cursor-pointer"
                            >
                              Inspeccionar
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* 3 Sequential Phases Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Card 1: Fase 1 */}
        <div className={`p-5 rounded-xl border flex flex-col justify-between ${
          phase1?.passed
            ? 'bg-[#111827] border-slate-800'
            : 'bg-rose-950/15 border-rose-900/40'
        }`}>
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold tracking-wider text-cyan-400 uppercase">
                Fase 1
              </span>
              <span className={`text-xs font-semibold ${phase1?.passed ? 'text-emerald-400' : 'text-rose-400'}`}>
                {phase1?.passed ? 'SUPERADA' : 'RECHAZADA'}
              </span>
            </div>

            <h3 className="text-lg font-bold text-white">
              Robustez Inicial &amp; Backtesting Split
            </h3>

            <p className="text-xs text-slate-400 leading-relaxed">
              Separación purgada In-Sample / Out-of-Sample, ratio WFER de Robert Pardo, matriz de estabilidad paramétrica ±5% y 1,000 permutaciones del Test del Mono.
            </p>

            <div className="space-y-2 pt-2 border-t border-slate-800/80 font-mono text-xs">
              <div className="flex justify-between items-center py-1">
                <span className="text-slate-400">WFER (Walk-Forward Efficiency):</span>
                <span className={`font-semibold tabular-nums ${phase1?.wfa?.isAdaptable ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {((phase1?.wfa?.wfer ?? 0) * 100).toFixed(1)}% {phase1?.wfa?.isAdaptable ? '(≥ 50%)' : '(< 50% FAIL)'}
                </span>
              </div>
              <div className="flex justify-between items-center py-1">
                <span className="text-slate-400">Estabilidad ±5% (Zona Robusta):</span>
                <span className={`font-semibold ${phase1?.robustness?.isRobust ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {phase1?.robustness?.status || 'N/A'}
                </span>
              </div>
              <div className="flex justify-between items-center py-1">
                <span className="text-slate-400">Test del Mono (p-value White):</span>
                <span className={`font-semibold tabular-nums ${phase1?.monkeyTest?.alphaValidated ? 'text-emerald-400' : 'text-rose-400'}`}>
                  p = {(phase1?.monkeyTest?.pValueSharpe ?? 1).toFixed(4)} {phase1?.monkeyTest?.alphaValidated ? '(< 0.05)' : '(≥ 0.05)'}
                </span>
              </div>
              <div className="flex justify-between items-center py-1">
                <span className="text-slate-400">Tolerancia a Deslizamiento:</span>
                <span className="font-semibold text-slate-200 tabular-nums">
                  Break-even: {phase1?.stressDecay?.breakEvenSlippageBps ?? 'N/A'}
                </span>
              </div>
            </div>
          </div>

          <div className="pt-4 mt-4 border-t border-slate-800">
            <button
              onClick={() => onNavigateTab('phase1')}
              className="w-full py-2 px-3 text-xs font-semibold text-slate-300 hover:text-white bg-slate-800/60 hover:bg-slate-800 rounded-lg transition-colors flex items-center justify-center gap-1.5 cursor-pointer"
            >
              <span>Auditar Módulos Fase 1</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* Card 2: Fase 2 */}
        <div className={`p-5 rounded-xl border flex flex-col justify-between ${
          phase2?.passed
            ? 'bg-[#111827] border-slate-800'
            : 'bg-amber-950/15 border-amber-900/40'
        }`}>
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold tracking-wider text-cyan-400 uppercase">
                Fase 2
              </span>
              <span className={`text-xs font-semibold ${phase2?.passed ? 'text-emerald-400' : 'text-amber-400'}`}>
                {phase2?.passed ? 'SUPERADA' : 'FILTRADA'}
              </span>
            </div>

            <h3 className="text-lg font-bold text-white">
              Filtro Institucional Avanzado
            </h3>

            <p className="text-xs text-slate-400 leading-relaxed">
              Combinatorial Purged Cross-Validation (CPCV) con purging y embargo (López de Prado), ANOVA de regímenes (Alfa vs Beta), penalización por latencia CPS y bootstrap Rademacher.
            </p>

            <div className="space-y-2 pt-2 border-t border-slate-800/80 font-mono text-xs">
              <div className="flex justify-between items-center py-1">
                <span className="text-slate-400">CPCV (Trayectorias OOS +):</span>
                <span className={`font-semibold tabular-nums ${phase2?.cpcv?.cpcvPassed ? 'text-emerald-400' : 'text-amber-400'}`}>
                  {(phase2?.cpcv?.pctPositivePaths ?? 0).toFixed(1)}% {phase2?.cpcv?.cpcvPassed ? '(≥ 75%)' : '(< 75% FAIL)'}
                </span>
              </div>
              <div className="flex justify-between items-center py-1">
                <span className="text-slate-400">ANOVA Regímenes (Beta Mercado):</span>
                <span className={`font-semibold tabular-nums ${phase2?.regimeAnova?.isAlphaPure ? 'text-emerald-400' : 'text-amber-400'}`}>
                  Beta = {(phase2?.regimeAnova?.marketBeta ?? 0).toFixed(2)} {phase2?.regimeAnova?.isAlphaPure ? '(Puro)' : '(Beta-driven)'}
                </span>
              </div>
              <div className="flex justify-between items-center py-1">
                <span className="text-slate-400">Métrica CPS (Caída Lag 1-Vela):</span>
                <span className={`font-semibold tabular-nums ${phase2?.latencyCps?.cpsPassed ? 'text-emerald-400' : 'text-amber-400'}`}>
                  -{(phase2?.latencyCps?.oneBarDecayPct ?? 0).toFixed(1)}% {phase2?.latencyCps?.cpsPassed ? '(≤ 25%)' : '(> 25% FRÁGIL)'}
                </span>
              </div>
              <div className="flex justify-between items-center py-1">
                <span className="text-slate-400">Bootstrap Rademacher (Inversión):</span>
                <span className={`font-semibold tabular-nums ${phase2?.rademacher?.passed ? 'text-emerald-400' : 'text-amber-400'}`}>
                  {(phase2?.rademacher?.survivalRatePct ?? 0).toFixed(1)}% Supervivencia
                </span>
              </div>
            </div>
          </div>

          <div className="pt-4 mt-4 border-t border-slate-800">
            <button
              onClick={() => onNavigateTab('phase2')}
              className="w-full py-2 px-3 text-xs font-semibold text-slate-300 hover:text-white bg-slate-800/60 hover:bg-slate-800 rounded-lg transition-colors flex items-center justify-center gap-1.5 cursor-pointer"
            >
              <span>Auditar Módulos Fase 2</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* Card 3: Fase 3 */}
        <div className="p-5 rounded-xl border bg-[#111827] border-cyan-900/40 flex flex-col justify-between">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold tracking-wider text-cyan-400 uppercase">
                Fase 3
              </span>
              <span className="text-xs font-semibold text-cyan-400">
                ACTIVA
              </span>
            </div>

            <h3 className="text-lg font-bold text-white">
              Motor Adaptativo &amp; ADN Estocástico
            </h3>

            <p className="text-xs text-slate-400 leading-relaxed">
              Mapeo de microestructura fractal mediante Exponente de Hurst (H) y velocidad de reversión de Ornstein-Uhlenbeck (λ) para enrutar hacia la estrategia óptima.
            </p>

            <div className="space-y-2 pt-2 border-t border-slate-800/80 font-mono text-xs">
              <div className="flex justify-between items-center py-1">
                <span className="text-slate-400">Exponente de Hurst (H):</span>
                <span className="font-semibold text-cyan-400 tabular-nums">
                  H = {(phase3?.hurst?.hurstExponent ?? 0.5).toFixed(3)}
                </span>
              </div>
              <div className="flex justify-between items-center py-1">
                <span className="text-slate-400">Diagnóstico Fractal:</span>
                <span className="font-semibold text-slate-200">
                  {phase3?.hurst?.regime === 'PERSISTENT_TREND' && 'Tendencial Persistente'}
                  {phase3?.hurst?.regime === 'ANTI_PERSISTENT_MEAN_REVERTING' && 'Anti-persistente (Reversión)'}
                  {phase3?.hurst?.regime === 'RANDOM_WALK_WHITE_NOISE' && 'Caminar Aleatorio (Ruido)'}
                  {!phase3?.hurst?.regime && 'Sin Diagnóstico'}
                </span>
              </div>
              <div className="flex justify-between items-center py-1">
                <span className="text-slate-400">Vida Media Ornstein-Uhlenbeck:</span>
                <span className="font-semibold text-slate-200 tabular-nums">
                  {(phase3?.ornsteinUhlenbeck?.halfLifeBars ?? 0).toFixed(1)} barras
                </span>
              </div>
              <div className="flex justify-between items-center py-1">
                <span className="text-slate-400">Enrutamiento Asignado:</span>
                <span className="font-semibold text-cyan-300 truncate max-w-[170px]" title={phase3?.routing?.routeTitle || 'N/A'}>
                  {phase3?.routing?.routeTitle || 'N/A'}
                </span>
              </div>
            </div>
          </div>

          <div className="pt-4 mt-4 border-t border-slate-800">
            <button
              onClick={() => onNavigateTab('phase3')}
              className="w-full py-2 px-3 text-xs font-semibold text-cyan-400 hover:text-white bg-cyan-950/40 hover:bg-cyan-900/60 border border-cyan-800/40 rounded-lg transition-colors flex items-center justify-center gap-1.5 cursor-pointer"
            >
              <span>Ver Matriz de Recalibración</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* Card 4: Fase 4 Despliegue Sistemático & TradingView */}
      <div className={`p-5 rounded-xl border flex flex-col md:flex-row md:items-center justify-between gap-4 ${
        result?.phase4?.qualified
          ? 'bg-gradient-to-r from-[#0d1726] to-[#0a1f2e] border-cyan-800/60'
          : 'bg-[#111827] border-slate-800'
      }`}>
        <div className="space-y-1.5 max-w-3xl">
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold tracking-wider text-cyan-400 uppercase">
              Fase 4: Despliegue Sistemático &amp; TradingView Pine Script v5
            </span>
            <span className={`text-[11px] font-mono px-2 py-0.5 rounded font-bold ${
              result?.phase4?.qualified
                ? 'bg-emerald-950/80 text-emerald-300 border border-emerald-800'
                : 'bg-slate-800 text-slate-400'
            }`}>
              {result?.phase4?.qualified ? 'PAQUETE GENERADO Y CERTIFICADO' : 'BLOQUEADO'}
            </span>
          </div>
          <h3 className="text-base font-bold text-white">
            Manual Operativo Markdown + Código TradingView v5 con Dashboard Renderizado
          </h3>
          <p className="text-xs text-slate-300 leading-relaxed">
            {result?.phase4?.qualified
              ? 'La estrategia cuenta con su Manual Sistemático completo (Checklist binario de entrada/salida, microestructura DMA y control de drawdown Grossman & Zhou) y su script Pine v5 compilable sin repintado con panel `table.new` adaptado a su ADN estocástico.'
              : 'El despliegue está bloqueado debido a fragilidad paramétrica. Revisa la Fase 3 para activar la estrategia recalibrada adaptada a la memoria fractal del activo.'
            }
          </p>
        </div>

        <div className="shrink-0">
          <button
            onClick={() => onNavigateTab('phase4')}
            className="w-full sm:w-auto px-5 py-2.5 text-xs font-bold tracking-wide text-white bg-cyan-600 hover:bg-cyan-500 rounded-lg shadow-sm transition-all whitespace-nowrap cursor-pointer flex items-center justify-center gap-2"
          >
            <span>Abrir Módulo de Despliegue</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Forensic Audit Insights */}
      <div className="p-5 rounded-xl border border-slate-800 bg-[#0d1322] space-y-3">
        <h3 className="text-sm font-semibold tracking-wide text-white uppercase flex items-center gap-2">
          <Cpu className="w-4 h-4 text-cyan-400" />
          <span>Veredicto Cuantitativo y Reglas Anti-Overfitting</span>
        </h3>
        <p className="text-xs text-slate-300 leading-relaxed">
          Este sistema rechaza por diseño el trading discrecional y la optimización ciega por fuerza bruta. Toda estrategia sometida a este laboratorio debe demostrar invarianza temporal, tolerancia a fricciones asintóticas y superioridad estadística sobre 1,000 monos aleatorios antes de recibir asignación de capital institucional.
        </p>
      </div>
    </div>
  );
};
