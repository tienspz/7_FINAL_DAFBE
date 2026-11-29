import React from 'react';
import { Layout } from '../../components/shell/Layout';
import { useDecision } from '../../data/hooks';
import { formatPercent, formatRawPercent, formatNumber } from '../../lib/format';
import { Skeleton } from '../../components/ui/Skeleton';
import { Badge } from '../../components/ui/Badge';
import { EmptyState } from '../../components/ui/EmptyState';
import { CheckCircle, AlertTriangle, AlertCircle, Info, ShieldCheck } from 'lucide-react';
import { i18n } from '../../i18n/vi';

export const DecisionPage: React.FC = () => {
  const { data, loading, error } = useDecision();

  const msft = data?.comparison?.find((c) => c.ticker === 'MSFT');
  const googl = data?.comparison?.find((c) => c.ticker === 'GOOGL');

  // Map status to badge tone
  const getStatusBadge = (status: string | undefined) => {
    switch (status) {
      case 'Tích cực':
      case 'positive':
        return <Badge tone="positive" icon={<CheckCircle size={12} />}>Tích cực</Badge>;
      case 'Trung lập':
      case 'neutral':
        return <Badge tone="neutral" icon={<Info size={12} />}>Trung lập</Badge>;
      case 'Cần thận trọng':
      case 'caution':
        return <Badge tone="caution" icon={<AlertTriangle size={12} />}>Cần thận trọng</Badge>;
      default:
        return <Badge tone="muted">{status || '—'}</Badge>;
    }
  };

  return (
    <Layout
      pageTitle={i18n.nav.decision}
      pageKicker="Hỗ trợ quyết định"
      pageSubtitle="Tổng hợp chỉ tiêu và trạng thái có giải thích. Hệ thống không đưa ra khuyến nghị mua hoặc bán."
      dataErrors={[error]}
    >
      <div className="stack">
        {/* Header Alert: No buy/sell recommendations */}
        <div className="decision-note">
          <ShieldCheck size={16} />
          <span>Hệ thống phân tích khách quan hỗ trợ quyết định. Báo cáo không đưa ra khuyến nghị mua hoặc bán cổ phiếu.</span>
        </div>

        {/* Section 1: Comprehensive Comparison Table (FR-31, FR-32) */}
        <section className="panel panel--roomy">
          <div className="panel__head">
            <div>
              <h2 className="panel__title panel__title--sm">Bảng tổng hợp chỉ tiêu &amp; Đánh giá trạng thái</h2>
              <p className="panel__sub">
                Phân nhóm theo 5 trụ cột: Lợi suất, Tăng trưởng, Hiệu quả, Định giá và Rủi ro
              </p>
            </div>
          </div>

          {loading ? (
            <Skeleton height={360} />
          ) : !data ? (
            <EmptyState>Chưa có dữ liệu đánh giá để hiển thị.</EmptyState>
          ) : (
            <div className="table-scroll">
              <table className="decision-table">
                <thead>
                  <tr>
                    <th scope="col">Trụ cột / Chỉ tiêu</th>
                    <th scope="col">Microsoft (MSFT)</th>
                    <th scope="col">Alphabet (GOOGL)</th>
                  </tr>
                </thead>
                <tbody>
                  {/* Status Row */}
                  <tr className="decision-table__status">
                    <td>Trạng thái tổng hợp</td>
                    <td>{getStatusBadge(msft?.status)}</td>
                    <td>{getStatusBadge(googl?.status)}</td>
                  </tr>

                  {/* 1. Lợi suất */}
                  <tr>
                    <td className="decision-table__label">Lợi suất theo quý (Stock Return)</td>
                    <td className="num">{formatPercent(msft?.stock_return_quarter)}</td>
                    <td className="num">{formatPercent(googl?.stock_return_quarter)}</td>
                  </tr>

                  {/* 2. Tăng trưởng */}
                  <tr>
                    <td className="decision-table__label">Tăng trưởng doanh thu (YoY)</td>
                    <td className="num">{formatPercent(msft?.revenue_growth_yoy)}</td>
                    <td className="num">{formatPercent(googl?.revenue_growth_yoy)}</td>
                  </tr>
                  <tr>
                    <td className="decision-table__label">Tăng trưởng dòng tiền tự do (FCF YoY)</td>
                    <td className="num">{formatPercent(msft?.fcf_growth_yoy)}</td>
                    <td className="num">{formatPercent(googl?.fcf_growth_yoy)}</td>
                  </tr>

                  {/* 3. Hiệu quả */}
                  <tr>
                    <td className="decision-table__label">Biên lợi nhuận hoạt động</td>
                    <td className="num">{formatPercent(msft?.operating_margin)}</td>
                    <td className="num">{formatPercent(googl?.operating_margin)}</td>
                  </tr>
                  <tr>
                    <td className="decision-table__label">Tỷ trọng R&amp;D / Doanh thu</td>
                    <td className="num">{formatPercent(msft?.rd_intensity)}</td>
                    <td className="num">{formatPercent(googl?.rd_intensity)}</td>
                  </tr>
                  <tr>
                    <td className="decision-table__label">Tỷ trọng CapEx / Doanh thu</td>
                    <td className="num">{formatPercent(msft?.capex_intensity)}</td>
                    <td className="num">{formatPercent(googl?.capex_intensity)}</td>
                  </tr>

                  {/* 4. Định giá */}
                  <tr>
                    <td className="decision-table__label">P/E trượt (12 tháng gần nhất)</td>
                    <td className="num">{formatNumber(msft?.pe_trailing, 1)}x</td>
                    <td className="num">{formatNumber(googl?.pe_trailing, 1)}x</td>
                  </tr>
                  <tr>
                    <td className="decision-table__label">EPS trượt (12 tháng)</td>
                    <td className="num">${formatNumber(msft?.eps_trailing_4q, 2)}</td>
                    <td className="num">${formatNumber(googl?.eps_trailing_4q, 2)}</td>
                  </tr>

                  {/* 5. Rủi ro */}
                  <tr>
                    <td className="decision-table__label">Độ biến động quy năm (Volatility)</td>
                    <td className="num">{formatRawPercent(msft?.annualized_volatility)}</td>
                    <td className="num">{formatRawPercent(googl?.annualized_volatility)}</td>
                  </tr>
                  <tr>
                    <td className="decision-table__label">Mức sụt giảm tối đa (Max Drawdown)</td>
                    <td className="num">{formatRawPercent(msft?.max_drawdown)}</td>
                    <td className="num">{formatRawPercent(googl?.max_drawdown)}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          )}
        </section>

        {/* Section 2: Divergence Warning Card (FR-36) */}
        <section className="panel">
          <div className="title-with-icon">
            <AlertCircle size={16} style={{ color: 'var(--neu)' }} />
            <h3 className="panel__title panel__title--sm">Cách đọc tín hiệu chi tiêu vốn và dòng tiền</h3>
          </div>
          <p className="ml-caption">
            Khi tỷ trọng chi tiêu tài sản cố định (CapEx Intensity) tăng nhanh trong khi tốc độ tăng trưởng dòng tiền tự do (FCF Growth) chậm lại hoặc suy giảm, biên an toàn của doanh nghiệp có thể bị thu hẹp trong ngắn hạn trước khi hạ tầng AI chuyển hóa thành doanh thu.
          </p>
        </section>

        {/* Section 3: Statutory Disclaimer (FR-35) */}
        {data?.disclaimer && (
          <div className="decision-disclaimer">
            <strong>Miễn trừ trách nhiệm:</strong> {data.disclaimer}
          </div>
        )}
      </div>
    </Layout>
  );
};
