import React from 'react';
import { useSearchParams } from 'react-router-dom';
import { Menu, Sun, Moon, RefreshCw } from 'lucide-react';
import { IconButton } from '../ui/IconButton';
import { Tooltip } from '../ui/Tooltip';
import { Freshness } from '../../api/types';
import { isStaticDeployment } from '../../api/base';
import { getBenchmarkFilter, getCompanyFilter } from '../../lib/filters';
import {
  applyTextSize,
  nextTextSize,
  readSavedTextSize,
  textSizeLabel,
  type TextSize,
} from '../../lib/text-size';

export interface TopbarProps {
  pageTitle: string;
  onOpenDrawer: () => void;
  drawerOpen: boolean;
  triggerRef?: React.Ref<HTMLButtonElement>;
  freshness: Freshness | null;
  hasNewData?: boolean;
  onReload?: () => void;
  isReloading?: boolean;
  reloadFeedback?: { type: 'success' | 'error'; message: string } | null;
  showCompanyFilter?: boolean;
  showBenchmarkFilter?: boolean;
}

export const Topbar: React.FC<TopbarProps> = ({
  pageTitle,
  onOpenDrawer,
  drawerOpen,
  triggerRef,
  freshness,
  hasNewData = false,
  onReload,
  isReloading = false,
  reloadFeedback = null,
  showCompanyFilter = false,
  showBenchmarkFilter = false,
}) => {
  const [searchParams, setSearchParams] = useSearchParams();
  const currentCompany = getCompanyFilter(searchParams.get('company'));
  const currentBenchmark = getBenchmarkFilter(searchParams.get('bench'));

  const [theme, setTheme] = React.useState<'dark' | 'light'>('dark');
  const [textSize, setTextSize] = React.useState<TextSize>('normal');

  React.useEffect(() => {
    const current = document.documentElement.getAttribute('data-theme') as 'dark' | 'light';
    if (current) setTheme(current);
    setTextSize(readSavedTextSize());
  }, []);

  const toggleTheme = () => {
    const next = theme === 'dark' ? 'light' : 'dark';
    setTheme(next);
    document.documentElement.setAttribute('data-theme', next);
    try {
      localStorage.setItem('aicor-theme', next);
    } catch {
      // localStorage error handled
    }
  };

  const cycleTextSize = () => {
    const next = nextTextSize(textSize);
    setTextSize(next);
    applyTextSize(next);
  };

  const handleCompanyChange = (c: string) => {
    const next = new URLSearchParams(searchParams);
    next.set('company', c);
    setSearchParams(next, { replace: true });
  };

  const handleBenchChange = (b: string) => {
    const next = new URLSearchParams(searchParams);
    next.set('bench', b);
    setSearchParams(next, { replace: true });
  };

  // Age in human readable format
  const ageSeconds = freshness?.age_seconds;
  const ageDescription = ageSeconds === undefined || ageSeconds === null
    ? 'chưa rõ tuổi dữ liệu'
    : ageSeconds < 60
      ? 'vừa cập nhật'
      : ageSeconds < 3600
        ? `cập nhật ${Math.floor(ageSeconds / 60)} phút trước`
        : ageSeconds < 86400
          ? `cập nhật ${Math.max(1, Math.floor(ageSeconds / 3600))} giờ trước`
          : `cập nhật ${Math.floor(ageSeconds / 86400)} ngày trước`;
  const isStatic = isStaticDeployment();
  const ageLabel = freshness?.stale
    ? `Dữ liệu cũ · ${ageDescription}`
    : isStatic
      ? `Bản công khai · ${ageDescription}`
      : freshness?.checksum_ok === false
        ? `Chưa xác minh · ${ageDescription}`
        : ageDescription;
  const isHealthy = freshness?.checksum_ok === true && !freshness.stale;
  const statusColor = !freshness || !freshness.available || freshness.stale
    ? 'var(--neg)'
    : isHealthy
      ? 'var(--pos)'
      : isStatic
        ? 'var(--msft)'
        : 'var(--neu)';
  const checksumText = freshness?.checksum_ok === true
    ? 'OK'
    : isStatic
      ? 'kiểm tra khi triển khai'
      : freshness?.checksum_ok === false
        ? 'chưa xác nhận'
        : '—';

  return (
    <header className="topbar-header">
      {/* Left: Hamburger & Page Title */}
      <div className="topbar-left">
        <IconButton
          ref={triggerRef}
          aria-label="Mở menu điều hướng"
          aria-expanded={drawerOpen}
          aria-controls="navigation-drawer"
          variant="ghost"
          onClick={onOpenDrawer}
        >
          <Menu size={20} />
        </IconButton>

        <div className="topbar-branding">
          <span className="topbar-brand">AICOR</span>
          <span className="topbar-separator">/</span>
          <span className="topbar-page-title">{pageTitle}</span>
        </div>
      </div>

      {/* Center: Global filter chips */}
      {(showCompanyFilter || showBenchmarkFilter) && (
        <div className="topbar-filters">
          {showCompanyFilter && (
            <>
              <div
                className="topbar-filter-group topbar-company-filter"
                role="group"
                aria-label="Bộ lọc doanh nghiệp"
              >
                {(['BOTH', 'MSFT', 'GOOGL'] as const).map((comp) => {
                  const isSelected = currentCompany === comp;
                  const label = comp === 'BOTH' ? 'So sánh' : comp;
                  return (
                    <button
                      key={comp}
                      className="topbar-filter-option"
                      aria-pressed={isSelected}
                      data-company={comp}
                      onClick={() => handleCompanyChange(comp)}
                    >
                      {label}
                    </button>
                  );
                })}
              </div>
              <select
                className="topbar-company-mobile"
                aria-label="Bộ lọc doanh nghiệp"
                value={currentCompany}
                onChange={(event) => handleCompanyChange(event.target.value)}
              >
                <option value="BOTH">So sánh</option>
                <option value="MSFT">MSFT</option>
                <option value="GOOGL">GOOGL</option>
              </select>
            </>
          )}

          {showBenchmarkFilter && (
            <>
              <div
                className="topbar-filter-group topbar-benchmark-filter"
                role="group"
                aria-label="Bộ lọc Benchmark"
              >
                {(['SPY', 'QQQ'] as const).map((b) => {
                  const isSelected = currentBenchmark === b;
                  return (
                    <button
                      key={b}
                      className="topbar-filter-option"
                      aria-pressed={isSelected}
                      onClick={() => handleBenchChange(b)}
                    >
                      {b}
                    </button>
                  );
                })}
              </div>
              <select
                className="topbar-benchmark-mobile"
                aria-label="Bộ lọc Benchmark"
                value={currentBenchmark}
                onChange={(event) => handleBenchChange(event.target.value)}
              >
                <option value="SPY">SPY</option>
                <option value="QQQ">QQQ</option>
              </select>
            </>
          )}
        </div>
      )}

      {/* Right: Sync Status & Theme Switch */}
      <div className="topbar-actions">
        {reloadFeedback && (
          <span
            role={reloadFeedback.type === 'error' ? 'alert' : 'status'}
            aria-live={reloadFeedback.type === 'error' ? 'assertive' : 'polite'}
            title={reloadFeedback.message}
            className="topbar-feedback"
            data-tone={reloadFeedback.type}
          >
            {reloadFeedback.message}
          </span>
        )}

        <div className="topbar-reload">
          <IconButton
            aria-label={hasNewData ? 'Có dữ liệu mới' : isReloading ? 'Đang cập nhật dữ liệu' : 'Tải lại dữ liệu'}
            aria-busy={isReloading}
            title={isReloading ? 'Đang cập nhật dữ liệu' : 'Tải lại dữ liệu'}
            variant={hasNewData ? 'secondary' : 'ghost'}
            size="sm"
            disabled={isReloading}
            onClick={onReload}
          >
            <RefreshCw size={16} aria-hidden="true" />
          </IconButton>
          {hasNewData && (
            <span role="status" className="topbar-new-data">
              Có dữ liệu mới
            </span>
          )}
        </div>

        <Tooltip
          content={`Snapshot: ${freshness?.snapshot_version || '—'} · As of: ${freshness?.data_as_of || '—'} · Checksum: ${checksumText}`}
        >
          <div
            className="topbar-freshness"
            role="status"
            aria-label={`Trạng thái dữ liệu: ${ageLabel}`}
            tabIndex={0}
          >
            <span
              className="topbar-dot"
              style={{ backgroundColor: statusColor }}
            />
            <span className="topbar-age">{ageLabel}</span>
          </div>
        </Tooltip>

        <button
          type="button"
          className="topbar-text-size"
          data-size={textSize}
          aria-label={`Cỡ chữ: ${textSizeLabel(textSize)}. Bấm để đổi cỡ chữ.`}
          title={`Cỡ chữ: ${textSizeLabel(textSize)} — bấm để đổi`}
          onClick={cycleTextSize}
        >
          <span aria-hidden="true">Aa</span>
          {textSize !== 'normal' && (
            <span className="topbar-text-size__mark" aria-hidden="true">
              {textSize === 'large' ? '+' : '++'}
            </span>
          )}
        </button>

        <IconButton
          aria-label={theme === 'dark' ? 'Chuyển sang chế độ sáng' : 'Chuyển sang chế độ tối'}
          variant="ghost"
          size="sm"
          onClick={toggleTheme}
        >
          {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
        </IconButton>

        <span className="visually-hidden" role="status" aria-live="polite">
          Cỡ chữ {textSizeLabel(textSize)}
        </span>
      </div>
    </header>
  );
};
