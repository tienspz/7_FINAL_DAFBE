import React, { useState, useRef, useCallback, useEffect } from 'react';
import { Topbar } from './Topbar';
import { QuarterRuler } from './QuarterRuler';
import { NavigationDrawer } from './NavigationDrawer';
import { Popover } from '../ui/Popover';
import { AlertCircle, Info } from 'lucide-react';
import { useSnapshotStream } from '../../api/sse';
import { prepareSnapshotRevalidation } from '../../api/client';
import { selectLatestFreshness } from '../../api/freshness';
import { useHealth } from '../../data/hooks';
import { reloadMountedData } from '../../data/reload';
import { i18n } from '../../i18n/vi';
import { formatDate } from '../../lib/format';
import { useDocumentMeta } from '../../lib/use-document-meta';

export interface LayoutProps {
  pageTitle: string;
  /** Small uppercase eyebrow above the page title. */
  pageKicker?: string;
  /** One sentence explaining what the page answers. */
  pageSubtitle?: string;
  children: React.ReactNode;
  dataErrors?: Array<Error | null | undefined>;
  showCompanyFilter?: boolean;
  showBenchmarkFilter?: boolean;
  showQuarterRuler?: boolean;
}

export const Layout: React.FC<LayoutProps> = ({
  pageTitle,
  pageKicker,
  pageSubtitle,
  children,
  dataErrors = [],
  showCompanyFilter = false,
  showBenchmarkFilter = false,
  showQuarterRuler = false,
}) => {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [isReloading, setIsReloading] = useState(false);
  const [reloadFeedback, setReloadFeedback] = useState<{
    type: 'success' | 'error';
    message: string;
  } | null>(null);
  const hamburgerRef = useRef<HTMLButtonElement>(null);
  useDocumentMeta(pageTitle, pageSubtitle);

  const { health } = useHealth();
  const { freshness: sseFreshness, hasNewData, resetNewDataNotice } = useSnapshotStream();
  const currentFreshness = selectLatestFreshness(sseFreshness, health?.snapshot);
  const closeDrawer = useCallback(() => setDrawerOpen(false), []);
  const errors = dataErrors.filter((error): error is Error => error instanceof Error);

  const handleReload = useCallback(async () => {
    if (isReloading) return;
    setIsReloading(true);
    setReloadFeedback(null);
    try {
      await prepareSnapshotRevalidation();
      const result = await reloadMountedData(true);
      if (result.errors.length > 0) {
        const detail = result.errors.map((error) => error.message).join(' · ');
        setReloadFeedback({
          type: 'error',
          message: `Không thể cập nhật đầy đủ dữ liệu: ${detail}`,
        });
        return;
      }

      resetNewDataNotice();
      setReloadFeedback({
        type: 'success',
        message: 'Đã tải lại snapshot đang phát hành.',
      });
    } catch (error) {
      const detail = error instanceof Error ? error.message : String(error);
      setReloadFeedback({ type: 'error', message: `Không thể cập nhật dữ liệu: ${detail}` });
    } finally {
      setIsReloading(false);
    }
  }, [isReloading, resetNewDataNotice]);

  useEffect(() => {
    if (!reloadFeedback || reloadFeedback.type !== 'success') return;
    const timeout = window.setTimeout(() => setReloadFeedback(null), 4000);
    return () => window.clearTimeout(timeout);
  }, [reloadFeedback]);

  return (
    <div className="app-shell">
      <Topbar
        pageTitle={pageTitle}
        onOpenDrawer={() => setDrawerOpen(true)}
        triggerRef={hamburgerRef}
        drawerOpen={drawerOpen}
        freshness={currentFreshness}
        hasNewData={hasNewData}
        onReload={handleReload}
        isReloading={isReloading}
        reloadFeedback={reloadFeedback}
        showCompanyFilter={showCompanyFilter}
        showBenchmarkFilter={showBenchmarkFilter}
      />

      {showQuarterRuler && <QuarterRuler />}

      {/* Statutory disclaimer (UI-07, FR-30, FR-35). Kept in normal flow so it
          is never hidden under the sticky header. */}
      <div className="disclaimer-bar">
        <Popover
          title="Tuyên bố miễn trừ trách nhiệm pháp lý"
          trigger={
            <span className="disclaimer-trigger">
              <Info size={13} className="disclaimer-trigger__icon" aria-hidden="true" />
              <span>{i18n.disclaimer.statutory}</span>
              <span className="disclaimer-trigger__link">Chi tiết</span>
            </span>
          }
        >
          <div className="disclaimer-detail">
            <p>{i18n.disclaimer.full}</p>
            <div className="disclaimer-note">
              <AlertCircle size={14} aria-hidden="true" />
              <span>Số liệu chưa tính thuế và phí giao dịch chi tiết của từng sàn.</span>
            </div>
          </div>
        </Popover>
      </div>

      <a className="skip-link" href="#main-content">Bỏ qua điều hướng</a>

      {errors.length > 0 && (
        <div role="alert" aria-live="polite" className="data-alert">
          <div className="data-alert__inner">
            <span>Dữ liệu chưa tải đầy đủ. Kiểm tra kết nối rồi thử lại.</span>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="data-alert__retry"
            >
              Thử tải lại
            </button>
          </div>
          <details className="data-alert__details">
            <summary className="data-alert__summary">Chi tiết lỗi</summary>
            <div className="data-alert__list">{errors.map((error) => error.message).join(' · ')}</div>
          </details>
        </div>
      )}

      <main id="main-content" className="page-enter app-main">
        <div className="container">
          <header className="page-head">
            <div>
              {pageKicker && <p className="page-head__kicker">{pageKicker}</p>}
              <h1 className="page-head__title">{pageTitle}</h1>
              {pageSubtitle && <p className="page-head__sub">{pageSubtitle}</p>}
            </div>
            <dl className="page-head__meta">
              <div>
                <dt>Snapshot</dt>
                <dd>{currentFreshness?.snapshot_version ?? '—'}</dd>
              </div>
              <div>
                <dt>Kỳ dữ liệu</dt>
                <dd>{currentFreshness?.data_as_of ? formatDate(currentFreshness.data_as_of) : '—'}</dd>
              </div>
            </dl>
          </header>
          {children}
        </div>
      </main>

      <NavigationDrawer
        isOpen={drawerOpen}
        onClose={closeDrawer}
        triggerRef={hamburgerRef}
        snapshotVersion={currentFreshness?.snapshot_version}
      />
    </div>
  );
};
