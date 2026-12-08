/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 * datasets.ts - Ticker Delimited OHLCV Ingestion, Strategy Evaluation & Independent Batch Runner
 */

import {
  AssetClassId,
  BatchTickerAuditRow,
  DataIntegrityReport,
  FullTorturePipelineResult,
  MarketBar,
  StrategyDataset,
  StrategyPresetId,
  TickerOption,
  TimeframeId
} from './types';
import { validateOHLCVIntegrity } from './data_validator';
import { getStrategyMetadata, runStrategyById } from './strategies_engine';
import { calcProfitFactor, calcSharpe } from './torture_math';

export const CRYPTO_TICKERS: TickerOption[] = [
  { ticker: 'BTC/USDT', label: 'Bitcoin (BTC/USDT)', assetClass: 'Crypto' },
  { ticker: 'ETH/USDT', label: 'Ethereum (ETH/USDT)', assetClass: 'Crypto' },
  { ticker: 'SOL/USDT', label: 'Solana (SOL/USDT)', assetClass: 'Crypto' },
  { ticker: 'XRP/USDT', label: 'Ripple (XRP/USDT)', assetClass: 'Crypto' }
];

export const SPREAD_TICKERS: TickerOption[] = [
  { ticker: 'BZ=F / CL=F', label: 'Brent / WTI (BZ=F / CL=F)', assetClass: 'Commodities / Spread' },
  { ticker: 'GC=F / SI=F', label: 'Oro / Plata (GC=F / SI=F)', assetClass: 'Commodities / Spread' },
  { ticker: 'GLD / SLV', label: 'SPDR Gold / Silver (GLD / SLV)', assetClass: 'Commodities / Spread' },
  { ticker: 'EURUSD=X / GBPUSD=X', label: 'EUR/USD vs GBP/USD', assetClass: 'Commodities / Spread' }
];

export const EQUITIES_TICKERS: TickerOption[] = [
  { ticker: 'SPY', label: 'S&P 500 ETF (SPY)', assetClass: 'Equities' },
  { ticker: 'QQQ', label: 'Nasdaq 100 ETF (QQQ)', assetClass: 'Equities' },
  { ticker: 'EURUSD=X', label: 'EUR/USD Spot (EURUSD=X)', assetClass: 'Equities' },
  { ticker: 'TLT', label: 'US 20Y Treasury (TLT)', assetClass: 'Equities' }
];

export const SYNTHETIC_TICKERS: TickerOption[] = [
  { ticker: 'GBM-SEED-42', label: 'GBM H=0.50 (Seed 42)', assetClass: 'Synthetic Noise' },
  { ticker: 'GBM-SEED-101', label: 'GBM H=0.50 (Seed 101)', assetClass: 'Synthetic Noise' },
  { ticker: 'GBM-SEED-777', label: 'GBM H=0.50 (Seed 777)', assetClass: 'Synthetic Noise' }
];

export const STRATEGY_TICKER_PRESETS: Record<StrategyPresetId, TickerOption[]> = {
  trend_momentum: [...CRYPTO_TICKERS, ...EQUITIES_TICKERS.slice(0, 3)],
  mean_reversion_spread: [...SPREAD_TICKERS, ...CRYPTO_TICKERS.slice(0, 2)],
  overfitted_curvefit_trap: [...EQUITIES_TICKERS, ...CRYPTO_TICKERS.slice(0, 2)],
  random_walk_noise: [...SYNTHETIC_TICKERS, ...EQUITIES_TICKERS.slice(0, 2), ...CRYPTO_TICKERS.slice(0, 2)]
};

export const DEFAULT_TICKER_BY_STRATEGY: Record<
  StrategyPresetId,
  { ticker: string; assetClass: Exclude<AssetClassId, 'Custom CSV OHLCV'>; timeframe: TimeframeId }
> = {
  trend_momentum: { ticker: 'BTC/USDT', assetClass: 'Crypto', timeframe: '1D' },
  mean_reversion_spread: { ticker: 'BZ=F / CL=F', assetClass: 'Commodities / Spread', timeframe: '1D' },
  overfitted_curvefit_trap: { ticker: 'SPY', assetClass: 'Equities', timeframe: '1D' },
  random_walk_noise: { ticker: 'GBM-SEED-42', assetClass: 'Synthetic Noise', timeframe: '1D' }
};

export const BATCH_PRESETS_BY_ASSET_CLASS: Record<
  Exclude<AssetClassId, 'Custom CSV OHLCV'>,
  string[]
> = {
  Crypto: ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'XRP/USDT'],
  'Commodities / Spread': ['BZ=F / CL=F', 'GC=F / SI=F', 'GLD / SLV'],
  Equities: ['SPY', 'QQQ', 'EURUSD=X'],
  'Synthetic Noise': ['GBM-SEED-42', 'GBM-SEED-101', 'GBM-SEED-777']
};

export function inferAssetClassFromTicker(
  ticker: string,
  fallbackClass: Exclude<AssetClassId, 'Custom CSV OHLCV'> = 'Equities'
): Exclude<AssetClassId, 'Custom CSV OHLCV'> {
  const clean = ticker.trim().toUpperCase();
  if (clean.startsWith('GBM-')) return 'Synthetic Noise';
  if (clean.includes('/') && !clean.endsWith('/USDT') && !clean.endsWith('/USD') && !clean.endsWith('/BTC')) {
    return 'Commodities / Spread';
  }
  if (clean.endsWith('/USDT') || clean.endsWith('-USDT') || clean.endsWith('-USD')) {
    return 'Crypto';
  }
  if (clean.includes('/')) {
    const parts = clean.split('/').map(s => s.trim());
    if (parts.length === 2 && !['USDT', 'USD', 'USDC', 'BTC', 'ETH'].includes(parts[1])) {
      return 'Commodities / Spread';
    }
    return 'Crypto';
  }
  return fallbackClass;
}

export function getFrictionByAssetClass(assetClass: AssetClassId): {
  commissionBps: number;
  slippageBps: number;
} {
  switch (assetClass) {
    case 'Crypto':
      return { commissionBps: 10.0, slippageBps: 5.0 };
    case 'Commodities / Spread':
      return { commissionBps: 2.5, slippageBps: 3.0 };
    case 'Equities':
      return { commissionBps: 1.0, slippageBps: 1.5 };
    default:
      return { commissionBps: 2.5, slippageBps: 2.0 };
  }
}

function createPrng(seed: number) {
  let s = seed % 2147483647;
  if (s <= 0) s += 2147483646;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

function gaussianRandom(prng: () => number, mean = 0, std = 1): number {
  const u1 = Math.max(1e-12, prng());
  const u2 = prng();
  const z0 = Math.sqrt(-2.0 * Math.log(u1)) * Math.cos(2.0 * Math.PI * u2);
  return mean + z0 * std;
}

function buildTradingCalendarDates(count: number, startUtcYear = 2021): string[] {
  const dates: string[] = [];
  const cursor = new Date(Date.UTC(startUtcYear, 0, 4));
  while (dates.length < count) {
    const day = cursor.getUTCDay();
    if (day !== 0 && day !== 6) {
      dates.push(cursor.toISOString().split('T')[0]);
    }
    cursor.setUTCDate(cursor.getUTCDate() + 1);
  }
  return dates;
}

function makeOhlcCandle(
  timestamp: string,
  prevClose: number,
  nextClose: number,
  prng: () => number,
  volScale: number,
  secondaryClose?: number
): MarketBar {
  const openGap = gaussianRandom(prng, 0, volScale * 0.25);
  const open = Math.max(0.5, prevClose * (1.0 + openGap));
  const close = Math.max(0.5, nextClose);
  const bodyHi = Math.max(open, close);
  const bodyLo = Math.min(open, close);
  const upperWick = Math.abs(gaussianRandom(prng, 0, volScale * 0.45)) * bodyHi;
  const lowerWick = Math.abs(gaussianRandom(prng, 0, volScale * 0.45)) * bodyLo;
  const high = bodyHi + upperWick;
  const low = Math.max(0.25, bodyLo - lowerWick);
  const moveRatio = Math.abs(close - open) / Math.max(1e-6, open);
  const volume = Math.round(12000 * (1.0 + moveRatio * 65.0 + prng() * 0.5));

  return {
    timestamp,
    open,
    high,
    low,
    close,
    volume,
    ...(secondaryClose !== undefined ? { secondaryClose } : {})
  };
}

function buildTrendOhlcvBars(): MarketBar[] {
  const prng = createPrng(101);
  const dates = buildTradingCalendarDates(1350, 2021);
  const bars: MarketBar[] = [];
  let price = 100.0;
  let momentum = 0.0006;

  for (let i = 0; i < dates.length; i++) {
    const shock = gaussianRandom(prng, 0, 0.011);
    momentum = 0.82 * momentum + 0.18 * shock + (i % 240 < 140 ? 0.00045 : -0.0002);
    const nextClose = Math.max(10.0, price * (1.0 + momentum + shock * 0.55));
    bars.push(makeOhlcCandle(dates[i], price, nextClose, prng, 0.011));
    price = nextClose;
  }
  return bars;
}

function buildPairSpreadOhlcvBars(): MarketBar[] {
  const prng = createPrng(202);
  const dates = buildTradingCalendarDates(1350, 2021);
  const bars: MarketBar[] = [];
  let p2 = 75.0;
  let spread = 0.0;
  const theta = 0.18;
  const sigma = 0.018;

  for (let i = 0; i < dates.length; i++) {
    const r2 = gaussianRandom(prng, 0.0001, 0.009);
    p2 = Math.max(10.0, p2 * (1.0 + r2));
    spread = spread * (1.0 - theta) + gaussianRandom(prng, 0, sigma);
    const prevP1 = bars.length > 0 ? bars[bars.length - 1].close : p2;
    const p1 = Math.max(10.0, p2 * Math.exp(spread));
    bars.push(makeOhlcCandle(dates[i], prevP1, p1, prng, 0.012, p2));
  }
  return bars;
}

function buildChoppyFxOhlcvBars(): MarketBar[] {
  const prng = createPrng(303);
  const dates = buildTradingCalendarDates(1350, 2021);
  const bars: MarketBar[] = [];
  let price = 1.12;

  for (let i = 0; i < dates.length; i++) {
    const regimeShift = i < 900 ? 0.00015 : -0.00018;
    const ret = gaussianRandom(prng, regimeShift, 0.0075);
    const nextClose = Math.max(0.5, price * (1.0 + ret));
    bars.push(makeOhlcCandle(dates[i], price, nextClose, prng, 0.0075));
    price = nextClose;
  }
  return bars;
}

function buildRandomWalkOhlcvBars(): MarketBar[] {
  const prng = createPrng(404);
  const dates = buildTradingCalendarDates(1350, 2021);
  const bars: MarketBar[] = [];
  let price = 100.0;

  for (let i = 0; i < dates.length; i++) {
    const whiteNoise = gaussianRandom(prng, 0, 0.0125);
    const nextClose = Math.max(10.0, price * (1.0 + whiteNoise));
    bars.push(makeOhlcCandle(dates[i], price, nextClose, prng, 0.0125));
    price = nextClose;
  }
  return bars;
}

export interface BuildDatasetOptions {
  ticker?: string;
  timeframe?: TimeframeId;
  providerUsed?: string;
  assetClass?: AssetClassId;
  commissionBps?: number;
  slippageBps?: number;
  fallbackTriggered?: boolean;
  fallbackReason?: string;
}

export function buildDatasetFromOHLCV(
  id: StrategyPresetId,
  bars: MarketBar[],
  integrityReport?: DataIntegrityReport,
  options: BuildDatasetOptions = {}
): StrategyDataset {
  const meta = getStrategyMetadata(id);
  const defaultSel = DEFAULT_TICKER_BY_STRATEGY[id];
  const assetClass: AssetClassId = options.assetClass || (integrityReport?.isCustomCsv ? 'Custom CSV OHLCV' : defaultSel.assetClass);
  const friction = getFrictionByAssetClass(assetClass);
  const commissionBps = options.commissionBps ?? integrityReport?.commissionBps ?? friction.commissionBps;
  const slippageBps = options.slippageBps ?? integrityReport?.slippageBps ?? friction.slippageBps;
  const ticker = options.ticker || integrityReport?.ticker || defaultSel.ticker;
  const timeframe: TimeframeId = options.timeframe || integrityReport?.timeframe || defaultSel.timeframe;
  const providerUsed =
    options.providerUsed ||
    integrityReport?.providerUsed ||
    (assetClass === 'Synthetic Noise' ? 'GBM Determinista (H=0.50)' : 'Serie Benchmark Inicial');

  const report =
    integrityReport ||
    validateOHLCVIntegrity(bars, providerUsed, false, 5.0, {
      ticker,
      providerUsed,
      timeframe,
      commissionBps,
      slippageBps,
      fallbackTriggered: options.fallbackTriggered,
      fallbackReason: options.fallbackReason
    });

  const exec = runStrategyById(
    id,
    bars,
    meta.baseParams.param1Val,
    meta.baseParams.param2Val,
    0,
    slippageBps,
    commissionBps
  );

  return {
    id,
    name: meta.name,
    ticker,
    timeframe,
    providerUsed,
    assetName: `${ticker} (${timeframe})`,
    assetClass,
    commissionBps,
    slippageBps,
    description: meta.description,
    expectedOutcome: meta.expectedOutcome,
    bars,
    strategyReturns: exec.netReturns,
    marketReturns: exec.marketOpenReturns,
    tradeSignals: exec.rawSignals,
    integrityReport: report,
    baseParams: meta.baseParams
  };
}

interface ApiMarketDataPayload {
  ticker: string;
  assetClass: Exclude<AssetClassId, 'Custom CSV OHLCV'>;
  timeframe: TimeframeId;
  timeframeLabel: string;
  providerUsed: string;
  fallbackTriggered: boolean;
  fallbackReason?: string;
  commissionBps: number;
  slippageBps: number;
  droppedOpenBar: boolean;
  bars: MarketBar[];
  error?: string;
}

export async function fetchLiveDataset(
  strategyId: StrategyPresetId,
  ticker: string,
  assetClass: Exclude<AssetClassId, 'Custom CSV OHLCV'>,
  timeframe: TimeframeId
): Promise<StrategyDataset> {
  const params = new URLSearchParams({
    assetClass,
    ticker: ticker.trim().toUpperCase(),
    timeframe
  });

  const resp = await fetch(`/api/market-data?${params.toString()}`);
  const payload = (await resp.json()) as ApiMarketDataPayload;
  if (!resp.ok || payload.error || !Array.isArray(payload.bars) || payload.bars.length === 0) {
    throw new Error(payload.error || `Error HTTP ${resp.status} descargando ${ticker} (${timeframe}).`);
  }

  const report = validateOHLCVIntegrity(payload.bars, payload.providerUsed, false, 5.0, {
    ticker: payload.ticker,
    providerUsed: payload.providerUsed,
    timeframe: payload.timeframe,
    commissionBps: payload.commissionBps,
    slippageBps: payload.slippageBps,
    fallbackTriggered: payload.fallbackTriggered,
    fallbackReason: payload.fallbackReason
  });

  return buildDatasetFromOHLCV(strategyId, payload.bars, report, {
    ticker: payload.ticker,
    timeframe: payload.timeframe,
    providerUsed: payload.providerUsed,
    assetClass: payload.assetClass,
    commissionBps: payload.commissionBps,
    slippageBps: payload.slippageBps,
    fallbackTriggered: payload.fallbackTriggered,
    fallbackReason: payload.fallbackReason
  });
}

export async function runIndependentMultiTickerBatch(
  strategyId: StrategyPresetId,
  tickers: string[],
  assetClass: Exclude<AssetClassId, 'Custom CSV OHLCV'>,
  timeframe: TimeframeId
): Promise<{ rows: BatchTickerAuditRow[]; errors: Array<{ ticker: string; error: string }> }> {
  const uniqueTickers = Array.from(new Set(tickers.map(t => t.trim().toUpperCase()).filter(Boolean)));
  const rows: BatchTickerAuditRow[] = [];
  const errors: Array<{ ticker: string; error: string }> = [];

  for (const tk of uniqueTickers) {
    try {
      const effectiveClass = inferAssetClassFromTicker(tk, assetClass);
      const resp = await fetch('/api/pipeline/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          strategy: strategyId,
          ticker: tk,
          assetClass: effectiveClass,
          timeframe
        })
      });

      if (!resp.ok) {
        const errPayload = await resp.json().catch(() => ({}));
        throw new Error(errPayload.error || `Error HTTP ${resp.status}`);
      }

      const { dataset: ds, pipelineResult: fullResult } = (await resp.json()) as {
        dataset: StrategyDataset;
        pipelineResult: FullTorturePipelineResult;
      };

      const sharpeNet = fullResult.phase1.robustness.baseSharpe ?? 0.0;
      const profitFactor = fullResult.phase1.robustness.baseProfitFactor ?? 1.0;
      const rep = ds.integrityReport;

      rows.push({
        ticker: ds.ticker,
        timeframe: ds.timeframe,
        assetClass: ds.assetClass,
        providerUsed: ds.providerUsed,
        startTimestamp: rep?.startTimestamp || ds.bars[0]?.timestamp || 'N/A',
        endTimestamp: rep?.endTimestamp || ds.bars[ds.bars.length - 1]?.timestamp || 'N/A',
        rows: rep?.rows ?? ds.bars.length,
        spanYears: rep?.spanYears ?? 0,
        isMinSpanValid: rep?.isMinSpanValid ?? false,
        sharpeNet,
        profitFactor,
        wferPct: fullResult.phase1.wfa.wferPct,
        wfaPassed: fullResult.phase1.wfa.isAdaptable,
        robustnessStatus: fullResult.phase1.robustness.status,
        monkeyPValue: fullResult.phase1.monkeyTest.pValueSharpe,
        monkeyPassed: fullResult.phase1.monkeyTest.alphaValidated,
        cpcvPctPositive: fullResult.phase2.cpcv.pctPositivePaths,
        cpcvPassed: fullResult.phase2.cpcv.cpcvPassed,
        cpsOneBarDecayPct: fullResult.phase2.latencyCps.oneBarDecayPct,
        cpsPassed: fullResult.phase2.latencyCps.cpsPassed,
        hurstExponent: fullResult.phase3.hurst.hurstExponent,
        hurstRegime: fullResult.phase3.hurst.regime,
        halfLifeBars: fullResult.phase3.ornsteinUhlenbeck.halfLifeBars,
        routingTitle: fullResult.phase3.routing.routeTitle,
        finalVerdict: fullResult.finalVerdict,
        dataset: ds,
        fullResult
      });
    } catch (err) {
      errors.push({
        ticker: tk,
        error: err instanceof Error ? err.message : `Error evaluando ${tk}`
      });
    }
  }

  return { rows, errors };
}

export const PRESET_DATASETS: Record<StrategyPresetId, StrategyDataset> = {
  trend_momentum: buildDatasetFromOHLCV('trend_momentum', buildTrendOhlcvBars(), undefined, {
    ticker: 'BTC/USDT',
    timeframe: '1D',
    assetClass: 'Crypto',
    providerUsed: 'Serie Benchmark Inicial (Cargando KuCoin API...)'
  }),
  mean_reversion_spread: buildDatasetFromOHLCV('mean_reversion_spread', buildPairSpreadOhlcvBars(), undefined, {
    ticker: 'BZ=F / CL=F',
    timeframe: '1D',
    assetClass: 'Commodities / Spread',
    providerUsed: 'Serie Benchmark Inicial (Cargando Yahoo Finance...)'
  }),
  overfitted_curvefit_trap: buildDatasetFromOHLCV('overfitted_curvefit_trap', buildChoppyFxOhlcvBars(), undefined, {
    ticker: 'SPY',
    timeframe: '1D',
    assetClass: 'Equities',
    providerUsed: 'Serie Benchmark Inicial (Cargando Yahoo Finance...)'
  }),
  random_walk_noise: buildDatasetFromOHLCV('random_walk_noise', buildRandomWalkOhlcvBars(), undefined, {
    ticker: 'GBM-SEED-42',
    timeframe: '1D',
    assetClass: 'Synthetic Noise',
    providerUsed: 'GBM Determinista (H=0.50)'
  })
};
