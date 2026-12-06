import React, { useMemo, useState } from 'react';
import type { EChartsOption } from 'echarts';
import { Layout } from '../../components/shell/Layout';
import { useMLModels } from '../../data/hooks';
import { EChart } from '../../components/charts/EChart';
import { getThemeColors, getEChartsBaseOption } from '../../lib/echarts-theme';
import { formatDate, formatNumber, formatPercent, formatPValue, formatQuarter } from '../../lib/format';
import { Skeleton } from '../../components/ui/Skeleton';
import { Segmented } from '../../components/ui/Segmented';
import { Badge, BadgeTone } from '../../components/ui/Badge';
import { EmptyState } from '../../components/ui/EmptyState';
import { useThemeMode } from '../../lib/use-theme-mode';
import { i18n } from '../../i18n/vi';
import { AlertTriangle, Brain, FlaskConical, Hash, Info, ShieldCheck } from 'lucide-react';

const FEATURE_LABELS: Record<string, string> = {
  lag1: 'Doanh thu quý trước (log)',
  lag2: 'Doanh thu 2 quý trước (log)',
  sin_next: 'Mùa vụ quý tới (sin)',
  cos_next: 'Mùa vụ quý tới (cos)',
  rd_intensity: 'R&D / Doanh thu',
  capex_intensity: 'CapEx / Doanh thu',
  operating_margin: 'Biên hoạt động',
  fcf_margin: 'Biên FCF',
  stock_return_quarter: 'Lợi suất cổ phiếu quý',
  ticker_googl: 'Alphabet (biến giả)',
  revenue_growth_yoy: 'Tăng trưởng DT YoY',
  rd_growth_yoy: 'Tăng trưởng R&D',
  capex_growth_yoy: 'Tăng trưởng CapEx',
};

const EVENT_CATEGORY_LABELS: Record<string, string> = {
  infrastructure: 'Hạ tầng AI',
  model_launch: 'Ra mắt mô hình',
  partnership: 'Hợp tác',
  platform_launch: 'Ra mắt nền tảng',
  product_launch: 'Ra mắt sản phẩm',
};

const VERDICT_LABELS: Record<string, string> = {
  beat_all_baselines: 'Vượt cả 4 baseline',
  beat_some_baselines: 'Vượt một phần baseline',
  beat_both_baselines: 'Vượt cả 2 baseline',
  beat_one_baseline: 'Vượt 1 baseline',
  did_not_beat_baselines: 'Không vượt baseline',
  beat_persistence: 'Vượt persistence',
  did_not_beat_persistence: 'Không vượt persistence',
  beats_naive: 'Vượt baseline',
  not_better_than_naive: 'Không vượt baseline',
  enriched: 'Có làm giàu sự kiện',
  no_enrichment: 'Không làm giàu',
  descriptive: 'Mô tả',
  insufficient_data: 'Thiếu dữ liệu',
};

function verdictTone(verdict: string): BadgeTone {
  if (
    verdict === 'beat_all_baselines' ||
    verdict === 'beat_both_baselines' ||
    verdict === 'beat_persistence' ||
    verdict === 'beats_naive' ||
    verdict === 'enriched'
  ) {
    return 'positive';
  }
  if (verdict === 'beat_some_baselines' || verdict === 'beat_one_baseline' || verdict === 'descriptive') {
    return 'neutral';
  }
  return 'muted';
}

function formatMusd(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return '—';
  return `${formatNumber(value, 0)} M$`;
}

const Section: React.FC<{
  title: string;
  subtitle?: string;
  right?: React.ReactNode;
  children: React.ReactNode;
}> = ({ title, subtitle, right, children }) => (
  <section className="panel">
    <div className="panel__head">
      <div>
        <h2 className="panel__title panel__title--sm">{title}</h2>
        {subtitle && <p className="panel__sub">{subtitle}</p>}
      </div>
      {right}
    </div>
    {children}
  </section>
);

const Stat: React.FC<{ label: string; value: string; hint?: string; tone?: BadgeTone }> = ({
  label,
  value,
  hint,
  tone,
}) => (
  <div className="stat-tile">
    <div className="stat-tile__label">{label}</div>
    <div className="stat-tile__value">
      <strong>{value}</strong>
      {tone && hint && <Badge tone={tone}>{hint}</Badge>}
    </div>
    {hint && !tone && <div className="stat-tile__hint">{hint}</div>}
  </div>
);

export const MLPage: React.FC = () => {
  const { data, loading, error } = useMLModels();
  const [company, setCompany] = useState<'MSFT' | 'GOOGL'>('MSFT');
  const isDark = useThemeMode();
  const colors = getThemeColors(isDark);
  const base = useMemo(() => getEChartsBaseOption(isDark), [isDark]);

  const forecastChart = useMemo(() => {
    if (!data) return {};
    const target = data.forecast.companies[company];
    const holdout = data.forecast.holdout
      .filter((row) => row.ticker === company)
      .sort((a, b) => a.calendar_key.localeCompare(b.calendar_key));
    const categories = [...holdout.map((row) => formatQuarter(row.calendar_key)), formatQuarter(target.target_quarter)];
    const color = company === 'MSFT' ? colors.msft : colors.googl;
    return {
      ...base,
      tooltip: {
        ...base.tooltip,
        trigger: 'axis',
        valueFormatter: (value: number) => formatMusd(value),
      },
      legend: {
        ...base.legend,
        data: [`${company} thực tế`, `${company} cơ sở`, `${company} ML`],
      },
      // The first and last quarter labels are centred on the plot edges, so they
      // need half a label of room on each side to avoid being cut off.
      grid: { ...base.grid, top: '18%', left: 36, right: 36 },
      xAxis: { ...base.xAxis, type: 'category', data: categories, boundaryGap: false },
      yAxis: { ...base.yAxis, type: 'value', name: 'M$', scale: true },
      series: [
        {
          name: `${company} thực tế`,
          type: 'line',
          data: [...holdout.map((row) => row.actual_musd), null],
          showSymbol: true,
          symbolSize: 6,
          lineStyle: { width: 2, color },
          itemStyle: { color },
        },
        {
          name: `${company} cơ sở`,
          type: 'line',
          data: [...holdout.map((row) => row.baseline_musd), target.prediction_musd],
          showSymbol: true,
          symbol: 'rect',
          symbolSize: 5,
          lineStyle: { width: 2.5, color, type: 'dashed' },
          itemStyle: { color },
          markLine: {
            symbol: 'none',
            lineStyle: { color: colors.neu, type: 'dashed' },
            label: { color: colors.neu, formatter: 'Dự báo' },
            data: [{ xAxis: formatQuarter(target.target_quarter) }],
          },
        },
        {
          name: `${company} ML`,
          type: 'line',
          data: [...holdout.map((row) => row.prediction_musd), target.model_prediction_musd],
          showSymbol: true,
          symbol: 'triangle',
          symbolSize: 5,
          lineStyle: { width: 1.5, color: colors.neu, type: 'dotted' },
          itemStyle: { color: colors.neu },
        },
      ],
    };
  }, [data, company, colors, base]);

  const intervalChart = useMemo(() => {
    if (!data) return {};
    const tickers: Array<'MSFT' | 'GOOGL'> = ['MSFT', 'GOOGL'];
    const items = tickers.map((ticker) => ({ ticker, ...data.forecast.companies[ticker] }));
    return {
      ...base,
      tooltip: {
        ...base.tooltip,
        trigger: 'item',
        formatter: (params: unknown) => {
          const index = (params as { dataIndex: number }).dataIndex;
          const item = items[index];
          return [
            `<strong>${item.ticker}</strong>`,
            `Dự báo cơ sở: ${formatMusd(item.prediction_musd)}`,
            `ML challenger: ${formatMusd(item.model_prediction_musd)}`,
            `Khoảng 80%: ${formatMusd(item.interval_musd[0])} – ${formatMusd(item.interval_musd[1])}`,
            `Nửa độ rộng: ± ${formatMusd((item.interval_musd[1] - item.interval_musd[0]) / 2)}`,
            `Tăng trưởng YoY hàm ý: ${formatPercent(item.prediction_growth_yoy)}`,
          ].join('<br/>');
        },
      },
      legend: {
        ...base.legend,
        data: ['Cận dưới', 'Cận trên', 'Điểm dự báo cơ sở'],
      },
      // Same treatment as the cluster scatter: the legend wraps on a narrow
      // screen, so the y name sits rotated inside the frame and the category
      // labels get room below the plot instead of being clipped. The gutter is
      // in pixels because the tick labels need ~48px at any chart width, and the
      // name is shortened because the full sentence was taller than the plot.
      grid: { ...base.grid, top: '24%', left: 84, right: '4%', bottom: '17%' },
      xAxis: { ...base.xAxis, type: 'category', data: tickers },
      yAxis: {
        ...base.yAxis,
        type: 'value',
        name: 'Δ M$',
        nameLocation: 'middle',
        nameRotate: 90,
        nameGap: 70,
        nameTextStyle: { color: colors.textMuted, fontSize: 13 },
        scale: true,
      },
      series: [
        {
          name: 'Cận dưới',
          type: 'bar',
          barWidth: 22,
          barGap: '18%',
          itemStyle: { color: colors.textMuted, opacity: 0.4 },
          data: items.map((item) => item.interval_musd[0] - item.prediction_musd),
        },
        {
          name: 'Cận trên',
          type: 'bar',
          barWidth: 22,
          itemStyle: { color: colors.textMuted, opacity: 0.4 },
          data: items.map((item) => item.interval_musd[1] - item.prediction_musd),
        },
        {
          name: 'Điểm dự báo cơ sở',
          type: 'scatter',
          symbol: 'diamond',
          symbolSize: 10,
          itemStyle: { color: colors.text },
          data: items.map((item) => [item.ticker, 0]),
        },
      ],
    };
  }, [data, colors, base]);

  const coefficientChart = useMemo(() => {
    if (!data) return {};
    const coefficients = [...data.growth_analysis.coefficients]
      .sort((a, b) => Math.abs(b.coefficient) - Math.abs(a.coefficient))
      .slice(0, 8)
      .reverse();
    const inPercentagePoints = (value: number) => value * 100;
    return {
      ...base,
      tooltip: {
        ...base.tooltip,
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        formatter: (params: unknown) => {
          const list = params as Array<{ dataIndex: number }>;
          const item = coefficients[list[0]?.dataIndex ?? -1];
          if (!item) return '';
          const value = (item.coefficient * 100).toFixed(2).replace('.', ',');
          const lines = [
            `<strong>${FEATURE_LABELS[item.feature] ?? item.feature}</strong>`,
            `Hệ số: ${value} pp / 1 độ lệch chuẩn`,
          ];
          if (item.ci_low !== undefined && item.ci_high !== undefined) {
            lines.push(
              `CI 90%: ${(item.ci_low * 100).toFixed(2).replace('.', ',')} – ${(item.ci_high * 100)
                .toFixed(2)
                .replace('.', ',')} pp`
            );
          }
          if (item.sign_stability !== undefined) {
            lines.push(`Ổn định dấu: ${formatPercent(item.sign_stability, 0)} số fold`);
          }
          return lines.join('<br/>');
        },
      },
      legend: { ...base.legend, show: false },
      // The unit used to be drawn at the axis end, where a narrow screen cut it
      // in half; centre it under the ticks with room for the label row instead.
      grid: { ...base.grid, left: '2%', right: '10%', top: '6%', bottom: '18%' },
      xAxis: {
        ...base.xAxis,
        type: 'value',
        name: 'pp / 1 độ lệch chuẩn',
        nameLocation: 'middle',
        nameGap: 22,
      },
      yAxis: {
        ...base.yAxis,
        type: 'category',
        data: coefficients.map((item) => FEATURE_LABELS[item.feature] ?? item.feature),
        axisLabel: { color: colors.textMuted, fontSize: 13 },
      },
      series: [
        {
          name: 'Hệ số',
          type: 'bar',
          data: coefficients.map((item) => ({
            value: inPercentagePoints(item.coefficient),
            itemStyle: { color: item.coefficient >= 0 ? colors.pos : colors.neg },
          })),
          barWidth: 12,
          label: {
            show: true,
            position: 'right',
            color: colors.textMuted,
            fontFamily: "'Atkinson Hyperlegible Mono', monospace",
            fontSize: 13,
            formatter: (params: unknown) => {
              const value = (params as { value: number }).value;
              return `${value.toFixed(2).replace('.', ',')} pp`;
            },
          },
        },
      ],
    };
  }, [data, colors, base]);

  const anomalyChart = useMemo(() => {
    if (!data) return {};
    const counts = new Map<string, { MSFT: number; GOOGL: number }>();
    const allDates: string[] = [];
    (['MSFT', 'GOOGL'] as const).forEach((ticker) => {
      const companyData = data.anomalies.companies[ticker];
      (companyData?.flagged_dates ?? []).forEach((day) => {
        allDates.push(day.date);
        const month = day.date.slice(0, 7);
        const entry = counts.get(month) ?? { MSFT: 0, GOOGL: 0 };
        entry[ticker] += 1;
        counts.set(month, entry);
      });
    });
    if (allDates.length === 0) return {};
    const sortedDates = [...allDates].sort();
    const months: string[] = [];
    let cursor = sortedDates[0].slice(0, 7);
    const lastMonth = sortedDates[sortedDates.length - 1].slice(0, 7);
    while (cursor <= lastMonth) {
      months.push(cursor);
      const [year, month] = cursor.split('-').map(Number);
      cursor = month === 12 ? `${year + 1}-01` : `${year}-${String(month + 1).padStart(2, '0')}`;
    }
    return {
      ...base,
      tooltip: { ...base.tooltip, trigger: 'axis' },
      legend: { ...base.legend, data: ['MSFT', 'GOOGL'] },
      grid: { ...base.grid, top: '16%' },
      xAxis: { ...base.xAxis, type: 'category', data: months },
      yAxis: { ...base.yAxis, type: 'value', name: 'ngày', minInterval: 1 },
      series: (['MSFT', 'GOOGL'] as const).map((ticker) => ({
        name: ticker,
        type: 'bar',
        stack: 'anomaly',
        barMaxWidth: 18,
        data: months.map((month) => counts.get(month)?.[ticker] ?? 0),
        itemStyle: { color: ticker === 'MSFT' ? colors.msft : colors.googl },
      })),
    };
  }, [data, colors, base]);

  const clusterChart = useMemo(() => {
    if (!data || !data.segment_clusters.available) return {};
    const clusters = data.segment_clusters.clusters;
    const palette = [colors.msft, colors.googl, colors.spy, colors.qqq, colors.neu];
    return {
      ...base,
      tooltip: {
        ...base.tooltip,
        trigger: 'item',
        formatter: (params: unknown) => {
          const point = params as { data: { name: string; value: number[] }; seriesName: string };
          const [growth, share, revenue] = point.data.value;
          return [
            `<strong>${point.data.name}</strong>`,
            `Cụm: ${point.seriesName}`,
            `Tăng trưởng YoY: ${formatPercent(growth / 100)}`,
            `Tỷ trọng doanh thu: ${formatPercent(share / 100)}`,
            `Doanh thu: ${formatMusd(revenue)}`,
          ].join('<br/>');
        },
      },
      legend: { ...base.legend, data: clusters.map((cluster) => cluster.label) },
      // The legend wraps to two rows on a narrow screen, so the axis names sit
      // inside the frame (y rotated, x below the ticks) instead of at the edges.
      grid: { ...base.grid, top: '24%', left: '20%', right: '4%', bottom: '17%' },
      xAxis: {
        ...base.xAxis,
        type: 'value',
        name: 'Tăng trưởng YoY (%)',
        nameLocation: 'middle',
        nameGap: 24,
        scale: true,
      },
      yAxis: {
        ...base.yAxis,
        type: 'value',
        name: 'Tỷ trọng doanh thu (%)',
        nameLocation: 'middle',
        nameRotate: 90,
        nameGap: 40,
        scale: true,
      },
      series: clusters.map((cluster, clusterIndex) => ({
        name: cluster.label,
        type: 'scatter',
        symbolSize: (value: number[]) => Math.max(9, Math.min(28, Math.sqrt(Math.max(value[2], 1)) / 80)),
        itemStyle: { color: palette[clusterIndex % palette.length], opacity: 0.85 },
        data: data.segment_clusters.assignments
          .filter((assignment) => assignment.cluster === cluster.id)
          .map((assignment) => ({
            name: `${assignment.ticker} · ${assignment.segment_name} · ${assignment.calendar_key}`,
            value: [assignment.growth * 100, assignment.share * 100, assignment.value_musd],
          })),
      })),
    };
  }, [data, colors, base]);

  const placeboCharts = useMemo(() => {
    const studyData = data?.event_study;
    const placeboData = studyData?.placebo;
    if (!studyData || !placeboData?.available) return [];
    return studyData.windows.flatMap((label) => {
      const stats = placeboData.windows[label];
      const histogram = stats?.null_histogram;
      const observed = stats?.observed;
      if (!histogram || observed == null) return [];
      const observedIndex = histogram.counts.findIndex(
        (_, index) => observed >= histogram.bin_edges[index] && observed <= histogram.bin_edges[index + 1]
      );
      return [
        {
          label,
          observed,
          option: {
            ...base,
            tooltip: {
              ...base.tooltip,
              trigger: 'axis' as const,
              valueFormatter: (value: number) => `${formatNumber(value, 0)} lần rút`,
            },
            grid: { ...base.grid, top: 12, bottom: 34, left: '12%', right: '4%' },
            xAxis: {
              ...base.xAxis,
              type: 'category' as const,
              name: 'CAR trung bình',
              nameLocation: 'middle' as const,
              nameGap: 24,
              axisLabel: { ...base.xAxis.axisLabel, interval: 3 },
              data: histogram.counts.map((_, index) =>
                formatPercent((histogram.bin_edges[index] + histogram.bin_edges[index + 1]) / 2)
              ),
            },
            yAxis: { ...base.yAxis, type: 'value' as const },
            series: [
              {
                type: 'bar' as const,
                data: histogram.counts.map((count, index) => ({
                  value: count,
                  itemStyle: { color: index === observedIndex ? colors.msft : colors.neu },
                })),
                barCategoryGap: '12%',
              },
            ],
          } as EChartsOption,
        },
      ];
    });
  }, [data, base, colors]);

  if (loading) {
    return (
      <Layout pageTitle={i18n.nav.ml}>
        <div className="stack stack--tight">
          <Skeleton height={120} />
          <Skeleton height={360} />
          <Skeleton height={320} />
        </div>
      </Layout>
    );
  }

  if (!data) {
    return (
      <Layout pageTitle={i18n.nav.ml} dataErrors={[error]}>
        <EmptyState>Chưa có artifact ML cho snapshot hiện tại.</EmptyState>
      </Layout>
    );
  }

  const forecast = data.forecast.companies[company];
  const growth = data.growth_analysis;
  const overlap = data.anomalies.event_overlap;
  const clusters = data.segment_clusters;
  const study = data.event_study;
  const nearWindow = study.summary['-1,+1'];
  const positiveShare = nearWindow?.positive_share;
  const placebo = study.placebo;
  const independence = study.independence;
  const sensitivity = study.sensitivity;
  const sensitivityComparison = sensitivity?.available ? sensitivity.comparison : null;
  const benchmarkSensitivity = study.benchmark_sensitivity;
  const benchmarkComparison = benchmarkSensitivity?.available
    ? benchmarkSensitivity.comparison
    : null;
  const categories = study.categories ?? [];
  const clusterColors = [colors.msft, colors.googl, colors.spy, colors.qqq, colors.neu];

  return (
    <Layout
      pageTitle={i18n.nav.ml}
      pageKicker="Mô hình"
      pageSubtitle="Baseline carry-forward, challenger Ridge/Lasso, phát hiện bất thường và phân nhóm mảng kinh doanh."
      dataErrors={[error]}
    >
      <div className="stack stack--lg">
        {/* Header */}
        <section className="panel">
          <div className="ml-intro">
            <div className="ml-intro__title">
              <Brain size={20} style={{ color: 'var(--accent)' }} />
              <h2>Học máy trên dữ liệu đang có</h2>
              <Badge tone="neutral">Thử nghiệm</Badge>
              <Badge tone="muted">snapshot {data.snapshot_version}</Badge>
              <Badge tone="muted">dữ liệu đến {formatDate(data.data_as_of)}</Badge>
            </div>
            <p className="ml-intro__text">
              Bốn mô hình chạy trên kho dữ liệu chuẩn hóa của pipeline: dự báo doanh thu quý tới, kiểm tra
              quan hệ đầu tư – tăng trưởng, phát hiện ngày bất thường quanh sự kiện AI và phân nhóm mảng
              kinh doanh. Mọi điểm số đều là ngoài mẫu theo thời gian, có baseline naive để so sánh và
              không dùng để khuyến nghị đầu tư.
            </p>
            <div className="ml-stats">
              <Stat
                label="Dự báo cơ sở"
                value={`${formatNumber(data.forecast.model.baselines.growth_persistence.mape_percent, 1)}% MAPE`}
                hint={`carry-forward YoY · ML ${formatNumber(data.forecast.model.metrics.mape_percent, 1)}%`}
              />
              <Stat
                label="Đầu tư → tăng trưởng"
                value={`${formatNumber(growth.metrics.mae * 100, 2)} pp`}
                hint={`baseline ${formatNumber(growth.baseline.mae * 100, 2)} pp`}
              />
              <Stat
                label="Bất thường quanh sự kiện AI"
                value={`${overlap.observed_hits}/${overlap.events}`}
                hint={`p = ${formatPValue(overlap.p_value)}`}
                tone={verdictTone(overlap.verdict)}
              />
              <Stat
                label="Phân cụm mảng"
                value={clusters.available ? `k = ${clusters.k}` : '—'}
                hint={clusters.available ? `silhouette ${formatNumber(clusters.silhouette, 2)}` : 'chưa đủ dữ liệu'}
              />
            </div>
            <div className="ml-stats ml-stats--notes">
              {[data.headline.forecast_text, data.headline.anomaly_text, data.headline.cluster_text].map((text) => (
                <div key={text} className="ml-note">
                  <Info size={14} />
                  <span>{text}</span>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Forecast */}
        <Section
          title="Dự báo doanh thu quý tới"
          subtitle={`Baseline carry-forward YoY được chọn · ML challenger ${data.forecast.model.selected.algorithm} α=${data.forecast.model.selected.alpha} · ${data.forecast.model.rows} quan sát · rolling-origin ${data.forecast.model.protocol.test_quarters} quý, gap ${data.forecast.model.protocol.gap_quarters} quý`}
          right={
            <Segmented
              ariaLabel="Chọn công ty cho biểu đồ dự báo"
              options={[
                { value: 'MSFT', label: 'Microsoft' },
                { value: 'GOOGL', label: 'Alphabet' },
              ]}
              value={company}
              onChange={(value) => setCompany(value as 'MSFT' | 'GOOGL')}
            />
          }
        >
          <div className="ml-stats ml-stats--wide">
            <Stat label={`Thực tế ${formatQuarter(forecast.origin_quarter)}`} value={formatMusd(forecast.last_actual_musd)} />
            <Stat
              label={`Dự báo cơ sở ${formatQuarter(forecast.target_quarter)}`}
              value={formatMusd(forecast.prediction_musd)}
              hint={`khoảng 80%: ${formatMusd(forecast.interval_musd[0])} – ${formatMusd(forecast.interval_musd[1])} · YoY ${formatPercent(forecast.prediction_growth_yoy)}`}
            />
            <Stat
              label="ML challenger"
              value={formatMusd(forecast.model_prediction_musd)}
              hint={`YoY ${formatPercent(forecast.model_growth_yoy)} · không được chọn`}
            />
            <Stat
              label="Sai số baseline"
              value={`${formatNumber(data.forecast.model.baselines.growth_persistence.mae_log, 4)} log`}
              hint={`MAPE ${formatNumber(data.forecast.model.baselines.growth_persistence.mape_percent, 2)}% · ML ${formatNumber(data.forecast.model.metrics.mae_log, 4)} log`}
            />
          </div>
          <p className="ml-caption ml-caption--lead">
            Điểm dự báo xuất bản là baseline carry-forward YoY (MAE{' '}
            {formatNumber(data.forecast.model.baselines.growth_persistence.mae_log, 4)} log), vì ML
            Ridge α={data.forecast.model.selected.alpha} đạt{' '}
            {formatNumber(data.forecast.model.metrics.mae_log, 4)} log — kém hơn{' '}
            {formatNumber(Math.abs(data.forecast.model.skill_vs_growth_persistence) * 100, 1)}% so với baseline.
            ML vẫn được hiển thị như challenger để kiểm tra, không dùng làm điểm dự báo.
          </p>
          <EChart
            option={forecastChart}
            className="chart-block"
            style={{ height: '340px' }}
            ariaLabel={`Doanh thu thực tế, dự báo cơ sở và ML challenger của ${company}, gồm quý ${forecast.target_quarter}`}
          />
          <EChart
            option={intervalChart}
            className="chart-block"
            style={{ height: '220px' }}
            ariaLabel="Khoảng dự báo 80 phần trăm doanh thu quý tới của MSFT và GOOGL"
          />
          <p className="ml-caption ml-caption--after">
            {data.forecast.interval_method} Coverage backtest của baseline:{' '}
            {formatNumber(data.forecast.calibration_coverage * 100, 1)}%. RMSE log:{' '}
            {formatNumber(data.forecast.sigma_log, 4)}. Baseline carry-forward giảm{' '}
            {formatNumber((1 - data.forecast.model.baselines.growth_persistence.mae_log / data.forecast.model.baselines.seasonal_naive.mae_log) * 100, 1)}%
            {' '}sai số so với seasonal naive và{' '}
            {formatNumber((1 - data.forecast.model.baselines.growth_persistence.mae_log / data.forecast.model.baselines.mean_growth_naive.mae_log) * 100, 1)}%
            {' '}so với mean growth.
            {' '}Dự báo dùng thông tin đến hết {formatQuarter(data.forecast.origin_quarter)}; quý 4 chưa
            công bố nên đây là dự báo ngoài mẫu thật.
          </p>
        </Section>

        {/* Investment → growth */}
        <Section
          title="Đầu tư quý trước có giải thích tăng trưởng quý sau?"
          subtitle={`${growth.selected.algorithm} α=${growth.selected.alpha} · huấn luyện ${growth.rows} · kiểm định ${growth.metrics.n} điểm · rolling-origin ${growth.protocol.test_quarters} quý · mục tiêu: tăng trưởng doanh thu quý t+1`}
          right={<Badge tone={verdictTone(growth.verdict)}>{VERDICT_LABELS[growth.verdict] ?? growth.verdict}</Badge>}
        >
          <div className="ml-stats">
            <Stat label="MAE mô hình" value={`${formatNumber(growth.metrics.mae * 100, 2)} pp`} />
            <Stat label="MAE persistence" value={`${formatNumber(growth.baseline.mae * 100, 2)} pp`} />
            <Stat
              label="Skill so với persistence"
              value={growth.skill_vs_persistence === null ? '—' : formatPercent(growth.skill_vs_persistence)}
              hint="dương mới là tốt hơn baseline"
            />
            <Stat label="Đúng hướng thay đổi" value={`${formatNumber(growth.directional_accuracy * 100, 1)}%`} />
          </div>
          <div className="ml-split">
            <EChart
              option={coefficientChart}
              className="chart-block"
              style={{ height: '320px' }}
              ariaLabel="Hệ số chuẩn hóa của các biến đầu tư trong mô hình tăng trưởng"
            />
            <div className="ml-aside">
              <div className="ml-callout">
                {growth.verdict_text}
                <div className="ml-callout__foot">
                  So với baseline tăng trưởng trung bình: {formatPercent(growth.skill_vs_mean_growth)}{' '}
                  (dương mới là tốt hơn baseline).
                </div>
              </div>
              <div className="ml-caption">
                Hệ số dương lớn nhất: CapEx intensity, biên hoạt động và doanh thu các quý trước đi
                cùng tăng trưởng quý sau trong mẫu này. Đây là liên hệ thống kê, không phải quan hệ
                nhân quả; hệ số không ổn định qua các fold vì n rất nhỏ.
              </div>
              <ul className="ml-list">
                {growth.limitations.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          </div>
        </Section>

        {/* Anomalies */}
        <Section
          title="Ngày bất thường và sự kiện AI"
          subtitle={`Isolation Forest · ${data.anomalies.method.n_estimators} cây · contamination ${data.anomalies.method.contamination * 100}% · cửa sổ ±${data.anomalies.method.window_trading_days} phiên`}
          right={<Badge tone={verdictTone(overlap.verdict)}>{VERDICT_LABELS[overlap.verdict] ?? overlap.verdict}</Badge>}
        >
          <div className="ml-stats">
            <Stat
              label="Ngày bị gắn cờ"
              value={`${data.anomalies.companies.MSFT?.flagged_days ?? 0} + ${data.anomalies.companies.GOOGL?.flagged_days ?? 0}`}
              hint={`trên ${formatNumber(data.anomalies.companies.MSFT?.trading_days ?? 0, 0)} phiên mỗi mã`}
            />
            <Stat label="Sự kiện trùng cửa sổ" value={`${overlap.observed_hits}/${overlap.events}`} hint={`tỷ lệ ${formatPercent(overlap.hit_rate ?? 0)}`} />
            <Stat label="So với ngẫu nhiên" value={`×${formatNumber(overlap.lift, 2)}`} hint={`kỳ vọng ${formatNumber(overlap.expected_hits, 1)} sự kiện`} />
            <Stat label="p-value hoán vị" value={formatPValue(overlap.p_value)} hint={`${formatNumber(overlap.permutation_iterations, 0)} lần hoán vị`} />
          </div>
          <p className="ml-caption">
            Baseline {overlap.baseline.method}: {overlap.baseline.observed_hits}/{overlap.events} sự kiện,
            lift ×{formatNumber(overlap.baseline.lift, 2)}, p = {formatPValue(overlap.baseline.p_value)}.{' '}
            McNemar p = {formatPValue(overlap.comparison.mcnemar_p)} →{' '}
            {overlap.comparison.verdict === 'beats_naive'
              ? 'Isolation Forest tốt hơn baseline.'
              : 'không có khác biệt so với baseline.'}
          </p>
          <EChart
            option={anomalyChart}
            className="chart-block"
            style={{ height: '260px' }}
            ariaLabel="Số ngày bất thường theo tháng của MSFT và GOOGL"
          />
          <div className="ml-table-wrap">
            <table className="ml-table">
              <caption>
                Đối chiếu 18 sự kiện AI đã kiểm chứng với cửa sổ ±{data.anomalies.method.window_trading_days} phiên giao dịch
              </caption>
              <thead>
                <tr>
                  <th scope="col">Ngày</th>
                  <th scope="col">Mã</th>
                  <th scope="col">Sự kiện</th>
                  <th scope="col">Trạng thái</th>
                </tr>
              </thead>
              <tbody>
                {overlap.matches.map((match) => (
                  <tr key={`${match.ticker}-${match.published_date}-${match.title ?? ''}`}>
                    <td className="num">{formatDate(match.published_date)}</td>
                    <td>
                      <Badge tone={match.ticker === 'MSFT' ? 'msft' : 'googl'}>{match.ticker}</Badge>
                    </td>
                    <td className="ml-table__muted">{match.title}</td>
                    <td>
                      {match.matched ? (
                        <Badge tone="positive">Bất thường {match.matched_date ? `· ${formatDate(match.matched_date)}` : ''}</Badge>
                      ) : (
                        <Badge tone="muted">Không trùng</Badge>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Section>

        {/* AI event study */}
        <Section
          title="Sự kiện AI & phản ứng giá"
          subtitle={`Market model · benchmark ${study.benchmark} · cửa sổ [-1,+1], [-5,+5], [0,+20] · n=${study.usable_event_count}`}
          right={<Badge tone="neutral">Exploratory</Badge>}
        >
          {study.available && study.usable ? (
            <>
              <div className="ml-stats">
                <Stat
                  label="Số sự kiện"
                  value={`${study.usable_event_count}/${study.event_count}`}
                  hint="ước lượng được market model"
                />
                <Stat
                  label="CAR trung bình [-1,+1]"
                  value={formatPercent(nearWindow?.mean)}
                  hint={`trung vị ${formatPercent(nearWindow?.median)}`}
                />
                <Stat
                  label="CI 95% CAR [-1,+1]"
                  value={
                    nearWindow?.ci95_low == null || nearWindow?.ci95_high == null
                      ? '—'
                      : `${formatPercent(nearWindow.ci95_low)} → ${formatPercent(nearWindow.ci95_high)}`
                  }
                  hint={`bootstrap ${formatNumber(study.inference?.ci95_iterations ?? 0, 0)} lần`}
                />
                <Stat
                  label="Tỷ lệ CAR dương"
                  value={positiveShare == null ? '—' : `${formatNumber(positiveShare * 100, 0)}%`}
                  hint="cửa sổ [-1,+1]"
                />
                <Stat
                  label="Benchmark"
                  value={study.benchmark}
                  hint={`ước lượng [${study.estimation_window.start}, ${study.estimation_window.end}] phiên · tối thiểu ${study.estimation_window.min_observations}`}
                />
              </div>
              <div className="ml-table-wrap">
                <table className="ml-table">
                  <caption>
                    Abnormal return luỹ kế quanh phiên công bố đầu tiên của {study.event_count} sự kiện AI đã kiểm chứng
                  </caption>
                  <thead>
                    <tr>
                      <th scope="col">Ngày</th>
                      <th scope="col">Mã</th>
                      <th scope="col">Sự kiện</th>
                      <th scope="col">CAR [-1,+1]</th>
                      <th scope="col">CAR [-5,+5]</th>
                      <th scope="col">CAR [0,+20]</th>
                    </tr>
                  </thead>
                  <tbody>
                    {study.events.map((event) => (
                      <tr key={`${event.id ?? event.ticker}-${event.published_date}`}>
                        <td className="num">{formatDate(event.event_date ?? event.published_date)}</td>
                        <td>
                          <Badge tone={event.ticker === 'MSFT' ? 'msft' : 'googl'}>{event.ticker}</Badge>
                        </td>
                        <td className="ml-table__muted">
                          {event.title}
                          {event.status !== 'ok' && (
                            <>
                              {' '}
                              <Badge tone="muted">thiếu dữ liệu</Badge>
                            </>
                          )}
                        </td>
                        <td className="num">{formatPercent(event.car['-1,+1'])}</td>
                        <td className="num">{formatPercent(event.car['-5,+5'])}</td>
                        <td className="num">{formatPercent(event.car['0,+20'])}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {sensitivityComparison && (
                <div
                  className={`ml-callout ml-caption--after${
                    sensitivityComparison.verdict === 'sensitive' ? ' ml-callout--caution' : ''
                  }`}
                >
                  <strong>Độ nhạy quy ước ngày:</strong> CAR [-1,+1] trung bình{' '}
                  {formatPercent(sensitivityComparison.mean_same_day)} nếu dùng phiên đầu tiên sau
                  ngày công bố (p = {formatPValue(sensitivityComparison.p_same_day)}), so với{' '}
                  {formatPercent(sensitivityComparison.mean_next_session)} nếu dời thêm một phiên
                  (p = {formatPValue(sensitivityComparison.p_next_session)}).
                  <div className="ml-callout__foot">{sensitivityComparison.verdict_text}</div>
                </div>
              )}
              {placebo.available && (
                <>
                  <p className="ml-caption ml-caption--after">
                    Placebo {formatNumber(placebo.iterations, 0)} lần rút, mỗi lần {placebo.events_per_draw} ngày
                    ngẫu nhiên cùng mã (loại ±{placebo.exclusion_sessions} phiên quanh sự kiện thật): p ={' '}
                    {formatPValue(placebo.windows['-1,+1']?.p_value)} [-1,+1] ·{' '}
                    {formatPValue(placebo.windows['-5,+5']?.p_value)} [-5,+5] ·{' '}
                    {formatPValue(placebo.windows['0,+20']?.p_value)} [0,+20]; p Holm ={' '}
                    {formatPValue(placebo.windows['-1,+1']?.p_value_holm)} ·{' '}
                    {formatPValue(placebo.windows['-5,+5']?.p_value_holm)} ·{' '}
                    {formatPValue(placebo.windows['0,+20']?.p_value_holm)}. p là tỷ lệ lần rút có CAR trung
                    bình ≥ CAR thật (một phía, Holm cho 3 cửa sổ); null trung bình [-1,+1]{' '}
                    {formatPercent(placebo.windows['-1,+1']?.null_mean)}.
                  </p>
                  {placeboCharts.length > 0 && (
                    <div className="ml-chart-grid">
                      {placeboCharts.map((chart) => (
                        <div key={chart.label}>
                          <p className="ml-caption">
                            Null {chart.label} · quan sát {formatPercent(chart.observed)} · cột xanh = bin chứa CAR
                            thật
                          </p>
                          <EChart
                            option={chart.option}
                            className="chart-block"
                            style={{ height: '200px' }}
                            ariaLabel={`Phân phối CAR trung bình của ${placebo.iterations} lần rút placebo cho cửa sổ ${chart.label}`}
                          />
                        </div>
                      ))}
                    </div>
                  )}
                </>
              )}
              {independence.available && (
                <p className="ml-caption ml-caption--after">
                  Tập không chồng lấn: {independence.event_count}/{study.usable_event_count} sự kiện cách nhau
                  &gt; {independence.separation_sessions} phiên (giữ sự kiện sớm nhất, loại{' '}
                  {independence.dropped_events.length} sự kiện gần nhau) — CAR [-1,+1]{' '}
                  {formatPercent(independence.summary['-1,+1']?.mean)}, p ={' '}
                  {formatPValue(independence.placebo?.windows['-1,+1']?.p_value)}, Holm{' '}
                  {formatPValue(independence.placebo?.windows['-1,+1']?.p_value_holm)}; [-5,+5] p ={' '}
                  {formatPValue(independence.placebo?.windows['-5,+5']?.p_value)}, [0,+20] p ={' '}
                  {formatPValue(independence.placebo?.windows['0,+20']?.p_value)}.
                </p>
              )}
              {benchmarkComparison && (
                <p className="ml-caption ml-caption--after">
                  Benchmark thay thế {benchmarkSensitivity?.benchmark}: CAR [-1,+1] trung bình{' '}
                  {formatPercent(benchmarkComparison.mean_alternative)} (p ={' '}
                  {formatPValue(benchmarkComparison.p_alternative)}), so với{' '}
                  {formatPercent(benchmarkComparison.mean_primary)} khi dùng {study.benchmark} (p ={' '}
                  {formatPValue(benchmarkComparison.p_primary)});{' '}
                  {benchmarkComparison.same_sign === false
                    ? 'hai benchmark cho dấu khác nhau.'
                    : 'hai benchmark cùng dấu.'}
                </p>
              )}
              {categories.length > 0 && (
                <div className="ml-table-wrap">
                  <table className="ml-table">
                    <caption>
                      CAR [-1,+1] theo loại sự kiện — n rất nhỏ, chỉ để mô tả, không kiểm định
                    </caption>
                    <thead>
                      <tr>
                        <th scope="col">Loại sự kiện</th>
                        <th scope="col">n</th>
                        <th scope="col">CAR trung bình</th>
                        <th scope="col">CI 95%</th>
                        <th scope="col">% dương</th>
                      </tr>
                    </thead>
                    <tbody>
                      {categories.map((category) => {
                        const stats = category.summary['-1,+1'];
                        return (
                          <tr key={category.category}>
                            <td>{EVENT_CATEGORY_LABELS[category.category] ?? category.category}</td>
                            <td className="num">{category.event_count}</td>
                            <td className="num">{formatPercent(stats?.mean)}</td>
                            <td className="num">
                              {stats?.ci95_low == null || stats?.ci95_high == null
                                ? '—'
                                : `${formatPercent(stats.ci95_low)} → ${formatPercent(stats.ci95_high)}`}
                            </td>
                            <td className="num">
                              {stats?.positive_share == null
                                ? '—'
                                : `${formatNumber(stats.positive_share * 100, 0)}%`}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
              <p className="ml-caption ml-caption--after">
                Chỉ là tương quan quanh sự kiện; không phải nhân quả hay khuyến nghị đầu tư. n=
                {study.usable_event_count} sự kiện, exploratory
                {independence.available && `; tập không chồng lấn chỉ còn ${independence.event_count} sự kiện`};
                mô hình chỉ có một nhân tố ({study.benchmark}) nên không dùng để giao dịch hay suy rộng ra ngoài
                mẫu.
              </p>
            </>
          ) : (
            <EmptyState>
              {study.reason ??
                (study.available
                  ? 'Không có sự kiện nào ước lượng được market model.'
                  : 'Chưa có dữ liệu event study cho snapshot hiện tại.')}
            </EmptyState>
          )}
        </Section>

        {/* Segments */}
        <Section
          title="Phân nhóm mảng kinh doanh"
          subtitle={
            clusters.available
              ? `K-means k=${clusters.k} · ${clusters.observations} quan sát mảng-quý · silhouette ${formatNumber(clusters.silhouette, 2)} · ARI bootstrap ${formatNumber(clusters.stability?.bootstrap_ari ?? 0, 2)} · chuẩn hóa ${clusters.scaler}`
              : 'Chưa đủ quan sát mảng-quý'
          }
          right={<Badge tone="neutral">Mô tả, không dự báo</Badge>}
        >
          {clusters.available ? (
            <>
              <div className="ml-stats ml-stats--wide">
                {clusters.clusters.map((cluster, index) => (
                  <div
                    key={cluster.id}
                    className="cluster-card"
                    data-cluster={index}
                    style={{ '--cluster-color': clusterColors[index % clusterColors.length] } as React.CSSProperties}
                  >
                    <div className="cluster-card__head">
                      <strong>{cluster.label}</strong>
                      <span className="cluster-card__count">n={cluster.observations}</span>
                    </div>
                    <div className="cluster-card__metrics">
                      Tăng trưởng {formatPercent(cluster.mean_growth)} · tỷ trọng {formatPercent(cluster.mean_share)}
                    </div>
                    <div className="cluster-card__members">
                      {cluster.members.map((member) => `${member.ticker} ${member.segment_name}`).join(' · ')}
                    </div>
                  </div>
                ))}
              </div>
              <EChart
                option={clusterChart}
                className="chart-block"
                style={{ height: '340px' }}
                ariaLabel="Phân tán tăng trưởng và tỷ trọng doanh thu của các mảng kinh doanh theo cụm"
              />
              <div className="ml-table-wrap">
                <table className="ml-table">
                  <caption>
                    Đóng góp vào thay đổi doanh thu hợp nhất, từ quan sát đầu đến quan sát cuối của mỗi mảng
                  </caption>
                  <thead>
                    <tr>
                      <th scope="col">Mảng</th>
                      <th scope="col">Quý gần nhất</th>
                      <th scope="col">Tăng trưởng</th>
                      <th scope="col">Tỷ trọng</th>
                      <th scope="col">Δ tỷ trọng</th>
                      <th scope="col">Đóng góp tăng trưởng</th>
                    </tr>
                  </thead>
                  <tbody>
                    {[...clusters.drivers]
                      .sort((a, b) => (b.growth_contribution ?? -1) - (a.growth_contribution ?? -1))
                      .map((driver) => (
                        <tr key={`${driver.ticker}-${driver.segment_name}`}>
                          <td>
                            <Badge tone={driver.ticker === 'MSFT' ? 'msft' : 'googl'}>{driver.ticker}</Badge>{' '}
                            <span>{driver.segment_name}</span>
                          </td>
                          <td className="num">{formatQuarter(driver.latest_quarter)}</td>
                          <td className="num">{formatPercent(driver.latest_growth)}</td>
                          <td className="num">{formatPercent(driver.latest_share)}</td>
                          <td className="num">{formatPercent(driver.share_change)}</td>
                          <td className="num">
                            {driver.growth_contribution === null ? '—' : formatPercent(driver.growth_contribution)}
                          </td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            <EmptyState>{clusters.reason ?? 'Chưa đủ quan sát mảng-quý để phân cụm.'}</EmptyState>
          )}
        </Section>

        {/* Model cards + provenance */}
        <Section
          title="Thẻ mô hình & khả năng tái lập"
          subtitle="Mỗi mô hình ghi rõ thuật toán, siêu tham số, cỡ mẫu, điểm số ngoài mẫu và baseline"
          right={<Badge tone="muted"><FlaskConical size={11} /> experimental</Badge>}
        >
          <div className="ml-table-wrap">
            <table className="ml-table">
              <thead>
                <tr>
                  <th scope="col">Mô hình</th>
                  <th scope="col">Thuật toán</th>
                  <th scope="col">Quan sát kiểm định</th>
                  <th scope="col">Điểm chính</th>
                  <th scope="col">Baseline</th>
                  <th scope="col">Kết luận</th>
                </tr>
              </thead>
              <tbody>
                {data.model_cards.map((card) => (
                  <tr key={card.id}>
                    <td className="ml-table__strong">{card.name}</td>
                    <td className="ml-table__muted">
                      {card.algorithm}
                      {card.hyperparameters.alpha !== undefined && ` · α=${card.hyperparameters.alpha}`}
                      {card.hyperparameters.k !== undefined && ` · k=${card.hyperparameters.k}`}
                    </td>
                    <td className="num">{formatNumber(card.rows, 0)}</td>
                    <td className="num">
                      {card.primary_metric}: {card.primary_value === null ? '—' : formatNumber(card.primary_value, 4)}
                    </td>
                    <td className="num">
                      {card.baseline_value === null ? '—' : formatNumber(card.baseline_value, 4)}
                    </td>
                    <td>
                      <Badge tone={verdictTone(card.verdict)}>{VERDICT_LABELS[card.verdict] ?? card.verdict}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="ml-prov">
            <div className="ml-prov__col">
              <div className="ml-prov__head">
                <Hash size={12} /> SHA-256 đầu vào
              </div>
              {Object.entries(data.inputs.sha256).map(([name, digest]) => (
                <div key={name} className="ml-hash-row">
                  <span>{name}</span>
                  <span title={digest}>{digest.slice(0, 12)}…</span>
                </div>
              ))}
            </div>
            <div className="ml-prov__col">
              <div className="ml-prov__head">
                <ShieldCheck size={12} /> Môi trường & dữ liệu
              </div>
              <div>Python {data.environment.python} · scikit-learn {data.environment.scikit_learn}</div>
              <div>numpy {data.environment.numpy} · pandas {data.environment.pandas}</div>
              <div>
                {data.inputs.rows.financial_quarters} quý · {data.inputs.rows.ai_events} sự kiện AI ·{' '}
                {data.inputs.rows.prices.MSFT} phiên MSFT / {data.inputs.rows.prices.GOOGL} phiên GOOGL
              </div>
              <div>seed {data.environment.seeds.global}</div>
            </div>
          </div>

          <div className="ml-warnings">
            {data.warnings.map((warning) => (
              <div key={warning} className="ml-warning">
                <AlertTriangle size={12} />
                <span>{warning}</span>
              </div>
            ))}
          </div>
        </Section>
      </div>
    </Layout>
  );
};
