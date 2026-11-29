import React from 'react';

export interface ChipProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  active?: boolean;
  icon?: React.ReactNode;
}

export const Chip: React.FC<ChipProps> = ({
  children,
  active = false,
  icon,
  style,
  className = '',
  ...props
}) => {
  return (
    <button
      style={style}
      className={`ui-chip ${active ? 'ui-chip--active' : ''} ${className}`}
      {...props}
    >
      {icon && <span className="ui-chip__icon">{icon}</span>}
      {children}
    </button>
  );
};
