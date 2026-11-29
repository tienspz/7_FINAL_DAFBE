import React from 'react';

export type BadgeTone = 'positive' | 'neutral' | 'caution' | 'msft' | 'googl' | 'muted';

export interface BadgeProps {
  children: React.ReactNode;
  tone?: BadgeTone;
  icon?: React.ReactNode;
  style?: React.CSSProperties;
  className?: string;
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  tone = 'neutral',
  icon,
  style,
  className = '',
}) => {
  return (
    <span
      style={style}
      className={`ui-badge ui-badge--${tone} ${className}`}
    >
      {icon && <span className="ui-badge__icon">{icon}</span>}
      {children}
    </span>
  );
};
