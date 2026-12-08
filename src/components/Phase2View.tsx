/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState } from 'react';
import {
  CPCVResult,
  RegimeAnovaResult,
  CPSResult,
  RademacherBootstrapResult
} from '../quant_engine/types';
import {
  Layers,
  GitBranch,
  Clock,
  Sparkles,
  CheckCircle2,
  XCircle,
  AlertTriangle
} from 'lucide-react';

interface Phase2ViewProps {
  cpcv: CPCVResult;
  regimeAnova: RegimeAnovaResult;
  latencyCps: CPSResult;
  rademacher: RademacherBootstrapResult;
}

export const Phase2View: React.FC<Phase2ViewProps> = ({
  cpcv,
  regimeAnova,
  latencyCps,
  rademacher
}) => {
  const [activeTab, setActiveTab] = useState<'cpcv' | 'anova' | 'cps' | 'rademacher'>('cpcv');

  return (
    <div className="space-y-6">
      {/* Sub-module Switcher Bar */}
      <div className="flex flex-wrap items-center gap-1 p-1 bg-[#111827] rounded-lg border border-slate-800">
        <button
          onClick={() => setActiveTab('cpcv')}
          className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
            activeTab === 'cpcv' ? 'bg-cyan-950 text-cyan-300 border border-cyan-800/60' : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          CPCV (Purging &amp; Embargo)
        </button>
        <button
          onClick={() => setActiveTab('anova')}
          className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
            activeTab === 'anova' ? 'bg-cyan-950 text-cyan-300 border border-cyan-800/60' : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          ANOVA de Regímenes (Alfa vs Beta)
        </button>
        <button
          onClick={() => setActiveTab('cps')}
          className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
            activeTab === 'cps' ? 'bg-cyan-950 text-cyan-300 border border-cyan-800/60' : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          Métrica CPS (Latencia de Órdenes)
        </button>
        <button
          onClick={() => setActiveTab('rademacher')}
          className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
            activeTab === 'rademacher' ? 'bg-cyan-950 text-cyan-300 border border-cyan-800/60' : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          Bootstrap de Residuos Inversos
        </button>
      </div>

      {/* SUBMODULE 1: CPCV */}
      {activeTab === 'cpcv' && (
        <div className="space-y-6">
          <div className="p-5 rounded-xl bg-[#111827] border border-slate-800 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <GitBranch className="w-4 h-4 text-cyan-400" />
                  <span>Combinatorial Purged Cross-Validation (CPCV)</span>
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Marcos López de Prado (AFML Caps. 7 &amp; 12): Partición combinatoria N=6 eligen k=2 bloques de prueba con Purging y Embargo del 1%.
                </p>
              </div>

              <div className={`px-4 py-2 rounded-lg border font-mono text-xs ${
                cpcv.cpcvPassed
                  ? 'bg-emerald-950/40 border-emerald-800/50 text-emerald-300'
                  : 'bg-rose-950/40 border-rose-800/50 text-rose-300'
              }`}>
                <div className="text-[10px] uppercase font-semibold text-slate-400">
                  Trayectorias OOS Positivas
                </div>
                <div className="text-lg font-bold tabular-nums">
                  {cpcv.pctPositivePaths.toFixed(1)}%
                  <span className="text-xs font-normal ml-1">
                    {cpcv.cpcvPassed ? '(≥ 75% PASS)' : '(< 75% FAIL)'}
                  </span>
                </div>
              </div>
            </div>

            {/* Metrics Row */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 font-mono text-xs">
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Total Trayectorias:</span>
                <div className="text-sm font-semibold text-white tabular-nums">
                  {cpcv.totalPaths} combinaciones
                </div>
              </div>
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Sharpe OOS Promedio:</span>
                <div className={`text-sm font-bold tabular-nums ${cpcv.meanSharpe > 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {cpcv.meanSharpe.toFixed(2)}
                </div>
              </div>
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Dispersión (Std Sharpe):</span>
                <div className="text-sm font-semibold text-slate-300 tabular-nums">
                  {cpcv.stdSharpe.toFixed(2)}
                </div>
              </div>
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Rango de Sharpe OOS:</span>
                <div className="text-sm font-semibold text-slate-300 tabular-nums">
                  [{cpcv.minSharpe.toFixed(2)} : {cpcv.maxSharpe.toFixed(2)}]
                </div>
              </div>
            </div>

            {/* Paths Table */}
            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2.5 px-3">Combinación</th>
                    <th className="py-2.5 px-3">Bloques Test</th>
                    <th className="py-2.5 px-3 text-right">Sharpe Test (OOS)</th>
                    <th className="py-2.5 px-3 text-right">Sharpe Train (IS)</th>
                    <th className="py-2.5 px-3 text-right">Muestras Purgadas/Embargo</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {cpcv.paths.map((p) => (
                    <tr key={p.combinationId} className="hover:bg-slate-800/30 transition-colors">
                      <td className="py-2 px-3 text-slate-300 font-semibold">
                        Trayectoria #{p.combinationId}
                      </td>
                      <td className="py-2 px-3 text-cyan-400">
                        Bloques [{p.testBlocks.join(', ')}]
                      </td>
                      <td className={`py-2 px-3 text-right font-semibold tabular-nums ${
                        p.testSharpe > 0 ? 'text-emerald-400' : 'text-rose-400'
                      }`}>
                        {p.testSharpe.toFixed(2)}
                      </td>
                      <td className="py-2 px-3 text-right text-slate-400 tabular-nums">
                        {p.trainSharpe.toFixed(2)}
                      </td>
                      <td className="py-2 px-3 text-right text-slate-500 tabular-nums">
                        {p.purgedSamples} barras
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <p className="text-xs text-slate-400 leading-relaxed pt-2 border-t border-slate-800">
              <span className="font-semibold text-slate-300">Fundamentación López de Prado: </span>
              {cpcv.recommendation}
            </p>
          </div>
        </div>
      )}

      {/* SUBMODULE 2: REGIME ANOVA */}
      {activeTab === 'anova' && (
        <div className="space-y-6">
          <div className="p-5 rounded-xl bg-[#111827] border border-slate-800 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <Layers className="w-4 h-4 text-cyan-400" />
                  <span>ANOVA de Regímenes: Descomposición Alfa vs Beta de Mercado</span>
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Análisis de varianza multifactorial para verificar si el retorno proviene de Alfa puro ortogonal o de indexación al Beta general.
                </p>
              </div>

              <div className={`px-4 py-2 rounded-lg border font-mono text-xs ${
                regimeAnova.isAlphaPure
                  ? 'bg-emerald-950/40 border-emerald-800/50 text-emerald-300'
                  : 'bg-amber-950/40 border-amber-800/50 text-amber-300'
              }`}>
                <div className="text-[10px] uppercase font-semibold text-slate-400">
                  Diagnóstico de Origen
                </div>
                <div className="text-base font-bold">
                  {regimeAnova.isAlphaPure ? 'ALFA PURO ORTOGONAL' : 'BETA-DRIVEN DEPENDENCY'}
                </div>
              </div>
            </div>

            {/* Regression Decomposition Stats */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 font-mono text-xs">
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Beta de Mercado (β):</span>
                <div className={`text-sm font-bold tabular-nums ${
                  Math.abs(regimeAnova.marketBeta) < 0.65 ? 'text-emerald-400' : 'text-amber-400'
                }`}>
                  β = {regimeAnova.marketBeta.toFixed(2)}
                </div>
              </div>
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Alfa Anualizado Puro (α):</span>
                <div className="text-sm font-bold text-cyan-400 tabular-nums">
                  α = {(regimeAnova.annualizedAlpha * 100).toFixed(1)}%
                </div>
              </div>
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Estadístico F de ANOVA:</span>
                <div className="text-sm font-semibold text-white tabular-nums">
                  F = {regimeAnova.fStatistic.toFixed(2)}
                </div>
              </div>
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Tamaño del Efecto (η²):</span>
                <div className="text-sm font-semibold text-slate-300 tabular-nums">
                  η² = {regimeAnova.etaSquared.toFixed(3)}
                </div>
              </div>
            </div>

            {/* 4 Regimes Quadrant Table */}
            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2.5 px-3">Cuadrante de Régimen</th>
                    <th className="py-2.5 px-3">Observaciones</th>
                    <th className="py-2.5 px-3 text-right">Retorno Diario Medio</th>
                    <th className="py-2.5 px-3 text-right">Retorno Anualizado</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {regimeAnova.groups.map((g) => (
                    <tr key={g.name} className="hover:bg-slate-800/30 transition-colors">
                      <td className="py-2.5 px-3 font-semibold text-white">
                        {g.label}
                      </td>
                      <td className="py-2.5 px-3 text-slate-400 tabular-nums">
                        {g.count} barras
                      </td>
                      <td className={`py-2.5 px-3 text-right font-semibold tabular-nums ${
                        g.meanDailyRet >= 0 ? 'text-slate-200' : 'text-rose-400'
                      }`}>
                        {(g.meanDailyRet * 100).toFixed(3)}%
                      </td>
                      <td className={`py-2.5 px-3 text-right font-bold tabular-nums ${
                        g.annualizedRet >= 0 ? 'text-emerald-400' : 'text-rose-400'
                      }`}>
                        {(g.annualizedRet * 100).toFixed(1)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <p className="text-xs text-slate-400 leading-relaxed pt-2 border-t border-slate-800">
              <span className="font-semibold text-slate-300">Fundamentación Bailey &amp; López de Prado (2012): </span>
              {regimeAnova.recommendation}
            </p>
          </div>
        </div>
      )}

      {/* SUBMODULE 3: CPS LATENCY DEGRADATION */}
      {activeTab === 'cps' && (
        <div className="space-y-6">
          <div className="p-5 rounded-xl bg-[#111827] border border-slate-800 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <Clock className="w-4 h-4 text-cyan-400" />
                  <span>Métrica CPS: Penalización por Latencia y Desgaste de Ejecución</span>
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Barry Johnson (2010): Retraso estocástico de 1, 2 y 3 velas simulando colas en el broker o DMA. Si el retraso de 1 vela reduce el Profit Factor en &gt; 25%, el Edge es frágil.
                </p>
              </div>

              <div className={`px-4 py-2 rounded-lg border font-mono text-xs ${
                latencyCps.cpsPassed
                  ? 'bg-emerald-950/40 border-emerald-800/50 text-emerald-300'
                  : 'bg-rose-950/40 border-rose-800/50 text-rose-300'
              }`}>
                <div className="text-[10px] uppercase font-semibold text-slate-400">
                  Degradación Lag 1-Vela
                </div>
                <div className="text-lg font-bold tabular-nums">
                  -{latencyCps.oneBarDecayPct.toFixed(1)}%
                  <span className="text-xs font-normal ml-1">
                    {latencyCps.cpsPassed ? '(≤ 25% PASS)' : '(> 25% FAIL)'}
                  </span>
                </div>
              </div>
            </div>

            {/* Delay Table */}
            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2.5 px-3">Retardo de Ejecución</th>
                    <th className="py-2.5 px-3 text-right">Profit Factor</th>
                    <th className="py-2.5 px-3 text-right">Sharpe Ratio</th>
                    <th className="py-2.5 px-3 text-right">Caída de Profit Factor</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {latencyCps.evaluations.map((ev) => (
                    <tr key={ev.barDelay} className="hover:bg-slate-800/30 transition-colors">
                      <td className="py-2.5 px-3 font-semibold text-white">
                        {ev.barDelay === 0 ? 'Base real shift(1) (Open t+1)' : `Latencia adicional +${ev.barDelay} vela(s)`}
                      </td>
                      <td className="py-2.5 px-3 text-right text-slate-200 tabular-nums">
                        {ev.profitFactor.toFixed(2)}
                      </td>
                      <td className="py-2.5 px-3 text-right font-semibold text-cyan-400 tabular-nums">
                        {ev.sharpeRatio.toFixed(2)}
                      </td>
                      <td className={`py-2.5 px-3 text-right font-bold tabular-nums ${
                        ev.pfDecayPct > 25.0 ? 'text-rose-400' : 'text-slate-300'
                      }`}>
                        {ev.pfDecayPct === 0 ? '0.0%' : `-${ev.pfDecayPct.toFixed(1)}%`}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <p className="text-xs text-slate-400 leading-relaxed pt-2 border-t border-slate-800">
              <span className="font-semibold text-slate-300">Fundamentación Barry Johnson: </span>
              {latencyCps.recommendation}
            </p>
          </div>
        </div>
      )}

      {/* SUBMODULE 4: RADEMACHER RESIDUAL BOOTSTRAP */}
      {activeTab === 'rademacher' && (
        <div className="space-y-6">
          <div className="p-5 rounded-xl bg-[#111827] border border-slate-800 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-cyan-400" />
                  <span>Bootstrap de Residuos Inversos (Vectores Rademacher)</span>
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Descomposición de la serie en Tendencia + Residuos. Multiplicación del ruido residual por signos Rademacher (ε ∈ &#123;-1, +1&#125;).
                </p>
              </div>

              <div className={`px-4 py-2 rounded-lg border font-mono text-xs ${
                rademacher.passed
                  ? 'bg-emerald-950/40 border-emerald-800/50 text-emerald-300'
                  : 'bg-rose-950/40 border-rose-800/50 text-rose-300'
              }`}>
                <div className="text-[10px] uppercase font-semibold text-slate-400">
                  Tasa de Supervivencia
                </div>
                <div className="text-lg font-bold tabular-nums">
                  {rademacher.survivalRatePct.toFixed(1)}%
                  <span className="text-xs font-normal ml-1">
                    {rademacher.passed ? '(≥ 70% PASS)' : '(< 70% FAIL)'}
                  </span>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 font-mono text-xs">
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Simulaciones Sintéticas:</span>
                <div className="text-sm font-semibold text-white tabular-nums">
                  {rademacher.nSimulations} rutas
                </div>
              </div>
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Sharpe Sintético Medio:</span>
                <div className={`text-sm font-bold tabular-nums ${rademacher.meanSyntheticSharpe > 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {rademacher.meanSyntheticSharpe.toFixed(2)}
                </div>
              </div>
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Percentil 10 (Cola Ruido):</span>
                <div className="text-sm font-semibold text-slate-300 tabular-nums">
                  {(rademacher?.percentiles?.p10 ?? 0).toFixed(2)}
                </div>
              </div>
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Percentil 90:</span>
                <div className="text-sm font-semibold text-slate-300 tabular-nums">
                  {(rademacher?.percentiles?.p90 ?? 0).toFixed(2)}
                </div>
              </div>
            </div>

            <p className="text-xs text-slate-400 leading-relaxed pt-2 border-t border-slate-800">
              <span className="font-semibold text-slate-300">Criterio Institucional: </span>
              {rademacher.recommendation}
            </p>
          </div>
        </div>
      )}
    </div>
  );
};
