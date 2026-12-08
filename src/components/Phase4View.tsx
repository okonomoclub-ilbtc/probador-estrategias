/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useState } from 'react';
import {
  FullTorturePipelineResult,
  Phase4DeploymentResult,
  StrategyDataset
} from '../quant_engine/types';
import {
  FileText,
  Code2,
  Copy,
  Check,
  Download,
  ShieldCheck,
  ShieldAlert,
  Sliders,
  Sparkles,
  Terminal,
  Activity,
  Layers,
  ArrowRight,
  ExternalLink
} from 'lucide-react';

interface Phase4ViewProps {
  phase4: Phase4DeploymentResult;
  dataset: StrategyDataset;
  result?: FullTorturePipelineResult;
  onNavigateTab: (tab: string) => void;
}

export const Phase4View: React.FC<Phase4ViewProps> = ({
  phase4,
  dataset,
  result,
  onNavigateTab
}) => {
  const [activeSubTab, setActiveSubTab] = useState<'manual' | 'pinescript' | 'dashboard_simulation'>('manual');
  const [copiedManual, setCopiedManual] = useState(false);
  const [copiedPine, setCopiedPine] = useState(false);

  const dnaTheme = phase4?.dnaTheme || {
    primaryColor: '#00E5FF',
    headerBg: '#00E5FF',
    headerFg: '#000000',
    bgColor: '#111827',
    label: 'Cargando ADN...',
    badgeEmoji: '🛡️'
  };
  const liveSim = phase4?.liveTableSimulation || {
    strategyName: dataset?.name || 'Estrategia',
    regime: 'DEFENSIVE CASH',
    signalState: 'MODO OBSERVADOR (CASH)',
    signalColor: '#FFD600',
    keyIndicatorLabel: 'Indicador Fractal',
    keyIndicatorValue: 'Hurst H=0.500',
    suggestedStopLoss: '-10.0 bps',
    riskPerTrade: '1.0% Capital'
  };

  // Simulation interactive state for the live Pine Script dashboard
  const [simulatedState, setSimulatedState] = useState<string>(liveSim.signalState);

  useEffect(() => {
    if (phase4?.liveTableSimulation?.signalState) {
      setSimulatedState(phase4.liveTableSimulation.signalState);
    }
  }, [phase4?.liveTableSimulation?.signalState]);

  const rep = dataset?.integrityReport;
  const bars = dataset?.bars || [];
  const startUtc = rep?.startTimestamp ?? bars[0]?.timestamp ?? 'N/A';
  const endUtc = rep?.endTimestamp ?? bars[bars.length - 1]?.timestamp ?? 'N/A';
  const totalBars = rep?.rows ?? bars.length;
  const spanYears = rep?.spanYears ?? 0;
  const tfLabel = rep?.timeframeLabel ?? `${dataset?.timeframe || '1D'} - Cierre UTC`;
  const isFiveYearsPlus = spanYears >= 5.0;
  const safeTickerSlug = (dataset?.ticker || 'TICKER').replace(/[^A-Z0-9]+/gi, '_').replace(/^_+|_+$/g, '');

  const handleCopyManual = () => {
    navigator.clipboard.writeText(phase4?.operationalManualMarkdown || '');
    setCopiedManual(true);
    setTimeout(() => setCopiedManual(false), 2000);
  };

  const handleDownloadManual = () => {
    const text = phase4?.operationalManualMarkdown || '';
    const blob = new Blob([text], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `MANUAL_SISTEMATICO_${(dataset?.id || 'STRATEGY').toUpperCase()}_${safeTickerSlug}_${dataset?.timeframe || '1D'}.md`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const handleCopyPine = () => {
    navigator.clipboard.writeText(phase4?.pineScriptV5Code || '');
    setCopiedPine(true);
    setTimeout(() => setCopiedPine(false), 2000);
  };

  const handleDownloadPine = () => {
    const text = phase4?.pineScriptV5Code || '';
    const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `QUANTLAB_${(dataset?.id || 'STRATEGY').toUpperCase()}_${safeTickerSlug}_${dataset?.timeframe || '1D'}_v5.pine`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* Qualification Hero Banner */}
      <div className={`p-6 rounded-xl border ${
        phase4?.qualified
          ? 'bg-emerald-950/20 border-emerald-800/40'
          : 'bg-rose-950/25 border-rose-800/40'
      }`}>
        <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
          <div className="space-y-2">
            <div className="flex items-center gap-2">
              {phase4?.qualified ? (
                <ShieldCheck className="w-5 h-5 text-emerald-400" />
              ) : (
                <ShieldAlert className="w-5 h-5 text-rose-400" />
              )}
              <span className="text-xs font-semibold tracking-wider uppercase text-slate-400">
                Fase 4: Módulo de Despliegue Sistemático &amp; TradingView
              </span>
            </div>
            <h2 className="text-xl md:text-2xl font-bold tracking-tight text-white flex items-center gap-2.5">
              <span>{dnaTheme.badgeEmoji}</span>
              <span>{dataset?.name || 'Estrategia'}</span>
            </h2>
            <p className="text-xs md:text-sm text-slate-300 max-w-3xl leading-relaxed">
              {phase4?.qualificationReason || 'Auditoría en proceso'}
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-start sm:items-center gap-2 shrink-0">
            <div className={`px-3 py-1.5 rounded-lg border font-mono text-xs font-bold ${
              phase4?.qualified
                ? 'bg-emerald-950/60 border-emerald-800 text-emerald-300'
                : 'bg-rose-950/60 border-rose-800 text-rose-300'
            }`}>
              {phase4?.qualified ? 'DESPLIEGUE APROBADO' : 'DESPLIEGUE BLOQUEADO'}
            </div>
          </div>
        </div>

        {/* Dynamic Microstructure DNA Palette preview */}
        <div className="mt-4 pt-3 border-t border-slate-800/80 flex flex-wrap items-center gap-4 text-xs font-mono">
          <div className="flex items-center gap-1.5">
            <span className="text-slate-400">Paleta ADN Estocástico:</span>
            <span
              className="w-3.5 h-3.5 rounded-full border border-slate-600 inline-block"
              style={{ backgroundColor: dnaTheme.primaryColor }}
            />
            <span className="text-white font-semibold">{dnaTheme.label}</span>
          </div>
          <span className="text-slate-600">|</span>
          <div className="text-slate-400">
            <span>TradingView: </span>
            <span className="text-slate-200">Pine Script v5 (Non-Repainting)</span>
          </div>
        </div>
      </div>

      {/* Navigation Sub-Tabs */}
      <div className="flex flex-wrap items-center gap-1 p-1 bg-[#111827] rounded-lg border border-slate-800">
        <button
          onClick={() => setActiveSubTab('manual')}
          className={`flex items-center gap-2 px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
            activeSubTab === 'manual'
              ? 'bg-cyan-950 text-cyan-300 border border-cyan-800/60 font-semibold'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <FileText className="w-3.5 h-3.5" />
          <span>1. Manual Sistemático de Operación (Markdown)</span>
        </button>

        <button
          onClick={() => setActiveSubTab('pinescript')}
          className={`flex items-center gap-2 px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
            activeSubTab === 'pinescript'
              ? 'bg-cyan-950 text-cyan-300 border border-cyan-800/60 font-semibold'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <Code2 className="w-3.5 h-3.5" />
          <span>2. Código Pine Script v5 (TradingView)</span>
        </button>

        <button
          onClick={() => setActiveSubTab('dashboard_simulation')}
          className={`flex items-center gap-2 px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
            activeSubTab === 'dashboard_simulation'
              ? 'bg-cyan-950 text-cyan-300 border border-cyan-800/60 font-semibold'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <Sliders className="w-3.5 h-3.5" />
          <span>3. Vista Previa del Dashboard en Vivo (`table.new`)</span>
        </button>
      </div>

      {/* TAB 1: OPERATIONAL MANUAL (MARKDOWN) */}
      {activeSubTab === 'manual' && (
        <div className="space-y-4">
          {/* Action Header */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 bg-[#111827] rounded-xl border border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <FileText className="w-4 h-4 text-cyan-400" />
                <span>Manual Técnico Sistemático de Grado Institucional</span>
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Formato Markdown estructurado con checklist binario, parámetros DMA y control de drawdown (Grossman &amp; Zhou).
              </p>
            </div>

            <div className="flex items-center gap-2 shrink-0">
              <button
                onClick={handleCopyManual}
                className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-slate-200 bg-slate-800 hover:bg-slate-700 rounded-lg border border-slate-700 transition-colors cursor-pointer"
              >
                {copiedManual ? (
                  <>
                    <Check className="w-3.5 h-3.5 text-emerald-400" />
                    <span className="text-emerald-400">¡Copiado!</span>
                  </>
                ) : (
                  <>
                    <Copy className="w-3.5 h-3.5" />
                    <span>Copiar Markdown</span>
                  </>
                )}
              </button>

              <button
                onClick={handleDownloadManual}
                className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-white bg-cyan-600 hover:bg-cyan-500 rounded-lg shadow-sm transition-colors cursor-pointer"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Descargar .md</span>
              </button>
            </div>
          </div>

          {/* Rendered Document View */}
          <div className="p-6 rounded-xl border border-slate-800 bg-[#0d1322] space-y-6 text-slate-300 text-xs leading-relaxed font-sans">
            <div className="border-b border-slate-800 pb-4 space-y-4">
              <div>
                <span className="text-cyan-400 font-mono text-[11px] font-semibold uppercase">
                  DOCUMENTO TÉCNICO DE EJECUCIÓN
                </span>
                <h1 className="text-xl font-bold text-white tracking-tight mt-1">
                  MANUAL SISTEMÁTICO DE OPERACIÓN INSTITUCIONAL
                </h1>
                <div className="flex flex-wrap items-center gap-3 text-xs text-slate-400 font-mono mt-2">
                  <span>Estrategia: {dataset?.name || 'Estrategia'}</span>
                  <span aria-hidden="true">·</span>
                  <span>Ticker: {dataset?.ticker || 'N/A'}</span>
                  <span aria-hidden="true">·</span>
                  <span>Régimen: {dnaTheme.label}</span>
                </div>
              </div>

              {/* Mandatory Traceability Card */}
              <div className="p-3.5 rounded-lg bg-[#080c14] border border-slate-800 space-y-2">
                <div className="text-[11px] font-mono uppercase tracking-wider text-cyan-400 font-semibold">
                  Ficha de Trazabilidad del Activo Auditado
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 font-mono text-xs">
                  <div className="p-2.5 rounded bg-slate-900/70 border border-slate-800">
                    <span className="text-[10px] text-slate-500 block">Ticker Exacto Evaluado:</span>
                    <span className="text-white font-bold">{dataset?.ticker || 'N/A'}</span>
                    <span className="text-[10px] text-slate-400 block">{dataset?.assetClass || 'N/A'}</span>
                  </div>
                  <div className="p-2.5 rounded bg-slate-900/70 border border-slate-800">
                    <span className="text-[10px] text-slate-500 block">Proveedor de Datos:</span>
                    <span className="text-cyan-300 font-semibold break-words">{dataset?.providerUsed || 'N/A'}</span>
                  </div>
                  <div className="p-2.5 rounded bg-slate-900/70 border border-slate-800">
                    <span className="text-[10px] text-slate-500 block">Temporalidad de Velas:</span>
                    <span className="text-white font-semibold">{tfLabel}</span>
                    <span className="text-[10px] text-slate-400 block">Ejecución causal shift(1)</span>
                  </div>
                  <div className="p-2.5 rounded bg-slate-900/70 border border-slate-800">
                    <span className="text-[10px] text-slate-500 block">Rango UTC &amp; Velas:</span>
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

            {/* Section 1 */}
            <div className="space-y-3">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
                <span className="text-cyan-400 font-mono">01.</span>
                <span>Core Lógico y Fundamento Económico</span>
              </h3>
              <div className="p-4 bg-[#080c14] rounded-lg border border-slate-800 space-y-2">
                <p className="leading-relaxed">
                  {phase4.operationalManualMarkdown.includes('La ventaja estadística descansa en la inercia')
                    ? `La ventaja estadística (Edge) sobre ${dataset.ticker} se fundamenta en la persistencia direccional de flujos institucionales y la asimetría informacional. El Exponente de Hurst In-Sample certifica la presencia de memoria a largo plazo (H > 0.55) descartando caminatas aleatorias, y el ratio Walk-Forward WFER cuantifica su adaptabilidad fuera de muestra.`
                    : `La ventaja cuantitativa sobre ${dataset.ticker} descansa en la provisión de liquidez ante agotamiento estocástico y la convergencia estructural hacia el equilibrio modelado mediante un proceso Ornstein-Uhlenbeck (con detección de anti-persistencia In-Sample H < 0.45 y verificación de fricción DMA).`
                  }
                </p>
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 pt-2 font-mono text-[11px]">
                  <div className="p-2 bg-slate-900/60 rounded border border-slate-800">
                    <span className="text-slate-500 block text-[10px]">Sharpe OOS Medio:</span>
                    <span className={`font-semibold tabular-nums ${(result?.phase1.wfa.avgOosSharpe ?? 0) > 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {result ? result.phase1.wfa.avgOosSharpe.toFixed(2) : 'N/A'}
                    </span>
                  </div>
                  <div className="p-2 bg-slate-900/60 rounded border border-slate-800">
                    <span className="text-slate-500 block text-[10px]">WFER (Pardo):</span>
                    <span className={`font-semibold tabular-nums ${result?.phase1.wfa.isAdaptable ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {result ? `${result.phase1.wfa.wferPct.toFixed(1)}%` : 'N/A'}
                    </span>
                  </div>
                  <div className="p-2 bg-slate-900/60 rounded border border-slate-800">
                    <span className="text-slate-500 block text-[10px]">Test del Mono (p):</span>
                    <span className={`font-semibold tabular-nums ${result?.phase1.monkeyTest.alphaValidated ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {result ? `p = ${result.phase1.monkeyTest.pValueSharpe.toFixed(4)}` : 'N/A'}
                    </span>
                  </div>
                  <div className="p-2 bg-slate-900/60 rounded border border-slate-800">
                    <span className="text-slate-500 block text-[10px]">Caída CPS 1-Vela:</span>
                    <span className={`font-semibold tabular-nums ${result?.phase2.latencyCps.cpsPassed ? 'text-cyan-400' : 'text-rose-400'}`}>
                      {result ? `-${result.phase2.latencyCps.oneBarDecayPct.toFixed(1)}%` : 'N/A'}
                    </span>
                  </div>
                  <div className="p-2 bg-slate-900/60 rounded border border-slate-800">
                    <span className="text-slate-500 block text-[10px]">Hurst In-Sample:</span>
                    <span className="font-semibold text-cyan-300 tabular-nums">
                      {result ? `H = ${result.phase3.hurst.hurstExponent.toFixed(3)}` : 'N/A'}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            {/* Section 2 */}
            <div className="space-y-3">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
                <span className="text-cyan-400 font-mono">02.</span>
                <span>Reglas Operativas Estrictas (Checklist Binario)</span>
              </h3>
              <div className="p-4 bg-[#080c14] rounded-lg border border-slate-800 space-y-3">
                <div className="text-[11px] font-semibold text-cyan-300 font-mono">
                  GATILLOS DE ENTRADA (Validación Obligatoria del 100%):
                </div>
                <ul className="space-y-1.5 font-mono text-[11px] text-slate-300">
                  <li className="flex items-start gap-2">
                    <span className="text-emerald-400 font-bold">[✓]</span>
                    <span>Filtro de Régimen: Exponente de Hurst compatible y media de referencia sincronizada.</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="text-emerald-400 font-bold">[✓]</span>
                    <span>Gatillo de Entrada: Cierre confirmado de vela (prohibido anticipar en vela abierta sin cierre).</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="text-emerald-400 font-bold">[✓]</span>
                    <span>Filtro de Volumen: Volumen de la vela de entrada &gt; 1.50x el promedio móvil simple de 20 períodos.</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="text-emerald-400 font-bold">[✓]</span>
                    <span>Volatilidad Mínima: ATR(14) sobre el percentil 30 para evitar trampas en liquidez seca.</span>
                  </li>
                </ul>

                <div className="text-[11px] font-semibold text-rose-300 font-mono pt-2 border-t border-slate-800">
                  CONDICIONES DE SALIDA Y GESTIÓN DE STOP LOSS:
                </div>
                <ul className="space-y-1.5 font-mono text-[11px] text-slate-300">
                  <li className="flex items-start gap-2">
                    <span className="text-rose-400 font-bold">[!]</span>
                    <span>Stop Loss Estructural: Inamovible tras ser fijado en el momento de la entrada.</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="text-rose-400 font-bold">[!]</span>
                    <span>Trailing Stop por Volatilidad: Activado tras superar 1.5R para asegurar ganancias.</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="text-rose-400 font-bold">[!]</span>
                    <span>Invalidación de Hipótesis: Cierre de vela contrario a la señal anula la posición sin discrecionalidad.</span>
                  </li>
                </ul>
              </div>
            </div>

            {/* Section 3 */}
            <div className="space-y-3">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
                <span className="text-cyan-400 font-mono">03.</span>
                <span>Parámetros de Fricción y Ejecución DMA</span>
              </h3>
              <div className="p-4 bg-[#080c14] rounded-lg border border-slate-800 font-mono text-xs space-y-2">
                <div className="flex justify-between py-1 border-b border-slate-800">
                  <span className="text-slate-400">Slippage Modelado ({dataset.assetClass}):</span>
                  <span className="font-semibold text-cyan-300 tabular-nums">
                    {dataset.slippageBps.toFixed(1)} bps por lado ({(dataset.slippageBps / 100).toFixed(3)}%)
                  </span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800">
                  <span className="text-slate-400">Comisiones Modeladas ({dataset.assetClass}):</span>
                  <span className="font-semibold text-slate-200 tabular-nums">
                    {dataset.commissionBps.toFixed(1)} bps por lado ({(dataset.commissionBps * 2).toFixed(1)} bps round-trip)
                  </span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800">
                  <span className="text-slate-400">Fricción Total por Lado:</span>
                  <span className="font-semibold text-slate-200 tabular-nums">
                    {(dataset.commissionBps + dataset.slippageBps).toFixed(1)} bps
                  </span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800">
                  <span className="text-slate-400">Tipo de Orden Mandatoria:</span>
                  <span className="font-semibold text-slate-200">IOC (Immediate-or-Cancel) / Next-Bar Open (shift 1)</span>
                </div>
                <div className="flex justify-between py-1">
                  <span className="text-slate-400">Temporalidad &amp; Liquidez:</span>
                  <span className="font-semibold text-emerald-400">{tfLabel} · Cierre confirmado UTC</span>
                </div>
              </div>
            </div>

            {/* Section 4 */}
            <div className="space-y-3">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
                <span className="text-cyan-400 font-mono">04.</span>
                <span>Gestión de Capital y Riesgo Institucional (Grossman &amp; Zhou)</span>
              </h3>
              <div className="p-4 bg-[#080c14] rounded-lg border border-slate-800 space-y-3 font-mono text-xs">
                <p className="text-slate-300 font-sans leading-relaxed">
                  El dimensionamiento se calcula estrictamente por riesgo fijo de volatilidad (1.0% de capital por operación). Si la cartera sufre caídas de cresta a valle, se activan los interruptores automáticos:
                </p>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3 pt-1">
                  <div className="p-3 bg-slate-900/80 rounded border border-slate-800">
                    <span className="text-slate-400 text-[10px] block">Riesgo por Operación:</span>
                    <span className="text-base font-bold text-emerald-400">1.0% Capital</span>
                    <span className="text-[10px] text-slate-500 block mt-0.5">Apalancamiento máx 3.0x</span>
                  </div>
                  <div className="p-3 bg-amber-950/20 rounded border border-amber-900/40">
                    <span className="text-amber-300 text-[10px] block">Pérdida Diaria Máxima:</span>
                    <span className="text-base font-bold text-amber-400">-2.5% Capital</span>
                    <span className="text-[10px] text-slate-500 block mt-0.5">Bloqueo por 24 horas</span>
                  </div>
                  <div className="p-3 bg-rose-950/20 rounded border border-rose-900/40">
                    <span className="text-rose-300 text-[10px] block">Peak-to-Trough Kill Switch:</span>
                    <span className="text-base font-bold text-rose-400">Drawdown &ge; 15.0%</span>
                    <span className="text-[10px] text-slate-500 block mt-0.5">Desconexión Pasarela</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: PINE SCRIPT V5 */}
      {activeSubTab === 'pinescript' && (
        <div className="space-y-4">
          {/* Action Header */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 bg-[#111827] rounded-xl border border-slate-800">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Code2 className="w-4 h-4 text-cyan-400" />
                <span>Script Completo Pine Script v5 para TradingView</span>
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Libre de repintado (non-repainting), con alertas configurables y dashboard informativo renderizado en esquina superior derecha.
              </p>
            </div>

            <div className="flex items-center gap-2 shrink-0">
              <button
                onClick={handleCopyPine}
                className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-slate-200 bg-slate-800 hover:bg-slate-700 rounded-lg border border-slate-700 transition-colors cursor-pointer"
              >
                {copiedPine ? (
                  <>
                    <Check className="w-3.5 h-3.5 text-emerald-400" />
                    <span className="text-emerald-400">¡Copiado!</span>
                  </>
                ) : (
                  <>
                    <Copy className="w-3.5 h-3.5" />
                    <span>Copiar Código</span>
                  </>
                )}
              </button>

              <button
                onClick={handleDownloadPine}
                className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-white bg-cyan-600 hover:bg-cyan-500 rounded-lg shadow-sm transition-colors cursor-pointer"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Descargar .pine</span>
              </button>
            </div>
          </div>

          {/* Code Viewer */}
          <div className="rounded-xl border border-slate-800 bg-[#060910] overflow-hidden">
            <div className="px-4 py-2 bg-[#0c111c] border-b border-slate-800 text-[11px] font-mono text-slate-400 flex justify-between items-center">
              <span>QUANTLAB_PINE_V5.pine</span>
              <span className="text-cyan-400">@version=5 // non-repainting</span>
            </div>
            <pre className="p-4 overflow-x-auto max-h-[550px] font-mono text-xs text-slate-300 leading-relaxed select-all">
              <code>{phase4.pineScriptV5Code}</code>
            </pre>
          </div>

          {/* Setup Instructions */}
          <div className="p-4 rounded-xl border border-slate-800 bg-[#111827] space-y-2 text-xs">
            <span className="font-semibold text-white flex items-center gap-1.5">
              <Terminal className="w-4 h-4 text-cyan-400" />
              <span>Instrucciones de Instalación en TradingView:</span>
            </span>
            <ol className="list-decimal list-inside space-y-1 text-slate-400 font-mono text-[11px]">
              <li>Abre TradingView y selecciona el gráfico del activo deseado.</li>
              <li>Abre el editor inferior <strong>Pine Editor</strong>.</li>
              <li>Pega el código completo y haz clic en <strong>Guardar</strong> y <strong>Añadir al gráfico</strong>.</li>
              <li>El dashboard institucional se renderizará automáticamente en la esquina superior derecha con la paleta de colores de su ADN estocástico.</li>
            </ol>
          </div>
        </div>
      )}

      {/* TAB 3: LIVE DASHBOARD SIMULATION */}
      {activeSubTab === 'dashboard_simulation' && (
        <div className="space-y-4">
          <div className="p-4 bg-[#111827] rounded-xl border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Sliders className="w-4 h-4 text-cyan-400" />
                <span>Simulador en Tiempo Real del Panel de TradingView (`table.new`)</span>
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Representación fiel de cómo se renderiza la tabla en TradingView según el ADN estocástico del activo.
              </p>
            </div>

            {/* Interactive Signal Switcher */}
            <div className="flex items-center gap-1.5 p-1 bg-[#0b0f19] rounded-lg border border-slate-800 text-[11px] font-mono">
              <span className="text-slate-400 px-2">Probar Estado:</span>
              <button
                onClick={() => setSimulatedState('🟢 COMPRA ACTIVA (LONG)')}
                className={`px-2 py-1 rounded cursor-pointer ${
                  simulatedState.includes('COMPRA') ? 'bg-emerald-950 text-emerald-300 border border-emerald-800' : 'text-slate-400'
                }`}
              >
                🟢 Long
              </button>
              <button
                onClick={() => setSimulatedState('🔴 VENTA ACTIVA (SHORT)')}
                className={`px-2 py-1 rounded cursor-pointer ${
                  simulatedState.includes('VENTA') ? 'bg-rose-950 text-rose-300 border border-rose-800' : 'text-slate-400'
                }`}
              >
                🔴 Short
              </button>
              <button
                onClick={() => setSimulatedState('🛡️ MODO OBSERVADOR (CASH)')}
                className={`px-2 py-1 rounded cursor-pointer ${
                  simulatedState.includes('OBSERVADOR') ? 'bg-amber-950 text-amber-300 border border-amber-800' : 'text-slate-400'
                }`}
              >
                🛡️ Cash
              </button>
              <button
                onClick={() => setSimulatedState('⚡ TAKE PROFIT ALCANZADO')}
                className={`px-2 py-1 rounded cursor-pointer ${
                  simulatedState.includes('PROFIT') ? 'bg-cyan-950 text-cyan-300 border border-cyan-800' : 'text-slate-400'
                }`}
              >
                ⚡ TP
              </button>
            </div>
          </div>

          {/* Simulated TradingView Chart Canvas Area */}
          <div className="h-[460px] rounded-xl border border-slate-800 bg-[#0d1117] relative p-6 overflow-hidden flex flex-col justify-between">
            {/* Background Grid Lines simulating TradingView Chart */}
            <div className="absolute inset-0 opacity-15 pointer-events-none">
              <div className="w-full h-full grid grid-cols-6 grid-rows-6 border border-slate-700">
                {Array.from({ length: 36 }).map((_, i) => (
                  <div key={i} className="border-b border-r border-slate-700" />
                ))}
              </div>
            </div>

            {/* Simulated Watermark */}
            <div className="relative z-10 flex items-center justify-between text-slate-500 font-mono text-xs">
              <div className="flex items-center gap-2">
                <span className="text-white font-bold">{dataset.ticker}</span>
                <span>·</span>
                <span>{dataset.timeframe}</span>
                <span>·</span>
                <span>QUANTLAB CERTIFIED</span>
              </div>
              <span className="text-[11px] text-slate-600">TradingView Chart Viewport (Simulation)</span>
            </div>

            {/* THE RENDERED PINE SCRIPT TABLE (TOP RIGHT) */}
            <div className="absolute top-4 right-4 z-20 w-80 shadow-2xl rounded-lg overflow-hidden border border-slate-700 font-mono text-xs">
              {/* Header Cell */}
              <div
                style={{
                  backgroundColor: dnaTheme.headerBg,
                  color: dnaTheme.headerFg
                }}
                className="px-3.5 py-2 font-bold flex items-center justify-between tracking-wide text-[11px]"
              >
                <span>⚡ QUANTLAB INSTITUTIONAL</span>
                <span className="text-[9px] uppercase tracking-wider font-extrabold border border-current px-1 rounded">
                  CERTIFIED
                </span>
              </div>

              {/* Table Rows */}
              <div style={{ backgroundColor: dnaTheme.bgColor }} className="divide-y divide-slate-800/80 p-1">
                <div className="flex justify-between items-center px-3 py-1.5 text-[11px]">
                  <span className="text-slate-400">Estrategia:</span>
                  <span className="text-white font-semibold truncate max-w-[170px]" title={dataset?.name || 'Estrategia'}>
                    {dataset?.name || 'Estrategia'}
                  </span>
                </div>

                <div className="flex justify-between items-center px-3 py-1.5 text-[11px]">
                  <span className="text-slate-400">Régimen Fractal:</span>
                  <span
                    style={{ color: dnaTheme.primaryColor }}
                    className="font-bold text-[10px]"
                  >
                    {dnaTheme.label}
                  </span>
                </div>

                <div className="flex justify-between items-center px-3 py-1.5 text-[11px]">
                  <span className="text-slate-400">Estado Operativo:</span>
                  <span className={`font-bold ${
                    simulatedState.includes('COMPRA') || simulatedState.includes('LONG') ? 'text-emerald-400' :
                    simulatedState.includes('VENTA') || simulatedState.includes('SHORT') ? 'text-rose-400' :
                    simulatedState.includes('PROFIT') ? 'text-cyan-400' : 'text-amber-400'
                  }`}>
                    {simulatedState}
                  </span>
                </div>

                <div className="flex justify-between items-center px-3 py-1.5 text-[11px]">
                  <span className="text-slate-400">{liveSim.keyIndicatorLabel}:</span>
                  <span className="text-white font-semibold tabular-nums">
                    {liveSim.keyIndicatorValue}
                  </span>
                </div>

                <div className="flex justify-between items-center px-3 py-1.5 text-[11px]">
                  <span className="text-slate-400">Stop Loss Sugerido:</span>
                  <span className="text-amber-400 font-semibold tabular-nums">
                    {liveSim.suggestedStopLoss}
                  </span>
                </div>

                <div className="flex justify-between items-center px-3 py-1.5 text-[11px]">
                  <span className="text-slate-400">Riesgo Institucional:</span>
                  <span className="text-cyan-300 font-semibold">
                    {liveSim.riskPerTrade}
                  </span>
                </div>
              </div>
            </div>

            {/* Bottom Candle Simulation Silhouette */}
            <div className="relative z-10 flex items-center justify-between text-[11px] text-slate-500 font-mono">
              <span>Non-repainting verification: confirm_bars=true</span>
              <span>Posición: table.new(position.top_right)</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
