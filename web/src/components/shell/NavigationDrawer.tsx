import React from 'react';
import { NavLink, useSearchParams } from 'react-router-dom';
import {
  LayoutDashboard,
  TrendingUp,
  Landmark,
  Cpu,
  Brain,
  Scale,
  BookOpenCheck,
  X,
} from 'lucide-react';
import { Drawer } from '../ui/Drawer';
import { IconButton } from '../ui/IconButton';

export interface NavigationDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  triggerRef: React.RefObject<HTMLButtonElement | null>;
  snapshotVersion?: string | null;
}

const NAV_ITEMS = [
  { path: '/', label: '1. Tổng quan', icon: LayoutDashboard },
  { path: '/investor', label: '2. Lợi suất cổ đông', icon: TrendingUp },
  { path: '/financials', label: '3. Tài chính', icon: Landmark },
  { path: '/ai', label: '4. Đầu tư AI', icon: Cpu },
  { path: '/ml', label: '5. Mô hình ML', icon: Brain },
  { path: '/decision', label: '6. Quyết định', icon: Scale },
  { path: '/methodology', label: '7. Phương pháp & nguồn', icon: BookOpenCheck },
];

export const NavigationDrawer: React.FC<NavigationDrawerProps> = ({
  isOpen,
  onClose,
  triggerRef,
  snapshotVersion = null,
}) => {
  const [searchParams] = useSearchParams();

  return (
    <Drawer isOpen={isOpen} onClose={onClose} triggerRef={triggerRef}>
      <div id="navigation-drawer" className="nav-drawer">
        {/* Drawer Header */}
        <div className="nav-drawer__head">
          <div>
            <div className="nav-drawer__brand">AICOR</div>
            <div className="nav-drawer__meta">MSFT vs GOOGL</div>
          </div>
          <IconButton aria-label="Đóng menu" variant="ghost" size="sm" onClick={onClose}>
            <X size={18} />
          </IconButton>
        </div>

        {/* Navigation list */}
        <nav aria-label="Danh mục chính" className="nav-drawer__list">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const nextParams = new URLSearchParams();
            if (['/', '/financials', '/ai'].includes(item.path) && searchParams.has('company')) {
              nextParams.set('company', searchParams.get('company')!);
            }
            if (['/', '/investor'].includes(item.path) && searchParams.has('bench')) {
              nextParams.set('bench', searchParams.get('bench')!);
            }
            if (item.path === '/financials' && searchParams.has('q')) {
              nextParams.set('q', searchParams.get('q')!);
            }
            if (item.path === '/ai' && searchParams.has('lag')) {
              nextParams.set('lag', searchParams.get('lag')!);
            }
            const searchString = nextParams.toString() ? `?${nextParams.toString()}` : '';
            const fullPath = `${item.path}${searchString}`;

            return (
              <NavLink
                key={item.path}
                to={fullPath}
                onClick={onClose}
                end={item.path === '/'}
                className={({ isActive }) =>
                  `nav-drawer__link${isActive ? ' nav-drawer__link--active' : ''}`
                }
              >
                <Icon size={17} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        {/* Drawer Footer */}
        <div className="nav-drawer__foot">
          <div className="nav-drawer__snapshot">Snapshot: {snapshotVersion}</div>
          <div className="nav-drawer__note">
            {snapshotVersion ? 'Dữ liệu có phiên bản' : 'Chưa có phiên bản dữ liệu'}
          </div>
        </div>
      </div>
    </Drawer>
  );
};
