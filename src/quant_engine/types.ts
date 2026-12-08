/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

export type StrategyPresetId = 
  | 'trend_momentum'
  | 'mean_reversion_spread'
  | 'overfitted_curvefit_trap'
  | 'random_walk_noise';

export type TimeframeId = '1D' | '4H' | '1H';

export type AssetClassId =
  | 'Equities'
  | 'Crypto'
  | 'Commodities / Spread'
  | 'Synthetic Noise'
  | 'Custom CSV OHLCV';

export interface TickerOption {
  ticker: string;
  label: string;
  assetClass: Exclude<AssetClassId, 'Custom CSV OHLCV'>;
}

export interface MarketBar {
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  secondaryClose?: number;
}

export interface DataIntegrityReport {
  sourceName: string;
  ticker: string;
  providerUsed: string;
  timeframe: TimeframeId;
  timeframeLabel: string;
  fallbackTriggered?: boolean;
  fallbackReason?: string;
  commissionBps: number;
  slippageBps: number;
  isCustomCsv: boolean;
  rows: number;
  startTimestamp: string;
  endTimestamp: string;
  spanYears: number;
  isMinSpanValid: boolean;
  isMonotonicIncreasing: boolean;
  duplicateTimestamps: number;
  nanOrInfCount: number;
  ohlcConsistencyErrors: number;
  medianIntervalSeconds: number;
  anomalousGapsCount: number;
  periodsPerYearEstimated: number;
  passed: boolean;
  errors: string[];
  warnings: string[];
}

export interface StrategyDataset {
  id: StrategyPresetId;
  name: string;
  ticker: string;
  timeframe: TimeframeId;
  providerUsed: string;
  assetName: string;
  assetClass: AssetClassId;
  commissionBps: number;
  slippageBps: number;
  description: string;
  expectedOutcome: 'Robust Trend' | 'Mean Reverting Edge' | 'Fails Phase 1 (Overfit)' | 'Fails Phase 1 (Noise)';
  bars: MarketBar[];
  strategyReturns: number[];
  marketReturns: number[];
  tradeSignals: number[];
  integrityReport?: DataIntegrityReport;
  baseParams: {
    param1Name: string;
    param1Val: number;
    param2Name: string;
    param2Val: number;
  };
}

export interface BatchTickerAuditRow {
  ticker: string;
  timeframe: TimeframeId;
  assetClass: AssetClassId;
  providerUsed: string;
  startTimestamp: string;
  endTimestamp: string;
  rows: number;
  spanYears: number;
  isMinSpanValid: boolean;
  sharpeNet: number;
  profitFactor: number;
  wferPct: number;
  wfaPassed: boolean;
  robustnessStatus: 'ROBUST' | 'FRAGILE';
  monkeyPValue: number;
  monkeyPassed: boolean;
  cpcvPctPositive: number;
  cpcvPassed: boolean;
  cpsOneBarDecayPct: number;
  cpsPassed: boolean;
  hurstExponent: number;
  hurstRegime: HurstResult['regime'];
  halfLifeBars: number;
  routingTitle: string;
  finalVerdict: FullTorturePipelineResult['finalVerdict'];
  dataset: StrategyDataset;
  fullResult: FullTorturePipelineResult;
}

export interface PurgedSplitResult {
  inSampleBars: number;
  purgedBars: number;
  outOfSampleBars: number;
  inSamplePct: number;
  purgedPct: number;
  outOfSamplePct: number;
  inSampleEquity: number[];
  outOfSampleEquity: number[];
  inSampleSharpe: number;
  outOfSampleSharpe: number;
}

export interface WFAWindowResult {
  split: number;
  isRange: [number, number];
  oosRange: [number, number];
  isSharpe: number;
  oosSharpe: number;
  isAnnualRet: number;
  oosAnnualRet: number;
}

export interface WFAResult {
  wfer: number;
  wferPct: number;
  status: 'PASS' | 'REJECT';
  isAdaptable: boolean;
  avgIsSharpe: number;
  avgOosSharpe: number;
  windows: WFAWindowResult[];
  recommendation: string;
}

export interface RobustnessCell {
  shift1: number;
  shift2: number;
  val1: number;
  val2: number;
  sharpe: number;
  profitFactor: number;
  isFragilePoint: boolean;
}

export interface RobustnessMatrixResult {
  status: 'ROBUST' | 'FRAGILE';
  isRobust: boolean;
  baseSharpe: number;
  basePF?: number;
  baseProfitFactor?: number;
  param1Name?: string;
  param2Name?: string;
  param1Base?: number;
  param2Base?: number;
  cells: RobustnessCell[];
  fragilityReasons: string[];
  recommendation: string;
}

export interface PermutationMonkeyResult {
  nPermutations: number;
  observedSharpe: number;
  pValueSharpe: number;
  alphaValidated: boolean;
  status: 'PASS' | 'REJECT';
  noisePercentiles: {
    p05: number;
    p50: number;
    p95: number;
    p99: number;
  };
  histogram: {
    bins: { min: number; max: number; count: number; label: string }[];
    observedBinIndex: number;
  };
  recommendation: string;
}

export interface StressDecayPoint {
  slippageBps: number;
  volFactor: number;
  sharpe: number;
  maxDrawdownPct: number;
  retentionPct: number;
}

export interface StressDecayResult {
  baseSharpe: number;
  baseMaxDrawdownPct: number;
  breakEvenSlippageBps: number | string;
  points: StressDecayPoint[];
  status: 'PASS' | 'FAIL';
}

export interface CPCVPath {
  combinationId: number;
  testBlocks: number[];
  testSharpe: number;
  trainSharpe: number;
  testSamples: number;
  purgedSamples: number;
}

export interface CPCVResult {
  totalPaths: number;
  meanSharpe: number;
  stdSharpe: number;
  pctPositivePaths: number;
  minSharpe: number;
  maxSharpe: number;
  paths: CPCVPath[];
  status: 'PASS' | 'FAIL';
  cpcvPassed: boolean;
  recommendation: string;
}

export interface RegimeGroupMetrics {
  name: string;
  label: string;
  count: number;
  meanDailyRet: number;
  annualizedRet: number;
}

export interface RegimeAnovaResult {
  fStatistic: number;
  etaSquared: number;
  marketBeta: number;
  annualizedAlpha: number;
  groups: RegimeGroupMetrics[];
  status: 'PASS' | 'REJECT';
  isAlphaPure: boolean;
  recommendation: string;
}

export interface CPSDelayResult {
  barDelay: number;
  profitFactor: number;
  sharpeRatio: number;
  pfDecayPct: number;
}

export interface CPSResult {
  status: 'PASS' | 'REJECT';
  cpsPassed: boolean;
  oneBarDecayPct: number;
  evaluations: CPSDelayResult[];
  recommendation: string;
}

export interface RademacherBootstrapResult {
  nSimulations: number;
  survivalRatePct: number;
  meanSyntheticSharpe: number;
  percentiles: {
    p10: number;
    p50: number;
    p90: number;
  };
  status: 'PASS' | 'REJECT';
  passed: boolean;
  recommendation: string;
}

export interface HurstResult {
  hurstExponent: number;
  regime: 'PERSISTENT_TREND' | 'ANTI_PERSISTENT_MEAN_REVERTING' | 'RANDOM_WALK_WHITE_NOISE';
  regimeDesc: string;
  rSquared: number;
  lags: number[];
  rsCurve: number[];
}

export interface OrnsteinUhlenbeckResult {
  isMeanReverting: boolean;
  reversionSpeedLambda: number;
  halfLifeBars: number;
  equilibriumMeanMu: number;
  diffusionSigma: number;
  recommendedLookback: number;
  status: string;
}

export interface AdaptiveRoutingDecision {
  route: 'TREND_EXPLOSIVE' | 'MEAN_REVERSION_COINTEGRATION' | 'DEFENSIVE_CASH' | 'MEAN_REVERSION_MODERATE' | 'TREND_MOMENTUM_BALANCED';
  routeTitle: string;
  action: 'ACTIVATE' | 'GATEWAY_DISCONNECT';
  riskProfile: string;
  parameters: Record<string, string | number>;
  routingRationale: string;
}

export interface Phase4DeploymentResult {
  qualified: boolean;
  qualificationReason: string;
  operationalManualMarkdown: string;
  pineScriptV5Code: string;
  dnaTheme: {
    primaryColor: string;
    headerBg: string;
    headerFg: string;
    bgColor: string;
    label: string;
    badgeEmoji: string;
  };
  liveTableSimulation: {
    strategyName: string;
    regime: string;
    signalState: string;
    signalColor: string;
    keyIndicatorLabel: string;
    keyIndicatorValue: string;
    suggestedStopLoss: string;
    riskPerTrade: string;
  };
}

export interface FullTorturePipelineResult {
  datasetId: StrategyPresetId;
  timestamp: string;
  phase1: {
    split: PurgedSplitResult;
    wfa: WFAResult;
    robustness: RobustnessMatrixResult;
    monkeyTest: PermutationMonkeyResult;
    stressDecay: StressDecayResult;
    passed: boolean;
  };
  phase2: {
    cpcv: CPCVResult;
    regimeAnova: RegimeAnovaResult;
    latencyCps: CPSResult;
    rademacher: RademacherBootstrapResult;
    passed: boolean;
  };
  phase3: {
    hurst: HurstResult;
    ornsteinUhlenbeck: OrnsteinUhlenbeckResult;
    routing: AdaptiveRoutingDecision;
  };
  phase4: Phase4DeploymentResult;
  finalVerdict: 'INSTITUTIONAL_ALPHA_APPROVED' | 'FAILS_PHASE_2_INSTITUTIONAL_FILTER' | 'FAILS_PHASE_1_RECALIBRATION_TRIGGERED';
}

export interface ScientificPaper {
  id: string;
  citation: string;
  authors: string;
  year: number;
  title: string;
  journal: string;
  doi?: string;
  pipelinePhase: 'FASE 1' | 'FASE 2' | 'FASE 3' | 'CORE ARCHITECTURE';
  moduleAttached: string;
  mathematicalFormula: string;
  institutionalThreshold: string;
  methodologicalCritique: string;
}
