import React, { useState, useMemo, useCallback } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Layout } from '../../components/shell/Layout';
import { useFinancials } from '../../data/hooks';
import { EChart } from '../../components/charts/EChart';
import { getThemeColors, getEChartsBaseOption } from '../../lib/echarts-theme';
import { formatPercent, formatDate, formatNumber } from '../../lib/format';
import { Skeleton } from '../../components/ui/Skeleton';
import { Segmented } from '../../components/ui/Segmented';
import { Tooltip } from '../../components/ui/Tooltip';
import { Badge } from '../../components/ui/Badge';
import { EmptyState } from '../../components/ui/EmptyState';
import type { ECharts } from 'echarts/core';
import { ExternalLink, AlertTriangle, Search } from 'lucide-react';
import { i18n } from '../../i18n/vi';
import { useThemeMode } from '../../lib/use-theme-mode';
import { getCompanyFilter } from '../../lib/filters';

type SortKey = 'calendar_key' | 'ticker' | 'revenue';

/** Charts on this page share the quarter axis, so they share one sync group. */
const CHART_GROUP = 'financials-quarters';

function Sparkline({ values, label }: { values: Array<number | null | undefined>; label: string }) {
  const valid = values.filter((value): value is number => typeof value === 'number' && Number.isFinite(value));
  if (valid.length < 2) {
    return <span aria-label={`${label}: chưa đủ dữ liệu`}>—</span>;
  }

  const min = Math.min(...valid);
  const range = Math.max(...valid) - min || 1;
  const points = values.map((value, index) => {
    if (typeof value !== 'number' || !Number.isFinite(value)) return null;
    return `${(index / Math.max(values.length - 1, 1)) * 80},${22 - ((value - min) / range) * 20}`;
  });
  const segments = points.slice(1).flatMap((point, index) =>
    point && points[index]
      ? [`M${points[index]} L${point}`]
      : []
  );

  return (
    <svg
      role="img"
      aria-label={label}
      viewBox="0 0 80 24"
      width="80"
      height="24"
      focusable="false"
    >
      <path d={segments.join(' ')} fill="none" stroke="var(--accent)" strokeWidth="1.5" />
    </svg>
  );
}

export const FinancialsPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedCompany = getCompanyFilter(searchParams.get('company'));

  const { data, loading, error } = useFinancials();
  const requestedQuarter = searchParams.get('q');
  const selectedQuarter = data?.quarters.some((quarter) => quarter.calendar_key === requestedQuarter)
    ? requestedQuarter
    : undefined;
  const rangeFrom = searchParams.get('from');
  const rangeTo = searchParams.get('to');

  const [activeMetric, setActiveMetric] = useState<string>('revenue_growth_yoy');
  const [searchFilter, setSearchFilter] = useState('');
  const [sort, setSort] = useState<{ key: SortKey; direction: 'ascending' | 'descending' }>({
    key: 'calendar_key',
    direction: 'descending',
  });

  const isDark = useThemeMode();
  const colors = getThemeColors(isDark);

  const METRIC_TABS = [
    { value: 'revenue_growth_yoy', label: 'Tăng trưởng DT (YoY)' },
    { value: 'operating_margin', label: 'Biên lợi nhuận HĐ' },
    { value: 'fcf_margin', label: 'Biên FCF' },
    { value: 'rd_intensity', label: 'Tỷ trọng R&D' },
    { value: 'capex_intensity', label: 'Tỷ trọng CapEx' },
    { value: 'roe', label: 'ROE' },
    { value: 'roic', label: 'ROIC' },
  ];

  const calendarKeys = useMemo(
    () => [...new Set(data?.quarters.map((quarter) => quarter.calendar_key) ?? [])].sort(),
    [data]
  );

  /** Index bounds of the brushed range, or null when no valid range is set. */
  const rangeBounds = useMemo<[number, number] | null>(() => {
    if (!rangeFrom || !rangeTo) return null;
    const left = calendarKeys.indexOf(rangeFrom);
    const right = calendarKeys.indexOf(rangeTo);
    if (left < 0 || right < 0) return null;
    return [Math.min(left, right), Math.max(left, right)];
  }, [calendarKeys, rangeFrom, rangeTo]);

  const zoomOption = useMemo(
    () => (rangeBounds
      ? [{
          type: 'inside' as const,
          xAxisIndex: 0,
          startValue: rangeBounds[0],
          endValue: rangeBounds[1],
          zoomOnMouseWheel: 'shift' as const,
          moveOnMouseWheel: false,
          moveOnMouseMove: false,
        }]
      : []),
    [rangeBounds]
  );

  const applyRange = useCallback((from: string, to: string) => {
    setSearchParams((current) => {
      const next = new URLSearchParams(current);
      if (from === to) {
        next.set('q', from);
        next.delete('from');
        next.delete('to');
      } else {
        next.set('from', from);
        next.set('to', to);
      }
      return next;
    }, { replace: true });
  }, [setSearchParams]);

  /** Chart zoom writes back to the URL so the ruler and table follow it. */
  const handleChartReady = useCallback((chart: ECharts) => {
    chart.on('dataZoom', () => {
      const option = chart.getOption() as unknown as { dataZoom?: Array<{ startValue?: number; endValue?: number }> };
      const zoom = option.dataZoom?.[0];
      if (!zoom) return;
      const fromIndex = Math.round(Number(zoom.startValue));
      const toIndex = Math.round(Number(zoom.endValue));
      const from = calendarKeys[fromIndex];
      const to = calendarKeys[toIndex];
      if (!from || !to) return;
      if (from === rangeFrom && to === rangeTo) return;
      applyRange(from, to);
    });
  }, [applyRange, calendarKeys, rangeFrom, rangeTo]);

  // Align both companies by calendar quarter so missing periods never shift values.
  const chartOption = useMemo(() => {
    if (!data?.quarters) return {};
    const baseOpt = getEChartsBaseOption(isDark);

    const quartersByCompany = {
      MSFT: new Map(data.quarters.filter((q) => q.ticker === 'MSFT').map((q) => [q.calendar_key, q])),
      GOOGL: new Map(data.quarters.filter((q) => q.ticker === 'GOOGL').map((q) => [q.calendar_key, q])),
    };
    const getValues = (ticker: 'MSFT' | 'GOOGL') => calendarKeys.map((key) => {
      const value = quartersByCompany[ticker].get(key)?.derived_metrics?.[activeMetric];
      return value !== null && value !== undefined ? Number((value * 100).toFixed(1)) : null;
    });

    const series = [];

    if (selectedCompany === 'BOTH' || selectedCompany === 'MSFT') {
      series.push({
        name: 'Microsoft (MSFT)',
        type: 'line',
        data: getValues('MSFT'),
        itemStyle: { color: colors.msft },
        lineStyle: { width: 2, color: colors.msft },
        showSymbol: true,
        symbol: 'circle',
        symbolSize: 6,
        ...(selectedQuarter ? {
          markLine: {
            silent: true,
            symbol: 'none',
            lineStyle: { color: colors.textMuted, type: 'dashed' },
            label: { formatter: selectedQuarter, color: colors.textMuted },
            data: [{ xAxis: selectedQuarter }],
          },
        } : {}),
      });
    }

    if (selectedCompany === 'BOTH' || selectedCompany === 'GOOGL') {
      series.push({
        name: 'Alphabet (GOOGL)',
        type: 'line',
        data: getValues('GOOGL'),
        itemStyle: { color: colors.googl },
        lineStyle: { width: 2, color: colors.googl },
        showSymbol: true,
        symbol: 'rect',
        symbolSize: 6,
        ...(selectedQuarter ? {
          markLine: {
            silent: true,
            symbol: 'none',
            lineStyle: { color: colors.textMuted, type: 'dashed' },
            label: { formatter: selectedQuarter, color: colors.textMuted },
            data: [{ xAxis: selectedQuarter }],
          },
        } : {}),
      });
    }

    return {
      ...baseOpt,
      tooltip: {
        ...baseOpt.tooltip,
        formatter: (params: Array<{ axisValue: string; marker: string; seriesName: string; value: number | null }>) => {
          if (!params || !params.length) return '';
          const rows = params.map((p) => `<div style="display:flex; justify-content:space-between; gap:16px;">
              <span>${p.marker} ${p.seriesName}</span>
              <span style="font-weight:600; font-variant-numeric:tabular-nums;">${p.value !== null ? `${String(p.value).replace('.', ',')}%` : '—'}</span>
            </div>`).join('');
          return `<div style="font-size:12px; color:#9AA3AE; margin-bottom:4px;">Quý ${params[0]?.axisValue}</div>${rows}`;
        },
      },
      legend: {
        ...baseOpt.legend,
        data: series.map((s) => s.name),
        formatter: (name: string) => (name.includes('(MSFT)') ? 'MSFT' : 'GOOGL'),
      },
      xAxis: {
        ...baseOpt.xAxis,
        type: 'category',
        data: calendarKeys,
        axisLabel: { ...baseOpt.xAxis.axisLabel, hideOverlap: true },
      },
      yAxis: {
        ...baseOpt.yAxis,
        name: '%',
        type: 'value',
      },
      dataZoom: zoomOption,
      series,
    };
  }, [data, activeMetric, selectedCompany, selectedQuarter, isDark, colors, calendarKeys, zoomOption]);

  /** Absolute revenue on the same quarter axis: crosshair and zoom stay in sync. */
  const revenueChartOption = useMemo(() => {
    if (!data?.quarters) return {};
    const baseOpt = getEChartsBaseOption(isDark);
    const byCompany = {
      MSFT: new Map(data.quarters.filter((q) => q.ticker === 'MSFT').map((q) => [q.calendar_key, q])),
      GOOGL: new Map(data.quarters.filter((q) => q.ticker === 'GOOGL').map((q) => [q.calendar_key, q])),
    };
    const values = (ticker: 'MSFT' | 'GOOGL') => calendarKeys.map((key) => {
      const revenue = byCompany[ticker].get(key)?.metrics?.revenue?.value;
      return typeof revenue === 'number' ? Number(revenue.toFixed(0)) : null;
    });

    const series = [];
    if (selectedCompany === 'BOTH' || selectedCompany === 'MSFT') {
      series.push({
        name: 'Microsoft (MSFT)',
        type: 'bar',
        data: values('MSFT'),
        itemStyle: { color: colors.msft, borderRadius: [3, 3, 0, 0] },
        barMaxWidth: 14,
        barGap: '12%',
        barCategoryGap: '32%',
      });
    }
    if (selectedCompany === 'BOTH' || selectedCompany === 'GOOGL') {
      series.push({
        name: 'Alphabet (GOOGL)',
        type: 'bar',
        data: values('GOOGL'),
        itemStyle: { color: colors.googl, borderRadius: [3, 3, 0, 0] },
        barMaxWidth: 14,
      });
    }

    return {
      ...baseOpt,
      grid: { ...baseOpt.grid, top: 8 },
      legend: { ...baseOpt.legend, show: false },
      tooltip: {
        ...baseOpt.tooltip,
        valueFormatter: (value: number) => (value === null ? '—' : `${formatNumber(value)} M$`),
      },
      xAxis: {
        ...baseOpt.xAxis,
        type: 'category',
        data: calendarKeys,
        axisLabel: { ...baseOpt.xAxis.axisLabel, hideOverlap: true },
      },
      yAxis: {
        ...baseOpt.yAxis,
        type: 'value',
        min: 0,
        axisLabel: { ...baseOpt.yAxis.axisLabel, formatter: (value: number) => formatNumber(value, 0) },
      },
      dataZoom: zoomOption,
      series,
    };
  }, [data, selectedCompany, isDark, colors, calendarKeys, zoomOption]);

  // Filtered quarters for data table (UI-13)
  const filteredQuarters = useMemo(() => {
    if (!data?.quarters) return [];
    const filtered = data.quarters.filter((q) => {
      const matchCompany = selectedCompany === 'BOTH' || q.ticker === selectedCompany;
      const matchSearch =
        !searchFilter ||
        q.calendar_key.toLowerCase().includes(searchFilter.toLowerCase()) ||
        q.ticker.toLowerCase().includes(searchFilter.toLowerCase());
      const inRange = !rangeBounds
        ? true
        : (() => {
            const index = calendarKeys.indexOf(q.calendar_key);
            return index >= rangeBounds[0] && index <= rangeBounds[1];
          })();
      return matchCompany && matchSearch && inRange;
    });

    return filtered.sort((left, right) => {
      const leftValue = sort.key === 'revenue'
        ? left.metrics?.revenue?.value ?? Number.NEGATIVE_INFINITY
        : left[sort.key];
      const rightValue = sort.key === 'revenue'
        ? right.metrics?.revenue?.value ?? Number.NEGATIVE_INFINITY
        : right[sort.key];
      const comparison = typeof leftValue === 'number' && typeof rightValue === 'number'
        ? leftValue - rightValue
        : String(leftValue).localeCompare(String(rightValue));
      return sort.direction === 'ascending' ? comparison : -comparison;
    });
  }, [data, selectedCompany, searchFilter, sort, rangeBounds, calendarKeys]);

  const setSortKey = (key: SortKey) => {
    setSort((current) => ({
      key,
      direction: current.key === key && current.direction === 'ascending' ? 'descending' : 'ascending',
    }));
  };

  // Cloud segments comparison (FR-21)
  const cloudSegments = useMemo(() => {
    if (!data?.segments) return [];
    return data.segments.filter(
      (segment) =>
        segment.comparable &&
        (selectedCompany === 'BOTH' || segment.ticker === selectedCompany) &&
        (segment.segment_name.includes('Cloud') || segment.segment_name.includes('Intelligent'))
    );
  }, [data, selectedCompany]);

  return (
    <Layout
      pageTitle={i18n.nav.financials}
      pageKicker="Hiệu quả kinh doanh"
      pageSubtitle="Doanh thu, biên lợi nhuận, dòng tiền, R&D và CapEx theo từng quý, đã quy đổi về quý lịch."
      dataErrors={[error]}
      showCompanyFilter
      showQuarterRuler
    >
      <div className="stack">
        {/* Metric Selector Tabs */}
        <section className="panel">
          <div className="panel__head panel__head--center">
            <div>
              <h2 className="panel__title">Chỉ số tài chính &amp; Hiệu quả vốn</h2>
              <p className="panel__sub">Quy đổi năm tài chính về quý lịch (Calendar Quarter)</p>
            </div>
            <Segmented
              ariaLabel="Chỉ số tài chính"
              options={METRIC_TABS}
              value={activeMetric}
              onChange={setActiveMetric}
              size="sm"
            />
          </div>

          {loading ? (
            <Skeleton height={360} />
          ) : data?.quarters?.length ? (
            <EChart
              option={chartOption}
              className="chart-block"
              style={{ height: '360px' }}
              ariaLabel={`So sánh ${activeMetric} theo quý`}
              groupId={CHART_GROUP}
              onChartReady={handleChartReady}
            />
          ) : <EmptyState>Chưa có dữ liệu tài chính để hiển thị biểu đồ.</EmptyState>}
        </section>

        {/* Absolute revenue on the same quarter axis */}
        {!loading && data?.quarters?.length ? (
          <section className="panel">
            <div className="panel__head panel__head--tight">
              <div>
                <h2 className="panel__title">Doanh thu theo quý</h2>
                <p className="panel__sub">
                  Giá trị tuyệt đối (triệu USD) — cùng trục quý với biểu đồ chỉ số, kéo thước quý để thu hẹp cả hai
                </p>
              </div>
            </div>
            <EChart
              option={revenueChartOption}
              className="chart-block"
              style={{ height: '240px' }}
              ariaLabel={`Doanh thu theo quý của ${selectedCompany === 'BOTH' ? 'MSFT và GOOGL' : selectedCompany}`}
              groupId={CHART_GROUP}
              onChartReady={handleChartReady}
            />
          </section>
        ) : null}

        {/* Section 2: Cloud Segments Comparison (FR-21) */}
        {cloudSegments.length > 0 && (
          <section className="panel">
            <div className="panel__head panel__head--tight panel__head--center">
              <div>
                <h3 className="panel__title panel__title--sm">Phân khúc Đám mây (Cloud Segment)</h3>
                <p className="panel__sub">
                  Doanh thu phân khúc được công bố; chỉ hiển thị các kỳ có phạm vi tương đương.
                </p>
              </div>
            </div>

            <div className="table-scroll">
              <table className="data-table">
                <thead>
                  <tr>
                    <th scope="col">Quý lịch</th>
                    <th scope="col">Công ty</th>
                    <th scope="col">Phân khúc</th>
                    <th scope="col" className="right">Doanh thu ($M)</th>
                    <th scope="col" className="center">Tính tương thích</th>
                  </tr>
                </thead>
                <tbody>
                  {cloudSegments.map((seg, idx) => (
                    <tr key={idx}>
                      <td className="num-left">{seg.calendar_key}</td>
                      <td>
                        <Badge tone={seg.ticker === 'MSFT' ? 'msft' : 'googl'}>{seg.ticker}</Badge>
                      </td>
                      <td>{seg.segment_name}</td>
                      <td className="num">{formatNumber(seg.value_musd)}</td>
                      <td className="center">
                        <Badge tone="positive">Tương đương</Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {/* Section 3: Interactive Metrics Table with Source Links & Low-Quality Flags (UI-13, FR-65) */}
        <section className="panel">
          <div className="panel__head panel__head--center">
            <div>
              <h3 className="panel__title panel__title--sm">Bảng chi tiết chỉ số báo cáo tài chính</h3>
              <p className="panel__sub">
                Truy vết từng dòng số liệu kèm ngày kết thúc kỳ thực tế và liên kết SEC 10-Q/10-K
              </p>
            </div>

            <div className="search-field">
              <Search size={14} aria-hidden="true" />
              <input
                type="text"
                name="financial-quarter-search"
                aria-label="Tìm theo quý hoặc mã cổ phiếu"
                autoComplete="off"
                placeholder="Tìm theo quý hoặc mã..."
                className="field-input"
                value={searchFilter}
                onChange={(e) => setSearchFilter(e.target.value)}
              />
              {searchFilter && (
                <button
                  type="button"
                  onClick={() => setSearchFilter('')}
                  className="text-button"
                >
                  Xóa tìm kiếm
                </button>
              )}
            </div>
          </div>

          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col" aria-sort={sort.key === 'calendar_key' ? sort.direction : 'none'}>
                    <button type="button" className="sort-button" onClick={() => setSortKey('calendar_key')}>Quý</button>
                  </th>
                  <th scope="col">Kỳ thực</th>
                  <th scope="col" aria-sort={sort.key === 'ticker' ? sort.direction : 'none'}>
                    <button type="button" className="sort-button" onClick={() => setSortKey('ticker')}>Mã</button>
                  </th>
                  <th scope="col" className="right" aria-sort={sort.key === 'revenue' ? sort.direction : 'none'}>
                    <button type="button" className="sort-button" onClick={() => setSortKey('revenue')}>Doanh thu</button>
                  </th>
                  <th scope="col" className="right">Tăng trưởng YoY</th>
                  <th scope="col" className="right">Biên HĐ</th>
                  <th scope="col" className="right">Biên FCF</th>
                  <th scope="col" className="right">R&amp;D</th>
                  <th scope="col" className="right">CapEx</th>
                  <th scope="col" className="center">Xu hướng doanh thu</th>
                  <th scope="col" className="center">Nguồn</th>
                </tr>
              </thead>
              <tbody>
                {filteredQuarters.length === 0 ? (
                  <tr>
                    <td colSpan={11} role="status" className="empty-cell">
                      {searchFilter ? 'Không tìm thấy kỳ phù hợp. Thử tìm theo quý hoặc mã MSFT, GOOGL.' : 'Không có dữ liệu cho doanh nghiệp hoặc kỳ đã chọn.'}
                    </td>
                  </tr>
                ) : filteredQuarters.map((q, idx) => {
                  const rev = q.metrics?.revenue;
                  const isLowQuality = rev?.quality === 'low';
                  const revGrowth = q.derived_metrics?.revenue_growth_yoy;
                  const opMargin = q.derived_metrics?.operating_margin;
                  const fcfMargin = q.derived_metrics?.fcf_margin;
                  const rdInt = q.derived_metrics?.rd_intensity;
                  const capexInt = q.derived_metrics?.capex_intensity;

                  return (
                    <tr
                      key={idx}
                      aria-current={q.calendar_key === selectedQuarter ? 'true' : undefined}
                    >
                      <td className="num-left">{q.calendar_key}</td>
                      <td className="meta">{formatDate(q.period_end)}</td>
                      <td>
                        <Badge tone={q.ticker === 'MSFT' ? 'msft' : 'googl'}>{q.ticker}</Badge>
                      </td>
                      <td className="num">
                        <span className="cell-inline">
                          {isLowQuality && (
                            <Tooltip content="Số liệu sơ bộ; cần đối chiếu lại">
                              <AlertTriangle size={12} style={{ color: 'var(--neu)' }} />
                            </Tooltip>
                          )}
                          {formatNumber(rev?.value)}
                        </span>
                      </td>
                      <td className="num">{formatPercent(revGrowth)}</td>
                      <td className="num">{formatPercent(opMargin)}</td>
                      <td className="num">{formatPercent(fcfMargin)}</td>
                      <td className="num">{formatPercent(rdInt)}</td>
                      <td className="num">{formatPercent(capexInt)}</td>
                      <td className="center">
                        <Sparkline
                          label={`${q.ticker} doanh thu qua các quý đến ${q.calendar_key}`}
                          values={(data?.quarters ?? [])
                            .filter((quarter) => quarter.ticker === q.ticker)
                            .sort((left, right) => left.calendar_key.localeCompare(right.calendar_key))
                            .map((quarter) => quarter.metrics?.revenue?.value)}
                        />
                      </td>
                      <td className="center">
                        {rev?.source_url ? (
                          <a
                            href={rev.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="link-quiet"
                            aria-label={`Xem nguồn doanh thu ${q.ticker} ${q.calendar_key}`}
                            title="Mở hồ sơ SEC EDGAR"
                          >
                            <ExternalLink size={13} />
                          </a>
                        ) : (
                          '—'
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </Layout>
  );
};
