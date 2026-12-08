/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 * data_validator.ts - Real OHLCV CSV/MT5 Parser, Temporal Integrity Audit & Leak-Free Microstructure DNA
 */

import {
  MarketBar,
  DataIntegrityReport,
  HurstResult,
  OrnsteinUhlenbeckResult,
  TimeframeId
} from './types';

export interface IntegrityAuditOptions {
  ticker?: string;
  providerUsed?: string;
  timeframe?: TimeframeId;
  commissionBps?: number;
  slippageBps?: number;
  fallbackTriggered?: boolean;
  fallbackReason?: string;
}

function inferTimeframeFromMedianSeconds(medianSec: number): TimeframeId {
  if (medianSec <= 5400) return '1H';
  if (medianSec <= 28800) return '4H';
  return '1D';
}

function detectDelimiter(headerLine: string): string {
  const candidates = [',', ';', '\t'];
  let best = ',';
  let bestCount = -1;
  for (const delim of candidates) {
    const count = headerLine.split(delim).length - 1;
    if (count > bestCount) {
      bestCount = count;
      best = delim;
    }
  }
  return best;
}

function parseTimestampMs(raw: string): number {
  const trimmed = raw.trim();
  if (!trimmed) return NaN;
  // Support MT5 format YYYY.MM.DD HH:MM:SS or YYYY.MM.DD
  const normalized = trimmed.replace(/^(\d{4})\.(\d{2})\.(\d{2})/, '$1-$2-$3');
  const parsed = Date.parse(normalized);
  if (!Number.isNaN(parsed)) return parsed;
  const num = Number(trimmed);
  if (Number.isFinite(num) && num > 1e8) {
    return num < 1e12 ? num * 1000 : num;
  }
  return NaN;
}

export function estimatePeriodsPerYearFromBars(bars: MarketBar[]): number {
  if (bars.length < 3) return 252.0;
  const timestamps = bars
    .map(b => parseTimestampMs(b.timestamp))
    .filter(t => Number.isFinite(t));
  if (timestamps.length < 3) return 252.0;

  const deltasSec: number[] = [];
  for (let i = 1; i < timestamps.length; i++) {
    const dt = (timestamps[i] - timestamps[i - 1]) / 1000.0;
    if (dt > 0) deltasSec.push(dt);
  }
  if (deltasSec.length === 0) return 252.0;

  deltasSec.sort((a, b) => a - b);
  const medianSec = deltasSec[Math.floor(deltasSec.length / 2)];
  if (medianSec >= 80000) {
    const spanDays = Math.max(1.0, (timestamps[timestamps.length - 1] - timestamps[0]) / 86400000.0);
    const barsPerYear = timestamps.length / (spanDays / 365.25);
    return Math.min(365.25, Math.max(52.0, barsPerYear));
  }
  return Math.max(252.0, (252.0 * 24.0 * 3600.0) / medianSec);
}

export function validateOHLCVIntegrity(
  bars: MarketBar[],
  sourceName: string,
  isCustomCsv: boolean,
  minYears = 5.0,
  options: IntegrityAuditOptions = {}
): DataIntegrityReport {
  const errors: string[] = [];
  const warnings: string[] = [];
  const fallbackTf = options.timeframe || '1D';
  const ticker = options.ticker || sourceName;
  const providerUsed = options.providerUsed || (isCustomCsv ? `CSV Local (${sourceName})` : sourceName);
  const commissionBps = options.commissionBps ?? 2.5;
  const slippageBps = options.slippageBps ?? 2.0;

  if (!bars || bars.length === 0) {
    return {
      sourceName,
      ticker,
      providerUsed,
      timeframe: fallbackTf,
      timeframeLabel: `${fallbackTf} - Cierre UTC`,
      fallbackTriggered: options.fallbackTriggered,
      fallbackReason: options.fallbackReason,
      commissionBps,
      slippageBps,
      isCustomCsv,
      rows: 0,
      startTimestamp: 'N/A',
      endTimestamp: 'N/A',
      spanYears: 0,
      isMinSpanValid: false,
      isMonotonicIncreasing: false,
      duplicateTimestamps: 0,
      nanOrInfCount: 0,
      ohlcConsistencyErrors: 0,
      medianIntervalSeconds: 0,
      anomalousGapsCount: 0,
      periodsPerYearEstimated: 252,
      passed: false,
      errors: ['El dataset OHLCV está vacío.'],
      warnings: []
    };
  }

  let isMonotonic = true;
  let duplicateCount = 0;
  let nanOrInfCount = 0;
  let ohlcErrors = 0;

  const seenTs = new Set<number>();
  const tsList: number[] = [];
  const deltasSec: number[] = [];

  for (let i = 0; i < bars.length; i++) {
    const b = bars[i];
    const ts = parseTimestampMs(b.timestamp);
    if (!Number.isFinite(ts)) {
      nanOrInfCount++;
    } else {
      if (seenTs.has(ts)) duplicateCount++;
      seenTs.add(ts);
      if (tsList.length > 0) {
        const prev = tsList[tsList.length - 1];
        if (ts <= prev) isMonotonic = false;
        const dtSec = (ts - prev) / 1000.0;
        if (dtSec > 0) deltasSec.push(dtSec);
      }
      tsList.push(ts);
    }

    const fields = [b.open, b.high, b.low, b.close, b.volume];
    let barHasInvalidNum = false;
    for (const v of fields) {
      if (!Number.isFinite(v)) {
        nanOrInfCount++;
        barHasInvalidNum = true;
      }
    }
    if (!barHasInvalidNum) {
      const maxOC = Math.max(b.open, b.close);
      const minOC = Math.min(b.open, b.close);
      if (
        b.open <= 0 ||
        b.close <= 0 ||
        b.high < maxOC - 1e-10 ||
        b.low > minOC + 1e-10 ||
        b.volume < 0
      ) {
        ohlcErrors++;
      }
    }
  }

  if (!isMonotonic) {
    errors.push('Índice temporal no estrictamente creciente (posible desorden o fuga temporal).');
  }
  if (duplicateCount > 0) {
    errors.push(`Se detectaron ${duplicateCount} timestamps duplicados.`);
  }
  if (nanOrInfCount > 0) {
    errors.push(`Se detectaron ${nanOrInfCount} valores NaN/Inf o fechas inválidas.`);
  }
  if (ohlcErrors > 0) {
    errors.push(`Se detectaron ${ohlcErrors} velas con inconsistencia lógica OHLCV.`);
  }

  const startMs = tsList.length > 0 ? tsList[0] : NaN;
  const endMs = tsList.length > 0 ? tsList[tsList.length - 1] : NaN;
  const spanYears = Number.isFinite(startMs) && Number.isFinite(endMs)
    ? (endMs - startMs) / (365.25 * 86400000.0)
    : 0;
  const isMinSpanValid = spanYears >= minYears;

  if (!isMinSpanValid) {
    errors.push(`Cobertura histórica de ${spanYears.toFixed(2)} años (< mínimo institucional de ${minYears.toFixed(1)} años).`);
  }

  const sortedDeltas = [...deltasSec].sort((a, b) => a - b);
  const medianDt = sortedDeltas.length > 0 ? sortedDeltas[Math.floor(sortedDeltas.length / 2)] : 86400;
  const gapThreshold = medianDt >= 80000 ? Math.max(medianDt * 5.5, 5.0 * 86400) : medianDt * 6.0;
  let anomalousGaps = 0;
  for (const dt of deltasSec) {
    if (dt > gapThreshold) anomalousGaps++;
  }
  if (anomalousGaps > 0) {
    warnings.push(`${anomalousGaps} huecos temporales superan el umbral esperado.`);
  }

  const periodsPerYearEstimated = estimatePeriodsPerYearFromBars(bars);
  const resolvedTimeframe = options.timeframe || inferTimeframeFromMedianSeconds(medianDt);

  return {
    sourceName,
    ticker,
    providerUsed,
    timeframe: resolvedTimeframe,
    timeframeLabel: `${resolvedTimeframe} - Cierre UTC`,
    fallbackTriggered: options.fallbackTriggered,
    fallbackReason: options.fallbackReason,
    commissionBps,
    slippageBps,
    isCustomCsv,
    rows: bars.length,
    startTimestamp: bars[0].timestamp,
    endTimestamp: bars[bars.length - 1].timestamp,
    spanYears,
    isMinSpanValid,
    isMonotonicIncreasing: isMonotonic,
    duplicateTimestamps: duplicateCount,
    nanOrInfCount,
    ohlcConsistencyErrors: ohlcErrors,
    medianIntervalSeconds: medianDt,
    anomalousGapsCount: anomalousGaps,
    periodsPerYearEstimated,
    passed: errors.length === 0,
    errors,
    warnings
  };
}

export function parseOHLCVCsv(
  csvText: string,
  sourceName = 'Archivo CSV OHLCV',
  tickerOverride?: string
): { bars: MarketBar[]; report: DataIntegrityReport } {
  const lines = csvText
    .replace(/\r\n/g, '\n')
    .replace(/\r/g, '\n')
    .split('\n')
    .map(l => l.trim())
    .filter(l => l.length > 0);

  if (lines.length < 30) {
    throw new Error(`El CSV contiene solo ${lines.length} filas; se requieren al menos 30 barras OHLCV.`);
  }

  const delim = detectDelimiter(lines[0]);
  const rawHeaders = lines[0].split(delim).map(h => h.trim().replace(/^<|>$/g, '').toLowerCase());

  const idxDate = rawHeaders.findIndex(h => ['date', 'timestamp', 'datetime', 'time'].includes(h));
  const idxTimeOnly = rawHeaders.findIndex((h, idx) => idx !== idxDate && h === 'time');
  const idxOpen = rawHeaders.indexOf('open');
  const idxHigh = rawHeaders.indexOf('high');
  const idxLow = rawHeaders.indexOf('low');
  const idxClose = rawHeaders.indexOf('close');
  const idxVol = rawHeaders.findIndex(h => ['volume', 'tickvol', 'vol', 'real_volume', 'tick_volume'].includes(h));
  const idxSec = rawHeaders.findIndex(h => ['secondary_close', 'close2', 'pair_close'].includes(h));

  if (idxDate < 0 || idxOpen < 0 || idxHigh < 0 || idxLow < 0 || idxClose < 0) {
    throw new Error(
      'Encabezado CSV inválido. Debe contener columnas timestamp/date, open, high, low, close (y volume/tickvol opcional).'
    );
  }

  const bars: MarketBar[] = [];
  for (let i = 1; i < lines.length; i++) {
    const cols = lines[i].split(delim);
    if (cols.length < 5) continue;

    const rawDate = cols[idxDate]?.trim() || '';
    const rawTime = idxTimeOnly >= 0 ? (cols[idxTimeOnly]?.trim() || '') : '';
    const rawTs = rawTime ? `${rawDate} ${rawTime}` : rawDate;
    const ms = parseTimestampMs(rawTs);
    const isoTs = Number.isFinite(ms) ? new Date(ms).toISOString().slice(0, 19).replace('T', ' ') : rawTs;

    const open = parseFloat(cols[idxOpen]);
    const high = parseFloat(cols[idxHigh]);
    const low = parseFloat(cols[idxLow]);
    const close = parseFloat(cols[idxClose]);
    const volume = idxVol >= 0 ? parseFloat(cols[idxVol]) : 10000;
    const secondaryClose = idxSec >= 0 ? parseFloat(cols[idxSec]) : undefined;

    bars.push({
      timestamp: isoTs,
      open,
      high,
      low,
      close,
      volume: Number.isFinite(volume) ? volume : 0,
      ...(secondaryClose !== undefined && Number.isFinite(secondaryClose) ? { secondaryClose } : {})
    });
  }

  const baseTicker = tickerOverride || sourceName.replace(/\.(csv|txt|tsv)$/i, '').toUpperCase();
  const report = validateOHLCVIntegrity(bars, sourceName, true, 5.0, {
    ticker: baseTicker,
    providerUsed: `CSV Local (${sourceName})`
  });
  return { bars, report };
}

export function computeHurstExponentDynamic(
  prices: number[],
  minLag = 10,
  maxLag = 100
): HurstResult {
  const clean = prices.filter(p => Number.isFinite(p) && p > 0);
  const logReturns: number[] = [];
  for (let i = 1; i < clean.length; i++) {
    logReturns.push(Math.log(clean[i] / clean[i - 1]));
  }

  const upperLag = Math.min(maxLag, Math.max(minLag + 4, Math.floor(logReturns.length / 4)));
  const candidateSet = new Set<number>();
  for (let i = 0; i < 10; i++) {
    const val = Math.round(minLag * Math.pow(upperLag / minLag, i / 9));
    if (val >= minLag && val <= upperLag) candidateSet.add(val);
  }
  const lags = Array.from(candidateSet).sort((a, b) => a - b);

  const rsCurve: number[] = [];
  const validLags: number[] = [];

  for (const lag of lags) {
    const nChunks = Math.floor(logReturns.length / lag);
    if (nChunks < 2) continue;

    let rsSum = 0;
    let validChunks = 0;

    for (let c = 0; c < nChunks; c++) {
      const start = c * lag;
      let cSum = 0;
      for (let i = 0; i < lag; i++) cSum += logReturns[start + i];
      const mean = cSum / lag;

      let vSum = 0;
      for (let i = 0; i < lag; i++) {
        const d = logReturns[start + i] - mean;
        vSum += d * d;
      }
      const std = Math.sqrt(vSum / (lag - 1));
      if (std <= 1e-12) continue;

      let cumDev = 0;
      let minDev = 0;
      let maxDev = 0;
      for (let i = 0; i < lag; i++) {
        cumDev += logReturns[start + i] - mean;
        if (cumDev < minDev) minDev = cumDev;
        if (cumDev > maxDev) maxDev = cumDev;
      }
      rsSum += (maxDev - minDev) / std;
      validChunks++;
    }

    if (validChunks > 0) {
      rsCurve.push(rsSum / validChunks);
      validLags.push(lag);
    }
  }

  if (validLags.length < 3) {
    return {
      hurstExponent: 0.5,
      regime: 'RANDOM_WALK_WHITE_NOISE',
      regimeDesc: 'Muestra insuficiente para regresión log-log R/S.',
      rSquared: 0.0,
      lags: validLags,
      rsCurve
    };
  }

  const lnX = validLags.map(l => Math.log(l));
  const lnY = rsCurve.map(rs => Math.log(Math.max(1e-9, rs)));
  const k = lnX.length;

  let sumX = 0;
  let sumY = 0;
  let sumXY = 0;
  let sumX2 = 0;
  for (let i = 0; i < k; i++) {
    sumX += lnX[i];
    sumY += lnY[i];
    sumXY += lnX[i] * lnY[i];
    sumX2 += lnX[i] * lnX[i];
  }

  const meanX = sumX / k;
  const meanY = sumY / k;
  const covXY = sumXY / k - meanX * meanY;
  const varX = sumX2 / k - meanX * meanX;

  const slope = varX > 1e-12 ? covXY / varX : 0.5;
  const intercept = meanY - slope * meanX;

  // Coeficiente de determinación R^2 calculado dinámicamente (cero valores hardcoded)
  let ssRes = 0;
  let ssTot = 0;
  for (let i = 0; i < k; i++) {
    const yHat = slope * lnX[i] + intercept;
    ssRes += (lnY[i] - yHat) ** 2;
    ssTot += (lnY[i] - meanY) ** 2;
  }
  const rSquared = ssTot > 1e-12 ? Math.min(1.0, Math.max(0.0, 1.0 - ssRes / ssTot)) : 0.0;
  const hurst = Math.max(0.05, Math.min(0.95, slope));

  let regime: HurstResult['regime'] = 'RANDOM_WALK_WHITE_NOISE';
  let regimeDesc = 'Geometric Brownian Motion (Random Walk). Memoryless noise.';
  if (hurst > 0.55) {
    regime = 'PERSISTENT_TREND';
    regimeDesc = 'Persistent Trending (Long memory). Strong directional autocorrelation.';
  } else if (hurst < 0.45) {
    regime = 'ANTI_PERSISTENT_MEAN_REVERTING';
    regimeDesc = 'Anti-Persistent (Mean-Reverting). Oscillates around structural equilibrium.';
  }

  return {
    hurstExponent: hurst,
    regime,
    regimeDesc,
    rSquared,
    lags: validLags,
    rsCurve
  };
}

export function estimateOrnsteinUhlenbeckDynamic(
  series: number[],
  dt = 1.0
): OrnsteinUhlenbeckResult {
  const clean = series.filter(v => Number.isFinite(v));
  const n = clean.length;
  if (n < 20 || dt <= 0) {
    return {
      isMeanReverting: false,
      reversionSpeedLambda: 0.0,
      halfLifeBars: 999.0,
      equilibriumMeanMu: clean[0] || 0.0,
      diffusionSigma: 0.0,
      recommendedLookback: 20,
      status: 'INSUFFICIENT_DATA'
    };
  }

  const xPrev: number[] = [];
  const dx: number[] = [];
  for (let i = 1; i < n; i++) {
    xPrev.push(clean[i - 1]);
    dx.push(clean[i] - clean[i - 1]);
  }

  const m = xPrev.length;
  let sumX = 0;
  let sumY = 0;
  let sumXY = 0;
  let sumX2 = 0;
  for (let i = 0; i < m; i++) {
    sumX += xPrev[i];
    sumY += dx[i];
    sumXY += xPrev[i] * dx[i];
    sumX2 += xPrev[i] * xPrev[i];
  }

  const meanX = sumX / m;
  const meanY = sumY / m;
  const covXY = sumXY / m - meanX * meanY;
  const varX = sumX2 / m - meanX * meanX;

  const b = varX > 1e-14 ? covXY / varX : 0.0;
  const a = meanY - b * meanX;

  // Volatilidad de difusión residual empírica calculada desde los residuos OLS (cero hardcode)
  let resSqSum = 0;
  let resMeanSum = 0;
  const residuals: number[] = [];
  for (let i = 0; i < m; i++) {
    const eps = dx[i] - (a + b * xPrev[i]);
    residuals.push(eps);
    resMeanSum += eps;
  }
  const resMean = resMeanSum / m;
  for (let i = 0; i < m; i++) {
    const diff = residuals[i] - resMean;
    resSqSum += diff * diff;
  }
  const ddof = m > 2 ? m - 2 : Math.max(1, m - 1);
  const diffusionSigma = Math.sqrt(resSqSum / ddof) / Math.sqrt(dt);

  if (b >= 0) {
    return {
      isMeanReverting: false,
      reversionSpeedLambda: 0.0,
      halfLifeBars: 999.0,
      equilibriumMeanMu: meanX,
      diffusionSigma,
      recommendedLookback: 20,
      status: 'NON_STATIONARY (No Mean Reversion)'
    };
  }

  const lambda = -b / dt;
  const halfLife = Math.log(2.0) / Math.max(1e-12, lambda);
  const mu = -a / b;
  const optLookback = Math.max(5, Math.min(120, Math.ceil(1.5 * halfLife)));

  return {
    isMeanReverting: true,
    reversionSpeedLambda: lambda,
    halfLifeBars: halfLife,
    equilibriumMeanMu: mu,
    diffusionSigma,
    recommendedLookback: optLookback,
    status: 'CONFIRMED_MEAN_REVERSION'
  };
}
