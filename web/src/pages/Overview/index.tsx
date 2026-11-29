import React, { useState, useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Layout } from '../../components/shell/Layout';
import { useOverview } from '../../data/hooks';
import { EChart } from '../../components/charts/EChart';
import { getThemeColors, getEChartsBaseOption } from '../../lib/echarts-theme';
import { formatPercent, formatQuarter } from '../../lib/format';
import { Skeleton } from '../../components/ui/Skeleton';
import { Segmented } from '../../components/ui/Segmented';
import { EmptyState } from '../../components/ui/EmptyState';
import { Tooltip } from '../../components/ui/Tooltip';
import { ExternalLink } from 'lucide-react';
import { i18n } from '../../i18n/vi';
import { useThemeMode } from '../../lib/use-theme-mode';
import { getBenchmarkFilter, getCompanyFilter } from '../../lib/filters';

interface Insight {
  label: string;
  value: string;
  detail: string;
  tone: 'pos' | 'neg' | 'neu';
}

/** Percentage-point gap, rendered with the Vietnamese decimal comma. */
function formatPoints(diff: number, signed = true): string {
  const sign = !signed ? '' : diff > 0 ? '+' : diff < 0 ? '−' : '';
  return `${sign}${Math.abs(diff).toFixed(1).replace('.', ',')} điểm %`;
}

const toPercent = (value: number): number => Math.round(value * 1000) / 10;

/**
 * Gap in percentage points between two ratios. Both sides are rounded first so
 * the stated gap always equals the difference of the two displayed values.
 */
function pointGap(left: number, right: number): number {
  return Math.round((toPercent(left) - toPercent(right)) * 10) / 10;
}

export const OverviewPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const selectedCompany = getCompanyFilter(searchParams.get('company'));
  const selectedBenchmark = getBenchmarkFilter(searchParams.get('bench'));

  const { data, loading, error } = useOverview();
  const availableQuarters = [...new Set(data?.business_comparison.MSFT.map((item) => item.calendar_key) ?? [])].sort();
  const [businessMetric, setBusinessMetric] = useState<'operating_margin' | 'fcf_margin' | 'revenue_growth_yoy'>('operating_margin');

  const isDark = useThemeMode();
  const colors = getThemeColors(isDark);

  const showMsft = selectedCompany === 'BOTH' || selectedCompany === 'MSFT';
  const showGoogl = selectedCompany === 'BOTH' || selectedCompany === 'GOOGL';

  /**
   * Observations are pure arithmetic on published KPI fields. Nothing is
   * inferred, scored or ranked beyond the difference between two numbers.
   */
  const insights = useMemo<Insight[]>(() => {
    if (!data?.kpis?.MSFT || !data?.kpis?.GOOGL) return [];
    const msft = data.kpis.MSFT;
    const googl = data.kpis.GOOGL;
    const quarter = formatQuarter(data.kpis.MSFT.latest_quarter);
    const items: Insight[] = [];

    if (typeof msft.revenue_growth_latest === 'number' && typeof googl.revenue_growth_latest === 'number') {
      const diff = pointGap(googl.revenue_growth_latest, msft.revenue_growth_latest);
      items.push({
        label: 'Tăng trưởng doanh thu',
        value: diff >= 0 ? `GOOGL nhanh hơn ${formatPoints(diff, false)}` : `MSFT nhanh hơn ${formatPoints(diff, false)}`,
        detail: `GOOGL ${formatPercent(googl.revenue_growth_latest)} · MSFT ${formatPercent(msft.revenue_growth_latest)} — ${quarter}`,
        tone: diff >= 0 ? 'pos' : 'neu',
      });
    }

    if (typeof msft.operating_margin_latest === 'number' && typeof googl.operating_margin_latest === 'number') {
      const diff = pointGap(msft.operating_margin_latest, googl.operating_margin_latest);
      items.push({
        label: 'Biên lợi nhuận hoạt động',
        value: diff >= 0 ? `MSFT cao hơn ${formatPoints(diff, false)}` : `GOOGL cao hơn ${formatPoints(diff, false)}`,
        detail: `MSFT ${formatPercent(msft.operating_margin_latest)} · GOOGL ${formatPercent(googl.operating_margin_latest)} — ${quarter}`,
        tone: 'neu',
      });
    }

    if (typeof msft.fcf_margin_latest === 'number' && typeof googl.fcf_margin_latest === 'number') {
      const bothNegative = msft.fcf_margin_latest < 0 && googl.fcf_margin_latest < 0;
      items.push({
        label: 'Biên dòng tiền tự do',
        value: bothNegative
          ? 'Cả hai cùng âm trong quý này'
          : msft.fcf_margin_latest >= googl.fcf_margin_latest
            ? `MSFT cao hơn ${formatPoints(pointGap(msft.fcf_margin_latest, googl.fcf_margin_latest), false)}`
            : `GOOGL cao hơn ${formatPoints(pointGap(googl.fcf_margin_latest, msft.fcf_margin_latest), false)}`,
        detail: `MSFT ${formatPercent(msft.fcf_margin_latest)} · GOOGL ${formatPercent(googl.fcf_margin_latest)} — ${quarter}`,
        tone: msft.fcf_margin_latest < 0 || googl.fcf_margin_latest < 0 ? 'neg' : 'pos',
      });
    }

    if (typeof msft.stock_return_1y === 'number' && typeof googl.stock_return_1y === 'number') {
      const diff = pointGap(msft.stock_return_1y, googl.stock_return_1y);
      items.push({
        label: 'Lợi suất 1 năm',
        value: diff >= 0 ? `MSFT dẫn ${formatPoints(diff, false)}` : `GOOGL dẫn ${formatPoints(diff, false)}`,
        detail: `MSFT ${formatPercent(msft.stock_return_1y)} · GOOGL ${formatPercent(googl.stock_return_1y)}`,
        tone: 'neu',
      });
    }

    return items.slice(0, 3);
  }, [data]);

  const comparisonRows = useMemo(() => {
    if (!data?.kpis?.MSFT || !data?.kpis?.GOOGL) return [];
    const m = data.kpis.MSFT;
    const g = data.kpis.GOOGL;
    const row = (
      label: string,
      key: 'stock_return_1y' | 'revenue_growth_latest' | 'operating_margin_latest' | 'fcf_margin_latest',
      sourceUrl?: string
    ) => {
      const msft = m[key];
      const googl = g[key];
      const diff = typeof msft === 'number' && typeof googl === 'number' ? pointGap(msft, googl) : null;
      return { label, key, msft, googl, diff, sourceUrl };
    };
    return [
      row(i18n.metrics.stock_return_1y, 'stock_return_1y'),
      row(i18n.metrics.revenue_growth_latest, 'revenue_growth_latest', m.revenue_source_url),
      row(i18n.metrics.operating_margin_latest, 'operating_margin_latest'),
      row(i18n.metrics.fcf_margin_latest, 'fcf_margin_latest'),
    ];
  }, [data]);

  const priceChartOption = useMemo(() => {
    if (!data?.normalized_prices) return {};
    const baseOpt = getEChartsBaseOption(isDark);

    const msftData = data.normalized_prices.MSFT || [];
    const googlData = data.normalized_prices.GOOGL || [];
    const benchData = data.normalized_prices[selectedBenchmark as 'SPY' | 'QQQ'] || [];

    const dates = msftData.map((d) => d.date);
    const series = [];

    if (showMsft) {
      series.push({
        name: 'MSFT',
        type: 'line',
        data: msftData.map((d) => d.value),
        itemStyle: { color: colors.msft },
        lineStyle: { width: 2, color: colors.msft },
        showSymbol: false,
        emphasis: { focus: 'series' },
      });
    }

    if (showGoogl) {
      series.push({
        name: 'GOOGL',
        type: 'line',
        data: googlData.map((d) => d.value),
        itemStyle: { color: colors.googl },
        lineStyle: { width: 2, color: colors.googl },
        showSymbol: false,
        emphasis: { focus: 'series' },
      });
    }

    series.push({
      name: selectedBenchmark,
      type: 'line',
      data: benchData.map((d) => d.value),
      itemStyle: { color: colors.spy },
      lineStyle: { width: 1.25, type: 'dashed', color: colors.spy },
      showSymbol: false,
    });

    return {
      ...baseOpt,
      tooltip: {
        ...baseOpt.tooltip,
        formatter: (params: Array<{ axisValue: string; marker: string; seriesName: string; value: number }>) => {
          if (!params || !params.length) return '';
          const rows = params
            .map(
              (p) => `<div style="display:flex; justify-content:space-between; gap:20px;">
                <span>${p.marker} ${p.seriesName}</span>
                <span style="font-weight:600; font-variant-numeric:tabular-nums;">${p.value?.toFixed(1).replace('.', ',')}</span>
              </div>`
            )
            .join('');
          return `<div style="font-size:12px; color:#9AA3AE; margin-bottom:4px;">${params[0]?.axisValue}</div>${rows}`;
        },
      },
      xAxis: {
        ...baseOpt.xAxis,
        type: 'category',
        data: dates,
        axisLabel: { ...baseOpt.xAxis.axisLabel, hideOverlap: true },
      },
      yAxis: {
        ...baseOpt.yAxis,
        type: 'value',
        scale: true,
        axisLabel: { ...baseOpt.yAxis.axisLabel, formatter: '{value}' },
      },
      series,
    };
  }, [data, selectedCompany, selectedBenchmark, isDark, colors, showMsft, showGoogl]);

  const businessChartOption = useMemo(() => {
    if (!data?.business_comparison) return {};
    const baseOpt = getEChartsBaseOption(isDark);

    const msftQuarters = data.business_comparison.MSFT || [];
    const googlQuarters = data.business_comparison.GOOGL || [];

    const categories = [...new Set([...msftQuarters, ...googlQuarters].map((quarter) => quarter.calendar_key))].sort();
    const valuesByQuarter = (quarters: typeof msftQuarters) => {
      const byQuarter = new Map(quarters.map((quarter) => [quarter.calendar_key, quarter]));
      return categories.map((key) => {
        const value = byQuarter.get(key)?.[businessMetric];
        return value !== null && value !== undefined ? Number((value * 100).toFixed(1)) : null;
      });
    };

    const series = [];

    if (showMsft) {
      series.push({
        name: 'MSFT',
        type: 'bar',
        data: valuesByQuarter(msftQuarters),
        itemStyle: { color: colors.msft, borderRadius: [3, 3, 0, 0] },
        barMaxWidth: 14,
        barGap: '12%',
        barCategoryGap: '32%',
      });
    }

    if (showGoogl) {
      series.push({
        name: 'GOOGL',
        type: 'bar',
        data: valuesByQuarter(googlQuarters),
        itemStyle: { color: colors.googl, borderRadius: [3, 3, 0, 0] },
        barMaxWidth: 14,
      });
    }

    return {
      ...baseOpt,
      tooltip: {
        ...baseOpt.tooltip,
        valueFormatter: (value: number) => (value === null ? '—' : `${value.toString().replace('.', ',')}%`),
      },
      xAxis: {
        ...baseOpt.xAxis,
        type: 'category',
        data: categories,
        axisLabel: {
          ...baseOpt.xAxis.axisLabel,
          interval: categories.length > 12 ? 1 : 0,
          hideOverlap: true,
        },
      },
      yAxis: {
        ...baseOpt.yAxis,
        type: 'value',
        // Bars must start at zero or their lengths mislead; keep negatives visible.
        min: (value: { min: number }) => Math.min(0, Math.floor(value.min / 10) * 10),
        axisLabel: { ...baseOpt.yAxis.axisLabel, formatter: '{value}%' },
      },
      series,
    };
  }, [data, businessMetric, isDark, colors, showMsft, showGoogl]);

  return (
    <Layout
      pageTitle={i18n.nav.overview}
      pageKicker="Bảng điều khiển"
      pageSubtitle="Hai góc nhìn cạnh nhau: lợi suất cổ đông và hiệu quả kinh doanh của Microsoft và Alphabet, mỗi số liệu truy vết được về hồ sơ SEC."
      dataErrors={[error]}
      showCompanyFilter
      showBenchmarkFilter
    >
      <div className="stack stack--loose">
        {loading && (
          <div className="stack stack--tight">
            <Skeleton height={120} />
            <Skeleton height={280} />
            <Skeleton height={380} />
          </div>
        )}

        {data && !loading && (
          <>
            {/* Observations computed from the published snapshot */}
            {insights.length > 0 && (
              <section aria-labelledby="signals-heading">
                <h2 id="signals-heading" className="section-label section-heading">
                  Điều đáng chú ý · quý gần nhất
                </h2>
                <div className="insight-grid">
                  {insights.map((insight) => (
                    <div key={insight.label} className="insight" data-tone={insight.tone}>
                      <span className="insight__label">{insight.label}</span>
                      <span className="insight__value">{insight.value}</span>
                      <span className="insight__detail">{insight.detail}</span>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {/* Compact comparative scorecard */}
            <section aria-labelledby="compare-heading" className="panel panel--flush">
              <div className="panel__head panel__head--baseline">
                <h2 id="compare-heading" className="panel__title panel__title--sm">
                  So sánh nhanh
                </h2>
                <span className="note-dim">
                  Kỳ {formatQuarter(data.latest_quarter)} · chênh lệch tính bằng điểm %
                </span>
              </div>
              <div className="compare-wrap">
                <table className="compare-table">
                  <thead>
                    <tr>
                      <th scope="col">Chỉ tiêu</th>
                      {showMsft && (
                        <th scope="col">
                          <span className="legend-key">
                            <span aria-hidden="true" className="legend-dot" />
                            Microsoft (MSFT)
                          </span>
                        </th>
                      )}
                      {showGoogl && (
                        <th scope="col">
                          <span className="legend-key">
                            <span aria-hidden="true" className="legend-dot legend-dot--square" />
                            Alphabet (GOOGL)
                          </span>
                        </th>
                      )}
                      {showMsft && showGoogl && <th scope="col" className="col-delta">MSFT − GOOGL</th>}
                    </tr>
                  </thead>
                  <tbody>
                    {comparisonRows.map((row) => (
                      <tr key={row.key}>
                        <td>
                          <span className="cell-key">
                            {row.label}
                            {row.sourceUrl && (
                              <Tooltip content="Xem hồ sơ nguồn SEC">
                                <a
                                  href={row.sourceUrl}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  aria-label={`Xem nguồn ${row.label}`}
                                  className="source-link"
                                >
                                  <ExternalLink size={12} />
                                </a>
                              </Tooltip>
                            )}
                          </span>
                        </td>
                        {showMsft && <td>{formatPercent(row.msft)}</td>}
                        {showGoogl && <td>{formatPercent(row.googl)}</td>}
                        {showMsft && showGoogl && (
                          <td className="col-delta">{row.diff === null ? '—' : formatPoints(row.diff)}</td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            {/* Normalized price comparison */}
            <section className="panel">
              <div className="panel__head panel__head--row">
                <div>
                  <h2 className="panel__title panel__title--sm">Giá chuẩn hóa · cơ sở 100</h2>
                  <p className="panel__sub">
                    252 phiên gần nhất, đối chiếu {selectedBenchmark}
                  </p>
                </div>
              </div>
              <EChart
                option={priceChartOption}
                className="chart-block chart-320"
                ariaLabel={`Giá chuẩn hóa của ${selectedCompany === 'BOTH' ? 'MSFT, GOOGL' : selectedCompany} và ${selectedBenchmark}`}
              />
            </section>

            {/* Quarterly business performance */}
            <section className="panel">
              <div className="panel__head panel__head--row">
                <div>
                  <h2 className="panel__title panel__title--sm">Hiệu quả kinh doanh theo quý</h2>
                  <p className="panel__sub">
                    {availableQuarters.length > 0
                      ? `${availableQuarters.length} quý · ${formatQuarter(availableQuarters[0])}–${formatQuarter(availableQuarters[availableQuarters.length - 1])}`
                      : 'Chưa có dữ liệu theo quý'}
                  </p>
                </div>
                <Segmented
                  ariaLabel="Chỉ số hiệu quả kinh doanh"
                  options={[
                    { value: 'operating_margin', label: 'Biên hoạt động' },
                    { value: 'fcf_margin', label: 'Biên FCF' },
                    { value: 'revenue_growth_yoy', label: 'Tăng trưởng DT' },
                  ]}
                  value={businessMetric}
                  onChange={setBusinessMetric}
                  size="sm"
                />
              </div>
              <EChart
                option={businessChartOption}
                className="chart-block chart-320"
                ariaLabel={`Hiệu quả kinh doanh theo quý của ${selectedCompany === 'BOTH' ? 'MSFT và GOOGL' : selectedCompany}`}
              />
            </section>
          </>
        )}

        {!loading && !data && <EmptyState>Không có dữ liệu tổng quan để hiển thị.</EmptyState>}
      </div>
    </Layout>
  );
};
