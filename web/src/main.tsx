import React from 'react';
import ReactDOM from 'react-dom/client';
import { App } from './App';
import { readSavedTextSize } from './lib/text-size';
import './styles/globals.css';
import './styles/shell.css';
import './styles/ui.css';
import './styles/kit.css';
import './styles/investor.css';

// Ensure default theme from localStorage or system preference
try {
  const savedTheme = localStorage.getItem('aicor-theme');
  if (savedTheme === 'light' || savedTheme === 'dark') {
    document.documentElement.setAttribute('data-theme', savedTheme);
  } else if (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches) {
    document.documentElement.setAttribute('data-theme', 'light');
  } else {
    document.documentElement.setAttribute('data-theme', 'dark');
  }
} catch {
  // localStorage blocked or unavailable
}

// Apply the saved reading-size preference before the first paint.
document.documentElement.setAttribute('data-text-size', readSavedTextSize());

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);

