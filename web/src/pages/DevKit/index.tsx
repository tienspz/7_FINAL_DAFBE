import React, { useState, useRef } from 'react';
import { Button } from '../../components/ui/Button';
import { IconButton } from '../../components/ui/IconButton';
import { Badge } from '../../components/ui/Badge';
import { Chip } from '../../components/ui/Chip';
import { Tooltip } from '../../components/ui/Tooltip';
import { Popover } from '../../components/ui/Popover';
import { Segmented } from '../../components/ui/Segmented';
import { Skeleton } from '../../components/ui/Skeleton';
import { Drawer } from '../../components/ui/Drawer';
import { Sun, Moon, Menu, ExternalLink, Info, CheckCircle, AlertTriangle } from 'lucide-react';

export const DevKitPage: React.FC = () => {
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<'MSFT' | 'GOOGL'>('MSFT');
  const [chipActive, setChipActive] = useState(true);
  const hamburgerRef = useRef<HTMLButtonElement>(null);

  const toggleTheme = () => {
    const nextTheme = theme === 'dark' ? 'light' : 'dark';
    setTheme(nextTheme);
    document.documentElement.setAttribute('data-theme', nextTheme);
  };

  return (
    <div className="kit">
      <div className="kit__inner">

        {/* Header */}
        <div className="kit__header">
          <div>
            <h1 className="kit__title">AICOR UI Kit (/__kit)</h1>
            <p className="kit__sub">Môi trường kiểm tra Design System, tokens và micro-interactions</p>
          </div>
          <div className="kit__actions">
            <Button variant="outline" size="sm" onClick={toggleTheme} icon={theme === 'dark' ? <Sun size={14}/> : <Moon size={14}/>}>
              Đổi Theme ({theme})
            </Button>
            <IconButton ref={hamburgerRef} aria-label="Mở menu" variant="secondary" onClick={() => setDrawerOpen(true)}>
              <Menu size={18} />
            </IconButton>
          </div>
        </div>

        {/* Section 1: Buttons */}
        <section className="kit__section">
          <h2 className="kit__heading">1. Buttons & IconButtons</h2>
          <div className="kit__row">
            <Button variant="primary">Primary</Button>
            <Button variant="secondary">Secondary</Button>
            <Button variant="outline">Outline</Button>
            <Button variant="ghost">Ghost</Button>
            <Button variant="secondary" icon={<ExternalLink size={14} />}>Xem nguồn</Button>
            <Button variant="secondary" disabled>Disabled</Button>
            <IconButton aria-label="Info"><Info size={16} /></IconButton>
          </div>
        </section>

        {/* Section 2: Badges & Chips */}
        <section className="kit__section">
          <h2 className="kit__heading">2. Badges & Chips</h2>
          <div className="kit__row">
            <Badge tone="positive" icon={<CheckCircle size={12}/>}>Tích cực</Badge>
            <Badge tone="neutral">Trung lập</Badge>
            <Badge tone="caution" icon={<AlertTriangle size={12}/>}>Cần thận trọng</Badge>
            <Badge tone="msft">Microsoft (MSFT)</Badge>
            <Badge tone="googl">Alphabet (GOOGL)</Badge>
            <Chip active={chipActive} onClick={() => setChipActive(!chipActive)}>
              Chip có thể bấm ({chipActive ? 'Active' : 'Inactive'})
            </Chip>
          </div>
        </section>

        {/* Section 3: Segmented & Tooltip & Popover */}
        <section className="kit__section">
          <h2 className="kit__heading">3. Segmented, Tooltip & Popover</h2>
          <div className="kit__row kit__row--wide">
            <Segmented
              ariaLabel="Công ty minh họa"
              options={[
                { value: 'MSFT', label: 'Microsoft' },
                { value: 'GOOGL', label: 'Alphabet' },
              ]}
              value={activeTab}
              onChange={setActiveTab}
            />

            <Tooltip content="Tooltip giải thích ngắn gọn dưới 12 từ.">
              <Button variant="outline" size="sm">Hover xem Tooltip</Button>
            </Tooltip>

            <Popover
              title="Cảnh báo pháp lý"
              trigger={<span className="kit__popover-trigger"><Info size={14} />Mở Popover</span>}
            >
              Tương quan không đồng nghĩa với quan hệ nhân quả. Số liệu mang tính khách quan thống kê.
            </Popover>
          </div>
        </section>

        {/* Section 4: Skeletons */}
        <section className="kit__section">
          <h2 className="kit__heading">4. Skeletons (Trạng thái nạp)</h2>
          <div className="kit__stack">
            <Skeleton height={28} width="60%" />
            <Skeleton height={16} width="100%" />
            <Skeleton height={16} width="80%" />
          </div>
        </section>

        {/* Drawer */}
        <Drawer
          isOpen={drawerOpen}
          onClose={() => setDrawerOpen(false)}
          triggerRef={hamburgerRef}
        >
          <div className="kit__drawer-body">
            <div className="kit__drawer-head">
              <span className="kit__drawer-title">Điều hướng</span>
              <Button size="sm" variant="ghost" onClick={() => setDrawerOpen(false)}>Đóng</Button>
            </div>
            <div className="kit__drawer-nav">
              <Button variant="ghost" className="kit__nav-button">1. Tổng quan</Button>
              <Button variant="ghost" className="kit__nav-button">2. Lợi suất cổ đông</Button>
              <Button variant="ghost" className="kit__nav-button">3. Tài chính</Button>
              <Button variant="ghost" className="kit__nav-button">4. Đầu tư AI</Button>
              <Button variant="ghost" className="kit__nav-button">5. Quyết định</Button>
              <Button variant="ghost" className="kit__nav-button">6. Phương pháp & nguồn</Button>
            </div>
            <div className="kit__drawer-foot">
              Snapshot: v20261106.9
            </div>
          </div>
        </Drawer>
      </div>
    </div>
  );
};
