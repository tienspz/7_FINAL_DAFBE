export interface ThemeColors {
  isDark: boolean;
  bg: string;
  surface: string;
  line: string;
  text: string;
  textMuted: string;
  msft: string;
  googl: string;
  spy: string;
  qqq: string;
  pos: string;
  neu: string;
  neg: string;
}

export function getThemeColors(isDark: boolean): ThemeColors {
  if (isDark) {
    return {
      isDark: true,
      bg: '#0B0C0E',
      surface: '#121417',
      line: '#242830',
      text: '#E9ECF0',
      textMuted: '#9AA3AE',
      msft: '#4FB8D4',
      googl: '#D9A03F',
      spy: '#6E7681',
      qqq: '#8B94A0',
      pos: '#45C48A',
      neu: '#D9B75A',
      neg: '#E47070',
    };
  }
  return {
    isDark: false,
    bg: '#F7F6F2',
    surface: '#FFFFFF',
    line: '#DDD9CF',
    text: '#101216',
    textMuted: '#525A66',
    msft: '#0E6F85',
    googl: '#8A5A12',
    spy: '#6B7480',
    qqq: '#3F4854',
    pos: '#0A7A4E',
    neu: '#8A6410',
    neg: '#B3352F',
  };
}

const NUMERIC_FONT = "'Atkinson Hyperlegible Next', sans-serif";

/** Shared ECharts frame: hairline grid, no chart junk, tabular labels. */
export function getEChartsBaseOption(isDark: boolean) {
  const c = getThemeColors(isDark);
  return {
    backgroundColor: 'transparent',
    color: [c.msft, c.googl, c.spy, c.qqq],
    textStyle: {
      fontFamily: NUMERIC_FONT,
      color: c.textMuted,
      fontSize: 12,
    },
    grid: {
      left: 4,
      right: 12,
      bottom: 4,
      top: 36,
      containLabel: true,
    },
    tooltip: {
      trigger: 'axis',
      backgroundColor: c.surface,
      borderColor: c.line,
      borderWidth: 1,
      padding: [8, 12],
      extraCssText: 'border-radius:8px; box-shadow:0 8px 24px rgba(0,0,0,0.24);',
      textStyle: {
        color: c.text,
        fontSize: 13,
        fontFamily: NUMERIC_FONT,
      },
      axisPointer: {
        type: 'line',
        lineStyle: { color: c.line, width: 1, type: 'solid' },
      },
    },
    legend: {
      icon: 'roundRect',
      itemWidth: 10,
      itemHeight: 10,
      itemGap: 18,
      textStyle: {
        color: c.textMuted,
        fontSize: 12,
        fontFamily: NUMERIC_FONT,
      },
      top: 0,
      right: 0,
    },
    xAxis: {
      axisLine: { lineStyle: { color: c.line } },
      axisTick: { show: false },
      axisLabel: {
        color: c.textMuted,
        fontSize: 12,
        fontFamily: NUMERIC_FONT,
        margin: 10,
      },
      splitLine: { show: false },
    },
    yAxis: {
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: {
        color: c.textMuted,
        fontSize: 12,
        fontFamily: NUMERIC_FONT,
        margin: 8,
      },
      splitLine: { lineStyle: { color: c.line, type: 'solid', opacity: 0.7 } },
    },
  };
}
