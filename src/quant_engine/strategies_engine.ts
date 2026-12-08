/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 * strategies_engine.ts - Exact Causal Next-Bar Open Execution for All 4 QuantLab Strategies
 */

import { MarketBar, StrategyPresetId } from './types';

export interface StrategyExecutionOutput {
  rawSignals: number[];
  executedPositions: number[];
  marketOpenReturns: number[];
  grossReturns: number[];
  netReturns: number[];
  transactionCosts: number[];
}

export function backtestNextOpenTS(
  bars: MarketBar[],
  rawSignals: number[],
  slippageBps = 2.0,
  commissionBps = 2.5,
  extraLatencyBars = 0
): StrategyExecutionOutput {
  const n = bars.length;
  const totalShift = 1 + Math.max(0, Math.floor(extraLatencyBars));
  const executedPositions = new Array<number>(n).fill(0.0);

  for (let t = totalShift; t < n; t++) {
    const s = rawSignals[t - totalShift];
    executedPositions[t] = Math.max(-1.0, Math.min(1.0, Number.isFinite(s) ? s : 0.0));
  }

  const marketOpenReturns = new Array<number>(n).fill(0.0);
  for (let t = 0; t < n; t++) {
    const openT = bars[t].open;
    if (openT <= 0) continue;
    if (t < n - 1) {
      marketOpenReturns[t] = (bars[t + 1].open - openT) / openT;
    } else {
      marketOpenReturns[t] = (bars[t].close - openT) / openT;
    }
  }

  const costRate = (slippageBps + commissionBps) / 10000.0;
  const grossReturns = new Array<number>(n).fill(0.0);
  const netReturns = new Array<number>(n).fill(0.0);
  const transactionCosts = new Array<number>(n).fill(0.0);

  for (let t = 0; t < n; t++) {
    const prevPos = t > 0 ? executedPositions[t - 1] : 0.0;
    const turnover = Math.abs(executedPositions[t] - prevPos);
    const cost = turnover * costRate;
    const gross = executedPositions[t] * marketOpenReturns[t];
    transactionCosts[t] = cost;
    grossReturns[t] = gross;
    netReturns[t] = gross - cost;
  }

  return {
    rawSignals,
    executedPositions,
    marketOpenReturns,
    grossReturns,
    netReturns,
    transactionCosts
  };
}

export function macroTrendMomentumTS(
  bars: MarketBar[],
  lookback = 20,
  atrMult = 2.5,
  extraLatencyBars = 0,
  atrPeriod = 14,
  volMult = 1.25,
  volWindow = 20,
  slippageBps = 2.0,
  commissionBps = 2.5
): StrategyExecutionOutput {
  const n = bars.length;
  const lb = Math.max(5, Math.round(lookback));
  const atrP = Math.max(3, Math.round(atrPeriod));
  const volW = Math.max(5, Math.round(volWindow));
  const mult = Math.max(0.5, atrMult);

  const tr = new Array<number>(n).fill(0.0);
  const trPref = new Array<number>(n + 1).fill(0.0);
  const volPref = new Array<number>(n + 1).fill(0.0);
  let volSum = 0;

  for (let t = 0; t < n; t++) {
    const hl = bars[t].high - bars[t].low;
    if (t === 0) {
      tr[t] = hl;
    } else {
      const pc = bars[t - 1].close;
      tr[t] = Math.max(hl, Math.abs(bars[t].high - pc), Math.abs(bars[t].low - pc));
    }
    trPref[t + 1] = trPref[t] + tr[t];
    volPref[t + 1] = volPref[t] + bars[t].volume;
    volSum += bars[t].volume;
  }

  const volMeanAll = volSum / Math.max(1, n);
  let volVar = 0;
  for (let t = 0; t < n; t++) volVar += (bars[t].volume - volMeanAll) ** 2;
  const hasVolVar = Math.sqrt(volVar / Math.max(1, n - 1)) > 1e-9;

  // O(N) monotonic deques for Donchian high/low over [t - lb, t - 1]
  const maxDq: number[] = [];
  const minDq: number[] = [];
  let maxHead = 0;
  let minHead = 0;

  const rawSignals = new Array<number>(n).fill(0.0);
  let pos = 0.0;
  let trailStop = NaN;

  const warmup = Math.max(lb + 1, atrP, volW);
  for (let t = 0; t < n; t++) {
    if (t >= warmup) {
      while (maxHead < maxDq.length && maxDq[maxHead] < t - lb) maxHead++;
      while (minHead < minDq.length && minDq[minHead] < t - lb) minHead++;

      const hh = bars[maxDq[maxHead]].high;
      const ll = bars[minDq[minHead]].low;
      const atr = (trPref[t + 1] - trPref[t + 1 - atrP]) / atrP;

      let volOk = true;
      if (hasVolVar) {
        const volSma = (volPref[t + 1] - volPref[t + 1 - volW]) / volW;
        volOk = bars[t].volume >= volSma * volMult;
      }

      const c = bars[t].close;
      if (pos === 1.0) {
        const cand = c - mult * atr;
        trailStop = Number.isNaN(trailStop) ? cand : Math.max(trailStop, cand);
        if (c < trailStop || c < ll) {
          pos = 0.0;
          trailStop = NaN;
          if (c < ll && volOk) {
            pos = -1.0;
            trailStop = c + mult * atr;
          }
        }
      } else if (pos === -1.0) {
        const cand = c + mult * atr;
        trailStop = Number.isNaN(trailStop) ? cand : Math.min(trailStop, cand);
        if (c > trailStop || c > hh) {
          pos = 0.0;
          trailStop = NaN;
          if (c > hh && volOk) {
            pos = 1.0;
            trailStop = c - mult * atr;
          }
        }
      } else {
        if (c > hh && volOk) {
          pos = 1.0;
          trailStop = c - mult * atr;
        } else if (c < ll && volOk) {
          pos = -1.0;
          trailStop = c + mult * atr;
        }
      }

      rawSignals[t] = pos;
    }

    while (maxDq.length > maxHead && bars[maxDq[maxDq.length - 1]].high <= bars[t].high) {
      maxDq.pop();
    }
    maxDq.push(t);

    while (minDq.length > minHead && bars[minDq[minDq.length - 1]].low >= bars[t].low) {
      minDq.pop();
    }
    minDq.push(t);
  }

  return backtestNextOpenTS(bars, rawSignals, slippageBps, commissionBps, extraLatencyBars);
}

export function cointegratedPairSpreadTS(
  bars: MarketBar[],
  zEntry = 1.8,
  lookback = 20,
  extraLatencyBars = 0,
  zExit = 0.0,
  zStop = 3.2,
  betaWindow = 60,
  slippageBps = 2.0,
  commissionBps = 2.5
): StrategyExecutionOutput {
  const n = bars.length;
  const lb = Math.max(5, Math.round(lookback));
  const bw = Math.max(lb + 5, Math.round(betaWindow));
  const entryZ = Math.max(0.5, zEntry);
  const stopZ = Math.max(entryZ + 0.5, zStop);

  const hasSecondary = bars.every(b => typeof b.secondaryClose === 'number' && (b.secondaryClose as number) > 0);
  const logP1 = bars.map(b => Math.log(Math.max(1e-9, b.close)));
  const logP2 = hasSecondary ? bars.map(b => Math.log(Math.max(1e-9, b.secondaryClose as number))) : [];

  const spread = new Array<number>(n).fill(0.0);
  const rollingBeta = new Array<number>(n).fill(1.0);

  // O(N) prefix sums for rolling beta & spread
  const p1Pref = new Array<number>(n + 1).fill(0.0);
  const p2Pref = new Array<number>(n + 1).fill(0.0);
  const p12Pref = new Array<number>(n + 1).fill(0.0);
  const p22Pref = new Array<number>(n + 1).fill(0.0);

  for (let t = 0; t < n; t++) {
    p1Pref[t + 1] = p1Pref[t] + logP1[t];
    if (hasSecondary) {
      const l2 = logP2[t];
      p2Pref[t + 1] = p2Pref[t] + l2;
      p12Pref[t + 1] = p12Pref[t] + logP1[t] * l2;
      p22Pref[t + 1] = p22Pref[t] + l2 * l2;
      if (t + 1 < bw) {
        spread[t] = logP1[t] - l2;
      } else {
        const start = t + 1 - bw;
        const sx = p2Pref[t + 1] - p2Pref[start];
        const sy = p1Pref[t + 1] - p1Pref[start];
        const sxy = p12Pref[t + 1] - p12Pref[start];
        const sx2 = p22Pref[t + 1] - p22Pref[start];
        const mx = sx / bw;
        const my = sy / bw;
        const cov = sxy / bw - mx * my;
        const vx = sx2 / bw - mx * mx;
        const beta = vx > 1e-12 ? Math.max(0.1, Math.min(5.0, cov / vx)) : 1.0;
        rollingBeta[t] = beta;
        spread[t] = logP1[t] - beta * l2;
      }
    } else {
      const start = Math.max(0, t - bw + 1);
      const slowEq = (p1Pref[t + 1] - p1Pref[start]) / (t - start + 1);
      spread[t] = logP1[t] - slowEq;
    }
  }

  // O(N) rolling mean and std of spread
  const spPref = new Array<number>(n + 1).fill(0.0);
  const sp2Pref = new Array<number>(n + 1).fill(0.0);
  for (let t = 0; t < n; t++) {
    spPref[t + 1] = spPref[t] + spread[t];
    sp2Pref[t + 1] = sp2Pref[t] + spread[t] * spread[t];
  }

  const rawSignals = new Array<number>(n).fill(0.0);
  let pos = 0.0;

  for (let t = lb; t < n; t++) {
    const start = t + 1 - lb;
    const s = spPref[t + 1] - spPref[start];
    const s2 = sp2Pref[t + 1] - sp2Pref[start];
    const mean = s / lb;
    const varPop = Math.max(0.0, s2 / lb - mean * mean);
    const std = Math.sqrt((varPop * lb) / Math.max(1, lb - 1));
    if (std <= 1e-12) continue;

    const z = (spread[t] - mean) / std;
    if (pos === 1.0) {
      if (z >= -zExit || z <= -stopZ) pos = 0.0;
    } else if (pos === -1.0) {
      if (z <= zExit || z >= stopZ) pos = 0.0;
    } else {
      if (z <= -entryZ && z > -stopZ) pos = 1.0;
      else if (z >= entryZ && z < stopZ) pos = -1.0;
    }
    rawSignals[t] = pos;
  }

  const bt = backtestNextOpenTS(bars, rawSignals, slippageBps, commissionBps, extraLatencyBars);
  if (hasSecondary) {
    const totalShift = 1 + Math.max(0, Math.floor(extraLatencyBars));
    const hedgedAssetRet = new Array<number>(n).fill(0.0);
    const grossReturns = new Array<number>(n).fill(0.0);
    const netReturns = new Array<number>(n).fill(0.0);
    for (let t = 0; t < n; t++) {
      const secT = bars[t].secondaryClose as number;
      const r2 = t < n - 1 && secT > 0 ? ((bars[t + 1].secondaryClose as number) - secT) / secT : 0.0;
      const betaExec = t >= totalShift ? rollingBeta[t - totalShift] : 1.0;
      const hRet = (bt.marketOpenReturns[t] - betaExec * r2) / (1.0 + Math.abs(betaExec));
      hedgedAssetRet[t] = hRet;
      const g = bt.executedPositions[t] * hRet;
      grossReturns[t] = g;
      netReturns[t] = g - bt.transactionCosts[t];
    }
    return {
      ...bt,
      marketOpenReturns: hedgedAssetRet,
      grossReturns,
      netReturns
    };
  }
  return bt;
}

export function curveFittedTrapTS(
  bars: MarketBar[],
  fastEma = 7.0,
  rsiThresh = 53.0,
  extraLatencyBars = 0,
  rsiPeriod = 5,
  slippageBps = 2.0,
  commissionBps = 2.5
): StrategyExecutionOutput {
  const n = bars.length;
  const fLen = Math.max(2, Math.round(fastEma));
  const sLen = fLen + 3;
  const rLen = Math.max(3, Math.round(rsiPeriod));

  const alphaFast = 2.0 / (fLen + 1.0);
  const alphaSlow = 2.0 / (sLen + 1.0);
  const alphaRsi = 1.0 / rLen;

  let emaFast = bars[0]?.close || 0;
  let emaSlow = bars[0]?.close || 0;
  let avgGain = 0.0;
  let avgLoss = 0.0;

  const rawSignals = new Array<number>(n).fill(0.0);
  const warmup = Math.max(sLen, rLen) + 1;

  for (let t = 1; t < n; t++) {
    const c = bars[t].close;
    const pc = bars[t - 1].close;
    emaFast = alphaFast * c + (1.0 - alphaFast) * emaFast;
    emaSlow = alphaSlow * c + (1.0 - alphaSlow) * emaSlow;

    const diff = c - pc;
    const gain = diff > 0 ? diff : 0.0;
    const loss = diff < 0 ? -diff : 0.0;
    avgGain = alphaRsi * gain + (1.0 - alphaRsi) * avgGain;
    avgLoss = alphaRsi * loss + (1.0 - alphaRsi) * avgLoss;
    const rsi = avgLoss > 1e-12 ? 100.0 - 100.0 / (1.0 + avgGain / avgLoss) : 50.0;

    if (t < warmup) continue;

    const range = bars[t].high - bars[t].low;
    const bodyRatio = range > 1e-12 ? (c - bars[t].open) / range : 0.0;
    const ret2 = t >= 2 && bars[t - 2].close > 0 ? (c - bars[t - 2].close) / bars[t - 2].close : 0.0;

    if (
      emaFast > emaSlow &&
      rsi >= rsiThresh &&
      rsi <= Math.min(95.0, rsiThresh + 9.0) &&
      bodyRatio > 0.12 &&
      ret2 > 0
    ) {
      rawSignals[t] = 1.0;
    } else if (
      emaFast < emaSlow &&
      rsi <= 100.0 - rsiThresh &&
      rsi >= Math.max(5.0, 100.0 - rsiThresh - 9.0) &&
      bodyRatio < -0.12 &&
      ret2 < 0
    ) {
      rawSignals[t] = -1.0;
    }
  }

  return backtestNextOpenTS(bars, rawSignals, slippageBps, commissionBps, extraLatencyBars);
}

export function randomWalkControlTS(
  bars: MarketBar[],
  lookback = 20,
  bandThreshold = 2.0,
  extraLatencyBars = 0,
  seed = 42,
  slippageBps = 2.0,
  commissionBps = 2.5
): StrategyExecutionOutput {
  const n = bars.length;
  const lb = Math.max(5, Math.round(lookback));
  const thresh = Math.max(0.5, bandThreshold);

  const rets = new Array<number>(n).fill(0.0);
  const rPref = new Array<number>(n + 1).fill(0.0);
  const r2Pref = new Array<number>(n + 1).fill(0.0);
  for (let t = 1; t < n; t++) {
    const r = bars[t - 1].close > 0 ? (bars[t].close - bars[t - 1].close) / bars[t - 1].close : 0.0;
    rets[t] = r;
    rPref[t + 1] = rPref[t] + r;
    r2Pref[t + 1] = r2Pref[t] + r * r;
  }

  let s = seed % 2147483647;
  if (s <= 0) s += 2147483646;
  const nextRand = () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };

  const rawSignals = new Array<number>(n).fill(0.0);
  let holdCounter = 0;
  let currentDir = 0.0;
  const holdLen = Math.max(2, Math.floor(lb / 4));

  for (let t = lb; t < n; t++) {
    const dir = nextRand() >= 0.5 ? 1.0 : -1.0;
    const start = t + 1 - lb;
    const sum = rPref[t + 1] - rPref[start];
    const sum2 = r2Pref[t + 1] - r2Pref[start];
    const mean = sum / lb;
    const varPop = Math.max(0.0, sum2 / lb - mean * mean);
    const vol = Math.sqrt((varPop * lb) / Math.max(1, lb - 1));
    const normMove = vol > 1e-12 ? Math.abs(rets[t]) / vol : 0.0;

    if (holdCounter > 0) {
      rawSignals[t] = currentDir;
      holdCounter--;
    } else if (normMove > thresh * 0.45) {
      currentDir = dir;
      rawSignals[t] = currentDir;
      holdCounter = holdLen;
    }
  }

  return backtestNextOpenTS(bars, rawSignals, slippageBps, commissionBps, extraLatencyBars);
}

export function runStrategyById(
  id: StrategyPresetId,
  bars: MarketBar[],
  param1Val: number,
  param2Val: number,
  extraLatencyBars = 0,
  slippageBps = 2.0,
  commissionBps = 2.5
): StrategyExecutionOutput {
  switch (id) {
    case 'trend_momentum':
      return macroTrendMomentumTS(bars, param1Val, param2Val, extraLatencyBars, 14, 1.25, 20, slippageBps, commissionBps);
    case 'mean_reversion_spread':
      return cointegratedPairSpreadTS(bars, param1Val, param2Val, extraLatencyBars, 0.0, 3.2, 60, slippageBps, commissionBps);
    case 'overfitted_curvefit_trap':
      return curveFittedTrapTS(bars, param1Val, param2Val, extraLatencyBars, 5, slippageBps, commissionBps);
    case 'random_walk_noise':
      return randomWalkControlTS(bars, param1Val, param2Val, extraLatencyBars, 42, slippageBps, commissionBps);
  }
}

export function getStrategyMetadata(id: StrategyPresetId): {
  name: string;
  description: string;
  expectedOutcome: 'Robust Trend' | 'Mean Reverting Edge' | 'Fails Phase 1 (Overfit)' | 'Fails Phase 1 (Noise)';
  baseParams: {
    param1Name: string;
    param1Val: number;
    param2Name: string;
    param2Val: number;
  };
} {
  switch (id) {
    case 'trend_momentum':
      return {
        name: '01. Institutional Macro Trend Momentum',
        description: 'Estrategia Donchian + filtro de volumen + trailing stop ATR con ejecución estricta en apertura siguiente (shift(1)).',
        expectedOutcome: 'Robust Trend',
        baseParams: {
          param1Name: 'Lookback Period',
          param1Val: 20,
          param2Name: 'ATR Multiplier',
          param2Val: 2.5
        }
      };
    case 'mean_reversion_spread':
      return {
        name: '02. Cointegrated Pair Spread',
        description: 'Arbitraje estadístico Ornstein-Uhlenbeck por Z-Score con hedge ratio OLS móvil causal y ejecución shift(1) al open.',
        expectedOutcome: 'Mean Reverting Edge',
        baseParams: {
          param1Name: 'Z-Score Entry',
          param1Val: 1.8,
          param2Name: 'Lookback Window',
          param2Val: 20
        }
      };
    case 'overfitted_curvefit_trap':
      return {
        name: '03. Curve-Fitted Trap',
        description: 'Sistema hiper-parametrizado de alta rotación (EMAs cortas + banda estrecha RSI(5)) ejecutado con shift(1) sin sesgo de anticipación.',
        expectedOutcome: 'Fails Phase 1 (Overfit)',
        baseParams: {
          param1Name: 'Fast EMA Length',
          param1Val: 7,
          param2Name: 'RSI Cutoff',
          param2Val: 53
        }
      };
    case 'random_walk_noise':
      return {
        name: '04. Random Walk Control',
        description: 'Control estadístico nulo con entradas aleatorias deterministas filtradas por volatilidad y ejecución shift(1) al open siguiente.',
        expectedOutcome: 'Fails Phase 1 (Noise)',
        baseParams: {
          param1Name: 'Vol Window',
          param1Val: 20,
          param2Name: 'Band Threshold',
          param2Val: 2.0
        }
      };
  }
}

export function computeFinalBarIndicators(
  bars: MarketBar[],
  lookback = 20,
  atrPeriod = 14
): { atr: number; atrPct: number; zScore: number } {
  const n = bars.length;
  if (n < 2) return { atr: 0, atrPct: 0, zScore: 0 };

  const startAtr = Math.max(1, n - atrPeriod);
  let trSum = 0;
  let atrCount = 0;
  for (let i = startAtr; i < n; i++) {
    const tr = Math.max(
      bars[i].high - bars[i].low,
      Math.abs(bars[i].high - bars[i - 1].close),
      Math.abs(bars[i].low - bars[i - 1].close)
    );
    trSum += tr;
    atrCount++;
  }
  const atr = atrCount > 0 ? trSum / atrCount : 0;
  const lastClose = bars[n - 1].close;
  const atrPct = lastClose > 0 ? (atr / lastClose) * 100.0 : 0;

  const lb = Math.max(5, Math.min(n, Math.round(lookback)));
  const startZ = n - lb;
  let sum = 0;
  for (let i = startZ; i < n; i++) sum += bars[i].close;
  const mean = sum / lb;
  let vSum = 0;
  for (let i = startZ; i < n; i++) vSum += (bars[i].close - mean) ** 2;
  const std = Math.sqrt(vSum / Math.max(1, lb - 1));
  const zScore = std > 1e-12 ? (lastClose - mean) / std : 0;

  return { atr, atrPct, zScore };
}
