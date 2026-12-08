/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useRef, useState } from 'react';
import { Header } from './components/Header';
import { StrategySelector } from './components/StrategySelector';
import { PipelineOverview } from './components/PipelineOverview';
import { Phase1View } from './components/Phase1View';
import { Phase2View } from './components/Phase2View';
import { Phase3View } from './components/Phase3View';
import { Phase4View } from './components/Phase4View';
import { LiteratureView } from './components/LiteratureView';
import { PythonCodeViewer } from './components/PythonCodeViewer';
import {
  DEFAULT_TICKER_BY_STRATEGY,
  PRESET_DATASETS,
  inferAssetClassFromTicker,
  runIndependentMultiTickerBatch
} from './quant_engine/datasets';
import { parseOHLCVCsv } from './quant_engine/data_validator';
import {
  AssetClassId,
  BatchTickerAuditRow,
  FullTorturePipelineResult,
  StrategyDataset,
  StrategyPresetId,
  TimeframeId
} from './quant_engine/types';

export default function App() {
  const initialSelection = DEFAULT_TICKER_BY_STRATEGY.trend_momentum;

  const [selectedId, setSelectedId] = useState<StrategyPresetId>('trend_momentum');
  const [selectedTicker, setSelectedTicker] = useState<string>(initialSelection.ticker);
  const [selectedAssetClass, setSelectedAssetClass] = useState<
    Exclude<AssetClassId, 'Custom CSV OHLCV'>
  >(initialSelection.assetClass);
  const [selectedTimeframe, setSelectedTimeframe] = useState<TimeframeId>(
    initialSelection.timeframe
  );

  const [activeTab, setActiveTab] = useState<string>('overview');
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [isLoadingData, setIsLoadingData] = useState<boolean>(true);
  const [dataError, setDataError] = useState<string | null>(null);
  const [reloadNonce, setReloadNonce] = useState<number>(0);

  const [dataset, setDataset] = useState<StrategyDataset>(() => PRESET_DATASETS.trend_momentum);
  const [pipelineResult, setPipelineResult] = useState<FullTorturePipelineResult | null>(null);

  const [batchResults, setBatchResults] = useState<BatchTickerAuditRow[]>([]);
  const [batchErrors, setBatchErrors] = useState<Array<{ ticker: string; error: string }>>([]);
  const [isBatchRunning, setIsBatchRunning] = useState<boolean>(false);

  const [customCsv, setCustomCsv] = useState<{
    text: string;
    filename: string;
  } | null>(null);
  const [csvError, setCsvError] = useState<string | null>(null);

  const fetchSeqRef = useRef<number>(0);
  const skipFetchKeyRef = useRef<string | null>(null);

  // Automatic real evaluation via Python institutional engine (py -3.11 src/python_modules/pipeline_api.py)
  useEffect(() => {
    const currentKey = `${selectedId}::${selectedTicker}::${selectedAssetClass}::${selectedTimeframe}::${customCsv ? customCsv.filename : 'none'}::${reloadNonce}`;
    if (skipFetchKeyRef.current === currentKey) {
      skipFetchKeyRef.current = null;
      return;
    }

    const requestId = ++fetchSeqRef.current;
    let cancelled = false;

    setIsLoadingData(true);
    setDataError(null);

    const payload: {
      strategy: StrategyPresetId;
      ticker: string;
      timeframe: TimeframeId;
      assetClass: string;
      csvContent?: string;
    } = {
      strategy: selectedId,
      ticker: customCsv ? customCsv.filename : selectedTicker,
      timeframe: selectedTimeframe,
      assetClass: customCsv ? 'Custom CSV OHLCV' : selectedAssetClass,
      ...(customCsv ? { csvContent: customCsv.text } : {})
    };

    fetch('/api/pipeline/evaluate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
      .then(async (res) => {
        if (!res.ok) {
          const errData = await res.json().catch(() => ({}));
          throw new Error(errData.error || `HTTP ${res.status}: Error en pipeline de Python`);
        }
        return res.json();
      })
      .then((data: { dataset: StrategyDataset; pipelineResult: FullTorturePipelineResult }) => {
        if (cancelled || requestId !== fetchSeqRef.current) return;
        setDataset(data.dataset);
        setPipelineResult(data.pipelineResult);
        setIsLoadingData(false);
      })
      .catch((err) => {
        if (cancelled || requestId !== fetchSeqRef.current) return;
        setDataError(err instanceof Error ? err.message : 'Error evaluando estrategia en Python.');
        setIsLoadingData(false);
      });

    return () => {
      cancelled = true;
    };
  }, [selectedId, selectedTicker, selectedAssetClass, selectedTimeframe, customCsv, reloadNonce]);

  const handleRunTorture = () => {
    setDataError(null);
    setPipelineResult(null);
    setIsLoadingData(true);
    setIsRunning(true);
    setReloadNonce((n) => n + 1);
    setTimeout(() => {
      setIsRunning(false);
    }, 400);
  };

  const handleSelectStrategy = (id: StrategyPresetId) => {
    const def = DEFAULT_TICKER_BY_STRATEGY[id];
    setDataError(null);
    setPipelineResult(null);
    setIsLoadingData(true);
    setSelectedId(id);
    setSelectedTicker(def.ticker);
    setSelectedAssetClass(def.assetClass);
    setSelectedTimeframe(def.timeframe);
    setCustomCsv(null);
    setCsvError(null);
    setBatchResults([]);
    setBatchErrors([]);
  };

  const handleSelectTickerAndTimeframe = (
    ticker: string,
    assetClass: Exclude<AssetClassId, 'Custom CSV OHLCV'>,
    timeframe: TimeframeId
  ) => {
    setCustomCsv(null);
    setCsvError(null);
    setDataError(null);
    setPipelineResult(null);
    setIsLoadingData(true);
    setSelectedTicker(ticker.trim().toUpperCase());
    setSelectedAssetClass(assetClass);
    setSelectedTimeframe(timeframe);
  };

  const handleRunBatchAudit = async (
    tickers: string[],
    assetClass: Exclude<AssetClassId, 'Custom CSV OHLCV'>,
    timeframe: TimeframeId
  ) => {
    setIsBatchRunning(true);
    setCustomCsv(null);
    setCsvError(null);
    setDataError(null);

    try {
      const res = await runIndependentMultiTickerBatch(selectedId, tickers, assetClass, timeframe);
      setBatchResults(res.rows);
      setBatchErrors(res.errors);

      if (res.rows.length > 0) {
        const first = res.rows[0];
        const nextClass = inferAssetClassFromTicker(first.ticker, assetClass);
        const nextKey = `${selectedId}::${first.ticker}::${nextClass}::${first.timeframe}::none::${reloadNonce}`;
        skipFetchKeyRef.current = nextKey;
        setSelectedTicker(first.ticker);
        setSelectedAssetClass(nextClass);
        setSelectedTimeframe(first.timeframe);
        setDataset(first.dataset);
        setPipelineResult(first.fullResult);
      }
      setActiveTab('overview');
    } catch (err) {
      setDataError(
        err instanceof Error ? err.message : 'Error ejecutando el lote independiente por activo.'
      );
    } finally {
      setIsBatchRunning(false);
    }
  };

  const handleInspectBatchRow = (row: BatchTickerAuditRow) => {
    const nextClass = inferAssetClassFromTicker(row.ticker, selectedAssetClass);
    const nextKey = `${selectedId}::${row.ticker}::${nextClass}::${row.timeframe}::none::${reloadNonce}`;
    skipFetchKeyRef.current = nextKey;
    setCustomCsv(null);
    setCsvError(null);
    setSelectedTicker(row.ticker);
    setSelectedAssetClass(nextClass);
    setSelectedTimeframe(row.timeframe);
    setDataset(row.dataset);
    setPipelineResult(row.fullResult);
  };

  const handleUploadCsv = (csvText: string, filename: string) => {
    try {
      const parsed = parseOHLCVCsv(csvText, filename);
      if (!parsed.report.passed) {
        setCsvError(parsed.report.errors.join(' | '));
      } else {
        setCsvError(null);
      }
      setDataError(null);
      setPipelineResult(null);
      setIsLoadingData(true);
      setCustomCsv({ text: csvText, filename });
      setReloadNonce((n) => n + 1);
    } catch (err) {
      setCsvError(err instanceof Error ? err.message : 'No se pudo procesar el archivo CSV.');
    }
  };

  const handleClearCsv = () => {
    setCustomCsv(null);
    setCsvError(null);
    setDataError(null);
    setPipelineResult(null);
    setIsLoadingData(true);
    setReloadNonce((n) => n + 1);
  };

  return (
    <div className="min-h-screen bg-[#080c14] text-slate-200 flex flex-col font-sans antialiased selection:bg-cyan-500 selection:text-black">
      <Header
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        onRunTorture={handleRunTorture}
        isRunning={isRunning || isLoadingData || isBatchRunning}
      />

      <StrategySelector
        selectedId={selectedId}
        onSelectStrategy={handleSelectStrategy}
        selectedTicker={selectedTicker}
        selectedAssetClass={selectedAssetClass}
        selectedTimeframe={selectedTimeframe}
        onSelectTickerAndTimeframe={handleSelectTickerAndTimeframe}
        onRunBatchAudit={handleRunBatchAudit}
        isLoadingData={isLoadingData}
        isBatchRunning={isBatchRunning}
        dataError={dataError}
        dataset={dataset}
        hasCustomCsv={customCsv !== null}
        csvError={csvError}
        onUploadCsv={handleUploadCsv}
        onClearCsv={handleClearCsv}
      />

      <main className="flex-1 max-w-7xl w-full mx-auto p-4 md:p-6 space-y-6">
        {dataError && (
          <div className="bg-rose-950/40 border border-rose-500/50 rounded-xl p-6 text-center space-y-3 shadow-lg">
            <div className="flex items-center justify-center gap-2 text-rose-400 font-bold text-sm">
              <span>Aviso del Pipeline Institucional:</span>
            </div>
            <p className="text-rose-200 font-mono text-xs max-w-2xl mx-auto break-words leading-relaxed">
              {dataError}
            </p>
            <div className="pt-2">
              <button
                onClick={() => setReloadNonce((n) => n + 1)}
                className="px-4 py-2 bg-rose-600/40 hover:bg-rose-600/60 text-white border border-rose-500/60 rounded-lg text-xs font-mono transition-all cursor-pointer"
              >
                Reintentar Evaluación
              </button>
            </div>
          </div>
        )}

        {isLoadingData && (
          <div className="flex flex-col items-center justify-center py-28 space-y-4">
            <div className="w-12 h-12 border-4 border-cyan-500 border-t-transparent rounded-full animate-spin" />
            <div className="text-center space-y-1">
              <p className="text-sm font-mono text-cyan-400 font-semibold">
                Evaluando nuevo ticker en Python ({selectedTicker} · {selectedTimeframe})...
              </p>
              <p className="text-xs font-mono text-slate-500">
                Auditoría temporal, shift(1), walk-forward, CPCV, Hurst y Pine Script v5...
              </p>
            </div>
          </div>
        )}

        {!isLoadingData && !dataError && pipelineResult && activeTab === 'overview' && (
          <PipelineOverview
            result={pipelineResult}
            dataset={dataset}
            batchResults={batchResults}
            batchErrors={batchErrors}
            onInspectBatchRow={handleInspectBatchRow}
            onNavigateTab={setActiveTab}
          />
        )}

        {!isLoadingData && !dataError && pipelineResult && activeTab === 'phase1' && (
          <Phase1View
            split={pipelineResult.phase1.split}
            wfa={pipelineResult.phase1.wfa}
            robustness={pipelineResult.phase1.robustness}
            monkeyTest={pipelineResult.phase1.monkeyTest}
            stressDecay={pipelineResult.phase1.stressDecay}
          />
        )}

        {!isLoadingData && !dataError && pipelineResult && activeTab === 'phase2' && (
          <Phase2View
            cpcv={pipelineResult.phase2.cpcv}
            regimeAnova={pipelineResult.phase2.regimeAnova}
            latencyCps={pipelineResult.phase2.latencyCps}
            rademacher={pipelineResult.phase2.rademacher}
          />
        )}

        {!isLoadingData && !dataError && pipelineResult && activeTab === 'phase3' && (
          <Phase3View
            hurst={pipelineResult.phase3.hurst}
            ou={pipelineResult.phase3.ornsteinUhlenbeck}
            routing={pipelineResult.phase3.routing}
          />
        )}

        {!isLoadingData && !dataError && pipelineResult && activeTab === 'phase4' && (
          <Phase4View
            phase4={pipelineResult.phase4}
            dataset={dataset}
            result={pipelineResult}
            onNavigateTab={setActiveTab}
          />
        )}

        {activeTab === 'literature' && <LiteratureView />}

        {activeTab === 'python_code' && <PythonCodeViewer />}
      </main>

      <footer className="border-t border-slate-800/80 bg-[#070a10] py-6 px-6 mt-12 text-center text-xs text-slate-500 font-mono">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div>
            <span>QuantLab Institutional Validation Engine</span>
            <span className="mx-2" aria-hidden="true">·</span>
            <span>Estadística Financiera No Discrecional</span>
          </div>
          <div className="text-slate-400">
            Fundamentado en Pardo (2008), López de Prado (2014, 2018), Aronson (2006) y Grech &amp; Mazur (2013)
          </div>
        </div>
      </footer>
    </div>
  );
}
