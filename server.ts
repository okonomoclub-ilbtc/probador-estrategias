/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 * server.ts - Express Backend + Vite Middleware & Real Market Data Engine (KuCoin / Yahoo Finance)
 */

import express from 'express';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

type TimeframeId = '1D' | '4H' | '1H';
type AssetClassId = 'Crypto' | 'Commodities / Spread' | 'Equities' | 'Synthetic Noise';

interface NormalizedBar {
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  secondaryClose?: number;
}

interface MarketDataResponse {
  ticker: string;
  assetClass: AssetClassId;
  timeframe: TimeframeId;
  timeframeLabel: string;
  providerUsed: string;
  fallbackTriggered: boolean;
  fallbackReason?: string;
  commissionBps: number;
  slippageBps: number;
  droppedOpenBar: boolean;
  bars: NormalizedBar[];
}

const FRICTION_BY_CLASS: Record<AssetClassId, { commissionBps: number; slippageBps: number }> = {
  Crypto: { commissionBps: 10.0, slippageBps: 5.0 },
  'Commodities / Spread': { commissionBps: 2.5, slippageBps: 3.0 },
  Equities: { commissionBps: 1.0, slippageBps: 1.5 },
  'Synthetic Noise': { commissionBps: 2.5, slippageBps: 2.0 }
};

const CACHE_TTL_MS = 15 * 60 * 1000;
const marketCache = new Map<string, { expiresAt: number; payload: MarketDataResponse }>();

function getIntervalSeconds(tf: TimeframeId): number {
  if (tf === '1H') return 3600;
  if (tf === '4H') return 14400;
  return 86400;
}

function formatUtcTimestamp(sec: number, tf: TimeframeId): string {
  const iso = new Date(sec * 1000).toISOString();
  if (tf === '1D') return iso.slice(0, 10);
  return iso.slice(0, 19).replace('T', ' ');
}

function normalizeKuCoinSymbol(ticker: string): string {
  const clean = ticker.trim().toUpperCase().replace(/\s+/g, '');
  if (clean.includes('/')) return clean.replace('/', '-');
  if (clean.includes('-')) return clean;
  if (clean.endsWith('USDT') && clean.length > 4) {
    return `${clean.slice(0, -4)}-USDT`;
  }
  if (clean.endsWith('USD') && clean.length > 3) {
    return `${clean.slice(0, -3)}-USDT`;
  }
  return `${clean}-USDT`;
}

function normalizeYahooCryptoTicker(ticker: string): string {
  const clean = ticker.trim().toUpperCase().replace(/\s+/g, '');
  const base = clean.split(/[/-]/)[0] || 'BTC';
  return `${base}-USD`;
}

function normalizeBarList(
  rawBars: Array<{ sec: number; open: number; high: number; low: number; close: number; volume: number; secondaryClose?: number }>,
  tf: TimeframeId
): { bars: NormalizedBar[]; droppedOpenBar: boolean } {
  const intervalSec = getIntervalSeconds(tf);
  const nowSec = Math.floor(Date.now() / 1000);

  // Deduplicate by timestamp (keep latest) and sort ascending
  const bySec = new Map<number, { sec: number; open: number; high: number; low: number; close: number; volume: number; secondaryClose?: number }>();
  for (const item of rawBars) {
    if (
      !Number.isFinite(item.sec) ||
      !Number.isFinite(item.open) ||
      !Number.isFinite(item.high) ||
      !Number.isFinite(item.low) ||
      !Number.isFinite(item.close) ||
      item.open <= 0 ||
      item.high <= 0 ||
      item.low <= 0 ||
      item.close <= 0
    ) {
      continue;
    }
    const normalizedSec = tf === '1D' ? Math.floor(item.sec / 86400) * 86400 : item.sec;
    bySec.set(normalizedSec, {
      ...item,
      sec: normalizedSec,
      high: Math.max(item.high, item.open, item.close),
      low: Math.min(item.low, item.open, item.close),
      volume: Number.isFinite(item.volume) && item.volume >= 0 ? item.volume : 0
    });
  }

  const sorted = Array.from(bySec.values()).sort((a, b) => a.sec - b.sec);
  let droppedOpenBar = false;

  if (sorted.length > 0) {
    const last = sorted[sorted.length - 1];
    const barEndSec = tf === '1D'
      ? last.sec + 86400
      : last.sec + intervalSec;
    if (barEndSec > nowSec) {
      sorted.pop();
      droppedOpenBar = true;
    }
  }

  const bars: NormalizedBar[] = sorted.map((b) => ({
    timestamp: formatUtcTimestamp(b.sec, tf),
    open: b.open,
    high: b.high,
    low: b.low,
    close: b.close,
    volume: b.volume,
    ...(typeof b.secondaryClose === 'number' && b.secondaryClose > 0
      ? { secondaryClose: b.secondaryClose }
      : {})
  }));

  return { bars, droppedOpenBar };
}

async function fetchKuCoinOHLCV(ticker: string, tf: TimeframeId, years = 5.25) {
  const symbol = normalizeKuCoinSymbol(ticker);
  const kcType = tf === '1H' ? '1hour' : tf === '4H' ? '4hour' : '1day';
  const intervalSec = getIntervalSeconds(tf);
  const endSec = Math.floor(Date.now() / 1000);
  const startSec = endSec - Math.ceil(years * 365.25 * 86400);
  const chunkSpanSec = 1400 * intervalSec;

  const ranges: Array<{ start: number; end: number }> = [];
  for (let cur = startSec; cur < endSec; cur += chunkSpanSec) {
    ranges.push({ start: cur, end: Math.min(endSec, cur + chunkSpanSec - 1) });
  }

  const rawBars: Array<{ sec: number; open: number; high: number; low: number; close: number; volume: number }> = [];
  const batchSize = 5;

  for (let i = 0; i < ranges.length; i += batchSize) {
    const batch = ranges.slice(i, i + batchSize);
    const results = await Promise.all(
      batch.map(async ({ start, end }) => {
        const url = `https://api.kucoin.com/api/v1/market/candles?type=${kcType}&symbol=${encodeURIComponent(symbol)}&startAt=${start}&endAt=${end}`;
        const resp = await fetch(url, { signal: AbortSignal.timeout(12000) });
        if (!resp.ok) {
          throw new Error(`KuCoin HTTP ${resp.status} (${symbol})`);
        }
        const json = (await resp.json()) as { code?: string; msg?: string; data?: string[][] };
        if (json.code !== '200000' || !Array.isArray(json.data)) {
          throw new Error(`KuCoin API error (${symbol}): ${json.msg || json.code || 'Sin datos'}`);
        }
        return json.data;
      })
    );

    for (const rows of results) {
      for (const row of rows) {
        // KuCoin format: [time_sec, open, close, high, low, volume, turnover]
        rawBars.push({
          sec: Number(row[0]),
          open: Number(row[1]),
          close: Number(row[2]),
          high: Number(row[3]),
          low: Number(row[4]),
          volume: Number(row[5])
        });
      }
    }
  }

  if (rawBars.length === 0) {
    throw new Error(`KuCoin no devolvió velas históricas para ${symbol} (${tf}).`);
  }

  return normalizeBarList(rawBars, tf);
}

function resample1HTo4H(
  bars1h: Array<{ sec: number; open: number; high: number; low: number; close: number; volume: number }>
): Array<{ sec: number; open: number; high: number; low: number; close: number; volume: number }> {
  const buckets = new Map<number, { sec: number; open: number; high: number; low: number; close: number; volume: number }>();
  const sorted = [...bars1h].sort((a, b) => a.sec - b.sec);

  for (const b of sorted) {
    const bucketSec = Math.floor(b.sec / 14400) * 14400;
    const existing = buckets.get(bucketSec);
    if (!existing) {
      buckets.set(bucketSec, { ...b, sec: bucketSec });
    } else {
      existing.high = Math.max(existing.high, b.high);
      existing.low = Math.min(existing.low, b.low);
      existing.close = b.close;
      existing.volume += b.volume;
    }
  }
  return Array.from(buckets.values()).sort((a, b) => a.sec - b.sec);
}

async function fetchYahooOHLCV(ticker: string, tf: TimeframeId) {
  const cleanTicker = ticker.trim();
  const yahooInterval = tf === '1D' ? '1d' : '1h';
  const yahooRange = tf === '1D' ? '6y' : '730d';
  const url = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(cleanTicker)}?range=${yahooRange}&interval=${yahooInterval}&includePrePost=false`;

  const resp = await fetch(url, {
    headers: { 'User-Agent': 'Mozilla/5.0 (QuantLab Institutional)' },
    signal: AbortSignal.timeout(12000)
  });

  if (!resp.ok) {
    throw new Error(`Yahoo Finance HTTP ${resp.status} para '${cleanTicker}'.`);
  }

  const json = (await resp.json()) as {
    chart?: {
      error?: { description?: string };
      result?: Array<{
        timestamp?: number[];
        indicators?: {
          quote?: Array<{
            open?: Array<number | null>;
            high?: Array<number | null>;
            low?: Array<number | null>;
            close?: Array<number | null>;
            volume?: Array<number | null>;
          }>;
        };
      }>;
    };
  };

  if (json.chart?.error) {
    throw new Error(`Yahoo Finance (${cleanTicker}): ${json.chart.error.description || 'Error desconocido'}`);
  }

  const result = json.chart?.result?.[0];
  const timestamps = result?.timestamp;
  const quote = result?.indicators?.quote?.[0];
  if (!timestamps || !quote || timestamps.length === 0) {
    throw new Error(`Yahoo Finance devolvió serie vacía para '${cleanTicker}'.`);
  }

  let rawBars: Array<{ sec: number; open: number; high: number; low: number; close: number; volume: number }> = [];
  for (let i = 0; i < timestamps.length; i++) {
    const o = quote.open?.[i];
    const h = quote.high?.[i];
    const l = quote.low?.[i];
    const c = quote.close?.[i];
    const v = quote.volume?.[i];
    if (o == null || h == null || l == null || c == null) continue;
    rawBars.push({
      sec: Number(timestamps[i]),
      open: Number(o),
      high: Number(h),
      low: Number(l),
      close: Number(c),
      volume: v != null ? Number(v) : 0
    });
  }

  if (tf === '4H') {
    rawBars = resample1HTo4H(rawBars);
  }

  return normalizeBarList(rawBars, tf);
}

function generateDeterministicGBM(ticker: string, tf: TimeframeId) {
  const seedMatch = ticker.match(/(\d+)/);
  let s = seedMatch ? parseInt(seedMatch[1], 10) : 42;
  s = s % 2147483647;
  if (s <= 0) s += 2147483646;

  const prng = () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
  const gauss = () => {
    const u1 = Math.max(1e-12, prng());
    const u2 = prng();
    return Math.sqrt(-2.0 * Math.log(u1)) * Math.cos(2.0 * Math.PI * u2);
  };

  const intervalSec = getIntervalSeconds(tf);
  const periodsPerYear = tf === '1H' ? 252 * 24 : tf === '4H' ? 252 * 6 : 252;
  const totalBars = tf === '1H' ? 12000 : tf === '4H' ? 7800 : 1350;
  // Span > 5.2 years cleanly across all timeframes
  const nowSec = Math.floor(Date.now() / 1000) - intervalSec * 2;
  const startSec = nowSec - Math.ceil(5.2 * 365.25 * 86400);
  const stepSec = Math.max(intervalSec, Math.floor((nowSec - startSec) / totalBars));

  const annualVol = 0.18;
  const dt = 1.0 / periodsPerYear;
  const rawBars: Array<{ sec: number; open: number; high: number; low: number; close: number; volume: number }> = [];
  let price = 100.0;

  for (let i = 0; i < totalBars; i++) {
    const z = gauss();
    const logRet = -0.5 * annualVol * annualVol * dt + annualVol * Math.sqrt(dt) * z;
    const nextClose = Math.max(1.0, price * Math.exp(logRet));
    const open = price;
    const bodyHi = Math.max(open, nextClose);
    const bodyLo = Math.min(open, nextClose);
    const wick = Math.abs(gauss()) * annualVol * Math.sqrt(dt) * 0.45;
    rawBars.push({
      sec: startSec + i * stepSec,
      open,
      high: bodyHi * (1.0 + wick),
      low: Math.max(0.5, bodyLo * (1.0 - wick)),
      close: nextClose,
      volume: Math.round(1000000 * (1.0 + Math.abs(z) * 0.4))
    });
    price = nextClose;
  }

  return normalizeBarList(rawBars, tf);
}

async function resolveMarketData(
  assetClass: AssetClassId,
  ticker: string,
  tf: TimeframeId
): Promise<MarketDataResponse> {
  const cleanTicker = ticker.trim().toUpperCase();
  const cacheKey = `${assetClass}::${cleanTicker}::${tf}`;
  const cached = marketCache.get(cacheKey);
  if (cached && cached.expiresAt > Date.now()) {
    return cached.payload;
  }

  const friction = FRICTION_BY_CLASS[assetClass];
  const timeframeLabel = `${tf} - Cierre UTC`;

  let payload: MarketDataResponse;

  if (assetClass === 'Crypto') {
    let fallbackTriggered = false;
    let fallbackReason: string | undefined;
    let normalized: { bars: NormalizedBar[]; droppedOpenBar: boolean } | null = null;
    let providerUsed = 'KuCoin API';

    try {
      normalized = await fetchKuCoinOHLCV(cleanTicker, tf, 5.25);
    } catch (err) {
      fallbackTriggered = true;
      fallbackReason = err instanceof Error ? err.message : 'Fallo de red KuCoin';
      const yfSymbol = normalizeYahooCryptoTicker(cleanTicker);
      normalized = await fetchYahooOHLCV(yfSymbol, tf);
      providerUsed = `Yahoo Finance (${yfSymbol} Fallback)`;
    }

    payload = {
      ticker: cleanTicker,
      assetClass,
      timeframe: tf,
      timeframeLabel,
      providerUsed,
      fallbackTriggered,
      ...(fallbackReason ? { fallbackReason } : {}),
      commissionBps: friction.commissionBps,
      slippageBps: friction.slippageBps,
      droppedOpenBar: normalized.droppedOpenBar,
      bars: normalized.bars
    };
  } else if (assetClass === 'Commodities / Spread') {
    const parts = cleanTicker.split('/').map((s) => s.trim()).filter(Boolean);
    const leg1 = parts[0] || 'BZ=F';
    const leg2 = parts[1] || 'CL=F';

    const [res1, res2] = await Promise.all([
      fetchYahooOHLCV(leg1, tf),
      fetchYahooOHLCV(leg2, tf)
    ]);

    const leg2Map = new Map<string, number>();
    for (const b of res2.bars) {
      leg2Map.set(b.timestamp, b.close);
    }

    const aligned: NormalizedBar[] = [];
    for (const b of res1.bars) {
      const secClose = leg2Map.get(b.timestamp);
      if (typeof secClose === 'number' && secClose > 0) {
        aligned.push({
          ...b,
          secondaryClose: secClose
        });
      }
    }

    if (aligned.length < 30) {
      throw new Error(`El inner join UTC entre ${leg1} y ${leg2} no produjo suficientes barras alineadas.`);
    }

    payload = {
      ticker: `${leg1} / ${leg2}`,
      assetClass,
      timeframe: tf,
      timeframeLabel,
      providerUsed: `Yahoo Finance (Inner-Join UTC: ${leg1} + ${leg2})`,
      fallbackTriggered: false,
      commissionBps: friction.commissionBps,
      slippageBps: friction.slippageBps,
      droppedOpenBar: res1.droppedOpenBar || res2.droppedOpenBar,
      bars: aligned
    };
  } else if (assetClass === 'Equities') {
    const normalized = await fetchYahooOHLCV(cleanTicker, tf);
    payload = {
      ticker: cleanTicker,
      assetClass,
      timeframe: tf,
      timeframeLabel,
      providerUsed: 'Yahoo Finance',
      fallbackTriggered: false,
      commissionBps: friction.commissionBps,
      slippageBps: friction.slippageBps,
      droppedOpenBar: normalized.droppedOpenBar,
      bars: normalized.bars
    };
  } else {
    const normalized = generateDeterministicGBM(cleanTicker, tf);
    payload = {
      ticker: cleanTicker,
      assetClass: 'Synthetic Noise',
      timeframe: tf,
      timeframeLabel,
      providerUsed: `GBM Determinista (H=0.50)`,
      fallbackTriggered: false,
      commissionBps: friction.commissionBps,
      slippageBps: friction.slippageBps,
      droppedOpenBar: normalized.droppedOpenBar,
      bars: normalized.bars
    };
  }

  marketCache.set(cacheKey, {
    expiresAt: Date.now() + CACHE_TTL_MS,
    payload
  });
  return payload;
}

interface PipelineOptions {
  strategy?: string;
  ticker?: string;
  timeframe?: string;
  assetClass?: string;
  csvPath?: string;
}

function executePythonPipeline(options: PipelineOptions): Promise<any> {
  return new Promise((resolve, reject) => {
    const pythonScript = path.resolve(__dirname, 'src', 'python_modules', 'pipeline_api.py');
    const args = [
      '-3.11',
      pythonScript,
      '--strategy', options.strategy || 'trend_momentum',
      '--ticker', options.ticker || 'BTC/USDT',
      '--timeframe', options.timeframe || '1D',
      '--asset-class', options.assetClass || 'Crypto',
    ];

    if (options.csvPath) {
      args.push('--csv-path', options.csvPath);
    }

    const pyProc = spawn('py', args, {
      cwd: __dirname,
      windowsHide: true,
    });

    let stdout = '';
    let stderr = '';

    pyProc.stdout.on('data', (chunk) => {
      stdout += chunk.toString();
    });

    pyProc.stderr.on('data', (chunk) => {
      stderr += chunk.toString();
    });

    pyProc.on('error', (err) => {
      reject(new Error(`Error al invocar py -3.11: ${err.message}`));
    });

    pyProc.on('close', (code) => {
      if (code !== 0) {
        return reject(
          new Error(`Python falló con código ${code}.\nSTDERR: ${stderr.trim()}\nSTDOUT: ${stdout.slice(0, 1000).trim()}`)
        );
      }

      try {
        const jsonMatch = stdout.indexOf('{"dataset":');
        const startIdx = jsonMatch !== -1 ? jsonMatch : stdout.indexOf('{');
        if (startIdx === -1) {
          throw new Error('No se encontró salida JSON en la respuesta de Python.');
        }
        const jsonStr = stdout.slice(startIdx);
        const parsed = JSON.parse(jsonStr);
        resolve(parsed);
      } catch (e) {
        reject(new Error(`Error analizando JSON retornado por Python: ${e instanceof Error ? e.message : String(e)}`));
      }
    });
  });
}

async function startServer() {
  const app = express();
  app.use(express.json({ limit: '50mb' }));

  const handlePipelineEvaluate = async (req: express.Request, res: express.Response) => {
    let tempCsvPath: string | null = null;
    try {
      const body = req.method === 'POST' ? req.body || {} : req.query || {};
      const strategy = String(body.strategy || 'trend_momentum').trim();
      const ticker = String(body.ticker || 'BTC/USDT').trim();
      const timeframe = String(body.timeframe || '1D').trim().toUpperCase();
      const assetClass = String(body.assetClass || 'Crypto').trim();
      let csvPath = body.csvPath ? String(body.csvPath).trim() : undefined;
      const csvContent = body.csvContent ? String(body.csvContent) : undefined;

      if (csvContent && !csvPath) {
        const tempFilename = `quantlab_custom_${Date.now()}_${Math.random().toString(36).slice(2, 8)}.csv`;
        tempCsvPath = path.join(os.tmpdir(), tempFilename);
        await fs.promises.writeFile(tempCsvPath, csvContent, 'utf-8');
        csvPath = tempCsvPath;
      }

      const result = await executePythonPipeline({
        strategy,
        ticker,
        timeframe,
        assetClass,
        csvPath,
      });

      res.json(result);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error ejecutando el pipeline en Python.';
      console.error('[Pipeline Evaluate Error]:', message);
      res.status(500).json({ error: message });
    } finally {
      if (tempCsvPath) {
        fs.promises.unlink(tempCsvPath).catch(() => {});
      }
    }
  };

  app.post('/api/pipeline/evaluate', handlePipelineEvaluate);
  app.get('/api/pipeline/evaluate', handlePipelineEvaluate);

  app.get('/api/market-data', async (req, res) => {
    try {
      const rawClass = String(req.query.assetClass || 'Crypto').trim();
      const rawTicker = String(req.query.ticker || 'BTC/USDT').trim();
      const rawTf = String(req.query.timeframe || '1D').trim().toUpperCase();

      const validAssetClasses: AssetClassId[] = [
        'Crypto',
        'Commodities / Spread',
        'Equities',
        'Synthetic Noise'
      ];
      const assetClass: AssetClassId = validAssetClasses.includes(rawClass as AssetClassId)
        ? (rawClass as AssetClassId)
        : 'Equities';

      const timeframe: TimeframeId =
        rawTf === '4H' || rawTf === '1H' ? (rawTf as TimeframeId) : '1D';

      const data = await resolveMarketData(assetClass, rawTicker, timeframe);
      res.json(data);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error descargando datos de mercado.';
      res.status(502).json({ error: message });
    }
  });

  if (process.env.NODE_ENV !== 'production') {
    const { createServer: createViteServer } = await import('vite');
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa'
    });
    app.use(vite.middlewares);
  } else {
    const distDir = path.resolve(__dirname, 'dist');
    app.use(express.static(distDir));
    app.get('*', (_req, res) => {
      res.sendFile(path.join(distDir, 'index.html'));
    });
  }

  const port = Number(process.env.PORT || 3000);
  app.listen(port, '0.0.0.0', () => {
    console.log(`QuantLab Institutional server listening on http://0.0.0.0:${port}`);
  });
}

startServer().catch((err) => {
  console.error('Failed to start server:', err);
  process.exit(1);
});
