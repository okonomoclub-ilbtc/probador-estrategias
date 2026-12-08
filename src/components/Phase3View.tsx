/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React from 'react';
import {
  HurstResult,
  OrnsteinUhlenbeckResult,
  AdaptiveRoutingDecision
} from '../quant_engine/types';
import {
  Compass,
  Cpu,
  ArrowRight,
  ShieldCheck,
  AlertOctagon,
  TrendingUp,
  RotateCcw,
  Zap
} from 'lucide-react';

interface Phase3ViewProps {
  hurst: HurstResult;
  ou: OrnsteinUhlenbeckResult;
  routing: AdaptiveRoutingDecision;
}

export const Phase3View: React.FC<Phase3ViewProps> = ({
  hurst,
  ou,
  routing
}) => {
  const isDefensive = routing?.route === 'DEFENSIVE_CASH';
  const hExp = hurst?.hurstExponent ?? 0.5;

  return (
    <div className="space-y-6">
      {/* Hero Routing Decision Card */}
      <div className={`p-6 rounded-xl border ${
        isDefensive
          ? 'bg-amber-950/25 border-amber-800/40'
          : 'bg-[#111827] border-cyan-800/50'
      }`}>
        <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
          <div className="space-y-2">
            <div className="flex items-center gap-2">
              <Compass className={`w-5 h-5 ${isDefensive ? 'text-amber-400' : 'text-cyan-400'}`} />
              <span className="text-xs font-semibold tracking-wider uppercase text-slate-400">
                Dictamen del Motor Adaptativo &amp; ADN Estocástico
              </span>
            </div>
            <h2 className="text-xl md:text-2xl font-bold tracking-tight text-white">
              {routing?.routeTitle || 'Régimen de Microestructura'}
            </h2>
            <p className="text-xs md:text-sm text-slate-300 max-w-3xl leading-relaxed">
              {routing?.routingRationale || ''}
            </p>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            <div className={`px-3 py-1.5 rounded-lg border font-mono text-xs font-bold ${
              isDefensive
                ? 'bg-rose-950/60 border-rose-800 text-rose-300'
                : 'bg-emerald-950/60 border-emerald-800 text-emerald-300'
            }`}>
              {routing?.action === 'ACTIVATE' ? 'ESTRATEGIA RECALIBRADA' : 'PASARELA DESCONECTADA'}
            </div>
          </div>
        </div>

        {/* Dynamic Actionable Parameters Strip */}
        <div className="mt-5 pt-4 border-t border-slate-800 grid grid-cols-2 md:grid-cols-4 gap-3">
          {Object.entries(routing?.parameters || {}).map(([k, v]) => (
            <div key={k} className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800/80">
              <div className="text-[10px] text-slate-400 uppercase tracking-wider truncate">
                {k}
              </div>
              <div className="text-xs font-semibold font-mono text-cyan-300 mt-0.5 truncate">
                {String(v)}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Grid: Microstructure DNA (Hurst & Ornstein-Uhlenbeck) */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Module A1: Exponente de Hurst */}
        <div className="p-5 rounded-xl bg-[#111827] border border-slate-800 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <Zap className="w-4 h-4 text-cyan-400" />
              <span>1. Exponente de Hurst (H) - Memoria Fractal</span>
            </h3>
            <span className="font-mono text-xs font-bold text-cyan-400 tabular-nums">
              H = {hExp.toFixed(3)}
            </span>
          </div>

          <p className="text-xs text-slate-400 leading-relaxed">
            Grech &amp; Mazur (2013): Análisis Rescaled Range (R/S) para clasificar el régimen del activo antes de arriesgar capital.
          </p>

          {/* Hurst Scale Visual Bar */}
          <div className="space-y-1.5 font-mono text-xs">
            <div className="flex justify-between text-[11px] text-slate-400">
              <span className="text-indigo-400">0.0 (Anti-persistente)</span>
              <span className="text-amber-400">0.50 (Ruido Blanco)</span>
              <span className="text-emerald-400">1.0 (Persistente)</span>
            </div>

            <div className="h-4 w-full bg-slate-900 rounded-full overflow-hidden relative border border-slate-700">
              {/* Markers for 0.45 and 0.55 */}
              <div className="absolute top-0 bottom-0 left-[45%] w-[10%] bg-amber-900/40 border-x border-amber-600/50" />
              {/* Needle Indicator */}
              <div
                style={{ left: `${Math.min(98, Math.max(2, hExp * 100))}%` }}
                className="absolute top-0 bottom-0 w-1.5 bg-cyan-400 shadow-sm shadow-cyan-400 -translate-x-1/2"
              />
            </div>
          </div>

          {/* Hurst Classification Box */}
          <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800 space-y-1 text-xs">
            <div className="flex justify-between items-center">
              <span className="text-slate-400">Diagnóstico de Microestructura:</span>
              <span className="font-semibold text-white font-mono">
                {hurst?.regime || 'Indeterminado'}
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              {hurst?.regimeDesc || ''}
            </p>
          </div>

          {/* Log-Log R/S Spectrum */}
          <div className="pt-2 border-t border-slate-800 text-[11px] font-mono text-slate-400 flex justify-between">
            <span>Regresión Log(R/S) vs Log(Lag): R² = {(hurst?.rSquared ?? 0).toFixed(2)}</span>
            <span>Lags Evaluados: [{(hurst?.lags || []).join(', ')}]</span>
          </div>
        </div>

        {/* Module A2: Velocidad de Reversión Ornstein-Uhlenbeck */}
        <div className="p-5 rounded-xl bg-[#111827] border border-slate-800 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <RotateCcw className="w-4 h-4 text-cyan-400" />
              <span>2. Proceso Estocástico Ornstein-Uhlenbeck</span>
            </h3>
            <span className="font-mono text-xs font-bold text-cyan-400 tabular-nums">
              t½ = {(ou?.halfLifeBars ?? 0).toFixed(1)} barras
            </span>
          </div>

          <p className="text-xs text-slate-400 leading-relaxed">
            Calibración paramétrica continua del lookback de volatilidad y Z-Score basada en la vida media real (half-life) de convergencia a la media.
          </p>

          <div className="grid grid-cols-2 gap-3 font-mono text-xs">
            <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
              <span className="text-slate-500 text-[10px]">Velocidad Reversión (λ):</span>
              <div className="text-sm font-bold text-white tabular-nums">
                λ = {(ou?.reversionSpeedLambda ?? 0).toFixed(4)}
              </div>
            </div>
            <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
              <span className="text-slate-500 text-[10px]">Media Equilibrio (μ):</span>
              <div className="text-sm font-bold text-white tabular-nums">
                μ = {(ou?.equilibriumMeanMu ?? 0).toFixed(2)}
              </div>
            </div>
            <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
              <span className="text-slate-500 text-[10px]">Difusión Residual (σ):</span>
              <div className="text-sm font-bold text-white tabular-nums">
                σ = {(ou?.diffusionSigma ?? 0).toFixed(4)}
              </div>
            </div>
            <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800">
              <span className="text-slate-500 text-[10px]">Lookback Óptimo (1.5 × t½):</span>
              <div className="text-sm font-bold text-cyan-400 tabular-nums">
                {ou?.recommendedLookback ?? 20} barras
              </div>
            </div>
          </div>

          <div className="p-3 bg-[#0b0f19] rounded-lg border border-slate-800 text-xs text-slate-400 leading-relaxed">
            <span className="font-semibold text-slate-300">Regla Adaptativa: </span>
            Ajustar la ventana de Bollinger Bands o Z-Score a {ou?.recommendedLookback ?? 20} períodos para sincronizar la captura estadística con la física del activo.
          </div>
        </div>
      </div>

      {/* Institutional Recalibration Matrix Table */}
      <div className="p-5 rounded-xl bg-[#111827] border border-slate-800 space-y-4">
        <h3 className="text-base font-bold text-white flex items-center gap-2">
          <Cpu className="w-4 h-4 text-cyan-400" />
          <span>Paso B: Matriz Institucional de Recalibración y Enrutamiento</span>
        </h3>
        <p className="text-xs text-slate-400 leading-relaxed">
          Reglas obligatorias de reconfiguración del sistema si la estrategia original falla las pruebas de tortura o el activo experimenta cambios de régimen.
        </p>

        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="py-2.5 px-3">Condición de Microestructura</th>
                <th className="py-2.5 px-3">Estrategia Asignada</th>
                <th className="py-2.5 px-3">Acción Paramétrica Mandatoria</th>
                <th className="py-2.5 px-3 text-right">Estado Actual</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              <tr className={`hover:bg-slate-800/30 transition-colors ${
                hExp < 0.38 ? 'bg-indigo-950/20 font-semibold' : ''
              }`}>
                <td className="py-3 px-3 text-slate-200">
                  Hurst &lt; 0.38 (Rango Profundo / Alta Anti-persistencia)
                </td>
                <td className="py-3 px-3 text-indigo-400">
                  Mean Reversion / Cointegration Spread
                </td>
                <td className="py-3 px-3 text-slate-300">
                  Reducir umbral Z-Score a ±1.80 y sincronizar ventana a 1.5 × t½
                </td>
                <td className="py-3 px-3 text-right">
                  {hExp < 0.38 ? (
                    <span className="text-emerald-400 font-bold">ACTIVO</span>
                  ) : (
                    <span className="text-slate-500">Inactivo</span>
                  )}
                </td>
              </tr>

              <tr className={`hover:bg-slate-800/30 transition-colors ${
                hExp > 0.62 ? 'bg-cyan-950/20 font-semibold' : ''
              }`}>
                <td className="py-3 px-3 text-slate-200">
                  Hurst &gt; 0.62 (Tendencia Fuerte / Persistencia)
                </td>
                <td className="py-3 px-3 text-cyan-400">
                  Trend Explosive Breakout &amp; ATR Trailing
                </td>
                <td className="py-3 px-3 text-slate-300">
                  Entrada Máximo de 20 períodos con filtro de Volumen &gt; 1.5x y trailing stop a 2.5x ATR
                </td>
                <td className="py-3 px-3 text-right">
                  {hExp > 0.62 ? (
                    <span className="text-emerald-400 font-bold">ACTIVO</span>
                  ) : (
                    <span className="text-slate-500">Inactivo</span>
                  )}
                </td>
              </tr>

              <tr className={`hover:bg-slate-800/30 transition-colors ${
                hExp >= 0.45 && hExp <= 0.55 ? 'bg-amber-950/20 font-semibold' : ''
              }`}>
                <td className="py-3 px-3 text-slate-200">
                  0.45 ≤ Hurst ≤ 0.55 ó Varianza Plana (Ruido Blanco)
                </td>
                <td className="py-3 px-3 text-amber-400">
                  DEFENSIVE CASH (Modo Observador)
                </td>
                <td className="py-3 px-3 text-slate-300">
                  Desconexión mandatoria de pasarela de órdenes. 100% Líquido en letras del tesoro / cash.
                </td>
                <td className="py-3 px-3 text-right">
                  {hExp >= 0.45 && hExp <= 0.55 ? (
                    <span className="text-amber-400 font-bold">ACTIVO (CASH)</span>
                  ) : (
                    <span className="text-slate-500">Inactivo</span>
                  )}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
