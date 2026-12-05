import { useState, useEffect, useCallback } from 'react';
import { fetchDataset, fetchHealth, FetchResult } from '../api/client';
import { HealthResponse } from '../api/types';
import { registerDataReloader } from './reload';

export function useDataset<T>(key: string) {
  const [result, setResult] = useState<FetchResult<T> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const loadData = useCallback(async (forceRevalidate = false) => {
    setLoading(true);
    try {
      const res = await fetchDataset<T>(key, { forceRevalidate });
      setResult(res);
      const warning = res.warning ? new Error(res.warning) : null;
      setError(warning);
      return warning;
    } catch (err) {
      const loadError = err instanceof Error ? err : new Error(String(err));
      setError(loadError);
      return loadError;
    } finally {
      setLoading(false);
    }
  }, [key]);

  useEffect(() => {
    const unregister = registerDataReloader(loadData);
    void loadData();
    return unregister;
  }, [loadData]);

  return {
    data: result?.data ?? null,
    source: result?.source ?? null,
    etag: result?.etag ?? null,
    snapshotVersion: result?.snapshotVersion ?? null,
    loading,
    error,
    reload: loadData,
  };
}

export function useHealth() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const loadHealth = useCallback(async () => {
    try {
      const result = await fetchHealth();
      if (!result) {
        const healthError = new Error('Không thể kiểm tra trạng thái backend hoặc manifest dữ liệu.');
        setHealth(null);
        setError(healthError);
        return healthError;
      }

      setHealth(result);
      setError(null);
      return null;
    } catch (err) {
      const healthError = err instanceof Error ? err : new Error(String(err));
      setError(healthError);
      return healthError;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const unregister = registerDataReloader(loadHealth);
    void loadHealth();
    return unregister;
  }, [loadHealth]);

  return { health, loading, error };
}

// Specialized typed hooks
export interface OverviewDataset {
  schema_version: string;
  snapshot_version: string;
  data_as_of: string;
  latest_quarter: string;
  kpis: {
    MSFT: {
      stock_return_1y: number;
      revenue_growth_latest: number;
      operating_margin_latest: number;
      fcf_margin_latest: number;
      latest_quarter: string;
      period_end: string;
      revenue_source_url: string;
    };
    GOOGL: {
      stock_return_1y: number;
      revenue_growth_latest: number;
      operating_margin_latest: number;
      fcf_margin_latest: number;
      latest_quarter: string;
      period_end: string;
      revenue_source_url: string;
    };
  };
  normalized_prices: Record<'GOOGL' | 'MSFT' | 'QQQ' | 'SPY', Array<{ date: string; value: number }>>;
  business_comparison: Record<'GOOGL' | 'MSFT', Array<{
    calendar_key: string;
    revenue_growth_yoy: number | null;
    operating_margin: number | null;
    fcf_margin: number | null;
  }>>;
}

export function useOverview() {
  return useDataset<OverviewDataset>('overview');
}

export interface InvestorDataset {
  roi_windows: Record<'MSFT' | 'GOOGL', {
    roi_1y: number | null;
    roi_3y: number | null;
    roi_5y: number | null;
    annualized_volatility: number | null;
    max_drawdown: number | null;
  }>;
  monthly_returns: Record<'MSFT' | 'GOOGL' | 'SPY' | 'QQQ', Array<{
    trade_date: string;
    return: number;
    adj_close: number;
  }>>;
  quarterly_returns: Record<'MSFT' | 'GOOGL' | 'SPY' | 'QQQ', Array<{
    calendar_key: string;
    trade_date: string;
    return: number;
  }>>;
  quarter_end_prices: Record<string, Record<string, number>>;
  excess_return_tests: Record<string, {
    statistic: number;
    p_value: string;
    p_adjusted: string;
    n: number;
    ci_95: [number, number];
    conclusion: string;
  }>;
  calculator_note: string;
}

export function useInvestor() {
  return useDataset<InvestorDataset>('investor');
}

export function usePrices(ticker: string) {
  return useDataset<{
    rows: import('../lib/finance').PriceRow[];
    source_url?: string;
    evidence_url?: string;
  }>(`prices/${ticker}`);
}

export interface FinancialMetric {
  value: number | null;
  unit: string;
  source_url?: string;
  evidence_url?: string;
  verification?: string;
  quality?: 'high' | 'low' | 'verified';
}

export interface FinancialsDataset {
  quarters: Array<{
    ticker: 'MSFT' | 'GOOGL';
    calendar_key: string;
    fiscal_period: string;
    period_end: string;
    metrics: Record<string, FinancialMetric>;
    derived_metrics: Record<string, number | null>;
  }>;
  segments: Array<{
    ticker: 'MSFT' | 'GOOGL';
    calendar_key: string;
    segment_name: string;
    value_musd: number;
    operating_income?: number;
    comparable: boolean;
    quality_flag?: string;
  }>;
}

export function useFinancials() {
  return useDataset<FinancialsDataset>('financials');
}

export interface AIAnalysisDataset {
  correlations: Array<{
    ticker: 'MSFT' | 'GOOGL';
    x: string;
    y: string;
    lag: number;
    method: string;
    statistic: number;
    p_value: string;
    p_adjusted: string;
    n: number;
    decision: string;
    note?: string;
  }>;
  indicators: Record<'MSFT' | 'GOOGL', Array<{
    calendar_key: string;
    rd_growth_yoy?: number | null;
    capex_growth_yoy?: number | null;
    revenue_growth_yoy?: number | null;
    fcf_growth_yoy?: number | null;
    operating_margin?: number | null;
    stock_return_quarter?: number | null;
  }>>;
  events: Array<{
    title: string;
    category: string;
    label: 'Reported' | 'Proxy' | 'Estimated';
    published_date: string;
    source_url: string;
    evidence_quote: string;
  }>;
  label_definitions: Record<string, string>;
  event_empty_state: string;
  warnings: string[];
}

export function useAIAnalysis() {
  return useDataset<AIAnalysisDataset>('ai_analysis');
}

export interface DecisionDataset {
  comparison: Array<{
    ticker: 'MSFT' | 'GOOGL';
    stock_return_quarter: number | null;
    revenue_growth_yoy: number | null;
    operating_margin: number | null;
    fcf_growth_yoy: number | null;
    rd_intensity: number | null;
    capex_intensity: number | null;
    eps_trailing_4q: number | null;
    pe_trailing: number | null;
    annualized_volatility: number | null;
    max_drawdown: number | null;
    status: string;
  }>;
  disclaimer: string;
}

export function useDecision() {
  return useDataset<DecisionDataset>('decision');
}

export interface MethodologyDataset {
  formulas: Record<string, { formula: string; description: string }>;
  sources: Array<{ id: string; name: string; kind: string; url: string; status: string; last_checked?: string }>;
  negative_sources: Array<{ id: string; name: string; url: string; status: string; reason: string }>;
  quality_report_summary: {
    total_metrics: number;
    verified_ratio: number;
    low_metric_cells: number;
    excluded_quarters: number;
  };
  link_report_summary: {
    total_links: number;
    valid_links: number;
    broken_links: number;
  };
}

export function useMethodology() {
  return useDataset<MethodologyDataset>('methodology');
}

export interface TestsDataset {
  results: Array<{
    bt_code: string;
    test_name: string;
    statistic?: number;
    p_value: string;
    p_adjusted: string | null;
    p_value_display?: string;
    n: number;
    ci_low?: number;
    ci_high?: number;
    decision: string;
    note?: string;
    quality_mode?: 'exclude_low' | 'label_low';
    excluded_quarters?: Array<{
      ticker: string;
      calendar_key: string;
      reason: string;
    }>;
  }>;
  alpha: number;
  quality_mode_comparison: Array<{
    quality_mode: 'exclude_low';
    bt_code: string;
    test_name: string;
    statistic?: number;
    n: number;
    p_value: string;
    p_adjusted: string | null;
    p_value_display?: string;
    ci_low?: number;
    ci_high?: number;
    note?: string;
    decision: string;
    excluded_quarters: Array<{
      ticker: string;
      calendar_key: string;
      reason: string;
    }>;
    low_quality_quarters: Array<{
      ticker: string;
      calendar_key: string;
      reason: string;
    }>;
  }>;
  warnings: string[];
}

export function useTests() {
  return useDataset<TestsDataset>('tests');
}

export interface MLModelCard {
  id: string;
  name: string;
  algorithm: string;
  hyperparameters: Record<string, number | string | null>;
  rows: number;
  primary_metric: string;
  primary_value: number | null;
  baseline_value: number | null;
  extra: Record<string, number | null>;
  verdict: string;
  verdict_text: string;
}

export interface MLRegressionMetrics {
  n: number;
  mae_log: number;
  rmse_log: number;
  r2_log: number | null;
  mape_percent: number;
  bias_log: number;
}

export interface MLForecastCompany {
  origin_quarter: string;
  target_quarter: string;
  last_actual_musd: number;
  prediction_musd: number;
  model_prediction_musd: number;
  prediction_source: string;
  interval_musd: [number, number];
  interval_level: number;
  prediction_growth_yoy: number | null;
  model_growth_yoy: number | null;
}

export interface MLCoefficient {
  feature: string;
  coefficient: number;
  ci_low?: number;
  ci_high?: number;
  sign_stability?: number;
}

export interface MLForecastModel {
  id: string;
  name: string;
  selected: { name: string; algorithm: string; alpha: number };
  metrics: MLRegressionMetrics;
  interval_coverage: number;
  residual_quantile: number;
  baselines: Record<string, MLRegressionMetrics>;
  skill_vs_best_baseline: number;
  skill_vs_seasonal_naive: number;
  skill_vs_last_quarter_naive: number;
  skill_vs_mean_growth_naive: number;
  skill_vs_growth_persistence: number;
  verdict: string;
  verdict_text: string;
  rows: number;
  protocol: {
    scheme: string;
    minimum_train_quarters: number;
    test_quarters: number;
    gap_quarters: number;
    evaluation_points: number;
    target: string;
  };
  coefficients: MLCoefficient[];
  folds: Array<{
    fold: number;
    train_rows: number;
    test_rows: number;
    test_first_quarter: string | null;
    test_last_quarter: string | null;
    mae_log: number;
  }>;
  limitations: string[];
}

export interface MLGrowthAnalysis {
  rows: number;
  selected: { name: string; algorithm: string; alpha: number };
  metrics: { n: number; mae: number; rmse: number; mape_percent: number };
  baseline: { n: number; mae: number; rmse: number };
  baseline_mean_growth: { n: number; mae: number; rmse: number };
  skill_vs_persistence: number | null;
  skill_vs_mean_growth: number | null;
  directional_accuracy: number;
  verdict: string;
  verdict_text: string;
  protocol: {
    scheme: string;
    minimum_train_quarters: number;
    test_quarters: number;
    gap_quarters: number;
    evaluation_points: number;
  };
  coefficients: MLCoefficient[];
  limitations: string[];
}

export interface MLAnomalyCompany {
  available: boolean;
  reason?: string;
  trading_days?: number;
  flagged_days?: number;
  base_rate?: number;
  score_threshold?: number;
  window?: string;
  flagged_dates?: Array<{ date: string; score: number; daily_return: number }>;
  top_days?: Array<{
    date: string;
    score: number;
    daily_return: number;
    intraday_range: number;
    volume_change: number;
    close: number;
  }>;
}

export interface MLEventMatch {
  id: string | null;
  ticker: 'MSFT' | 'GOOGL';
  title: string | null;
  published_date: string;
  category: string | null;
  matched: boolean;
  matched_date: string | null;
  window_trading_days: number;
}

export interface MLAnomalies {
  method: {
    algorithm: string;
    features: string[];
    contamination: number;
    n_estimators: number;
    seed: number;
    window_trading_days: number;
  };
  companies: Record<string, MLAnomalyCompany>;
  event_overlap: {
    events: number;
    observed_hits: number;
    hit_rate: number | null;
    expected_hits: number;
    base_hit_rate: number | null;
    lift: number | null;
    p_value: number;
    permutation_iterations: number;
    verdict: string;
    verdict_text: string;
    matches: MLEventMatch[];
    baseline_matches: MLEventMatch[];
    baseline: {
      method: string;
      observed_hits: number;
      hit_rate: number | null;
      expected_hits: number;
      lift: number | null;
      p_value: number;
    };
    comparison: {
      both: number;
      if_only: number;
      naive_only: number;
      neither: number;
      mcnemar_p: number;
      verdict: string;
      verdict_text: string;
    };
  };
  limitations: string[];
}

export interface MLEventStudyWindowStats {
  n: number;
  mean: number | null;
  median: number | null;
  positive_share: number | null;
  ci95_low: number | null;
  ci95_high: number | null;
}

export interface MLEventStudyEvent {
  id: string | null;
  ticker: 'MSFT' | 'GOOGL';
  title: string | null;
  category: string | null;
  published_date: string;
  event_date: string | null;
  estimation_obs: number;
  alpha: number | null;
  beta: number | null;
  car: Record<string, number | null>;
  status: 'ok' | 'insufficient_window' | 'missing_price';
  reason?: string;
  truncated_windows?: string[];
}

export interface MLEventStudyPlaceboHistogram {
  bin_edges: number[];
  counts: number[];
}

export interface MLEventStudyPlaceboWindow {
  observed: number | null;
  null_mean: number | null;
  null_std: number | null;
  null_p05: number | null;
  null_p95: number | null;
  p_value: number | null;
  p_value_holm: number | null;
  null_histogram: MLEventStudyPlaceboHistogram | null;
  draws: number;
}

export interface MLEventStudyPlacebo {
  available: boolean;
  reason?: string;
  method: string;
  iterations: number;
  seed: number;
  exclusion_sessions: number;
  events_per_draw: number;
  eligible_sessions: Record<string, number>;
  windows: Record<string, MLEventStudyPlaceboWindow>;
}

export interface MLEventStudyDroppedEvent {
  id: string | null;
  ticker: string;
  event_date: string | null;
  reason: string;
}

export interface MLEventStudyIndependence {
  available: boolean;
  reason?: string;
  separation_sessions: number;
  rule: string;
  event_count: number;
  dropped_events: MLEventStudyDroppedEvent[];
  summary: Record<string, MLEventStudyWindowStats>;
  placebo?: MLEventStudyPlacebo;
}

export interface MLEventStudyCompact {
  available: boolean;
  reason?: string | null;
  benchmark: string | null;
  event_date_rule: string | null;
  event_count: number;
  usable_event_count: number;
  summary: Record<string, MLEventStudyWindowStats>;
  placebo: {
    available: boolean;
    iterations: number | null;
    events_per_draw: number | null;
    windows: Record<
      string,
      {
        observed: number | null;
        p_value: number | null;
        p_value_holm: number | null;
        null_mean: number | null;
        null_p05: number | null;
        null_p95: number | null;
      }
    >;
  };
  independence: {
    available: boolean;
    event_count: number;
    summary: Record<string, MLEventStudyWindowStats>;
    placebo: Record<string, { p_value: number | null; p_value_holm: number | null }>;
  };
}

export interface MLEventStudySensitivity {
  available: boolean;
  reason?: string;
  rule: string;
  study?: MLEventStudyCompact;
  comparison?: {
    near_window: string;
    mean_same_day: number | null;
    mean_next_session: number | null;
    mean_delta: number | null;
    p_same_day: number | null;
    p_next_session: number | null;
    sign_flip: boolean | null;
    p_crosses_0_05: boolean | null;
    verdict: 'sensitive' | 'stable';
    verdict_text: string;
  };
}

export interface MLEventStudyBenchmarkSensitivity {
  available: boolean;
  benchmark?: string;
  reason?: string;
  study?: MLEventStudyCompact;
  comparison?: {
    near_window: string;
    mean_primary: number | null;
    mean_alternative: number | null;
    mean_delta: number | null;
    p_primary: number | null;
    p_alternative: number | null;
    same_sign: boolean | null;
  };
}

export interface MLEventStudyCategory {
  category: string;
  event_count: number;
  summary: Record<string, MLEventStudyWindowStats>;
}

export interface MLEventStudy {
  available: boolean;
  reason?: string;
  usable: boolean;
  benchmark: string;
  method?: {
    model: string;
    return_definition: string;
    event_date_rule: string;
  };
  inference?: {
    ci95_method: string;
    ci95_iterations: number;
    ci95_seed: number;
  };
  estimation_window: { start: number; end: number; min_observations: number };
  windows: string[];
  event_count: number;
  usable_event_count: number;
  events: MLEventStudyEvent[];
  summary: Record<string, MLEventStudyWindowStats>;
  placebo: MLEventStudyPlacebo;
  independence: MLEventStudyIndependence;
  sensitivity: MLEventStudySensitivity;
  benchmark_sensitivity: MLEventStudyBenchmarkSensitivity;
  categories: MLEventStudyCategory[];
  limitations: string[];
}

export interface MLCluster {
  id: number;
  label: string;
  description: string;
  observations: number;
  mean_growth: number;
  mean_share: number;
  mean_revenue_musd: number;
  growth_volatility: number;
  members: Array<{
    ticker: 'MSFT' | 'GOOGL';
    segment_name: string;
    observations: number;
    mean_growth: number;
    mean_share: number;
  }>;
}

export interface MLSegmentClusters {
  available: boolean;
  reason?: string;
  observations: number;
  k?: number;
  silhouette?: number;
  segment_integrity?: boolean;
  scaler?: string;
  selection_rule?: string;
  stability?: {
    bootstrap_ari: number;
    p05: number;
    iterations: number;
  };
  candidates: Array<{
    k: number;
    silhouette: number;
    sizes: number[];
    segment_integrity: boolean;
    eligible: boolean;
  }>;
  clusters: MLCluster[];
  drivers: Array<{
    ticker: 'MSFT' | 'GOOGL';
    segment_name: string;
    segment_scheme: string;
    latest_quarter: string;
    latest_revenue_musd: number;
    latest_growth: number;
    latest_share: number;
    share_change: number;
    growth_contribution: number | null;
    cluster: number;
  }>;
  assignments: Array<{
    ticker: 'MSFT' | 'GOOGL';
    segment_name: string;
    segment_scheme: string;
    calendar_key: string;
    growth: number;
    share: number;
    value_musd: number;
    cluster: number;
  }>;
  limitations: string[];
}

export interface MLDataset {
  schema_version: string;
  snapshot_version: string;
  generated_at: string;
  data_as_of: string;
  status: string;
  headline: {
    forecast_text: string;
    anomaly_text: string;
    cluster_text: string;
    primary_model: string;
    forecast_skill_vs_best_baseline: number;
    anomaly_p_value: number;
    cluster_k: number | null;
  };
  summary: {
    forecast_companies: number;
    forecast_target_quarter: string | null;
    anomaly_flagged_days: number;
    segment_observations: number;
    segment_clusters: number | null;
    event_study_events: number;
  };
  inputs: {
    rows: { financial_quarters: number; ai_events: number; prices: Record<string, number> };
    sha256: Record<string, string>;
  };
  environment: {
    python: string;
    scikit_learn: string;
    numpy: string;
    pandas: string;
    seeds: Record<string, number>;
  };
  forecast: {
    target: string;
    unit: string;
    horizon: string;
    origin_quarter: string;
    target_quarter: string;
    prediction_source: string;
    challenger: string;
    interval_method: string;
    sigma_log: number;
    residual_quantile: number;
    calibration_coverage: number;
    companies: Record<'MSFT' | 'GOOGL', MLForecastCompany>;
    holdout: Array<{
      ticker: 'MSFT' | 'GOOGL';
      calendar_key: string;
      actual_musd: number;
      prediction_musd: number;
      baseline_musd: number;
    }>;
    model: MLForecastModel;
  };
  growth_analysis: MLGrowthAnalysis;
  anomalies: MLAnomalies;
  event_study: MLEventStudy;
  segment_clusters: MLSegmentClusters;
  model_cards: MLModelCard[];
  warnings: string[];
}

export function useMLModels() {
  return useDataset<MLDataset>('ml_models');
}
