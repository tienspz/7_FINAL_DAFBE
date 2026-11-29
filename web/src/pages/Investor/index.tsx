import React, { useState, useMemo, useEffect, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Layout } from '../../components/shell/Layout';
import { useInvestor, usePrices } from '../../data/hooks';
import { EChart } from '../../components/charts/EChart';
import { getThemeColors, getEChartsBaseOption } from '../../lib/echarts-theme';
import { formatCurrency, formatPercent, formatRawPercent, formatPValue, formatDate } from '../../lib/format';
import { calculateInvestment, CalculatorResult } from '../../lib/finance';
import { Skeleton } from '../../components/ui/Skeleton';
import { Segmented } from '../../components/ui/Segmented';
import { Button } from '../../components/ui/Button';
import { Badge } from '../../components/ui/Badge';
import { EmptyState } from '../../components/ui/EmptyState';
import { Download, Bookmark, Trash2, ArrowRight, ImageDown, AlertTriangle } from 'lucide-react';
import { i18n } from '../../i18n/vi';
import { useThemeMode } from '../../lib/use-theme-mode';
import { getBenchmarkFilter } from '../../lib/filters';

interface SavedScenario {
  id: string;
  name: string;
  ticker: 'MSFT' | 'GOOGL';
  capital: number;
  dateBuy: string;
  dateEval: string;
  finalValue: number;
  profit: number;
  roi: number;
}

export const InvestorPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const selectedBenchmark = getBenchmarkFilter(searchParams.get('bench'));

  // Calculator State
  const [calcTicker, setCalcTicker] = useState<'MSFT' | 'GOOGL'>('MSFT');
  const [capital, setCapital] = useState<number>(1000);
  const [fees, setFees] = useState<number>(0);
  const [dateBuy, setDateBuy] = useState<string>('2022-01-03');
  const [dateEval, setDateEval] = useState<string>('2026-09-30');
  const [calcError, setCalcError] = useState<string | null>(null);
  const [calcResult, setCalcResult] = useState<CalculatorResult | null>(null);
  const [storageError, setStorageError] = useState(false);
  const [chartReady, setChartReady] = useState(false);
  const chartInstance = useRef<import('echarts/core').ECharts | null>(null);

  // Price Mode: absolute vs normalized (UI-10)
  const [priceMode, setPriceMode] = useState<'normalized' | 'absolute'>('normalized');
  const [returnPeriod, setReturnPeriod] = useState<'monthly' | 'quarterly'>('monthly');

  // Scenarios State (saved in localStorage)
  const [scenarios, setScenarios] = useState<SavedScenario[]>([]);
  const persistScenarios = (nextScenarios: SavedScenario[]) => {
    setScenarios(nextScenarios);
    try {
      localStorage.setItem('aicor-saved-scenarios', JSON.stringify(nextScenarios));
      setStorageError(false);
    } catch {
      setStorageError(true);
    }
  };

  useEffect(() => {
    try {
      const saved = localStorage.getItem('aicor-saved-scenarios');
      if (!saved) return;
      const parsed: unknown = JSON.parse(saved);
      if (
        Array.isArray(parsed) &&
        parsed.every((scenario) =>
          scenario &&
          typeof scenario.id === 'string' &&
          typeof scenario.name === 'string' &&
          (scenario.ticker === 'MSFT' || scenario.ticker === 'GOOGL') &&
          typeof scenario.capital === 'number' &&
          typeof scenario.dateBuy === 'string' &&
          typeof scenario.dateEval === 'string' &&
          typeof scenario.finalValue === 'number' &&
          typeof scenario.profit === 'number' &&
          typeof scenario.roi === 'number'
        )
      ) {
        setScenarios(parsed.slice(0, 10));
      }
    } catch {
      setStorageError(true);
    }
  }, []);

  const { data: investorData, loading: investorLoading, error: investorError } = useInvestor();
  const { data: pricesData, loading: pricesLoading, snapshotVersion, error: pricesError } = usePrices(calcTicker);
  const { data: benchmarkData, error: benchmarkError } = usePrices(selectedBenchmark);

  const benchmarkComparison = useMemo(() => {
    if (!calcResult) return null;
    if (!benchmarkData?.rows?.length) {
      return { roi: null, error: `Chưa có dữ liệu ${selectedBenchmark} để so sánh.` };
    }
    try {
      const result = calculateInvestment(benchmarkData.rows, { capital, fees, dateBuy, dateEval });
      return { roi: result.roi, error: null };
    } catch (error) {
      return {
        roi: null,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }, [calcResult, benchmarkData, capital, fees, dateBuy, dateEval, selectedBenchmark]);

  const isDark = useThemeMode();
  const colors = getThemeColors(isDark);

  // Run calculation when prices load or inputs change
  useEffect(() => {
    if (!pricesData?.rows || pricesData.rows.length === 0) return;
    try {
      const res = calculateInvestment(pricesData.rows, {
        capital,
        fees,
        dateBuy,
        dateEval,
      });
      setCalcResult(res);
      setCalcError(null);
    } catch (err) {
      setCalcError(err instanceof Error ? err.message : String(err));
      setCalcResult(null);
    }
  }, [pricesData, capital, fees, dateBuy, dateEval]);

  // Save Scenario (FR-58)
  const handleSaveScenario = () => {
    if (!calcResult) return;
    const newScenario: SavedScenario = {
      id: Date.now().toString(),
      name: `Kịch bản ${calcTicker} (${formatDate(dateBuy)} - ${formatDate(dateEval)})`,
      ticker: calcTicker,
      capital,
      dateBuy,
      dateEval,
      finalValue: calcResult.finalValue,
      profit: calcResult.profit,
      roi: calcResult.roi,
    };
    persistScenarios([newScenario, ...scenarios.slice(0, 9)]);
  };

  const handleDeleteScenario = (id: string) => {
    if (!window.confirm('Xóa kịch bản đầu tư này?')) return;
    persistScenarios(scenarios.filter((s) => s.id !== id));
  };

  const handleRenameScenario = (id: string, name: string) => {
    persistScenarios(scenarios.map((scenario) =>
      scenario.id === id ? { ...scenario, name } : scenario
    ));
  };

  // Export CSV (FR-55, FR-57)
  const handleExportCSV = () => {
    if (!calcResult) return;
    const headers = ['Ma_co_phieu', 'Von_dau_tu', 'Phi', 'Ngay_mua', 'Ngay_danh_gia', 'Gia_mua', 'Gia_danh_gia', 'Co_tuc', 'Gia_tri_cuoi', 'Loi_nhuan', 'ROI', 'Nguon_du_lieu', 'Phien_ban_snapshot'];
    const row = [
      calcTicker,
      capital,
      fees,
      calcResult.actualDateBuy,
      calcResult.actualDateEval,
      calcResult.buyPrice,
      calcResult.evalPrice,
      calcResult.totalDividends.toFixed(2),
      calcResult.finalValue.toFixed(2),
      calcResult.profit.toFixed(2),
      (calcResult.roi * 100).toFixed(2) + '%',
      pricesData?.source_url ?? `Dataset prices/${calcTicker}`,
      snapshotVersion ?? '—',
    ];
    const escapeCsv = (value: string | number) => `"${String(value).replace(/"/g, '""')}"`;
    const csvContent = new Blob(
      [[headers, row].map((line) => line.map(escapeCsv).join(',')).join('\r\n')],
      { type: 'text/csv;charset=utf-8' }
    );
    const url = URL.createObjectURL(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', url);
    link.setAttribute('download', `aicor_calculator_${calcTicker}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const handleExportPNG = () => {
    const chart = chartInstance.current;
    if (!chart) return;
    const link = document.createElement('a');
    link.href = chart.getDataURL({ type: 'png', pixelRatio: 2, backgroundColor: colors.bg });
    link.download = `aicor_prices_${calcTicker}.png`;
    link.click();
  };

  // Historical Price Chart Option
  const priceChartOption = useMemo(() => {
    if (!pricesData?.rows || pricesData.rows.length === 0) return {};
    const baseOpt = getEChartsBaseOption(isDark);

    const rows = pricesData.rows;
    const dates = rows.map((r) => r.date);

    let stockValues: number[];
    let benchValues: number[] = [];

    if (priceMode === 'normalized') {
      const basePrice = rows[0]?.adj_close || 1;
      stockValues = rows.map((r) => (r.adj_close / basePrice) * 100);

      if (benchmarkData?.rows) {
        const baseBench = benchmarkData.rows[0]?.adj_close || 1;
        benchValues = benchmarkData.rows.map((r) => (r.adj_close / baseBench) * 100);
      }
    } else {
      stockValues = rows.map((r) => r.adj_close);
    }

    const series: any[] = [
      {
        name: calcTicker,
        type: 'line',
        data: stockValues,
        itemStyle: { color: calcTicker === 'MSFT' ? colors.msft : colors.googl },
        lineStyle: { width: 2, color: calcTicker === 'MSFT' ? colors.msft : colors.googl },
        showSymbol: false,
      },
    ];

    if (priceMode === 'normalized' && benchValues.length > 0) {
      series.push({
        name: `${selectedBenchmark} (Benchmark)`,
        type: 'line',
        data: benchValues,
        itemStyle: { color: colors.spy },
        lineStyle: { width: 1.5, type: 'dashed' as const, color: colors.spy },
        showSymbol: false,
      });
    }

    return {
      ...baseOpt,
      tooltip: {
        ...baseOpt.tooltip,
        trigger: 'axis',
      },
      legend: {
        ...baseOpt.legend,
        data: series.map((s) => s.name),
      },
      dataZoom: [{ type: 'inside' }, { type: 'slider', bottom: 0, height: 20 }],
      xAxis: {
        ...baseOpt.xAxis,
        type: 'category',
        data: dates,
      },
      yAxis: {
        ...baseOpt.yAxis,
        name: priceMode === 'normalized' ? 'Cơ sở 100' : 'USD ($)',
        type: 'value',
      },
      series,
    };
  }, [pricesData, benchmarkData, calcTicker, priceMode, selectedBenchmark, isDark, colors]);

  const returnsChartOption = useMemo(() => {
    if (!investorData) return {};
    const companyReturns = returnPeriod === 'monthly'
      ? investorData.monthly_returns[calcTicker]
      : investorData.quarterly_returns[calcTicker];
    const benchmarkReturns = returnPeriod === 'monthly'
      ? investorData.monthly_returns[selectedBenchmark]
      : investorData.quarterly_returns[selectedBenchmark];
    const benchmarkByPeriod = new Map(
      benchmarkReturns.map((item) => [
        'calendar_key' in item ? item.calendar_key : item.trade_date,
        item.return,
      ])
    );
    const periods = companyReturns.map((item) =>
      'calendar_key' in item ? item.calendar_key : item.trade_date
    );
    const baseOption = getEChartsBaseOption(isDark);

    return {
      ...baseOption,
      tooltip: {
        ...baseOption.tooltip,
        trigger: 'axis',
      },
      legend: {
        ...baseOption.legend,
        data: [calcTicker, selectedBenchmark],
      },
      dataZoom: [{ type: 'inside' }, { type: 'slider', bottom: 0, height: 20 }],
      xAxis: {
        ...baseOption.xAxis,
        type: 'category',
        data: periods,
      },
      yAxis: {
        ...baseOption.yAxis,
        type: 'value',
        name: '%',
      },
      series: [
        {
          name: calcTicker,
          type: 'bar',
          data: companyReturns.map((item) => Number((item.return * 100).toFixed(2))),
          itemStyle: { color: calcTicker === 'MSFT' ? colors.msft : colors.googl },
        },
        {
          name: selectedBenchmark,
          type: 'bar',
          data: periods.map((period) => {
            const value = benchmarkByPeriod.get(period);
            return value === undefined ? null : Number((value * 100).toFixed(2));
          }),
          itemStyle: { color: colors.spy },
        },
      ],
    };
  }, [investorData, returnPeriod, calcTicker, selectedBenchmark, isDark, colors]);

  const bt1 = investorData?.excess_return_tests?.MSFT;

  return (
    <Layout
      pageTitle={i18n.nav.investor}
      pageKicker="Lợi suất cổ đông"
      pageSubtitle="Mô phỏng một khoản đầu tư và so sánh lợi suất thực tế của MSFT, GOOGL với SPY và QQQ."
      dataErrors={[investorError, pricesError, benchmarkError]}
      showBenchmarkFilter
    >
      <div className="inv-stack">
        
        {/* Section 1: Stock Investment Calculator (F1, FR-01..FR-10) */}
        <section aria-labelledby="calculator-heading" className="inv-section">
          <div className="inv-section__head">
            <div role="group" aria-label="Cổ phiếu tính toán">
              <div className="inv-title-row">
                <h2 id="calculator-heading" className="inv-title">Máy tính đầu tư cổ phiếu</h2>
                <Badge tone="muted">{i18n.labels.illustration_tag}</Badge>
              </div>
              <p className="inv-sub">
                Tính toán giá trị nắm giữ dựa trên giá đóng cửa thực tế và cổ tức nhận được
              </p>
            </div>

            <div className="inv-actions">
              <Button size="sm" variant="outline" onClick={handleExportCSV} icon={<Download size={14} />}>
                {i18n.labels.export_csv}
              </Button>
              <Button size="sm" variant="secondary" onClick={handleSaveScenario} icon={<Bookmark size={14} />}>
                {i18n.labels.save_scenario}
              </Button>
            </div>
          </div>

          {/* Calculator Inputs Grid */}
          <div className="inv-grid">
            {/* Ticker */}
            <div>
              <label className="inv-field">Cổ phiếu</label>
              <Segmented
                ariaLabel="Cổ phiếu tính toán"
                options={[
                  { value: 'MSFT', label: 'Microsoft (MSFT)' },
                  { value: 'GOOGL', label: 'Alphabet (GOOGL)' },
                ]}
                value={calcTicker}
                onChange={setCalcTicker}
                size="sm"
              />
            </div>

            {/* Capital */}
            <div>
              <label htmlFor="capital-input" className="inv-field">
                Vốn đầu tư (USD)
              </label>
              <input
                id="capital-input"
                name="investment-capital"
                type="number"
                min="1"
                autoComplete="off"
                value={capital}
                onChange={(e) => setCapital(Number(e.target.value))}
                className="inv-input"
              />
            </div>

            {/* Date Buy */}
            <div>
              <label htmlFor="date-buy" className="inv-field">
                Ngày mua
              </label>
              <input
                id="date-buy"
                name="investment-buy-date"
                type="date"
                autoComplete="off"
                value={dateBuy}
                onChange={(e) => setDateBuy(e.target.value)}
                className="inv-input"
              />
            </div>

            {/* Date Eval */}
            <div>
              <label htmlFor="date-eval" className="inv-field">
                Ngày đánh giá
              </label>
              <input
                id="date-eval"
                name="investment-evaluation-date"
                type="date"
                autoComplete="off"
                value={dateEval}
                onChange={(e) => setDateEval(e.target.value)}
                className="inv-input"
              />
            </div>

            {/* Fees */}
            <div>
              <label htmlFor="fees-input" className="inv-field">
                Phí giao dịch (USD)
              </label>
              <input
                id="fees-input"
                name="investment-fees"
                type="number"
                min="0"
                autoComplete="off"
                value={fees}
                onChange={(e) => setFees(Number(e.target.value))}
                className="inv-input"
              />
            </div>
          </div>

          {/* Validation Error Message */}
          {calcError && (
            <div role="alert" aria-live="polite" className="inv-error">
              <AlertTriangle size={14} aria-hidden="true" /> {calcError}
            </div>
          )}

          {/* Calculator Results */}
          {calcResult && (
            <div className="inv-result">
              <div className="inv-result__grid">
                <div>
                  <span className="inv-stat__label">Giá trị cuối (Vt)</span>
                  <div className="inv-stat__value inv-stat__value--lg">
                    {formatCurrency(calcResult.finalValue)}
                  </div>
                </div>

                <div>
                  <span className="inv-stat__label">Lợi nhuận ròng</span>
                  <div
                    className="inv-stat__value"
                    data-tone={calcResult.profit >= 0 ? 'pos' : 'neg'}
                  >
                    {calcResult.profit >= 0 ? '+' : ''}{formatCurrency(calcResult.profit)}
                  </div>
                </div>

                <div>
                  <span className="inv-stat__label">Tỷ suất sinh lời (ROI)</span>
                  <div
                    className="inv-stat__value"
                    data-tone={calcResult.roi >= 0 ? 'pos' : 'neg'}
                  >
                    {formatPercent(calcResult.roi)}
                  </div>
                </div>

                <div>
                  <span className="inv-stat__label">Lợi suất quy năm</span>
                  <div className="inv-stat__value">
                    {formatPercent(calcResult.annualizedRoi)}
                  </div>
                </div>

                <div>
                  <span className="inv-stat__label">So với {selectedBenchmark}</span>
                  <div
                    className="inv-stat__value"
                    data-tone={benchmarkComparison?.roi !== null && benchmarkComparison?.roi !== undefined && calcResult.roi >= benchmarkComparison.roi ? 'pos' : 'neg'}
                  >
                    {benchmarkComparison?.roi === null || benchmarkComparison?.roi === undefined
                      ? '—'
                      : formatPercent(calcResult.roi - benchmarkComparison.roi)}
                  </div>
                  {benchmarkComparison?.error && (
                    <span role="status" className="inv-stat__hint">
                      {benchmarkComparison.error}
                    </span>
                  )}
                </div>

                <div>
                  <span className="inv-stat__label">Số cổ phiếu / Cổ tức</span>
                  <div className="inv-stat__value inv-stat__value--plain">
                    {calcResult.shares.toFixed(2)} CP · {formatCurrency(calcResult.totalDividends)}
                  </div>
                </div>
              </div>

              {calcResult.notes.length > 0 && (
                <div className="inv-notes">
                  {calcResult.notes.map((n, idx) => (
                    <div key={idx}>ℹ {n}</div>
                  ))}
                </div>
              )}
            </div>
          )}
        </section>

        {/* Section 2: Saved Scenarios Comparison (F10, FR-58..60) */}
        {scenarios.length > 0 && (
          <section className="inv-card">
            <h3 className="inv-title inv-title--sm inv-title--spaced">
              Kịch bản đầu tư đã lưu · So sánh ({scenarios.length})
            </h3>
            {storageError && (
              <p role="status" aria-live="polite" className="inv-error inv-error--inline">
                Không thể lưu kịch bản trên thiết bị này.
              </p>
            )}
            <div className="inv-scenarios">
              {scenarios.map((sc) => (
                <div key={sc.id} className="inv-scenario">
                  <div className="inv-scenario__top">
                    <Badge tone={sc.ticker === 'MSFT' ? 'msft' : 'googl'}>{sc.ticker}</Badge>
                    <input
                      aria-label={`Tên kịch bản ${sc.ticker}`}
                      name={`scenario-${sc.id}`}
                      autoComplete="off"
                      value={sc.name}
                      onChange={(event) => handleRenameScenario(sc.id, event.target.value)}
                      className="inv-scenario__name"
                    />
                    <button
                      onClick={() => handleDeleteScenario(sc.id)}
                      className="inv-scenario__delete"
                      title="Xóa kịch bản"
                      aria-label={`Xóa kịch bản ${sc.name}`}
                    >
                      <Trash2 size={13} />
                    </button>
                  </div>
                  <div className="inv-scenario__dates">
                    {formatDate(sc.dateBuy)} <ArrowRight size={11} /> {formatDate(sc.dateEval)}
                  </div>
                  <div className="inv-scenario__bottom">
                    <span className="inv-scenario__capital">Vốn: {formatCurrency(sc.capital)}</span>
                    <span className="inv-scenario__value" data-tone={sc.profit >= 0 ? 'pos' : 'neg'}>
                      {formatCurrency(sc.finalValue)} ({formatPercent(sc.roi)})
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Section 3: Historical Prices Chart (UI-10) */}
        <section className="inv-card">
          <div className="inv-section__head">
            <div>
              <h3 className="inv-title inv-title--sm">Biểu đồ giá lịch sử & Lợi suất tích lũy</h3>
              <p className="inv-sub">Dữ liệu giá điều chỉnh từ 2020 đến 2026</p>
            </div>
            <div className="inv-actions inv-actions--wrap">
              <Segmented
                ariaLabel="Chế độ hiển thị giá"
                options={[
                  { value: 'normalized', label: 'Chuẩn hóa (Base 100)' },
                  { value: 'absolute', label: 'Giá tuyệt đối ($)' },
                ]}
                value={priceMode}
                onChange={setPriceMode}
                size="sm"
              />
              <Button size="sm" variant="outline" onClick={handleExportPNG} icon={<ImageDown size={14} />} disabled={!chartReady}>
                {i18n.labels.export_png}
              </Button>
            </div>
          </div>
          {pricesLoading ? (
            <Skeleton height={360} />
          ) : pricesData?.rows?.length ? (
            <EChart
              option={priceChartOption}
              ariaLabel={`Giá lịch sử ${calcTicker}${priceMode === 'normalized' ? ` và ${selectedBenchmark} chuẩn hóa` : ''}`}
              onChartReady={(chart) => {
                chartInstance.current = chart;
                setChartReady(true);
              }}
            />
          ) : <EmptyState>Chưa có dữ liệu giá cho cổ phiếu đã chọn.</EmptyState>}
        </section>

        <section className="inv-card">
          <div className="inv-section__head inv-section__head--tight">
            <h3 className="inv-title inv-title--sm">Lợi suất theo kỳ</h3>
            <Segmented
              ariaLabel="Kỳ lợi suất"
              options={[
                { value: 'monthly', label: 'Tháng' },
                { value: 'quarterly', label: 'Quý' },
              ]}
              value={returnPeriod}
              onChange={setReturnPeriod}
              size="sm"
            />
          </div>
          {investorLoading ? (
            <Skeleton height={320} />
          ) : investorData ? (
            <EChart
              option={returnsChartOption}
              className="chart-320"
              ariaLabel={`Lợi suất ${returnPeriod === 'monthly' ? 'theo tháng' : 'theo quý'} của ${calcTicker} và ${selectedBenchmark}`}
            />
          ) : (
            <EmptyState>Chưa có dữ liệu lợi suất để hiển thị.</EmptyState>
          )}
        </section>

        {/* Section 4: ROI Windows & Hypothesis BT1 */}
        {investorData && (
          <div className="inv-split">
            {/* ROI Windows */}
            <div className="inv-card">
              <h3 className="inv-title inv-title--sm inv-title--spaced">Cửa sổ lợi suất & Rủi ro</h3>
              <div className="inv-windows">
                {(['MSFT', 'GOOGL'] as const).map((t) => {
                  const win = investorData.roi_windows[t];
                  return (
                    <div key={t} className="inv-window">
                      <Badge tone={t === 'MSFT' ? 'msft' : 'googl'}>{t}</Badge>
                      <div className="inv-window__metrics">
                        <span>1Y: <strong>{formatPercent(win?.roi_1y)}</strong></span>
                        <span>3Y: <strong>{formatPercent(win?.roi_3y)}</strong></span>
                        <span>5Y: <strong>{formatPercent(win?.roi_5y)}</strong></span>
                        <span>Vol: <strong>{formatRawPercent(win?.annualized_volatility)}</strong></span>
                        <span>MDD: <strong>{formatRawPercent(win?.max_drawdown)}</strong></span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Hypothesis BT1 Card (FR-50) */}
            {bt1 && (
              <div className="inv-card">
                <div className="inv-bt1__head">
                  <h3 className="inv-title inv-title--sm">Kiểm định BT1: Excess Return</h3>
                  <Badge tone="muted">H0: μ = 0</Badge>
                </div>
                <p className="inv-bt1__lead">
                  {bt1.conclusion}
                </p>
                <div className="inv-bt1__grid">
                  <div className="inv-bt1__cell">
                    <div className="inv-bt1__cell-label">t-statistic</div>
                    <div className="inv-bt1__cell-value">{bt1.statistic.toFixed(2)}</div>
                  </div>
                  <div className="inv-bt1__cell">
                    <div className="inv-bt1__cell-label">p-value</div>
                    <div className="inv-bt1__cell-value">{formatPValue(bt1.p_value)}</div>
                  </div>
                  <div className="inv-bt1__cell">
                    <div className="inv-bt1__cell-label">Số mẫu (n)</div>
                    <div className="inv-bt1__cell-value">{bt1.n}</div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </Layout>
  );
};
