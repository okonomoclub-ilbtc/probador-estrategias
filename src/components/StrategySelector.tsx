/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useRef, useState } from 'react';
import {
  Upload,
  RotateCcw,
  CheckCircle2,
  AlertTriangle,
  Search,
  Layers,
  Clock,
  Loader2
} from 'lucide-react';
import {
  AssetClassId,
  StrategyDataset,
  StrategyPresetId,
  TimeframeId
} from '../quant_engine/types';
import {
  BATCH_PRESETS_BY_ASSET_CLASS,
  STRATEGY_TICKER_PRESETS,
  inferAssetClassFromTicker
} from '../quant_engine/datasets';

interface StrategySelectorProps {
  selectedId: StrategyPresetId;
  onSelectStrategy: (id: StrategyPresetId) => void;
  selectedTicker: string;
  selectedAssetClass: Exclude<AssetClassId, 'Custom CSV OHLCV'>;
  selectedTimeframe: TimeframeId;
  onSelectTickerAndTimeframe: (
    ticker: string,
    assetClass: Exclude<AssetClassId, 'Custom CSV OHLCV'>,
    timeframe: TimeframeId
  ) => void;
  onRunBatchAudit: (
    tickers: string[],
    assetClass: Exclude<AssetClassId, 'Custom CSV OHLCV'>,
    timeframe: TimeframeId
  ) => void;
  isLoadingData: boolean;
  isBatchRunning: boolean;
  dataError: string | null;
  dataset: StrategyDataset;
  hasCustomCsv: boolean;
  csvError: string | null;
  onUploadCsv: (csvText: string, filename: string) => void;
  onClearCsv: () => void;
}

export const StrategySelector: React.FC<StrategySelectorProps> = ({
  selectedId,
  onSelectStrategy,
  selectedTicker,
  selectedAssetClass,
  selectedTimeframe,
  onSelectTickerAndTimeframe,
  onRunBatchAudit,
  isLoadingData,
  isBatchRunning,
  dataError,
  dataset,
  hasCustomCsv,
  csvError,
  onUploadCsv,
  onClearCsv
}) => {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [customTickerInput, setCustomTickerInput] = useState<string>('');
  const [customAssetClass, setCustomAssetClass] =
    useState<Exclude<AssetClassId, 'Custom CSV OHLCV'>>(selectedAssetClass);
  const [batchInput, setBatchInput] = useState<string>(
    BATCH_PRESETS_BY_ASSET_CLASS[selectedAssetClass].join(', ')
  );

  const presets: { id: StrategyPresetId; label: string }[] = [
    { id: 'trend_momentum', label: '01. Macro Trend Momentum' },
    { id: 'mean_reversion_spread', label: '02. Cointegrated Pair Spread' },
    { id: 'overfitted_curvefit_trap', label: '03. Curve-Fitted Trap' },
    { id: 'random_walk_noise', label: '04. Random Walk Control' }
  ];

  const timeframes: TimeframeId[] = ['1D', '4H', '1H'];
  const tickerPresets = STRATEGY_TICKER_PRESETS[selectedId] || [];

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        onUploadCsv(reader.result, file.name);
      }
    };
    reader.readAsText(file);
    e.target.value = '';
  };

  const handleCustomTickerSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = customTickerInput.trim().toUpperCase();
    if (!trimmed) return;
    const inferred = inferAssetClassFromTicker(trimmed, customAssetClass);
    onSelectTickerAndTimeframe(trimmed, inferred, selectedTimeframe);
  };

  const handleBatchSubmit = () => {
    const list = batchInput
      .split(',')
      .map((s) => s.trim().toUpperCase())
      .filter(Boolean);
    if (list.length === 0) return;
    onRunBatchAudit(list, selectedAssetClass, selectedTimeframe);
  };

  const handlePresetBatch = (cls: Exclude<AssetClassId, 'Custom CSV OHLCV'>) => {
    const list = BATCH_PRESETS_BY_ASSET_CLASS[cls];
    setBatchInput(list.join(', '));
    onRunBatchAudit(list, cls, selectedTimeframe);
  };

  const integrity = dataset.integrityReport;

  return (
    <div className="bg-[#111827] border-b border-slate-800 p-5">
      <div className="max-w-7xl mx-auto space-y-4">
        {/* Top Row: Title & Strategy Tabs + CSV */}
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="text-xs font-semibold tracking-wider text-cyan-400 uppercase">
              Estrategia Vectorizada &amp; Delimitación Estricta por Activo (Ejecución shift(1))
            </div>
            <h1 className="text-xl font-bold text-white tracking-tight mt-0.5 flex items-center gap-2.5">
              <span>{dataset?.name || 'Cargando Estrategia...'}</span>
              <span className="text-xs font-mono px-2 py-0.5 rounded bg-cyan-950/80 border border-cyan-800/70 text-cyan-300">
                {selectedTicker} · {selectedTimeframe}
              </span>
            </h1>
            <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400 mt-1 font-mono">
              <span>Proveedor: {dataset?.providerUsed || 'Cargando...'}</span>
              <span aria-hidden="true">·</span>
              <span>Clase: {selectedAssetClass}</span>
              <span aria-hidden="true">·</span>
              <span>
                Fricción: {(dataset?.commissionBps ?? 0).toFixed(1)} + {(dataset?.slippageBps ?? 0).toFixed(1)} bps
              </span>
              {dataset?.baseParams && (
                <>
                  <span aria-hidden="true">·</span>
                  <span>
                    {dataset.baseParams.param1Name}: {dataset.baseParams.param1Val}, {dataset.baseParams.param2Name}: {dataset.baseParams.param2Val}
                  </span>
                </>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {/* Strategy Switcher */}
            <div className="flex flex-wrap items-center gap-1.5 p-1 bg-[#0b0f19] rounded-lg border border-slate-800">
              {presets.map((preset) => {
                const active = selectedId === preset.id;
                return (
                  <button
                    key={preset.id}
                    onClick={() => {
                      const nextDef = STRATEGY_TICKER_PRESETS[preset.id][0];
                      setCustomAssetClass(nextDef.assetClass);
                      setBatchInput(BATCH_PRESETS_BY_ASSET_CLASS[nextDef.assetClass].join(', '));
                      onSelectStrategy(preset.id);
                    }}
                    className={`px-3 py-1.5 text-xs font-medium rounded-md transition-all whitespace-nowrap shrink-0 cursor-pointer ${
                      active
                        ? 'bg-slate-800 text-white shadow-sm border border-slate-700'
                        : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
                    }`}
                  >
                    <span>{preset.label}</span>
                  </button>
                );
              })}
            </div>

            {/* Real OHLCV CSV Uploader */}
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,.txt,.tsv"
              onChange={handleFileChange}
              className="hidden"
            />
            <button
              onClick={() => fileInputRef.current?.click()}
              className="flex items-center gap-1.5 px-3 py-2 text-xs font-semibold text-cyan-300 bg-cyan-950/50 hover:bg-cyan-900/60 border border-cyan-800/60 rounded-lg transition-colors cursor-pointer whitespace-nowrap"
            >
              <Upload className="w-3.5 h-3.5" />
              <span>CSV Local (5+ años)</span>
            </button>

            {hasCustomCsv && (
              <button
                onClick={onClearCsv}
                className="flex items-center gap-1.5 px-3 py-2 text-xs font-semibold text-slate-300 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg transition-colors cursor-pointer whitespace-nowrap"
                title="Volver a descarga automática por ticker"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>Restaurar API</span>
              </button>
            )}
          </div>
        </div>

        {/* Explicit Ticker + Timeframe + Custom Ticker + Multi-Asset Batch Controls */}
        <div className="p-3.5 rounded-xl bg-[#0b0f19] border border-slate-800 space-y-3">
          <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-3">
            {/* Curated Ticker Buttons */}
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-[11px] font-mono uppercase tracking-wider text-slate-400 mr-1">
                Ticker Activo:
              </span>
              {tickerPresets.map((opt) => {
                const isSelected = !hasCustomCsv && selectedTicker === opt.ticker;
                return (
                  <button
                    key={opt.ticker}
                    disabled={isLoadingData}
                    onClick={() => {
                      setCustomAssetClass(opt.assetClass);
                      setBatchInput(BATCH_PRESETS_BY_ASSET_CLASS[opt.assetClass].join(', '));
                      onSelectTickerAndTimeframe(opt.ticker, opt.assetClass, selectedTimeframe);
                    }}
                    className={`px-2.5 py-1 text-xs font-mono rounded-md border transition-colors cursor-pointer whitespace-nowrap ${
                      isSelected
                        ? 'bg-cyan-950 text-cyan-200 border-cyan-600 font-semibold'
                        : 'bg-slate-900/70 text-slate-300 border-slate-800 hover:border-slate-600 hover:text-white'
                    }`}
                  >
                    {opt.ticker}
                  </button>
                );
              })}
            </div>

            {/* Timeframe Selector (1D, 4H, 1H) */}
            <div className="flex items-center gap-2 shrink-0">
              <span className="text-[11px] font-mono uppercase tracking-wider text-slate-400 flex items-center gap-1">
                <Clock className="w-3.5 h-3.5 text-cyan-400" />
                <span>Temporalidad:</span>
              </span>
              <div className="flex items-center gap-1 p-0.5 bg-slate-900 rounded-lg border border-slate-800">
                {timeframes.map((tf) => {
                  const active = selectedTimeframe === tf;
                  return (
                    <button
                      key={tf}
                      disabled={isLoadingData || hasCustomCsv}
                      onClick={() => onSelectTickerAndTimeframe(selectedTicker, selectedAssetClass, tf)}
                      className={`px-2.5 py-1 text-xs font-mono rounded transition-colors cursor-pointer ${
                        active
                          ? 'bg-cyan-600 text-white font-bold'
                          : 'text-slate-400 hover:text-white disabled:opacity-40'
                      }`}
                    >
                      {tf}
                    </button>
                  );
                })}
              </div>
              {isLoadingData && (
                <span className="flex items-center gap-1.5 text-xs font-mono text-cyan-400">
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>Descargando...</span>
                </span>
              )}
            </div>
          </div>

          {/* Second Row: Custom Ticker Input + Independent Multi-Ticker Batch Audit */}
          <div className="pt-2.5 border-t border-slate-800/80 flex flex-col lg:flex-row lg:items-center justify-between gap-3">
            {/* Custom Ticker Form */}
            <form onSubmit={handleCustomTickerSubmit} className="flex flex-wrap items-center gap-2">
              <label className="text-[11px] font-mono text-slate-400">
                Ticker Personalizado:
              </label>
              <input
                type="text"
                value={customTickerInput}
                onChange={(e) => setCustomTickerInput(e.target.value)}
                placeholder="Ej. AVAX/USDT, AAPL, GC=F / SI=F"
                className="px-2.5 py-1.5 text-xs font-mono bg-slate-900 border border-slate-700 rounded-md text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500 w-56"
              />
              <select
                value={customAssetClass}
                onChange={(e) => setCustomAssetClass(e.target.value as Exclude<AssetClassId, 'Custom CSV OHLCV'>)}
                className="px-2 py-1.5 text-xs font-mono bg-slate-900 border border-slate-700 rounded-md text-slate-200 focus:outline-none focus:border-cyan-500"
              >
                <option value="Crypto">Crypto (KuCoin / YF)</option>
                <option value="Commodities / Spread">Spread (Yahoo Join)</option>
                <option value="Equities">Equities / FX (Yahoo)</option>
                <option value="Synthetic Noise">Synthetic GBM</option>
              </select>
              <button
                type="submit"
                disabled={isLoadingData || !customTickerInput.trim()}
                className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-white bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-md transition-colors cursor-pointer disabled:opacity-50"
              >
                <Search className="w-3.5 h-3.5 text-cyan-400" />
                <span>Cargar Ticker</span>
              </button>
            </form>

            {/* Independent Multi-Ticker Batch Audit */}
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-[11px] font-mono text-slate-400 flex items-center gap-1">
                <Layers className="w-3.5 h-3.5 text-emerald-400" />
                <span>Lote Independiente:</span>
              </span>
              <input
                type="text"
                value={batchInput}
                onChange={(e) => setBatchInput(e.target.value)}
                className="px-2.5 py-1.5 text-xs font-mono bg-slate-900 border border-slate-700 rounded-md text-slate-200 focus:outline-none focus:border-emerald-500 w-64"
                title="Tickers separados por coma; cada uno se audita por separado en Fases 1, 2 y 3"
              />
              <button
                type="button"
                disabled={isBatchRunning || isLoadingData}
                onClick={handleBatchSubmit}
                className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-white bg-emerald-700 hover:bg-emerald-600 rounded-md transition-colors cursor-pointer disabled:opacity-50 whitespace-nowrap"
              >
                {isBatchRunning ? (
                  <>
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    <span>Auditando Lote...</span>
                  </>
                ) : (
                  <span>Comparar Por Activo</span>
                )}
              </button>
              <button
                type="button"
                disabled={isBatchRunning || isLoadingData}
                onClick={() => handlePresetBatch('Crypto')}
                className="px-2.5 py-1.5 text-[11px] font-mono text-cyan-300 bg-cyan-950/50 hover:bg-cyan-900/60 border border-cyan-800/60 rounded-md transition-colors cursor-pointer disabled:opacity-50 whitespace-nowrap"
                title="Ejecuta pipeline independiente para BTC/USDT, ETH/USDT, SOL/USDT y XRP/USDT"
              >
                Crypto 4x (BTC/ETH/SOL/XRP)
              </button>
            </div>
          </div>
        </div>

        {/* Temporal Integrity Audit Bar */}
        {integrity && (
          <div className={`px-3.5 py-2.5 rounded-lg border text-xs font-mono flex flex-wrap items-center justify-between gap-3 ${
            integrity.passed
              ? 'bg-[#0b0f19] border-slate-800 text-slate-300'
              : 'bg-rose-950/30 border-rose-800/50 text-rose-200'
          }`}>
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="flex items-center gap-1.5 font-semibold">
                {integrity.passed ? (
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                ) : (
                  <AlertTriangle className="w-3.5 h-3.5 text-rose-400 shrink-0" />
                )}
                <span>Auditoría OHLCV:</span>
              </span>
              <span className="text-white font-bold">{integrity.ticker || selectedTicker}</span>
              <span className="text-slate-600">|</span>
              <span className="text-cyan-300 font-semibold">{integrity.providerUsed || 'N/A'}</span>
              <span className="text-slate-600">|</span>
              <span className="text-slate-200">{integrity.timeframeLabel || selectedTimeframe}</span>
              <span className="text-slate-600">|</span>
              <span className="tabular-nums">{(integrity.rows ?? 0).toLocaleString()} velas</span>
              <span className="text-slate-600">|</span>
              <span className="tabular-nums">
                {(integrity.startTimestamp || 'N/A').slice(0, 10)} → {(integrity.endTimestamp || 'N/A').slice(0, 10)} ({(integrity.spanYears ?? 0).toFixed(2)} años)
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-3 text-[11px]">
              <span className={integrity.isMinSpanValid ? 'text-emerald-400' : 'text-rose-400'}>
                Hist &gt;5A: {integrity.isMinSpanValid ? 'OK' : 'FAIL'}
              </span>
              <span className={integrity.isMonotonicIncreasing ? 'text-emerald-400' : 'text-rose-400'}>
                Monotonía: {integrity.isMonotonicIncreasing ? 'OK' : 'FAIL'}
              </span>
              <span className={integrity.duplicateTimestamps === 0 ? 'text-emerald-400' : 'text-rose-400'}>
                Duplicados: {integrity.duplicateTimestamps ?? 0}
              </span>
              <span className={integrity.ohlcConsistencyErrors === 0 ? 'text-emerald-400' : 'text-rose-400'}>
                OHLC Err: {integrity.ohlcConsistencyErrors ?? 0}
              </span>
            </div>
          </div>
        )}

        {(dataError || csvError) && (
          <div className="px-3.5 py-2 rounded-lg bg-rose-950/40 border border-rose-800/60 text-xs text-rose-200 font-mono">
            {csvError ? `Error CSV: ${csvError}` : `Aviso de evaluación (${selectedTicker} ${selectedTimeframe}): ${dataError}`}
          </div>
        )}

        {integrity && !integrity.isMinSpanValid && (
          <div className="px-3.5 py-2 rounded-lg bg-amber-950/30 border border-amber-800/50 text-xs text-amber-200 font-mono">
            Aviso de cobertura: {(integrity.errors || []).join(' · ') || 'Historial inferior a 5 años'}
          </div>
        )}

        <p className="text-xs text-slate-400 leading-relaxed max-w-4xl">
          {dataset?.description || ''}
        </p>
      </div>
    </div>
  );
};
