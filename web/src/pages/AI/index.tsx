import React, { useState, useMemo } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Layout } from '../../components/shell/Layout';
import { useAIAnalysis, useMLModels } from '../../data/hooks';
import { EChart } from '../../components/charts/EChart';
import { getThemeColors, getEChartsBaseOption } from '../../lib/echarts-theme';
import { formatPValue, formatDate, formatPercent } from '../../lib/format';
import { Skeleton } from '../../components/ui/Skeleton';
import { Badge } from '../../components/ui/Badge';
import { EmptyState } from '../../components/ui/EmptyState';
import { ExternalLink, Sparkles, Clock } from 'lucide-react';
import { i18n } from '../../i18n/vi';
import { useThemeMode } from '../../lib/use-theme-mode';
import { getCompanyFilter } from '../../lib/filters';

export const AIPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedCompany = getCompanyFilter(searchParams.get('company'));
  const selectedCompanies: Array<'MSFT' | 'GOOGL'> = selectedCompany === 'BOTH'
    ? ['MSFT', 'GOOGL']
    : [selectedCompany];

  const { data, loading, error } = useAIAnalysis();
  const { data: ml } = useMLModels();
  const eventStudy = ml?.event_study;

  // Lag slider k = 0..4 (UI-12)
  const requestedLag = Number(searchParams.get('lag'));
  const lagK = Number.isInteger(requestedLag) && requestedLag >= 0 && requestedLag <= 4
    ? requestedLag
    : 1;
  const [selectedEventIndex, setSelectedEventIndex] = useState<number | null>(null);

  const handleLagChange = (nextLag: number) => {
    const nextParams = new URLSearchParams(searchParams);
    nextParams.set('lag', String(nextLag));
    setSearchParams(nextParams, { replace: true });
  };

  const isDark = useThemeMode();
  const colors = getThemeColors(isDark);

  // Quarterly AI Indicators Chart with Events Overlay
  const indicatorsChartOption = useMemo(() => {
    if (!data?.indicators) return {};
    const baseOpt = getEChartsBaseOption(isDark);
    const quarters = [...new Set(selectedCompanies.flatMap((company) =>
      data.indicators[company].map((item) => item.calendar_key)
    ))].sort();
    const indicatorsByCompany = selectedCompanies.map((company) => {
      const byQuarter = new Map(data.indicators[company].map((item) => [item.calendar_key, item]));
      return { company, byQuarter };
    });

    return {
      ...baseOpt,
      tooltip: {
        ...baseOpt.tooltip,
        trigger: 'axis',
      },
      legend: {
        ...baseOpt.legend,
        data: selectedCompanies.flatMap((company) => [`${company} · R&D`, `${company} · CapEx`]),
      },
      xAxis: {
        ...baseOpt.xAxis,
        type: 'category',
        data: quarters,
      },
      yAxis: {
        ...baseOpt.yAxis,
        name: '%',
        type: 'value',
      },
      series: indicatorsByCompany.flatMap(({ company, byQuarter }) => {
        const color = company === 'MSFT' ? colors.msft : colors.googl;
        const seriesData = (key: 'rd_growth_yoy' | 'capex_growth_yoy') => quarters.map((quarter) => {
          const value = byQuarter.get(quarter)?.[key];
          return value !== null && value !== undefined ? Number((value * 100).toFixed(1)) : null;
        });
        return [
          {
            name: `${company} · R&D`,
            type: 'line',
            data: seriesData('rd_growth_yoy'),
            itemStyle: { color },
            lineStyle: { width: 2, color },
            showSymbol: true,
            symbol: 'circle',
            symbolSize: 6,
          },
          {
            name: `${company} · CapEx`,
            type: 'line',
            data: seriesData('capex_growth_yoy'),
            itemStyle: { color },
            lineStyle: { width: 2, color, type: 'dashed' },
            showSymbol: true,
            symbol: 'rect',
            symbolSize: 6,
          },
        ];
      }),
    };
  }, [data, selectedCompany, isDark, colors]);

  const rows = ['rd_growth_yoy', 'capex_growth_yoy'];
  const cols = ['revenue_growth_yoy', 'fcf_growth_yoy', 'operating_margin', 'stock_return_quarter'];

  const getColLabel = (c: string) => {
    switch (c) {
      case 'revenue_growth_yoy': return 'Tăng trưởng DT';
      case 'fcf_growth_yoy': return 'Tăng trưởng FCF';
      case 'operating_margin': return 'Biên HĐ';
      case 'stock_return_quarter': return 'Lợi suất CP';
      default: return c;
    }
  };

  const getRowLabel = (r: string) => {
    switch (r) {
      case 'rd_growth_yoy': return 'Tăng trưởng R&D';
      case 'capex_growth_yoy': return 'Tăng trưởng CapEx';
      default: return r;
    }
  };

  return (
    <Layout
      pageTitle={i18n.nav.ai}
      pageKicker="Đầu tư AI"
      pageSubtitle="Tương quan có độ trễ giữa R&D, CapEx và kết quả kinh doanh. Đây là tương quan, không phải quan hệ nhân quả."
      dataErrors={[error]}
      showCompanyFilter
    >
      <div className="stack">
        {/* Section 1: Lagged Correlation Matrix Heatmap (UI-12, FR-30) */}
        <section className="panel panel--wide">
          <div className="panel__head">
            <div>
              <h2 className="panel__title">Ma trận tương quan đầu tư AI</h2>
              <p className="panel__sub">
                Chi tiêu R&amp;D, CapEx liên hệ thế nào với các chỉ số tài chính sau k quý
              </p>
              {selectedCompany === 'BOTH' && (
                <div className="chip-row" aria-label="Chú giải doanh nghiệp">
                  {[
                    { ticker: 'MSFT', name: 'Microsoft', color: 'var(--msft)' },
                    { ticker: 'GOOGL', name: 'Alphabet', color: 'var(--googl)' },
                  ].map((company) => (
                    <span key={company.ticker} className="chip-row__item">
                      <span aria-hidden="true" className="dot" style={{ backgroundColor: company.color }} />
                      {company.name} ({company.ticker})
                    </span>
                  ))}
                </div>
              )}
            </div>

            {/* Slider k = 0..4 with keyboard support */}
            <div className="lag-control">
              <Clock size={15} aria-hidden="true" />
              <label htmlFor="lag-slider">
                Độ trễ
                <strong>{lagK} quý</strong>
              </label>
              <input
                id="lag-slider"
                type="range"
                min="0"
                max="4"
                step="1"
                value={lagK}
                onChange={(e) => handleLagChange(Number(e.target.value))}
                aria-valuemin={0}
                aria-valuemax={4}
                aria-valuenow={lagK}
                aria-label="Chọn độ trễ k quý"
              />
            </div>
          </div>

          {loading ? (
            <Skeleton height={200} />
          ) : data ? (
            <div className="table-scroll">
              <div role="table" aria-label="Ma trận tương quan theo doanh nghiệp" className="ai-matrix">
                <div role="row" className="ai-matrix__row">
                  <div role="columnheader" />
                  {cols.map((col) => (
                    <div key={col} role="columnheader" className="ai-matrix__col">
                      {getColLabel(col)}
                    </div>
                  ))}
                </div>

                {rows.map((rowKey) => (
                  <div key={rowKey} role="row" className="ai-matrix__row">
                    <div role="rowheader" className="ai-matrix__rowhead">
                      {getRowLabel(rowKey)}
                    </div>

                    {cols.map((colKey) => (
                      <div key={colKey} role="cell" className="ai-cell">
                        {selectedCompanies.map((company) => {
                          const item = data?.correlations.find(
                            (correlation) => correlation.ticker === company
                              && correlation.lag === lagK
                              && correlation.x === rowKey
                              && correlation.y === colKey
                          );
                          const r = item?.statistic;
                          const n = item?.n;
                          const pAdjusted = item?.p_adjusted ?? item?.p_value;

                          return (
                            <div
                              key={company}
                              data-company={company}
                              className="ai-company"
                              aria-label={`${company}, r ${r !== undefined ? r.toFixed(2) : 'không có dữ liệu'}, p ${item ? formatPValue(pAdjusted) : 'không có dữ liệu'}, n ${n ?? 'không có dữ liệu'}${n !== undefined && n < 30 ? ', mẫu nhỏ' : ''}`}
                            >
                              <div className="ai-company__head">
                                <span className="ai-company__name">{company}</span>
                                <span className="ai-company__value">
                                  r = {r !== undefined ? r.toFixed(2).replace('.', ',') : '—'}
                                </span>
                              </div>
                              <div className="ai-company__meta">
                                <span>p = {item ? formatPValue(pAdjusted) : '—'}</span>
                                <span>n = {n ?? '—'}{n !== undefined && n < 30 ? '*' : ''}</span>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            </div>
          ) : <EmptyState>Chưa có dữ liệu tương quan cho doanh nghiệp đã chọn.</EmptyState>}

          <div className="panel__footnote">
            <strong>r</strong> là hệ số tương quan · <strong>p</strong> là xác suất đã hiệu chỉnh ·{' '}
            <strong>n</strong> là số quan sát · * mẫu nhỏ (dưới 30), chỉ mang tính tham khảo.
          </div>
        </section>

        {/* Section 2: Quarterly AI Indicators */}
        <section className="panel">
          <div className="panel__head panel__head--tight">
            <div>
              <h3 className="panel__title panel__title--sm">
                Tăng trưởng R&amp;D và CapEx theo quý{selectedCompany === 'BOTH' ? '' : ` (${selectedCompany})`}
              </h3>
              <p className="panel__sub">Chỉ số đầu vào chi tiêu hạ tầng &amp; nghiên cứu AI</p>
            </div>
          </div>
          {loading ? (
            <Skeleton height={320} />
          ) : selectedCompanies.some((company) => (data?.indicators[company].length ?? 0) > 0) ? (
            <EChart
              option={indicatorsChartOption}
              className="chart-block"
              style={{ height: '320px' }}
              ariaLabel={`Tăng trưởng R&D và CapEx theo quý của ${selectedCompanies.join(' và ')}`}
            />
          ) : <EmptyState>Chưa có dữ liệu chi tiêu R&D và CapEx.</EmptyState>}
        </section>

        {/* Section 3: Timeline of 18 AI Events (FR-29) */}
        {data && (
          <section className="panel panel--wide">
            <div className="title-with-icon">
              <Sparkles size={16} aria-hidden="true" style={{ color: 'var(--msft)' }} />
              <h3 className="panel__title panel__title--sm">
                Dòng sự kiện AI &amp; Trích dẫn bằng chứng ({data.events.length} sự kiện)
              </h3>
            </div>

            <div className="ai-events">
              {data.events.length === 0 ? (
                <EmptyState>Chưa có sự kiện AI trong bộ dữ liệu hiện tại.</EmptyState>
              ) : data.events.map((ev, idx) => {
                const isSelected = selectedEventIndex === idx;
                return (
                  <div key={idx} className="ai-event" data-selected={isSelected}>
                    <div className="ai-event__head">
                      <span className="ai-event__date">{formatDate(ev.published_date)}</span>
                      <Badge tone={ev.label === 'Reported' ? 'positive' : ev.label === 'Proxy' ? 'neutral' : 'caution'}>
                        {ev.label}
                      </Badge>
                    </div>

                    <button
                      type="button"
                      className="ai-event__title"
                      aria-expanded={isSelected}
                      aria-controls={`ai-event-${idx}`}
                      onClick={() => setSelectedEventIndex(isSelected ? null : idx)}
                    >
                      {ev.title}
                    </button>

                    {isSelected && (
                      <div id={`ai-event-${idx}`} className="ai-event__body">
                        <div className="ai-event__category">{ev.category}</div>
                        <div className="ai-event__quote">“{ev.evidence_quote}”</div>
                        {ev.source_url && (
                          <div className="ai-event__source">
                            <a href={ev.source_url} target="_blank" rel="noopener noreferrer">
                              <span>Xem nguồn</span>
                              <ExternalLink size={11} />
                            </a>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </section>
        )}

        {ml && (
          <section className="panel panel--wide ml-brief" aria-label="Tín hiệu từ mô hình thử nghiệm">
            <div className="panel__head">
              <div>
                <h2 className="panel__title">Tín hiệu từ mô hình thử nghiệm</h2>
                <p className="panel__sub">
                  Chạy trên snapshot {ml.snapshot_version}, dữ liệu đến {formatDate(ml.data_as_of)}. Mỗi kết quả gắn
                  baseline, khoảng kiểm định và giới hạn riêng; đây là tham khảo, không phải kết luận nhân quả.
                </p>
              </div>
              <Badge tone={ml.status === 'ok' ? 'neutral' : 'caution'}>
                {ml.status === 'ok' ? 'đã kiểm tra' : 'thử nghiệm'}
              </Badge>
            </div>

            <div className="ml-brief__grid">
              <div className="ml-brief__item">
                <span className="ml-brief__label">Dự báo doanh thu quý tới</span>
                <span className="ml-brief__value">
                  {Object.entries(ml.forecast.companies).map(([ticker, company]) =>
                    `${ticker} ${Math.round(company.prediction_musd).toLocaleString('vi-VN')} triệu USD`,
                  ).join(' · ')}
                </span>
                <p className="ml-brief__note">{ml.headline.forecast_text}</p>
                <p className="ml-brief__note">
                  Khoảng {Math.round((ml.forecast.companies.MSFT?.interval_level ?? 0.8) * 100)}% từ phân vị phần dư
                  ngoài mẫu; challenger {ml.forecast.model.selected.algorithm}, skill so với baseline tốt nhất{' '}
                  {formatPercent(ml.forecast.model.skill_vs_best_baseline)}.
                </p>
              </div>

              <div className="ml-brief__item">
                <span className="ml-brief__label">Ngày bất thường &amp; sự kiện AI</span>
                <span className="ml-brief__value">
                  {Object.entries(ml.anomalies.companies)
                    .filter(([, company]) => company.available)
                    .map(([ticker, company]) => `${ticker} ${company.flagged_days}/${company.trading_days} phiên`)
                    .join(' · ')}
                </span>
                <p className="ml-brief__note">{ml.headline.anomaly_text}</p>
                <p className="ml-brief__note">
                  {ml.anomalies.event_overlap.observed_hits}/{ml.anomalies.event_overlap.events} sự kiện nằm trong cửa sổ
                  bất thường · lift {ml.anomalies.event_overlap.lift ?? '—'} · p ={' '}
                  {formatPValue(ml.anomalies.event_overlap.p_value)}. Trùng ngày chỉ là bối cảnh.
                </p>
              </div>

              {eventStudy?.available && eventStudy.usable && (
                <div className="ml-brief__item">
                  <span className="ml-brief__label">Event study AI</span>
                  <span className="ml-brief__value">
                    CAR [-1,+1] {formatPercent(eventStudy.summary['-1,+1']?.mean)} · n=
                    {eventStudy.usable_event_count}
                  </span>
                  <p className="ml-brief__note">
                    CI 95% {formatPercent(eventStudy.summary['-1,+1']?.ci95_low)} →{' '}
                    {formatPercent(eventStudy.summary['-1,+1']?.ci95_high)}; placebo p ={' '}
                    {formatPValue(eventStudy.placebo?.windows['-1,+1']?.p_value)}.
                  </p>
                  <p className="ml-brief__note">
                    {eventStudy.sensitivity?.comparison
                      ? `Nếu tin công bố sau giờ đóng cửa (dời một phiên): ${formatPercent(
                          eventStudy.sensitivity.comparison.mean_next_session,
                        )} (p = ${formatPValue(eventStudy.sensitivity.comparison.p_next_session)}).`
                      : 'Chưa có kiểm tra độ nhạy theo quy ước ngày.'}
                  </p>
                </div>
              )}

              <div className="ml-brief__item">
                <span className="ml-brief__label">Phân nhóm segment</span>
                <span className="ml-brief__value">
                  {ml.segment_clusters.available
                    ? `${ml.segment_clusters.k} cụm · ${ml.segment_clusters.observations} quan sát`
                    : 'Chưa đủ quan sát'}
                </span>
                <p className="ml-brief__note">{ml.headline.cluster_text}</p>
                <p className="ml-brief__note">
                  Chỉ dùng segment được đánh dấu comparable; độ ổn định bootstrap ARI{' '}
                  {ml.segment_clusters.available ? ml.segment_clusters.stability?.bootstrap_ari ?? '—' : '—'}.
                </p>
              </div>
            </div>

            <div className="ml-brief__actions">
              <Link className="ui-button ui-button--sm ui-button--outline" to="/ml">
                Chi tiết mô hình, hệ số &amp; giới hạn
              </Link>
              <span className="ml-brief__note">{ml.warnings[0]}</span>
            </div>
          </section>
        )}
      </div>
    </Layout>
  );
};
