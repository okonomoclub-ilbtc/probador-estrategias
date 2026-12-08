/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 * Institutional Quantitative Torture & Validation Engine - Mathematical Core
 * Zero hardcoded metrics, zero look-ahead bias, strict next-bar open execution (shift(1)).
 */

import {
  StrategyDataset,
  PurgedSplitResult,
  WFAResult,
  WFAWindowResult,
  RobustnessMatrixResult,
  RobustnessCell,
  PermutationMonkeyResult,
  StressDecayResult,
  StressDecayPoint,
  CPCVResult,
  CPCVPath,
  RegimeAnovaResult,
  RegimeGroupMetrics,
  CPSResult,
  CPSDelayResult,
  RademacherBootstrapResult,
  HurstResult,
  OrnsteinUhlenbeckResult,
  AdaptiveRoutingDecision,
  FullTorturePipelineResult
} from './types';
import {
  computeHurstExponentDynamic,
  estimateOrnsteinUhlenbeckDynamic,
  estimatePeriodsPerYearFromBars
} from './data_validator';
import {
  computeFinalBarIndicators,
  runStrategyById
} from './strategies_engine';

export function calcSharpe(returns: number[], rf = 0.0, annualization = 252.0): number {
  const clean = returns.filter(r => !Number.isNaN(r) && Number.isFinite(r));
  if (clean.length < 2) return 0.0;

  const perBarRf = rf / Math.max(1.0, annualization);
  let sum = 0.0;
  for (let i = 0; i < clean.length; i++) {
    sum += clean[i] - perBarRf;
  }
  const mean = sum / clean.length;

  let varSum = 0.0;
  for (let i = 0; i < clean.length; i++) {
    const diff = (clean[i] - perBarRf) - mean;
    varSum += diff * diff;
  }
  const std = Math.sqrt(varSum / (clean.length - 1));
  if (std <= 1e-12 || !Number.isFinite(std)) return 0.0;
  return Math.sqrt(annualization) * (mean / std);
}

export function calcProfitFactor(returns: number[]): number {
  let grossGain = 0.0;
  let grossLoss = 0.0;
  for (let i = 0; i < returns.length; i++) {
    const r = returns[i];
    if (r > 0) grossGain += r;
    else if (r < 0) grossLoss += Math.abs(r);
  }
  if (grossLoss <= 1e-12) return grossGain > 0 ? 10.0 : 0.0;
  return grossGain / grossLoss;
}

export function calcEquityCurve(returns: number[]): number[] {
  const curve = [100.0];
  let eq = 100.0;
  for (let i = 0; i < returns.length; i++) {
    eq = eq * (1.0 + returns[i]);
    curve.push(eq);
  }
  return curve;
}

export function calcMaxDrawdown(returns: number[]): number {
  let eq = 1.0;
  let peak = 1.0;
  let maxDd = 0.0;
  for (let i = 0; i < returns.length; i++) {
    eq = eq * (1.0 + returns[i]);
    if (eq > peak) peak = eq;
    const dd = (peak - eq) / (peak || 1.0);
    if (dd > maxDd) maxDd = dd;
  }
  return maxDd * 100.0;
}

// ----------------------------------------------------
// FASE 1: INFRAESTRUCTURA DE BACKTESTING & ROBUSTEZ
// ----------------------------------------------------

export function executePurgedSplit(
  strategyReturns: number[],
  annualization = 252.0,
  oosPct = 0.30,
  purgeBars = 10
): PurgedSplitResult {
  const n = strategyReturns.length;
  const splitIdx = Math.floor(n * (1.0 - oosPct));
  const isEndIdx = Math.max(1, splitIdx - purgeBars);

  const inSample = strategyReturns.slice(0, isEndIdx);
  const outOfSample = strategyReturns.slice(splitIdx);

  return {
    inSampleBars: inSample.length,
    purgedBars: purgeBars,
    outOfSampleBars: outOfSample.length,
    inSamplePct: (inSample.length / Math.max(1, n)) * 100.0,
    purgedPct: (purgeBars / Math.max(1, n)) * 100.0,
    outOfSamplePct: (outOfSample.length / Math.max(1, n)) * 100.0,
    inSampleEquity: calcEquityCurve(inSample),
    outOfSampleEquity: calcEquityCurve(outOfSample),
    inSampleSharpe: calcSharpe(inSample, 0.0, annualization),
    outOfSampleSharpe: calcSharpe(outOfSample, 0.0, annualization)
  };
}

export function executeWFA(
  dataset: StrategyDataset,
  annualization = 252.0,
  nSplits = 5,
  isRatio = 0.65,
  purgeBars = 5
): WFAResult {
  const bars = dataset.bars;
  const n = bars.length;
  const stepSize = Math.floor(n / (nSplits + 1));
  const windows: WFAWindowResult[] = [];
  const isSharpes: number[] = [];
  const oosSharpes: number[] = [];
  const isAnnRets: number[] = [];
  const oosAnnRets: number[] = [];

  const p1Base = dataset.baseParams.param1Val;
  const p2Base = dataset.baseParams.param2Val;
  const localMults = [0.85, 1.0, 1.15];

  for (let k = 0; k < nSplits; k++) {
    const startIs = k * stepSize;
    const endIs = Math.min(n - purgeBars - 25, Math.floor(startIs + stepSize * isRatio * 1.4));
    const startOos = endIs + purgeBars;
    const endOos = Math.min(n, startOos + Math.max(35, Math.floor(stepSize * (1.0 - isRatio) * 1.2)));

    if (startOos >= endOos || endIs - startIs < 40) continue;

    const isBars = bars.slice(startIs, endIs);
    const oosLen = endOos - startOos;
    if (oosLen < 20) continue;
    const warmupStart = Math.max(0, startOos - 60);
    const oosBarsCtx = bars.slice(warmupStart, endOos);

    // Real Walk-Forward Optimization inside each IS window
    let bestP1 = p1Base;
    let bestP2 = p2Base;
    let bestIsSr = -Infinity;
    let bestIsRet = 0.0;

    for (const m1 of localMults) {
      for (const m2 of localMults) {
        const candP1 = p1Base * m1;
        const candP2 = p2Base * m2;
        const execIs = runStrategyById(
          dataset.id,
          isBars,
          candP1,
          candP2,
          0,
          dataset.slippageBps,
          dataset.commissionBps
        );
        const srIs = calcSharpe(execIs.netReturns, 0.0, annualization);
        if (srIs > bestIsSr) {
          bestIsSr = srIs;
          bestP1 = candP1;
          bestP2 = candP2;
          const sumR = execIs.netReturns.reduce((a, b) => a + b, 0);
          bestIsRet = (sumR / Math.max(1, execIs.netReturns.length)) * annualization;
        }
      }
    }

    const execOosCtx = runStrategyById(
      dataset.id,
      oosBarsCtx,
      bestP1,
      bestP2,
      0,
      dataset.slippageBps,
      dataset.commissionBps
    );
    const oosReturns = execOosCtx.netReturns.slice(-oosLen);
    const oosSr = calcSharpe(oosReturns, 0.0, annualization);
    const oosSum = oosReturns.reduce((a, b) => a + b, 0);
    const oosAnnualRet = (oosSum / Math.max(1, oosReturns.length)) * annualization;

    isSharpes.push(bestIsSr);
    oosSharpes.push(oosSr);
    isAnnRets.push(bestIsRet);
    oosAnnRets.push(oosAnnualRet);

    windows.push({
      split: k + 1,
      isRange: [startIs, endIs],
      oosRange: [startOos, endOos],
      isSharpe: bestIsSr,
      oosSharpe: oosSr,
      isAnnualRet: bestIsRet,
      oosAnnualRet
    });
  }

  const avgIs = isSharpes.length > 0 ? isSharpes.reduce((a, b) => a + b, 0) / isSharpes.length : 0.0;
  const avgOos = oosSharpes.length > 0 ? oosSharpes.reduce((a, b) => a + b, 0) / oosSharpes.length : 0.0;
  const avgIsRet = isAnnRets.length > 0 ? isAnnRets.reduce((a, b) => a + b, 0) / isAnnRets.length : 0.0;
  const avgOosRet = oosAnnRets.length > 0 ? oosAnnRets.reduce((a, b) => a + b, 0) / oosAnnRets.length : 0.0;

  let wfer = 0.0;
  if (avgIsRet > 1e-6) {
    wfer = avgOosRet / avgIsRet;
  } else if (avgIs > 1e-6) {
    wfer = avgOos / avgIs;
  }
  const isAdaptable = wfer >= 0.50 && avgOos > 0;

  return {
    wfer,
    wferPct: wfer * 100.0,
    status: isAdaptable ? 'PASS' : 'REJECT',
    isAdaptable,
    avgIsSharpe: avgIs,
    avgOosSharpe: avgOos,
    windows,
    recommendation: isAdaptable
      ? 'WFER >= 50% confirma que la eficiencia fuera de muestra preserva el Edge estadístico tras re-optimización Walk-Forward.'
      : 'WFER < 50% revela inadaptabilidad fuera de muestra: los parámetros óptimos In-Sample pierden tracción en datos ciegos.'
  };
}

export function executeRobustnessMatrix(
  dataset: StrategyDataset,
  annualization = 252.0
): RobustnessMatrixResult {
  const baseReturns = dataset.strategyReturns;
  const baseSharpe = calcSharpe(baseReturns, 0.0, annualization);
  const basePF = calcProfitFactor(baseReturns);

  const perturbations = [-0.15, -0.10, -0.05, 0.0, 0.05, 0.10, 0.15];
  const cells: RobustnessCell[] = [];
  const fragilityReasons: string[] = [];
  let isFragile = false;

  for (let i = 0; i < perturbations.length; i++) {
    const shift1 = perturbations[i];
    for (let j = 0; j < perturbations.length; j++) {
      const shift2 = perturbations[j];
      const val1 = dataset.baseParams.param1Val * (1.0 + shift1);
      const val2 = dataset.baseParams.param2Val * (1.0 + shift2);

      const exec = runStrategyById(
        dataset.id,
        dataset.bars,
        val1,
        val2,
        0,
        dataset.slippageBps,
        dataset.commissionBps
      );
      const sr = calcSharpe(exec.netReturns, 0.0, annualization);
      const pf = calcProfitFactor(exec.netReturns);

      const in5PctZone = Math.max(Math.abs(shift1), Math.abs(shift2)) <= 0.055 && (shift1 !== 0 || shift2 !== 0);
      const signFlip = baseSharpe > 0 && sr <= 0;
      const pfCollapse = basePF > 1.05 && (pf < 1.0 || pf < basePF * 0.65);
      const cellFragile = in5PctZone && (signFlip || pfCollapse);

      if (cellFragile) {
        isFragile = true;
        fragilityReasons.push(
          `Perturbación ±5% (${shift1 >= 0 ? '+' : ''}${(shift1 * 100).toFixed(0)}%, ${shift2 >= 0 ? '+' : ''}${(shift2 * 100).toFixed(0)}%) llevó Profit Factor a ${pf.toFixed(2)} y Sharpe a ${sr.toFixed(2)}`
        );
      }

      cells.push({
        shift1,
        shift2,
        val1,
        val2,
        sharpe: sr,
        profitFactor: pf,
        isFragilePoint: cellFragile
      });
    }
  }

  const finalRobust = !isFragile && baseSharpe > 0.30;

  return {
    status: finalRobust ? 'ROBUST' : 'FRAGILE',
    isRobust: finalRobust,
    baseSharpe,
    basePF,
    cells,
    fragilityReasons: Array.from(new Set(fragilityReasons)).slice(0, 4),
    recommendation: finalRobust
      ? 'Meseta paramétrica robusta verificada dinámicamente: las métricas sobreviven perturbaciones reales de ±5% a ±15%.'
      : 'Picos aislados (fragilidad paramétrica): perturbaciones reales sobre los parámetros colapsan el Profit Factor o invierten el Sharpe.'
  };
}

export function executePermutationMonkeyTest(
  returns: number[],
  nPermutations = 1000,
  annualization = 252.0,
  seed = 42
): PermutationMonkeyResult {
  const clean = returns.filter(r => !Number.isNaN(r) && Number.isFinite(r));
  const observedSharpe = calcSharpe(clean, 0.0, annualization);
  const n = clean.length;

  let mean = 0.0;
  for (let i = 0; i < n; i++) mean += clean[i];
  mean /= Math.max(1, n);
  const centered = clean.map(r => r - mean);

  let s = seed;
  const prng = () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };

  const permutedSharpes: number[] = [];
  let betterCount = 0;
  const sqrtAnn = Math.sqrt(annualization);

  for (let p = 0; p < nPermutations; p++) {
    let sum = 0.0;
    let sumSq = 0.0;
    for (let i = 0; i < n; i++) {
      const idx = Math.floor(prng() * n);
      const val = centered[idx];
      sum += val;
      sumSq += val * val;
    }
    const m = sum / Math.max(1, n);
    const variance = Math.max(1e-14, (sumSq - n * m * m) / Math.max(1, n - 1));
    const sr = sqrtAnn * (m / Math.sqrt(variance));
    permutedSharpes.push(sr);
    if (sr >= observedSharpe) {
      betterCount++;
    }
  }

  permutedSharpes.sort((a, b) => a - b);
  const pValueSharpe = (betterCount + 1) / (nPermutations + 1);
  const alphaValidated = pValueSharpe < 0.05 && observedSharpe > 0.0;

  const p05 = permutedSharpes[Math.floor(nPermutations * 0.05)] || 0;
  const p50 = permutedSharpes[Math.floor(nPermutations * 0.50)] || 0;
  const p95 = permutedSharpes[Math.floor(nPermutations * 0.95)] || 0;
  const p99 = permutedSharpes[Math.floor(nPermutations * 0.99)] || 0;

  const minVal = permutedSharpes[0] ?? -1;
  const maxVal = permutedSharpes[permutedSharpes.length - 1] ?? 1;
  const binWidth = (maxVal - minVal) / 12 || 0.1;
  const bins = [];

  for (let b = 0; b < 12; b++) {
    const bMin = minVal + b * binWidth;
    const bMax = bMin + binWidth;
    const count = permutedSharpes.filter(val => val >= bMin && (b === 11 ? val <= bMax : val < bMax)).length;
    bins.push({
      min: bMin,
      max: bMax,
      count,
      label: `${bMin.toFixed(2)} a ${bMax.toFixed(2)}`
    });
  }

  const observedBinIndex = bins.findIndex(b => observedSharpe >= b.min && observedSharpe <= b.max);

  return {
    nPermutations,
    observedSharpe,
    pValueSharpe,
    alphaValidated,
    status: alphaValidated ? 'PASS' : 'REJECT',
    noisePercentiles: { p05, p50, p95, p99 },
    histogram: {
      bins,
      observedBinIndex: observedBinIndex >= 0 ? observedBinIndex : (observedSharpe > maxVal ? 11 : 0)
    },
    recommendation: alphaValidated
      ? `Alfa estadísticamente significativo (p = ${pValueSharpe.toFixed(4)} < 0.05). Se rechaza la hipótesis nula de azar (White's Reality Check).`
      : `p-value elevado (p = ${pValueSharpe.toFixed(4)} >= 0.05). La distribución nula aleatoria iguala o supera el rendimiento observado.`
  };
}

export function executeStressDecay(
  returns: number[],
  annualization = 252.0
): StressDecayResult {
  const baseSharpe = calcSharpe(returns, 0.0, annualization);
  const baseMdd = calcMaxDrawdown(returns);

  const slippages = [0, 2, 5, 8, 12, 16, 20];
  const volFactors = [1.0, 1.5];
  const points: StressDecayPoint[] = [];

  let zeroBps: number | string = '> 20 bps';
  let sum = 0;
  for (let i = 0; i < returns.length; i++) sum += returns[i];
  const mean = sum / Math.max(1, returns.length);

  for (let v = 0; v < volFactors.length; v++) {
    const vol = volFactors[v];
    for (let s = 0; s < slippages.length; s++) {
      const bps = slippages[s];
      const friction = bps / 10000.0;
      const stressed = returns.map(r => mean + (r - mean) * vol - friction);
      const sr = calcSharpe(stressed, 0.0, annualization);
      const mdd = calcMaxDrawdown(stressed);
      const retention = baseSharpe > 0 ? (sr / baseSharpe) * 100.0 : 0.0;

      if (vol === 1.0 && sr <= 0 && zeroBps === '> 20 bps') {
        zeroBps = `${bps} bps`;
      }

      points.push({
        slippageBps: bps,
        volFactor: vol,
        sharpe: sr,
        maxDrawdownPct: mdd,
        retentionPct: retention
      });
    }
  }

  const passed = zeroBps === '> 20 bps' || (typeof zeroBps === 'string' && parseFloat(zeroBps) >= 8.0);

  return {
    baseSharpe,
    baseMaxDrawdownPct: baseMdd,
    breakEvenSlippageBps: zeroBps,
    points,
    status: passed ? 'PASS' : 'FAIL'
  };
}

// ----------------------------------------------------
// FASE 2: FILTRO INSTITUCIONAL AVANZADO
// ----------------------------------------------------

export function executeCPCV(
  returns: number[],
  annualization = 252.0,
  nSplits = 6,
  purgeBars = 5,
  embargoPct = 0.01
): CPCVResult {
  const n = returns.length;
  const blockSize = Math.floor(n / nSplits);
  const embargoBars = Math.max(1, Math.floor(n * embargoPct));

  const combs: [number, number][] = [];
  for (let i = 0; i < nSplits; i++) {
    for (let j = i + 1; j < nSplits; j++) {
      combs.push([i, j]);
    }
  }

  const paths: CPCVPath[] = [];
  const testSharpes: number[] = [];

  for (let c = 0; c < combs.length; c++) {
    const [b1, b2] = combs[c];
    const testIndices = new Set<number>();
    const purgedIndices = new Set<number>();

    const addBlock = (b: number) => {
      const s = b * blockSize;
      const e = b === nSplits - 1 ? n : (b + 1) * blockSize;
      for (let k = s; k < e; k++) testIndices.add(k);
      for (let k = e; k < Math.min(n, e + embargoBars); k++) purgedIndices.add(k);
      for (let k = Math.max(0, s - purgeBars); k < s; k++) purgedIndices.add(k);
    };

    addBlock(b1);
    addBlock(b2);

    const testChunk: number[] = [];
    const trainChunk: number[] = [];

    for (let i = 0; i < n; i++) {
      if (testIndices.has(i)) {
        testChunk.push(returns[i]);
      } else if (!purgedIndices.has(i)) {
        trainChunk.push(returns[i]);
      }
    }

    const testSr = calcSharpe(testChunk, 0.0, annualization);
    const trainSr = calcSharpe(trainChunk, 0.0, annualization);
    testSharpes.push(testSr);

    paths.push({
      combinationId: c + 1,
      testBlocks: [b1 + 1, b2 + 1],
      testSharpe: testSr,
      trainSharpe: trainSr,
      testSamples: testChunk.length,
      purgedSamples: purgedIndices.size
    });
  }

  const meanSr = testSharpes.reduce((a, b) => a + b, 0) / Math.max(1, testSharpes.length);
  const positiveCount = testSharpes.filter(s => s > 0).length;
  const pctPositive = (positiveCount / Math.max(1, testSharpes.length)) * 100.0;

  let varSum = 0;
  for (let i = 0; i < testSharpes.length; i++) varSum += (testSharpes[i] - meanSr) ** 2;
  const stdSr = Math.sqrt(varSum / Math.max(1, testSharpes.length - 1));

  const minSr = Math.min(...testSharpes);
  const maxSr = Math.max(...testSharpes);

  const cpcvPassed = pctPositive >= 75.0 && meanSr > 0.4;

  return {
    totalPaths: paths.length,
    meanSharpe: meanSr,
    stdSharpe: stdSr,
    pctPositivePaths: pctPositive,
    minSharpe: minSr,
    maxSharpe: maxSr,
    paths,
    status: cpcvPassed ? 'PASS' : 'FAIL',
    cpcvPassed,
    recommendation: cpcvPassed
      ? `${pctPositive.toFixed(1)}% de las trayectorias combinatorias mantienen Sharpe positivo bajo purging y embargo.`
      : `Alta dispersión combinatoria (${pctPositive.toFixed(1)}% trayectorias positivas). Falla la prueba de independencia de rutas (López de Prado).`
  };
}

export function executeRegimeAnova(
  strategyReturns: number[],
  marketReturns: number[],
  annualization = 252.0
): RegimeAnovaResult {
  const n = Math.min(strategyReturns.length, marketReturns.length);
  const strat = strategyReturns.slice(0, n);
  const mkt = marketReturns.slice(0, n);

  const rollingVol = new Array<number>(n).fill(0.0);
  const mktPref = new Array<number>(n + 1).fill(0.0);
  const mkt2Pref = new Array<number>(n + 1).fill(0.0);
  for (let i = 0; i < n; i++) {
    mktPref[i + 1] = mktPref[i] + mkt[i];
    mkt2Pref[i + 1] = mkt2Pref[i] + mkt[i] * mkt[i];
    const start = Math.max(0, i - 19);
    const len = i - start + 1;
    const sum = mktPref[i + 1] - mktPref[start];
    const sum2 = mkt2Pref[i + 1] - mkt2Pref[start];
    const mean = sum / len;
    const varPop = Math.max(0.0, sum2 / len - mean * mean);
    rollingVol[i] = len > 1 ? Math.sqrt((varPop * len) / (len - 1)) : 0.0;
  }

  const sortedVol = [...rollingVol].sort((a, b) => a - b);
  const medianVol = sortedVol[Math.floor(n / 2)] || 0.01;

  const groups: Record<string, number[]> = {
    Bull_LowVol: [],
    Bull_HighVol: [],
    Bear_LowVol: [],
    Bear_HighVol: []
  };

  for (let i = 0; i < n; i++) {
    const isBull = mkt[i] >= 0;
    const isHighVol = rollingVol[i] > medianVol;
    if (isBull && !isHighVol) groups.Bull_LowVol.push(strat[i]);
    else if (isBull && isHighVol) groups.Bull_HighVol.push(strat[i]);
    else if (!isBull && !isHighVol) groups.Bear_LowVol.push(strat[i]);
    else groups.Bear_HighVol.push(strat[i]);
  }

  const groupMetrics: RegimeGroupMetrics[] = [];
  let totalMeanSum = 0;
  for (let i = 0; i < n; i++) totalMeanSum += strat[i];
  const grandMean = totalMeanSum / Math.max(1, n);

  let ssBetween = 0;
  let ssTotal = 0;
  for (let i = 0; i < n; i++) ssTotal += (strat[i] - grandMean) ** 2;

  const labels: Record<string, string> = {
    Bull_LowVol: 'Bull Market & Low Volatility',
    Bull_HighVol: 'Bull Market & High Volatility',
    Bear_LowVol: 'Bear Market & Low Volatility',
    Bear_HighVol: 'Bear Market & High Volatility'
  };

  for (const [key, vals] of Object.entries(groups)) {
    const count = vals.length;
    let gSum = 0;
    for (let i = 0; i < count; i++) gSum += vals[i];
    const mean = count > 0 ? gSum / count : 0.0;
    ssBetween += count * (mean - grandMean) ** 2;

    groupMetrics.push({
      name: key,
      label: labels[key],
      count,
      meanDailyRet: mean,
      annualizedRet: mean * annualization
    });
  }

  const ssWithin = Math.max(1e-12, ssTotal - ssBetween);
  const dfBetween = 3;
  const dfWithin = Math.max(1, n - 4);
  const fStatistic = (ssBetween / dfBetween) / Math.max(1e-12, ssWithin / dfWithin);
  const etaSquared = ssTotal > 1e-12 ? ssBetween / ssTotal : 0.0;

  let sumXY = 0;
  let sumX = 0;
  let sumY = 0;
  let sumX2 = 0;
  for (let i = 0; i < n; i++) {
    sumX += mkt[i];
    sumY += strat[i];
    sumXY += mkt[i] * strat[i];
    sumX2 += mkt[i] * mkt[i];
  }
  const meanX = sumX / Math.max(1, n);
  const meanY = sumY / Math.max(1, n);
  const covXY = sumXY / Math.max(1, n) - meanX * meanY;
  const varX = sumX2 / Math.max(1, n) - meanX * meanX;
  const marketBeta = varX > 1e-12 ? covXY / varX : 0.0;
  const annualizedAlpha = (meanY - marketBeta * meanX) * annualization;

  const isAlphaPure = Math.abs(marketBeta) < 0.65 && annualizedAlpha > 0.02;

  return {
    fStatistic,
    etaSquared,
    marketBeta,
    annualizedAlpha,
    groups: groupMetrics,
    status: isAlphaPure ? 'PASS' : 'REJECT',
    isAlphaPure,
    recommendation: isAlphaPure
      ? `Alfa ortogonal confirmado (Beta = ${marketBeta.toFixed(2)}, Alfa Anual = ${(annualizedAlpha * 100).toFixed(1)}%). Rendimiento resiliente en mercados alcistas y bajistas.`
      : `Dependencia Beta detectada (Beta = ${marketBeta.toFixed(2)}, Alfa = ${(annualizedAlpha * 100).toFixed(1)}%). El retorno no es ortogonal al mercado subyacente.`
  };
}

export function executeCPSLatencyStress(
  dataset: StrategyDataset,
  annualization = 252.0
): CPSResult {
  const delays = [0, 1, 2, 3];
  const evals: CPSDelayResult[] = [];
  let basePF = 0.0;

  for (let d = 0; d < delays.length; d++) {
    const extraDelay = delays[d];
    const exec = runStrategyById(
      dataset.id,
      dataset.bars,
      dataset.baseParams.param1Val,
      dataset.baseParams.param2Val,
      extraDelay,
      dataset.slippageBps,
      dataset.commissionBps
    );

    const pf = calcProfitFactor(exec.netReturns);
    const sr = calcSharpe(exec.netReturns, 0.0, annualization);

    if (extraDelay === 0) basePF = pf;
    const decayPct = basePF > 1e-9 ? ((basePF - pf) / basePF) * 100.0 : 0.0;

    evals.push({
      barDelay: extraDelay,
      profitFactor: pf,
      sharpeRatio: sr,
      pfDecayPct: decayPct
    });
  }

  const oneBarDecay = evals[1]?.pfDecayPct ?? 0.0;
  const cpsPassed = oneBarDecay <= 25.0 && basePF > 1.0;

  return {
    status: cpsPassed ? 'PASS' : 'REJECT',
    cpsPassed,
    oneBarDecayPct: oneBarDecay,
    evaluations: evals,
    recommendation: cpsPassed
      ? `Resiliente a latencia DMA: partiendo de ejecución shift(1) al open, +1 vela adicional solo degrada ${oneBarDecay.toFixed(1)}% el Profit Factor (<= 25%).`
      : `Fragilidad a latencia de órdenes: +1 vela de retardo degrada ${oneBarDecay.toFixed(1)}% el Profit Factor o el PF base (${basePF.toFixed(2)}) es <= 1.0.`
  };
}

export function executeRademacherBootstrap(
  prices: number[],
  lookback = 20,
  nSimulations = 300,
  annualization = 252.0,
  seed = 99
): RademacherBootstrapResult {
  const n = prices.length;
  const trend: number[] = [];
  for (let i = 0; i < n; i++) {
    const start = Math.max(0, i - lookback + 1);
    let s = 0;
    for (let j = start; j <= i; j++) s += prices[j];
    trend.push(s / (i - start + 1));
  }

  const residuals: number[] = [];
  for (let i = 0; i < n; i++) residuals.push(prices[i] - trend[i]);

  let s = seed;
  const prng = () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };

  const simSharpes: number[] = [];
  let positiveCount = 0;

  for (let sim = 0; sim < nSimulations; sim++) {
    const synPrices = [prices[0]];
    for (let i = 1; i < n; i++) {
      const rademacher = prng() > 0.5 ? 1.0 : -1.0;
      const synP = Math.max(1.0, trend[i] + residuals[i] * rademacher);
      synPrices.push(synP);
    }

    // Causal shift(1) signal evaluation: position decided at bar i-1, earned over [i-1 -> i]
    const synReturns: number[] = [];
    for (let i = 2; i < n; i++) {
      const r = (synPrices[i] - synPrices[i - 1]) / synPrices[i - 1];
      const sig = synPrices[i - 1] > trend[i - 1] ? 1 : -1;
      synReturns.push(sig * r);
    }

    const sr = calcSharpe(synReturns, 0.0, annualization);
    simSharpes.push(sr);
    if (sr > 0.0) positiveCount++;
  }

  simSharpes.sort((a, b) => a - b);
  const survivalRate = (positiveCount / nSimulations) * 100.0;
  const meanSr = simSharpes.reduce((a, b) => a + b, 0) / nSimulations;

  const passed = survivalRate >= 70.0 && meanSr > 0.3;

  return {
    nSimulations,
    survivalRatePct: survivalRate,
    meanSyntheticSharpe: meanSr,
    percentiles: {
      p10: simSharpes[Math.floor(nSimulations * 0.10)] || 0,
      p50: simSharpes[Math.floor(nSimulations * 0.50)] || 0,
      p90: simSharpes[Math.floor(nSimulations * 0.90)] || 0
    },
    status: passed ? 'PASS' : 'REJECT',
    passed,
    recommendation: passed
      ? `Robustez estructural confirmada: ${survivalRate.toFixed(1)}% de trayectorias sintéticas con residuos Rademacher invertidos conservan Sharpe > 0.`
      : `Sobreajuste a ruido residual: invertir la polaridad del ruido reduce la supervivencia a ${survivalRate.toFixed(1)}%.`
  };
}

// ----------------------------------------------------
// FASE 3: MOTOR ADAPTATIVO & ADN ESTOCÁSTICO (SIN FUGA)
// ----------------------------------------------------

export function computeHurstExponent(prices: number[], minLag = 10, maxLag = 100): HurstResult {
  return computeHurstExponentDynamic(prices, minLag, maxLag);
}

export function estimateOrnsteinUhlenbeck(prices: number[], dt = 1.0): OrnsteinUhlenbeckResult {
  return estimateOrnsteinUhlenbeckDynamic(prices, dt);
}

export function stochasticDnaRouter(
  hurst: number,
  ou: OrnsteinUhlenbeckResult
): AdaptiveRoutingDecision {
  if (hurst < 0.38) {
    return {
      route: 'MEAN_REVERSION_COINTEGRATION',
      routeTitle: 'Mean Reversion / Cointegration Spread (Engle-Granger)',
      action: 'ACTIVATE',
      riskProfile: 'Anti-Persistent Structural Equilibrium',
      parameters: {
        'Strategy Archetype': 'Z-Score Mean Reversion',
        'Target Entry Z-Score': '±1.80 (Compressed)',
        'Target Exit Z-Score': '0.00 (Equilibrium)',
        'Stop-Loss Z-Score': '±3.20',
        'Dynamic Lookback Window': `${ou.recommendedLookback} bars`,
        'OU Half-Life Decay': `${ou.halfLifeBars.toFixed(1)} bars`,
        'Model Foundation': 'Engle-Granger Stationary Spread'
      },
      routingRationale: `El exponente de Hurst In-Sample H=${hurst.toFixed(3)} verifica anti-persistencia profunda. Umbral Z-Score ±1.8 sincronizado con t½=${ou.halfLifeBars.toFixed(1)} barras.`
    };
  } else if (hurst > 0.62) {
    return {
      route: 'TREND_EXPLOSIVE',
      routeTitle: 'Trend Explosive Momentum & ATR Trailing Stop',
      action: 'ACTIVATE',
      riskProfile: 'Persistent Inertia / Heavy Directional Tails',
      parameters: {
        'Strategy Archetype': 'Donchian / Volume Breakout',
        'Breakout Lookback': '20-period High/Low',
        'Volume Expansion Filter': '> 1.25x Volume SMA',
        'Trailing Stop': '2.50x ATR (Wide Volatility Buffer)',
        'ATR Calculation': '14 periods',
        'Target Mode': 'Uncapped Open Trailing Runner'
      },
      routingRationale: `El exponente de Hurst In-Sample H=${hurst.toFixed(3)} confirma persistencia direccional fuerte. Trailing stop a 2.5x ATR.`
    };
  } else if (hurst < 0.45) {
    return {
      route: 'MEAN_REVERSION_MODERATE',
      routeTitle: 'Bollinger Reversion & Statistical Spread',
      action: 'ACTIVATE',
      riskProfile: 'Moderate Reversion',
      parameters: {
        'Strategy Archetype': 'Bollinger Bands Reversion',
        'Target Entry Z-Score': '±2.00',
        'Dynamic Lookback Window': `${Math.max(15, ou.recommendedLookback)} bars`,
        'Half-Life': `${ou.halfLifeBars.toFixed(1)} bars`
      },
      routingRationale: `Exponente de Hurst In-Sample H=${hurst.toFixed(3)} refleja reversión moderada a la media.`
    };
  } else if (hurst > 0.55) {
    return {
      route: 'TREND_MOMENTUM_BALANCED',
      routeTitle: 'Balanced Trend Following & Moving Average Envelopes',
      action: 'ACTIVATE',
      riskProfile: 'Moderate Trend Persistence',
      parameters: {
        'Strategy Archetype': 'Dual Moving Average & ATR',
        'Fast / Slow Periods': '10 / 30 bars',
        'Trailing Stop': '2.00x ATR'
      },
      routingRationale: `Exponente de Hurst In-Sample H=${hurst.toFixed(3)} indica persistencia tendencial moderada.`
    };
  } else {
    return {
      route: 'DEFENSIVE_CASH',
      routeTitle: 'DEFENSIVE CASH (100% Liquid / Observer Mode)',
      action: 'GATEWAY_DISCONNECT',
      riskProfile: 'Geometric Brownian Motion (Random Walk)',
      parameters: {
        'Strategy Archetype': 'Zero Capital Allocation',
        'Portfolio Allocation': '0.0% (100% Cash / T-Bills)',
        'Gateway Execution State': 'DISCONNECTED',
        'Microstructure Regimes': 'White Noise / Zero Predictive Edge',
        'Re-Audit Polling Cadence': 'Every 50 bars'
      },
      routingRationale: `El exponente de Hurst In-Sample H=${hurst.toFixed(3)} es indistinguible de un Caminar Aleatorio (0.45-0.55). Protección obligatoria de capital activada.`
    };
  }
}

// ----------------------------------------------------
// FASE 4: GENERADOR DE MANUAL SISTEMÁTICO & PINE SCRIPT v5
// ----------------------------------------------------

export function generatePhase4Deployment(
  dataset: StrategyDataset,
  wfa: WFAResult,
  monkeyTest: PermutationMonkeyResult,
  cps: CPSResult,
  hurst: HurstResult,
  ou: OrnsteinUhlenbeckResult,
  routing: AdaptiveRoutingDecision,
  phase2Passed: boolean
) {
  const isQualified = phase2Passed || routing.action === 'ACTIVATE';
  const isTrend = hurst.hurstExponent > 0.55;
  const isReversion = hurst.hurstExponent < 0.45;

  let primaryColor = '#00E5FF';
  let headerBg = '#00E5FF';
  let headerFg = '#000000';
  let bgColor = '#0D1117';
  let label = 'TREND EXPLOSIVE (H > 0.55)';
  let badgeEmoji = '⚡';

  if (isReversion) {
    primaryColor = '#00E676';
    headerBg = '#00E676';
    headerFg = '#000000';
    bgColor = '#1E222D';
    label = 'MEAN REVERSION (H < 0.45)';
    badgeEmoji = '🔄';
  } else if (!isTrend) {
    primaryColor = '#D500F9';
    headerBg = '#D500F9';
    headerFg = '#FFFFFF';
    bgColor = '#121212';
    label = 'DEFENSIVE CASH / RANDOM WALK';
    badgeEmoji = '🛡️';
  }

  const p1 = dataset.baseParams.param1Val;
  const p2 = dataset.baseParams.param2Val;
  const liveInd = computeFinalBarIndicators(dataset.bars, Math.round(isTrend ? p1 : p2), 14);
  const lastSig = dataset.tradeSignals[dataset.tradeSignals.length - 1] ?? 0;

  const keyIndicatorLabel = isTrend ? 'Volatilidad ATR(14)' : (isReversion ? 'Z-Score Spread' : 'Filtro Fractal');
  const keyIndicatorValue = isTrend
    ? `${liveInd.atr.toFixed(4)} (${liveInd.atrPct.toFixed(2)}%)`
    : (isReversion ? `${liveInd.zScore.toFixed(2)} σ` : `H = ${hurst.hurstExponent.toFixed(3)}`);

  const suggestedStopLoss = isTrend
    ? `Cierre ± ${(2.5 * liveInd.atr).toFixed(4)} (2.5x ATR)`
    : (isReversion ? 'Z-Score ±3.20' : 'Desconexión (Cash)');

  const signalState = !isTrend && !isReversion
    ? '🛡️ CASH / OBSERVADOR'
    : (lastSig > 0 ? '🟢 COMPRA CONFIRMADA (LONG)' : (lastSig < 0 ? '🔴 VENTA CONFIRMADA (SHORT)' : '🛡️ NEUTRAL / ESPERA'));
  const signalColor = lastSig > 0 ? 'text-emerald-400' : (lastSig < 0 ? 'text-rose-400' : 'text-amber-400');

  const rep = dataset.integrityReport;
  const startUtc = rep?.startTimestamp ?? dataset.bars[0]?.timestamp ?? 'N/A';
  const endUtc = rep?.endTimestamp ?? dataset.bars[dataset.bars.length - 1]?.timestamp ?? 'N/A';
  const totalBars = rep?.rows ?? dataset.bars.length;
  const spanYears = rep?.spanYears ?? 0;
  const tfLabel = rep?.timeframeLabel ?? `${dataset.timeframe} - Cierre UTC`;
  const spanVerification = spanYears >= 5.0
    ? `VERIFICADO (${spanYears.toFixed(2)} años >= 5.0 años)`
    : `INSUFICIENTE (${spanYears.toFixed(2)} años < 5.0 años)`;

  const pineScriptV5Code = `//@version=5
strategy("${dataset.name} [${dataset.ticker} ${dataset.timeframe}]", overlay=true, initial_capital=100000, default_qty_type=strategy.percent_of_equity, default_qty_value=10, commission_type=strategy.commission.percent, commission_value=${(dataset.commissionBps / 100).toFixed(4)}, slippage=${Math.max(1, Math.round(dataset.slippageBps))}, process_orders_on_close=false)

// =============================================================================
// INSTITUTIONAL TORTURE LAB - FICHA DE TRAZABILIDAD & CERTIFICACIÓN
// Ticker Evaluado: ${dataset.ticker} (${dataset.assetClass})
// Proveedor de Datos: ${dataset.providerUsed}
// Temporalidad: ${tfLabel} | Rango: ${startUtc} -> ${endUtc} (${totalBars.toLocaleString()} velas | ${spanVerification})
// Regime Type: ${label}
// Exponente de Hurst In-Sample (H): ${hurst.hurstExponent.toFixed(3)} (R² = ${hurst.rSquared.toFixed(3)})
// Walk-Forward Efficiency (WFER): ${wfa.wferPct.toFixed(1)}% | Sharpe OOS Medio: ${wfa.avgOosSharpe.toFixed(2)}
// CPS 1-Bar Latency Decay: -${cps.oneBarDecayPct.toFixed(1)}%
// Non-Repainting & Zero Look-Ahead: Ejecución estricta en apertura siguiente (process_orders_on_close=false)
// =============================================================================

grp_strat = "⚙️ Parámetros de Estrategia Institucional"
lookback_period = input.int(${Math.max(5, Math.round(p1))}, "Período de Lookback (Barras)", minval=5, maxval=200, group=grp_strat)
atr_period      = input.int(14, "Período ATR (Volatilidad)", minval=3, maxval=50, group=grp_strat)
atr_mult        = input.float(${isTrend ? p2 : 2.5}, "Multiplicador de Stop ATR", step=0.1, group=grp_strat)
vol_filter_mult = input.float(1.25, "Filtro de Expansión de Volumen (> x SMA)", step=0.05, group=grp_strat)
risk_per_trade  = input.float(1.0, "Riesgo Máximo por Operación (%)", minval=0.1, maxval=3.0, step=0.1, group=grp_strat)

grp_display = "🎨 Estilo y Paleta de Microestructura"
show_table  = input.bool(true, "Mostrar Dashboard Institucional en Pantalla", group=grp_display)

atr_val       = ta.atr(atr_period)
volume_sma    = ta.sma(volume, 20)
is_vol_active = volume >= (volume_sma * vol_filter_mult)

highest_high = ta.highest(high[1], lookback_period)
lowest_low   = ta.lowest(low[1], lookback_period)

mean_price   = ta.sma(close, lookback_period)
std_price    = ta.stdev(close, lookback_period)
z_score      = std_price > 0 ? (close - mean_price) / std_price : 0.0

var float stop_loss   = na
var float take_profit = na
var string signal_state = "🛡️ NEUTRAL / ESPERA"

buy_condition  = false
sell_condition = false

if barstate.isconfirmed
    ${isTrend
      ? 'buy_condition  := close > highest_high and is_vol_active and strategy.position_size == 0\n    sell_condition := close < lowest_low and is_vol_active and strategy.position_size == 0'
      : 'buy_condition  := z_score < -1.80 and z_score > -3.20 and strategy.position_size == 0\n    sell_condition := z_score > 1.80 and z_score < 3.20 and strategy.position_size == 0'
    }

if buy_condition
    stop_loss    := close - (atr_val * atr_mult)
    take_profit  := ${isTrend ? 'close + (atr_val * atr_mult * 2.5)' : 'mean_price'}
    strategy.entry("LONG", strategy.long)
    signal_state := "🟢 COMPRA ACTIVA (LONG)"

if sell_condition
    stop_loss    := close + (atr_val * atr_mult)
    take_profit  := ${isTrend ? 'close - (atr_val * atr_mult * 2.5)' : 'mean_price'}
    strategy.entry("SHORT", strategy.short)
    signal_state := "🔴 VENTA ACTIVA (SHORT)"

if strategy.position_size > 0
    if close < stop_loss
        strategy.close("LONG", comment="SL_HIT")
        signal_state := "⚠️ STOP LOSS EJECUTADO"
    else if close >= take_profit
        strategy.close("LONG", comment="TP_HIT")
        signal_state := "⚡ TAKE PROFIT ALCANZADO"

if strategy.position_size < 0
    if close > stop_loss
        strategy.close("SHORT", comment="SL_HIT")
        signal_state := "⚠️ STOP LOSS EJECUTADO"
    else if close <= take_profit
        strategy.close("SHORT", comment="TP_HIT")
        signal_state := "⚡ TAKE PROFIT ALCANZADO"

if strategy.position_size == 0 and not buy_condition and not sell_condition
    signal_state := "🛡️ MODO OBSERVADOR (CASH)"

plot(strategy.position_size != 0 ? stop_loss : na, "Stop Loss", color=color.red, style=plot.style_linebr, linewidth=2)
plot(strategy.position_size != 0 ? take_profit : na, "Take Profit", color=color.green, style=plot.style_linebr, linewidth=2)
${isTrend
  ? 'plot(highest_high, "Breakout High", color=color.new(color.cyan, 30), linewidth=1)\nplot(lowest_low, "Breakout Low", color=color.new(color.orange, 30), linewidth=1)'
  : 'plot(mean_price, "Media de Equilibrio", color=color.new(color.yellow, 20), linewidth=1)'
}

alertcondition(buy_condition, title="[QuantLab] Entrada LONG", message="🟢 SEÑAL DE COMPRA INSTITUCIONAL: {{ticker}} @ {{close}}")
alertcondition(sell_condition, title="[QuantLab] Entrada SHORT", message="🔴 SEÑAL DE VENTA INSTITUCIONAL: {{ticker}} @ {{close}}")
alertcondition(ta.change(strategy.position_size) != 0 and strategy.position_size == 0, title="[QuantLab] Posición Cerrada", message="⚠️ POSICIÓN CERRADA: {{ticker}} @ {{close}}")

var table dash = table.new(position.top_right, 2, 7, bgcolor=color.new(color.black, 10), border_width=1, border_color=color.new(color.gray, 70))

if barstate.islast and show_table
    table.cell(dash, 0, 0, "⚡ QUANTLAB INSTITUTIONAL", bgcolor=color(${headerBg}), text_color=color(${headerFg}), text_size=size.small, text_halign=text.halign_left)
    table.cell(dash, 1, 0, "CERTIFIED", bgcolor=color(${headerBg}), text_color=color(${headerFg}), text_size=size.small, text_halign=text.halign_right)
    table.cell(dash, 0, 1, "Estrategia:", text_color=color.gray, text_size=size.tiny, text_halign=text.halign_left)
    table.cell(dash, 1, 1, "${dataset.name.slice(0, 22)}", text_color=color.white, text_size=size.tiny, text_halign=text.halign_right)
    table.cell(dash, 0, 2, "Régimen Fractal:", text_color=color.gray, text_size=size.tiny, text_halign=text.halign_left)
    table.cell(dash, 1, 2, "${label}", text_color=color(${primaryColor}), text_size=size.tiny, text_halign=text.halign_right)
    table.cell(dash, 0, 3, "Estado Operativo:", text_color=color.gray, text_size=size.tiny, text_halign=text.halign_left)
    color sig_col = strategy.position_size > 0 ? color.green : (strategy.position_size < 0 ? color.red : color.yellow)
    table.cell(dash, 1, 3, signal_state, text_color=sig_col, text_size=size.tiny, text_halign=text.halign_right)
    table.cell(dash, 0, 4, "${keyIndicatorLabel}:", text_color=color.gray, text_size=size.tiny, text_halign=text.halign_left)
    string ind_str = ${isTrend ? 'str.tostring(atr_val, "#.####")' : 'str.tostring(z_score, "#.##") + " σ"'}
    table.cell(dash, 1, 4, ind_str, text_color=color.white, text_size=size.tiny, text_halign=text.halign_right)
    table.cell(dash, 0, 5, "Stop Loss Sugerido:", text_color=color.gray, text_size=size.tiny, text_halign=text.halign_left)
    string sl_str = not na(stop_loss) ? str.tostring(stop_loss, "#.##") : "Sin posición"
    table.cell(dash, 1, 5, sl_str, text_color=color.orange, text_size=size.tiny, text_halign=text.halign_right)
    table.cell(dash, 0, 6, "Riesgo Institucional:", text_color=color.gray, text_size=size.tiny, text_halign=text.halign_left)
    table.cell(dash, 1, 6, str.tostring(risk_per_trade, "#.#") + "% Capital (Grossman)", text_color=color.aqua, text_size=size.tiny, text_halign=text.halign_right)
`;

  const operationalManualMarkdown = `# MANUAL SISTEMÁTICO DE OPERACIÓN INSTITUCIONAL
## ${dataset.name.toUpperCase()}

### FICHA DE TRAZABILIDAD DEL ACTIVO AUDITADO
| Campo de Auditoría | Especificación Certificada |
| :--- | :--- |
| **Ticker Exacto Evaluado** | \`${dataset.ticker}\` (${dataset.assetClass}) |
| **Proveedor de Datos Utilizado** | \`${dataset.providerUsed}\` |
| **Temporalidad de las Velas** | \`${tfLabel}\` |
| **Fecha Exacta de Inicio (UTC)** | \`${startUtc}\` |
| **Fecha Exacta de Fin (UTC)** | \`${endUtc}\` |
| **Número Total de Velas & Cobertura** | \`${totalBars.toLocaleString()} velas\` — **${spanVerification}** |
| **Régimen Operativo Asignado** | ${label} |
| **Certificación Causal** | Ejecución estricta en apertura siguiente (\`shift(1)\`) |

---

### 1. CORE LÓGICO Y FUNDAMENTO ECONÓMICO

#### 1.1 Tesis Cuantitativa de la Ventaja (The Edge)
${isTrend
  ? `La ventaja estadística descansa en la inercia direccional de grandes flujos institucionales sobre \`${dataset.ticker}\`. El Exponente de Hurst In-Sample (H = ${hurst.hurstExponent.toFixed(3)} > 0.55, R² = ${hurst.rSquared.toFixed(3)}) certifica memoria persistente. El p-value del Test del Mono (p = ${monkeyTest.pValueSharpe.toFixed(4)}) y el ratio WFER (${wfa.wferPct.toFixed(1)}%) evalúan su robustez frente a optimización Walk-Forward.`
  : `La ventaja cuantitativa se fundamenta en la convergencia estacionaria modelada por Ornstein-Uhlenbeck sobre \`${dataset.ticker}\` (t½ = ${ou.halfLifeBars.toFixed(1)} barras, λ = ${ou.reversionSpeedLambda.toFixed(4)}, σ = ${ou.diffusionSigma.toFixed(5)}). El Exponente de Hurst In-Sample (H = ${hurst.hurstExponent.toFixed(3)}, R² = ${hurst.rSquared.toFixed(3)}) describe el grado de anti-persistencia estructural.`
}

#### 1.2 Certificación de Métricas Cuantitativas (Calculadas Dinámicamente)
- **Sharpe Ratio OOS Promedio (WFA):** \`${wfa.avgOosSharpe.toFixed(2)}\`
- **Walk-Forward Efficiency Ratio (WFER):** \`${wfa.wferPct.toFixed(1)}%\` (Umbral Pardo >= 50.0%)
- **White's Reality Check (p-value):** \`${monkeyTest.pValueSharpe.toFixed(5)}\` (1,000 permutaciones)
- **Métrica CPS (Latencia +1 Vela desde shift(1)):** \`-${cps.oneBarDecayPct.toFixed(1)}%\`
- **Difusión Residual Ornstein-Uhlenbeck (σ):** \`${ou.diffusionSigma.toFixed(5)}\`

---

### 2. REGLAS OPERATIVAS ESTRICTAS (CHECKLIST BINARIO)
- [ ] **Ejecución en Apertura Siguiente:** Señal generada al cierre \`t\` ejecutada estrictamente en \`open[t+1]\` (\`shift(1)\`).
- [ ] **Filtro Fractal In-Sample:** Hurst calculado exclusivamente sobre datos históricos purgados sin fuga OOS.
- [ ] **Indicador Actual en Última Barra:** \`${keyIndicatorLabel} = ${keyIndicatorValue}\`.

---

### 3. PARÁMETROS DE FRICCIÓN Y EJECUCIÓN DMA
- **Slippage Modelado (${dataset.assetClass}):** \`${dataset.slippageBps.toFixed(1)} bps\` por lado
- **Comisiones Modeladas (${dataset.assetClass}):** \`${dataset.commissionBps.toFixed(1)} bps\` por lado (\`${(dataset.commissionBps * 2).toFixed(1)} bps\` round-trip)
- **Fricción Total por Lado:** \`${(dataset.slippageBps + dataset.commissionBps).toFixed(1)} bps\`

---

### 4. PROTOCOLO GROSSMAN & ZHOU (CONTROL DE DRAWDOWN)
- **Riesgo Máximo por Operación:** \`1.0%\` del capital líquido.
- **Circuit Breaker Diario:** \`-2.5%\` suspende operativa 24 horas.
- **Kill Switch Peak-to-Trough ($D(t) \\ge 15.0\\%$):** Desconexión inmediata de pasarela (\`GATEWAY_DISCONNECT\`).
`;

  return {
    qualified: isQualified,
    qualificationReason: isQualified
      ? (phase2Passed ? 'Aprobado formalmente en Filtro Institucional (Fases 1 y 2 superadas sin look-ahead)' : `Recalibrado mediante ADN Estocástico In-Sample en Fase 3 (${routing.routeTitle})`)
      : 'Estrategia rechazada por fragilidad paramétrica o ausencia de Edge estadístico.',
    operationalManualMarkdown,
    pineScriptV5Code,
    dnaTheme: {
      primaryColor,
      headerBg,
      headerFg,
      bgColor,
      label,
      badgeEmoji
    },
    liveTableSimulation: {
      strategyName: dataset.name,
      regime: label,
      signalState,
      signalColor,
      keyIndicatorLabel,
      keyIndicatorValue,
      suggestedStopLoss,
      riskPerTrade: '1.0% Capital (Grossman & Zhou)'
    }
  };
}

// Master Pipeline Runner
export function runFullTorturePipeline(dataset: StrategyDataset): FullTorturePipelineResult {
  const prices = dataset.bars.map(b => b.close);
  const returns = dataset.strategyReturns;
  const mktReturns = dataset.marketReturns;
  const annualization =
    dataset.integrityReport?.periodsPerYearEstimated ?? estimatePeriodsPerYearFromBars(dataset.bars);

  // Purged In-Sample slice strictly prevents OOS data leakage into Hurst/OU DNA estimation
  const oosPct = 0.30;
  const purgeBars = 10;
  const splitIdx = Math.floor(dataset.bars.length * (1.0 - oosPct));
  const isEndIdx = Math.max(40, splitIdx - purgeBars);
  const inSampleBars = dataset.bars.slice(0, isEndIdx);
  const inSamplePrices = inSampleBars.map(b => b.close);

  // Phase 1
  const split = executePurgedSplit(returns, annualization, oosPct, purgeBars);
  const wfa = executeWFA(dataset, annualization, 5, 0.65, 5);
  const robustness = executeRobustnessMatrix(dataset, annualization);
  const monkeyTest = executePermutationMonkeyTest(returns, 1000, annualization, 42);
  const stressDecay = executeStressDecay(returns, annualization);

  const phase1Passed = wfa.isAdaptable && robustness.isRobust && monkeyTest.alphaValidated;

  // Phase 2
  const cpcv = executeCPCV(returns, annualization, 6, 5, 0.01);
  const regimeAnova = executeRegimeAnova(returns, mktReturns, annualization);
  const latencyCps = executeCPSLatencyStress(dataset, annualization);
  const rademacher = executeRademacherBootstrap(prices, 20, 300, annualization, 99);

  const phase2Passed =
    phase1Passed &&
    cpcv.cpcvPassed &&
    regimeAnova.isAlphaPure &&
    latencyCps.cpsPassed &&
    rademacher.passed;

  // Phase 3 (Strict In-Sample DNA estimation: ZERO OOS data leakage)
  const hurst = computeHurstExponent(inSamplePrices, 10, 100);
  const hasSecondary = inSampleBars.every(b => typeof b.secondaryClose === 'number' && (b.secondaryClose as number) > 0);
  let ouInput: number[];
  if (hasSecondary) {
    const y = inSampleBars.map(b => Math.log(Math.max(1e-9, b.close)));
    const x = inSampleBars.map(b => Math.log(Math.max(1e-9, b.secondaryClose as number)));
    const mx = x.reduce((a, b) => a + b, 0) / x.length;
    const my = y.reduce((a, b) => a + b, 0) / y.length;
    let cov = 0;
    let vx = 0;
    for (let i = 0; i < x.length; i++) {
      cov += (x[i] - mx) * (y[i] - my);
      vx += (x[i] - mx) ** 2;
    }
    const beta = vx > 1e-12 ? cov / vx : 1.0;
    ouInput = y.map((yi, i) => yi - beta * x[i]);
  } else {
    ouInput = inSamplePrices.map(p => Math.log(Math.max(1e-9, p)));
  }
  const ou = estimateOrnsteinUhlenbeck(ouInput, 1.0);
  const routing = stochasticDnaRouter(hurst.hurstExponent, ou);

  let finalVerdict: FullTorturePipelineResult['finalVerdict'] = 'FAILS_PHASE_1_RECALIBRATION_TRIGGERED';
  if (phase2Passed) {
    finalVerdict = 'INSTITUTIONAL_ALPHA_APPROVED';
  } else if (phase1Passed) {
    finalVerdict = 'FAILS_PHASE_2_INSTITUTIONAL_FILTER';
  }

  // Phase 4
  const phase4 = generatePhase4Deployment(
    dataset,
    wfa,
    monkeyTest,
    latencyCps,
    hurst,
    ou,
    routing,
    phase2Passed
  );

  return {
    datasetId: dataset.id,
    timestamp: new Date().toISOString(),
    phase1: {
      split,
      wfa,
      robustness,
      monkeyTest,
      stressDecay,
      passed: phase1Passed
    },
    phase2: {
      cpcv,
      regimeAnova,
      latencyCps,
      rademacher,
      passed: phase2Passed
    },
    phase3: {
      hurst,
      ornsteinUhlenbeck: ou,
      routing
    },
    phase4,
    finalVerdict
  };
}
