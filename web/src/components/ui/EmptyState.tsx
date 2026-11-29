import React from 'react';

export const EmptyState: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <div role="status" className="ui-empty-state">
    {children}
  </div>
);
