import React, { useState } from 'react';
import { Layout } from '../../components/shell/Layout';
import { useMethodology, useTests, useHealth } from '../../data/hooks';
import { formatPValue } from '../../lib/format';
import { Skeleton } from '../../components/ui/Skeleton';
import { Badge } from '../../components/ui/Badge';
import { Segmented } from '../../components/ui/Segmented';
import { EmptyState } from '../../components/ui/EmptyState';
import { ExternalLink, CheckCircle, ShieldCheck, Database, FileText } from 'lucide-react';
import { i18n } from '../../i18n/vi';

export const MethodologyPage: React.FC = () => {
  const { data: methodData, loading: methodLoading, error: methodError } = useMethodology();
  const { data: testsData, loading: testsLoading, error: testsError } = useTests();
  const { health, error: healthError } = useHealth();

  const [qualityMode, setQualityMode] = useState<'exclude_low' | 'label_low'>('exclude_low');

  const snapshot = health?.snapshot;
  const testRows = testsData
    ? [
        ...testsData.results.filter((result) => result.bt_code === 'BT1'),
        ...(qualityMode === 'exclude_low'
          ? testsData.quality_mode_comparison
          : testsData.results.filter((result) => result.quality_mode === 'label_low')),
      ]
    : [];
  const getSourceTone = (status: string) => {
    if (status.startsWith('qualified') || status.startsWith('reachable')) return 'positive' as const;
    if (status.includes('retired') || status.includes('rejected') || status.includes('broken')) return 'caution' as const;
    return 'muted' as const;
  };

  return (
    <Layout
      pageTitle={i18n.nav.methodology}
      pageKicker="Phương pháp"
      pageSubtitle="Công thức, nguồn dữ liệu, kiểm định giả thuyết và những giới hạn đã biết của phân tích."
      dataErrors={[methodError, testsError, healthError]}
    >
      <div className="stack stack--section">
        {/* Table of contents / Anchor links */}
        <nav aria-label="Mục lục phương pháp" className="method-nav">
          <a href="#system-status">1. Trạng thái hệ thống</a>
          <span className="method-nav__sep">•</span>
          <a href="#quality-summary">2. Báo cáo chất lượng</a>
          <span className="method-nav__sep">•</span>
          <a href="#hypothesis-tests">3. Kiểm định BT1–BT5</a>
          <span className="method-nav__sep">•</span>
          <a href="#formulas">4. Công thức tính toán</a>
          <span className="method-nav__sep">•</span>
          <a href="#sources">5. Nguồn dữ liệu (21 nguồn)</a>
        </nav>

        {/* Section 1: System Status (Read-only) */}
        <section id="system-status" className="panel panel--roomy">
          <div className="method-head">
            <Database size={16} style={{ color: 'var(--pos)' }} />
            <h2 className="panel__title">1. Trạng thái hệ thống &amp; Snapshot</h2>
          </div>

          <div className="method-grid">
            <div className="method-tile">
              <div className="method-tile__label">Phiên bản Snapshot</div>
              <div className="method-tile__value">{snapshot?.snapshot_version || '—'}</div>
            </div>

            <div className="method-tile">
              <div className="method-tile__label">Dữ liệu tính đến ngày</div>
              <div className="method-tile__value">{snapshot?.data_as_of || '—'}</div>
            </div>

            <div className="method-tile">
              <div className="method-tile__label">Toàn vẹn Checksum SHA-256</div>
              <div
                className="method-tile__value method-tile__value--checksum"
                data-state={snapshot?.checksum_ok ? 'ok' : 'warn'}
              >
                {snapshot?.checksum_ok ? <CheckCircle size={14} /> : <ShieldCheck size={14} />}
                <span>{snapshot?.checksum_ok ? 'Checksum hợp lệ' : 'Chưa xác nhận checksum'}</span>
              </div>
            </div>

            <div className="method-tile">
              <div className="method-tile__label">Số tệp dataset</div>
              <div className="method-tile__value">
                {snapshot?.file_count ?? '—'} {snapshot ? 'tệp JSON' : ''}
              </div>
            </div>
          </div>
        </section>

        {/* Section 2: Quality Summary (FR-63) */}
        <section id="quality-summary" className="panel panel--roomy">
          <div className="method-head">
            <ShieldCheck size={16} style={{ color: 'var(--msft)' }} />
            <h2 className="panel__title">2. Báo cáo chất lượng &amp; Đối chiếu độc lập (Reconcile)</h2>
          </div>

          {methodLoading ? (
            <div className="method-grid">
              {[1, 2, 3, 4].map((i) => <Skeleton key={i} height={80} />)}
            </div>
          ) : !methodData?.quality_report_summary ? (
            <EmptyState>Chưa có báo cáo chất lượng dữ liệu.</EmptyState>
          ) : (
            <div className="method-grid">
              <div className="method-tile">
                <div className="method-tile__label">Tỷ lệ Verified</div>
                <div className="method-tile__value method-tile__value--lg method-tile__value--pos">
                  {(methodData.quality_report_summary.verified_ratio * 100).toFixed(1)}%
                </div>
              </div>

              <div className="method-tile">
                <div className="method-tile__label">Chỉ số có cảnh báo Low-quality</div>
                <div className="method-tile__value method-tile__value--lg">
                  {methodData.quality_report_summary.low_metric_cells}
                </div>
              </div>

              <div className="method-tile">
                <div className="method-tile__label">Quý loại trừ do thiếu dữ liệu</div>
                <div className="method-tile__value method-tile__value--lg">
                  {methodData.quality_report_summary.excluded_quarters}
                </div>
              </div>

              <div className="method-tile">
                <div className="method-tile__label">Liên kết hợp lệ (Link Report)</div>
                <div className="method-tile__value method-tile__value--lg method-tile__value--pos">
                  {methodData.link_report_summary?.valid_links ?? '—'} / {methodData.link_report_summary?.total_links ?? '—'}
                </div>
              </div>
            </div>
          )}
        </section>

        {/* Section 3: Hypothesis Tests BT1–BT5 (FR-50..52) */}
        <section id="hypothesis-tests" className="panel panel--roomy">
          <div className="method-head method-head--split">
            <div>
              <h2 className="panel__title">3. Kết quả kiểm định giả thuyết kinh tế lượng (BT1–BT5)</h2>
              <p className="panel__sub">
                Mức ý nghĩa α = {testsData?.alpha ?? '—'} · Hiệu chỉnh Holm cho kiểm định đa biến
              </p>
            </div>

            {/* Quality mode toggle (FR-52) */}
            <Segmented
              ariaLabel="Chế độ xử lý số liệu sơ bộ"
              options={[
                { value: 'exclude_low', label: 'Loại trừ số liệu sơ bộ' },
                { value: 'label_low', label: 'Giữ lại kèm nhãn cảnh báo' },
              ]}
              value={qualityMode}
              onChange={setQualityMode}
              size="sm"
            />
          </div>

          {testsLoading ? (
            <Skeleton height={200} />
          ) : !testsData ? (
            <EmptyState>Chưa có kết quả kiểm định để hiển thị.</EmptyState>
          ) : (
            <div className="method-scroll">
              <table className="method-table">
                <thead>
                  <tr>
                    <th scope="col">Mã</th>
                    <th scope="col">Tên giả thuyết</th>
                    <th scope="col" className="right">Thống kê (t / r)</th>
                    <th scope="col" className="right">p thô</th>
                    <th scope="col" className="right">p hiệu chỉnh</th>
                    <th scope="col" className="center">Số mẫu (n)</th>
                    <th scope="col" className="right">CI 95%</th>
                    <th scope="col">Kết luận học thuật</th>
                  </tr>
                </thead>
                <tbody>
                  {testRows.length === 0 ? (
                    <tr><td colSpan={8}><EmptyState>Không có kết quả cho chế độ chất lượng đã chọn.</EmptyState></td></tr>
                  ) : testRows.map((t, idx) => {
                    const isLowN = t.n < 30; // FR-53
                    const btCode = t.bt_code;
                    const testName = t.test_name;
                    const decisionText =
                      t.decision === 'reject_h0'
                        ? 'Bác bỏ H0'
                        : t.decision === 'fail_to_reject_h0'
                        ? 'Không bác bỏ H0'
                        : t.decision || 'Tham khảo';
                    const isReject = t.decision === 'reject_h0';
                    const stat = typeof t.statistic === 'number' ? t.statistic.toFixed(2) : '—';
                    const pVal = t.p_value_display || t.p_value;
                    const pAdj = t.p_adjusted;

                    return (
                      <tr key={`${btCode}-${testName}-${idx}`}>
                        <td className="num method-table__code">{btCode}</td>
                        <td>
                          <div className="method-table__name">{testName}</div>
                          {t.note && <div className="method-table__note">{t.note}</div>}
                          {t.excluded_quarters && t.excluded_quarters.length > 0 && (
                            <details>
                              <summary>{t.excluded_quarters.length} quý bị loại</summary>
                              {t.excluded_quarters.map((quarter, quarterIndex) => (
                                <div key={`${quarter.ticker}-${quarter.calendar_key}-${quarterIndex}`}>
                                  {quarter.ticker} · {quarter.calendar_key}: {quarter.reason}
                                </div>
                              ))}
                            </details>
                          )}
                        </td>
                        <td className="num right">{stat}</td>
                        <td className="num right">{formatPValue(pVal)}</td>
                        <td className="num right">{pAdj === null ? '—' : formatPValue(pAdj)}</td>
                        <td className="num center">
                          {t.n} {isLowN && <span title="n < 30: số liệu tham khảo" className="method-table__low">*</span>}
                        </td>
                        <td className="num right">
                          {typeof t.ci_low === 'number' && typeof t.ci_high === 'number'
                            ? `${t.ci_low.toFixed(3)} – ${t.ci_high.toFixed(3)}`
                            : '—'}
                        </td>
                        <td>
                          <Badge tone={isReject ? 'positive' : 'neutral'}>
                            {decisionText}
                          </Badge>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>

        {/* Section 4: Formulas (FR-61) */}
        <section id="formulas" className="panel panel--roomy">
          <div className="method-head">
            <FileText size={16} style={{ color: 'var(--googl)' }} />
            <h2 className="panel__title">4. Bảng quy chuẩn công thức tài chính</h2>
          </div>

          {methodLoading ? (
            <div className="method-grid method-grid--formulas">
              {[1, 2, 3, 4].map((i) => <Skeleton key={i} height={100} />)}
            </div>
          ) : !methodData?.formulas || Object.keys(methodData.formulas).length === 0 ? (
            <EmptyState>Chưa có công thức để hiển thị.</EmptyState>
          ) : (
            <div className="method-grid method-grid--formulas">
              {Object.entries(methodData.formulas).map(([key, item]) => (
                <div key={key} className="method-formula">
                  <div className="method-formula__name">{key}</div>
                  <code>{item.formula}</code>
                  <div className="method-formula__desc">{item.description}</div>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Section 5: Data Sources (21 sources + negative sources, FR-62) */}
        <section id="sources" className="panel panel--roomy">
          <div className="method-head method-head--split">
            <div>
              <h2 className="panel__title">
                5. Danh mục nguồn dữ liệu{methodData?.sources ? ` (${methodData.sources.length})` : ''} &amp; Nguồn phủ định
              </h2>
              <p className="panel__sub">
                Tất cả các con số đều có thể đối chiếu chéo về cổng thông tin gốc
              </p>
            </div>
          </div>

          {methodLoading ? (
            <Skeleton height={200} />
          ) : !methodData?.sources ? (
            <EmptyState>Chưa có danh mục nguồn dữ liệu.</EmptyState>
          ) : methodData.sources.length === 0 ? (
            <EmptyState>Danh mục nguồn dữ liệu hiện đang trống.</EmptyState>
          ) : (
            <div className="method-scroll">
              <table className="method-table">
                <thead>
                  <tr>
                    <th scope="col">Tên nguồn</th>
                    <th scope="col">Phân loại</th>
                    <th scope="col">Địa chỉ liên kết</th>
                    <th scope="col" className="center">Trạng thái</th>
                  </tr>
                </thead>
                <tbody>
                  {methodData.sources.map((src) => (
                    <tr key={src.id}>
                      <td className="method-table__name">{src.name}</td>
                      <td className="method-table__note">{src.kind}</td>
                      <td>
                        <a
                          href={src.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          aria-label={`Mở nguồn ${src.name}`}
                          className="method-source-link"
                        >
                          <span>{src.url.replace('https://', '')}</span>
                          <ExternalLink size={11} />
                        </a>
                      </td>
                      <td className="center">
                        <Badge tone={getSourceTone(src.status)}>{src.status}</Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {methodData?.negative_sources && methodData.negative_sources.length > 0 && (
            <div className="method-scroll method-scroll--spaced">
              <h3 className="method-subhead">
                Nguồn đã loại ({methodData.negative_sources.length})
              </h3>
              <table className="method-table">
                <thead>
                  <tr>
                    <th scope="col">Nguồn</th>
                    <th scope="col">Trạng thái</th>
                    <th scope="col">Lý do</th>
                  </tr>
                </thead>
                <tbody>
                  {methodData.negative_sources.map((source) => (
                    <tr key={source.id}>
                      <td>
                        <a href={source.url} target="_blank" rel="noopener noreferrer" aria-label={`Mở nguồn bị loại ${source.name}`}>
                          {source.name}
                        </a>
                      </td>
                      <td><Badge tone={getSourceTone(source.status)}>{source.status}</Badge></td>
                      <td className="method-table__note">{source.reason}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </Layout>
  );
};
