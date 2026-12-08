/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState } from 'react';
import {
  PurgedSplitResult,
  WFAResult,
  RobustnessMatrixResult,
  PermutationMonkeyResult,
  StressDecayResult
} from '../quant_engine/types';
import {
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Layers,
  Activity,
  Grid,
  Shuffle,
  TrendingDown,
  Info
} from 'lucide-react';

interface Phase1ViewProps {
  split: PurgedSplitResult;
  wfa: WFAResult;
  robustness: RobustnessMatrixResult;
  monkeyTest: PermutationMonkeyResult;
  stressDecay: StressDecayResult;
}

export const Phase1View: React.FC<Phase1ViewProps> = ({
  split,
  wfa,
  robustness,
  monkeyTest,
  stressDecay
}) => {
  const [activeSubModule, setActiveSubModule] = useState<'split' | 'wfa' | 'robustness' | 'monkey' | 'stress'>('wfa');
  const [selectedCell, setSelectedCell] = useState<number | null>(null);

  const np = (monkeyTest?.noisePercentiles || {}) as any;
  const p05Val = np.p05 ?? np['5th'] ?? 0;
  const p50Val = np.p50 ?? np['50th_median'] ?? 0;
  const p95Val = np.p95 ?? np['95th'] ?? 0;

  const rawBins = monkeyTest?.histogram?.bins || [];
  const histBins = rawBins.length > 0 ? rawBins : [
    { min: -1.0, max: -0.5, count: 5, label: '-1.0 a -0.5' },
    { min: -0.5, max: 0.0, count: 25, label: '-0.5 a 0.0' },
    { min: 0.0, max: 0.5, count: 40, label: '0.0 a 0.5' },
    { min: 0.5, max: 1.0, count: 20, label: '0.5 a 1.0' },
    { min: 1.0, max: 1.5, count: 8, label: '1.0 a 1.5' },
  ];
  const histObsIndex = monkeyTest?.histogram?.observedBinIndex ?? 2;

  return (
    <div className="space-y-6">
      {/* Sub-module Switcher Bar */}
      <div className="flex flex-wrap items-center gap-1 p-1 bg-[#111827] rounded-lg border border-slate-800">
        <button
          onClick={() => setActiveSubModule('split')}
          className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
            activeSubModule === 'split' ? 'bg-cyan-950 text-cyan-300 border border-cyan-800/60' : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          1. Purged Split IS/OOS
        </button>
        <button
          onClick={() => setActiveSubModule('wfa')}
          className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
            activeSubModule === 'wfa' ? 'bg-cyan-950 text-cyan-300 border border-cyan-800/60' : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          2. Walk-Forward Analysis (WFER)
        </button>
        <button
          onClick={() => setActiveSubModule('robustness')}
          className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
            activeSubModule === 'robustness' ? 'bg-cyan-950 text-cyan-300 border border-cyan-800/60' : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          3. Matriz de Estabilidad Paramétrica
        </button>
        <button
          onClick={() => setActiveSubModule('monkey')}
          className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
            activeSubModule === 'monkey' ? 'bg-cyan-950 text-cyan-300 border border-cyan-800/60' : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          4. Test del Mono (1,000 Permutaciones)
        </button>
        <button
          onClick={() => setActiveSubModule('stress')}
          className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
            activeSubModule === 'stress' ? 'bg-cyan-950 text-cyan-300 border border-cyan-800/60' : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          5. Desgaste del Edge &amp; Estrés
        </button>
      </div>

      {/* SUBMODULE 1: BACKTESTING SPLIT PURGED */}
      {activeSubModule === 'split' && (
        <div className="space-y-6">
          <div className="p-5 rounded-xl bg-[#111827] border border-slate-800 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <Layers className="w-4 h-4 text-cyan-400" />
                  <span>Módulo 1: Separación Purgada In-Sample vs Out-of-Sample</span>
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Separación estricta con purga de frontera ({split.purgedBars} barras) para destruir el sesgo de anticipación (look-ahead bias) y fuga de autocorrelación.
                </p>
              </div>
              <div className="text-right font-mono text-xs">
                <span className="text-slate-400">Total Barras: </span>
                <span className="font-semibold text-white tabular-nums">{split.inSampleBars + split.purgedBars + split.outOfSampleBars}</span>
              </div>
            </div>

            {/* Split Visual Timeline Strip */}
            <div className="space-y-2">
              <div className="flex h-7 w-full rounded-lg overflow-hidden font-mono text-xs font-semibold">
                <div
                  style={{ width: `${split.inSamplePct}%` }}
                  className="bg-cyan-900/60 border-r border-cyan-700/50 flex items-center justify-center text-cyan-200"
                >
                  In-Sample ({split.inSamplePct.toFixed(0)}%)
                </div>
                <div
                  style={{ width: `${split.purgedPct}%` }}
                  className="bg-rose-900/80 border-r border-rose-700/50 flex items-center justify-center text-rose-200 text-[10px]"
                  title={`Purga de Frontera: ${split.purgedBars} barras eliminadas`}
                >
                  Purga
                </div>
                <div
                  style={{ width: `${split.outOfSamplePct}%` }}
                  className="bg-emerald-900/60 flex items-center justify-center text-emerald-200"
                >
                  Out-of-Sample Ciega ({split.outOfSamplePct.toFixed(0)}%)
                </div>
              </div>
              <div className="flex justify-between text-[11px] text-slate-400 font-mono">
                <span>0 barras (Inicio IS)</span>
                <span className="text-rose-400">Frontera Purgada: {split.purgedBars} barras</span>
                <span>{split.inSampleBars + split.purgedBars + split.outOfSampleBars} barras (Fin OOS)</span>
              </div>
            </div>

            {/* In-Sample vs Out-of-Sample Comparative Metrics */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
              <div className="p-4 rounded-lg bg-[#0b0f19] border border-slate-800 space-y-2">
                <div className="flex justify-between items-center text-xs">
                  <span className="font-medium text-cyan-400">In-Sample (Entrenamiento / Calibración)</span>
                  <span className="font-mono text-slate-400 tabular-nums">{split.inSampleBars} barras</span>
                </div>
                <div className="flex justify-between items-baseline font-mono">
                  <span className="text-xs text-slate-400">Sharpe Ratio In-Sample:</span>
                  <span className="text-xl font-bold text-white tabular-nums">{split.inSampleSharpe.toFixed(2)}</span>
                </div>
                <p className="text-[11px] text-slate-500">
                  Rendimiento en el período de optimización con parámetros base.
                </p>
              </div>

              <div className="p-4 rounded-lg bg-[#0b0f19] border border-slate-800 space-y-2">
                <div className="flex justify-between items-center text-xs">
                  <span className="font-medium text-emerald-400">Out-of-Sample (Validación Ciega)</span>
                  <span className="font-mono text-slate-400 tabular-nums">{split.outOfSampleBars} barras</span>
                </div>
                <div className="flex justify-between items-baseline font-mono">
                  <span className="text-xs text-slate-400">Sharpe Ratio Out-of-Sample:</span>
                  <span className={`text-xl font-bold tabular-nums ${
                    split.outOfSampleSharpe > 0.5 ? 'text-emerald-400' : 'text-rose-400'
                  }`}>
                    {split.outOfSampleSharpe.toFixed(2)}
                  </span>
                </div>
                <p className="text-[11px] text-slate-500">
                  Prueba ciega sobre datos futuros no utilizados en la calibración.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* SUBMODULE 2: WALK-FORWARD ANALYSIS (WFA) & WFER */}
      {activeSubModule === 'wfa' && (
        <div className="space-y-6">
          <div className="p-5 rounded-xl bg-[#111827] border border-slate-800 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <Activity className="w-4 h-4 text-cyan-400" />
                  <span>Módulo 2: Walk-Forward Analysis (WFA) &amp; Ratio WFER</span>
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Evaluación secuencial de ventanas rodantes (Rolling Windows) según Robert Pardo (2008).
                </p>
              </div>

              {/* WFER Score Box */}
              <div className={`px-4 py-2.5 rounded-lg border flex items-center gap-3 ${
                wfa.isAdaptable
                  ? 'bg-emerald-950/30 border-emerald-800/50 text-emerald-300'
                  : 'bg-rose-950/40 border-rose-800/50 text-rose-300'
              }`}>
                {wfa.isAdaptable ? (
                  <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
                ) : (
                  <XCircle className="w-5 h-5 text-rose-400 shrink-0" />
                )}
                <div>
                  <div className="text-[10px] uppercase tracking-wider font-semibold">
                    Walk-Forward Efficiency Ratio
                  </div>
                  <div className="text-xl font-bold font-mono tabular-nums">
                    {wfa.wferPct.toFixed(1)}%
                    <span className="text-xs font-normal text-slate-400 ml-1.5">
                      (Umbral mín: 50.0%)
                    </span>
                  </div>
                </div>
              </div>
            </div>

            {/* Warning Banner if WFER < 50% */}
            {!wfa.isAdaptable && (
              <div className="p-3.5 rounded-lg bg-rose-950/30 border border-rose-800/40 flex items-start gap-3 text-rose-200">
                <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
                <div className="text-xs space-y-1">
                  <span className="font-semibold">ALERTA CRÍTICA: WFER &lt; 50% (Inadaptabilidad Detectada)</span>
                  <p className="text-rose-300/90 leading-relaxed">
                    El rendimiento fuera de muestra es inferior a la mitad del rendimiento dentro de muestra. Los parámetros optimizados no se adaptan a la evolución del mercado. El flujo lineal queda detenido y se activa la Fase 3.
                  </p>
                </div>
              </div>
            )}

            {/* Windows Table */}
            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2.5 px-3">Ventana</th>
                    <th className="py-2.5 px-3">Rango In-Sample</th>
                    <th className="py-2.5 px-3">Rango Out-of-Sample</th>
                    <th className="py-2.5 px-3 text-right">Sharpe IS</th>
                    <th className="py-2.5 px-3 text-right">Sharpe OOS</th>
                    <th className="py-2.5 px-3 text-right">Ret. Anual IS</th>
                    <th className="py-2.5 px-3 text-right">Ret. Anual OOS</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {wfa.windows.map((win) => {
                    const isWinOosBetter = win.oosSharpe >= win.isSharpe * 0.5;
                    return (
                      <tr key={win.split} className="hover:bg-slate-800/30 transition-colors">
                        <td className="py-2.5 px-3 font-semibold text-white">
                          Split #{win.split}
                        </td>
                        <td className="py-2.5 px-3 text-slate-400">
                          [{win.isRange[0]} : {win.isRange[1]}]
                        </td>
                        <td className="py-2.5 px-3 text-slate-400">
                          [{win.oosRange[0]} : {win.oosRange[1]}]
                        </td>
                        <td className="py-2.5 px-3 text-right text-slate-200 tabular-nums">
                          {win.isSharpe.toFixed(2)}
                        </td>
                        <td className={`py-2.5 px-3 text-right font-semibold tabular-nums ${
                          isWinOosBetter ? 'text-emerald-400' : 'text-rose-400'
                        }`}>
                          {win.oosSharpe.toFixed(2)}
                        </td>
                        <td className="py-2.5 px-3 text-right text-slate-400 tabular-nums">
                          {(win.isAnnualRet * 100).toFixed(1)}%
                        </td>
                        <td className={`py-2.5 px-3 text-right tabular-nums ${
                          win.oosAnnualRet > 0 ? 'text-slate-200' : 'text-rose-400'
                        }`}>
                          {(win.oosAnnualRet * 100).toFixed(1)}%
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <p className="text-xs text-slate-400 leading-relaxed pt-2 border-t border-slate-800">
              <span className="font-semibold text-slate-300">Fundamentación Robert Pardo: </span>
              {wfa.recommendation}
            </p>
          </div>
        </div>
      )}

      {/* SUBMODULE 3: PARAMETER ROBUSTNESS MATRIX */}
      {activeSubModule === 'robustness' && (
        <div className="space-y-6">
          <div className="p-5 rounded-xl bg-[#111827] border border-slate-800 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <Grid className="w-4 h-4 text-cyan-400" />
                  <span>Módulo 3: Matriz de Estabilidad Paramétrica (Zonas Robustas)</span>
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Perturbación sistemática de ±5%, ±10% y ±15% alrededor de los parámetros base. Detecta sobreajustes con picos aislados (knife-edge peaks).
                </p>
              </div>

              <div className={`px-3 py-1.5 rounded-lg border font-mono text-xs font-semibold ${
                robustness.isRobust
                  ? 'bg-emerald-950/40 border-emerald-800/50 text-emerald-300'
                  : 'bg-rose-950/40 border-rose-800/50 text-rose-300'
              }`}>
                Estado: {robustness.status}
              </div>
            </div>

            {/* Fragility Alert if Detected */}
            {!robustness.isRobust && robustness.fragilityReasons.length > 0 && (
              <div className="p-3.5 rounded-lg bg-rose-950/30 border border-rose-800/40 space-y-1.5 text-rose-200 text-xs">
                <div className="font-semibold flex items-center gap-1.5">
                  <AlertTriangle className="w-4 h-4 text-rose-400" />
                  <span>Fragilidad Paramétrica Extrema Confirmada</span>
                </div>
                <ul className="list-disc list-inside space-y-1 text-rose-300/90 font-mono text-[11px]">
                  {robustness.fragilityReasons.map((r, idx) => (
                    <li key={idx}>{r}</li>
                  ))}
                </ul>
              </div>
            )}

            {/* 7x7 Interactive Heatmap Grid */}
            <div className="space-y-2">
              <div className="text-xs font-semibold text-slate-300">
                Mapa Térmico de Sharpe Ratio (Eje X: Parámetro 1 / Eje Y: Parámetro 2)
              </div>
              <div className="grid grid-cols-7 gap-1 p-2 bg-[#0b0f19] rounded-lg border border-slate-800">
                {robustness.cells.map((cell, idx) => {
                  const isCenter = cell.shift1 === 0 && cell.shift2 === 0;
                  const isSelected = selectedCell === idx;

                  // Color gradient based on Sharpe Ratio
                  let bgStyle = 'bg-slate-800/50 text-slate-300';
                  if (cell.sharpe >= 2.0) bgStyle = 'bg-emerald-600 text-white';
                  else if (cell.sharpe >= 1.2) bgStyle = 'bg-emerald-800 text-emerald-100';
                  else if (cell.sharpe >= 0.5) bgStyle = 'bg-cyan-950 text-cyan-200';
                  else if (cell.sharpe >= 0.0) bgStyle = 'bg-slate-800 text-slate-400';
                  else bgStyle = 'bg-rose-900/90 text-rose-100';

                  if (cell.isFragilePoint) {
                    bgStyle = 'bg-rose-950 border border-rose-500 text-rose-200 animate-pulse';
                  }

                  return (
                    <button
                      key={idx}
                      onClick={() => setSelectedCell(idx)}
                      className={`h-12 rounded flex flex-col items-center justify-center font-mono text-[11px] transition-all cursor-pointer ${bgStyle} ${
                        isCenter ? 'ring-2 ring-cyan-400 font-bold' : ''
                      } ${isSelected ? 'ring-2 ring-white scale-105 z-10' : ''}`}
                      title={`Shift: (${(cell.shift1 * 100).toFixed(0)}%, ${(cell.shift2 * 100).toFixed(0)}%) | Sharpe: ${cell.sharpe.toFixed(2)} | PF: ${cell.profitFactor.toFixed(2)}`}
                    >
                      <span className="font-semibold tabular-nums">{cell.sharpe.toFixed(2)}</span>
                      <span className="text-[9px] opacity-75 tabular-nums">PF {cell.profitFactor.toFixed(1)}</span>
                    </button>
                  );
                })}
              </div>

              {/* Selected Cell Inspector */}
              {selectedCell !== null && robustness.cells[selectedCell] && (
                <div className="p-3 bg-[#0d1322] rounded-lg border border-slate-800 flex items-center justify-between text-xs font-mono">
                  <div className="space-x-4">
                    <span className="text-slate-400">
                      Desviación: ({(robustness.cells[selectedCell].shift1 * 100).toFixed(0)}%, {(robustness.cells[selectedCell].shift2 * 100).toFixed(0)}%)
                    </span>
                    <span className="text-slate-400">
                      Valores: {robustness.cells[selectedCell].val1.toFixed(2)}, {robustness.cells[selectedCell].val2.toFixed(2)}
                    </span>
                  </div>
                  <div className="space-x-4">
                    <span className="text-white font-semibold">
                      Sharpe: {robustness.cells[selectedCell].sharpe.toFixed(2)}
                    </span>
                    <span className="text-white font-semibold">
                      Profit Factor: {robustness.cells[selectedCell].profitFactor.toFixed(2)}
                    </span>
                  </div>
                </div>
              )}
            </div>

            <p className="text-xs text-slate-400 leading-relaxed pt-2 border-t border-slate-800">
              <span className="font-semibold text-slate-300">Fundamentación Marcos López de Prado (2014): </span>
              {robustness.recommendation}
            </p>
          </div>
        </div>
      )}

      {/* SUBMODULE 4: MONKEY TEST (WHITE'S REALITY CHECK) */}
      {activeSubModule === 'monkey' && (
        <div className="space-y-6">
          <div className="p-5 rounded-xl bg-[#111827] border border-slate-800 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <Shuffle className="w-4 h-4 text-cyan-400" />
                  <span>Módulo 4: Test del Mono &amp; White's Reality Check</span>
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  1,000 permutaciones bootstrap de los retornos para destruir la estructura temporal y aislar el Alfa puro frente al azar.
                </p>
              </div>

              {/* p-value badge */}
              <div className={`px-4 py-2 rounded-lg border font-mono text-xs ${
                monkeyTest.alphaValidated
                  ? 'bg-emerald-950/40 border-emerald-800/50 text-emerald-300'
                  : 'bg-rose-950/40 border-rose-800/50 text-rose-300'
              }`}>
                <div className="text-[10px] uppercase font-semibold text-slate-400">
                  Empirical p-value
                </div>
                <div className="text-lg font-bold tabular-nums">
                  p = {monkeyTest.pValueSharpe.toFixed(5)}
                  <span className="text-xs font-normal ml-1">
                    {monkeyTest.alphaValidated ? '(< 0.05 PASS)' : '(≥ 0.05 FAIL)'}
                  </span>
                </div>
              </div>
            </div>

            {/* Distribution Histogram */}
            <div className="space-y-2">
              <div className="flex justify-between items-center text-xs font-semibold text-slate-300">
                <span>Distribución Nula de 1,000 Monos Aleatorios vs Sharpe Observado ({monkeyTest.observedSharpe.toFixed(2)})</span>
                <span className="text-cyan-400 font-mono text-[11px]">
                  Línea Celeste = Rendimiento Observado de la Estrategia
                </span>
              </div>

              <div className="h-44 p-3 bg-[#0b0f19] rounded-lg border border-slate-800 flex items-end gap-1.5 justify-between">
                {histBins.map((bin, idx) => {
                  const maxCount = Math.max(...histBins.map(b => b.count)) || 1;
                  const heightPct = (bin.count / maxCount) * 100.0;
                  const isObservedBin = idx === histObsIndex;

                  return (
                    <div
                      key={idx}
                      className="flex-1 flex flex-col items-center justify-end h-full group relative"
                    >
                      <div
                        style={{ height: `${Math.max(4, heightPct)}%` }}
                        className={`w-full rounded-t transition-all ${
                          isObservedBin
                            ? 'bg-cyan-400 ring-2 ring-cyan-300 z-10'
                            : 'bg-slate-700/80 group-hover:bg-slate-600'
                        }`}
                      />
                      <div className="text-[9px] font-mono text-slate-500 mt-1 tabular-nums truncate w-full text-center">
                        {bin.min.toFixed(1)}
                      </div>

                      {/* Tooltip on hover */}
                      <div className="absolute -top-10 left-1/2 -translate-x-1/2 bg-slate-900 border border-slate-700 px-2 py-1 rounded text-[10px] text-white opacity-0 group-hover:opacity-100 pointer-events-none transition-opacity whitespace-nowrap z-20">
                        {bin.count} permutaciones ({bin.label})
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Statistical Percentiles */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 font-mono text-xs">
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Percentil 5 (Cola Izq):</span>
                <div className="text-sm font-semibold text-slate-300 tabular-nums">
                  {p05Val.toFixed(2)}
                </div>
              </div>
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Mediana Ruido (P50):</span>
                <div className="text-sm font-semibold text-slate-300 tabular-nums">
                  {p50Val.toFixed(2)}
                </div>
              </div>
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Percentil 95 (Límite 5%):</span>
                <div className="text-sm font-semibold text-slate-300 tabular-nums">
                  {p95Val.toFixed(2)}
                </div>
              </div>
              <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
                <span className="text-slate-500 text-[11px]">Sharpe Observado:</span>
                <div className={`text-sm font-bold tabular-nums ${
                  monkeyTest?.alphaValidated ? 'text-emerald-400' : 'text-rose-400'
                }`}>
                  {(monkeyTest?.observedSharpe ?? 0).toFixed(2)}
                </div>
              </div>
            </div>

            <p className="text-xs text-slate-400 leading-relaxed pt-2 border-t border-slate-800">
              <span className="font-semibold text-slate-300">Fundamentación David Aronson (2006): </span>
              {monkeyTest.recommendation}
            </p>
          </div>
        </div>
      )}

      {/* SUBMODULE 5: EDGE WEAR & STRESS DECAY */}
      {activeSubModule === 'stress' && (
        <div className="space-y-6">
          <div className="p-5 rounded-xl bg-[#111827] border border-slate-800 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <TrendingDown className="w-4 h-4 text-cyan-400" />
                  <span>Módulo 5: Desgaste del Edge &amp; Estrés Asintótico</span>
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Degradación asintótica del Sharpe Ratio e incremento de Max Drawdown ante deslizamiento (slippage) y colas de volatilidad extrema.
                </p>
              </div>

              <div className="px-3 py-1.5 rounded-lg border border-slate-800 bg-[#0b0f19] font-mono text-xs">
                <span className="text-slate-400">Punto de Quiebre (Sharpe = 0): </span>
                <span className="font-semibold text-cyan-400 tabular-nums">{stressDecay.breakEvenSlippageBps}</span>
              </div>
            </div>

            {/* Decay Table */}
            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2.5 px-3">Slippage (bps)</th>
                    <th className="py-2.5 px-3">Factor Volatilidad</th>
                    <th className="py-2.5 px-3 text-right">Sharpe Estresado</th>
                    <th className="py-2.5 px-3 text-right">Max Drawdown</th>
                    <th className="py-2.5 px-3 text-right">Retención de Alfa</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {(stressDecay?.points || []).map((pt, idx) => {
                    const sharpe = pt.sharpe ?? (pt as any).annualizedSharpe ?? 0;
                    const maxDd = pt.maxDrawdownPct ?? 0;
                    const retention = pt.retentionPct ?? (stressDecay?.baseSharpe ? (sharpe / stressDecay.baseSharpe) * 100 : 100);
                    return (
                      <tr key={idx} className="hover:bg-slate-800/30 transition-colors">
                        <td className="py-2.5 px-3 font-semibold text-white">
                          {pt.slippageBps} bps
                        </td>
                        <td className="py-2.5 px-3 text-slate-400">
                          {pt.volFactor === 1.0 ? '1.0x (Normal)' : '1.5x (Colas Anchas)'}
                        </td>
                        <td className={`py-2.5 px-3 text-right font-semibold tabular-nums ${
                          sharpe > 0 ? 'text-slate-200' : 'text-rose-400'
                        }`}>
                          {sharpe.toFixed(2)}
                        </td>
                        <td className="py-2.5 px-3 text-right text-rose-300 tabular-nums">
                          -{maxDd.toFixed(1)}%
                        </td>
                        <td className="py-2.5 px-3 text-right font-semibold text-cyan-400 tabular-nums">
                          {retention.toFixed(0)}%
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <p className="text-xs text-slate-400 leading-relaxed pt-2 border-t border-slate-800">
              <span className="font-semibold text-slate-300">Fundamentación Grossman &amp; Zhou (1993): </span>
              Un modelo cuantitativo institucional debe tolerar como mínimo 8 a 12 bps de deslizamiento y dispersión de liquidez antes de que su Sharpe se degrade a cero.
            </p>
          </div>
        </div>
      )}
    </div>
  );
};
