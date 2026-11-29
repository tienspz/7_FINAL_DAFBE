import React, { useEffect, useRef, useState } from 'react';
import type { EChartsOption } from 'echarts';
import type { ECharts } from 'echarts/core';

/**
 * Groups are connected once per page lifetime. Charts that join later still
 * receive pointer/zoom actions because ECharts resolves the group members at
 * event time.
 */
const connectedGroups = new Set<string>();

export interface EChartProps {
  option: EChartsOption;
  style?: React.CSSProperties;
  className?: string;
  ariaLabel?: string;
  onChartReady?: (chart: ECharts) => void;
  groupId?: string;
}

export const EChart: React.FC<EChartProps> = ({
  option,
  style,
  className = '',
  ariaLabel = 'Biểu đồ dữ liệu',
  onChartReady,
  groupId,
}) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<ECharts | null>(null);
  const [chartReady, setChartReady] = useState(false);
  const [chartError, setChartError] = useState<string | null>(null);
  const [reducedMotion, setReducedMotion] = useState(() =>
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  );

  useEffect(() => {
    const preference = window.matchMedia('(prefers-reduced-motion: reduce)');
    const updatePreference = () => setReducedMotion(preference.matches);
    preference.addEventListener('change', updatePreference);
    return () => preference.removeEventListener('change', updatePreference);
  }, []);

  useEffect(() => {
    const element = chartRef.current;
    if (!element) return;

    let active = true;
    let initializing = false;
    let observer: IntersectionObserver | null = null;
    let resizeObserver: ResizeObserver | null = null;
    const handleResize = () => chartInstance.current?.resize();

    const initialize = async () => {
      if (initializing || chartInstance.current) return;
      initializing = true;
      try {
        const [echarts, charts, components, renderers] = await Promise.all([
          import('echarts/core'),
          import('echarts/charts'),
          import('echarts/components'),
          import('echarts/renderers'),
        ]);
        if (!active || !chartRef.current) return;

        echarts.use([
          charts.BarChart,
          charts.LineChart,
          charts.ScatterChart,
          components.AxisPointerComponent,
          components.DataZoomComponent,
          components.GridComponent,
          components.LegendComponent,
          components.MarkLineComponent,
          components.TooltipComponent,
          renderers.CanvasRenderer,
        ]);
        const chart = echarts.init(chartRef.current);
        chartInstance.current = chart;
        if (groupId) {
          chart.group = groupId;
          if (!connectedGroups.has(groupId)) {
            // Links tooltip/crosshair and dataZoom across charts in the group.
            echarts.connect(groupId);
            connectedGroups.add(groupId);
          }
        }
        setChartReady(true);

        if (typeof ResizeObserver !== 'undefined') {
          resizeObserver = new ResizeObserver(handleResize);
          resizeObserver.observe(chartRef.current);
        } else {
          window.addEventListener('resize', handleResize);
        }
      } catch (error) {
        if (active) {
          setChartError(error instanceof Error ? error.message : String(error));
        }
      }
    };

    // IntersectionObserver keeps the first paint cheap, but a tab that is not
    // visible (or an immediate scroll jump) may never deliver the callback.
    // The timeout guarantees a chart is rendered instead of staying blank.
    const fallback = window.setTimeout(() => {
      observer?.disconnect();
      void initialize();
    }, 800);

    if (typeof IntersectionObserver === 'undefined') {
      void initialize();
    } else {
      observer = new IntersectionObserver(
        (entries) => {
          if (entries.some((entry) => entry.isIntersecting)) {
            observer?.disconnect();
            void initialize();
          }
        },
        { rootMargin: '160px' }
      );
      observer.observe(element);
    }

    return () => {
      active = false;
      window.clearTimeout(fallback);
      observer?.disconnect();
      resizeObserver?.disconnect();
      window.removeEventListener('resize', handleResize);
      chartInstance.current?.dispose();
      chartInstance.current = null;
    };
  }, [groupId]);

  useEffect(() => {
    if (!chartInstance.current) return;
    chartInstance.current.setOption({
      ...option,
      animation: !reducedMotion,
      animationDuration: reducedMotion ? 0 : 650,
      animationEasing: 'cubicOut',
    }, true);
  }, [option, reducedMotion, chartReady]);

  useEffect(() => {
    if (chartInstance.current && chartReady) onChartReady?.(chartInstance.current);
  }, [chartReady, onChartReady]);

  return (
    <div
      ref={chartRef}
      style={style}
      className={`echarts-container ${className}`}
      data-reduced-motion={reducedMotion}
      data-chart-loaded={chartReady}
      role="img"
      aria-label={chartError ? `${ariaLabel}. Lỗi: ${chartError}` : ariaLabel}
      aria-busy={!chartReady && !chartError}
    >
      {chartError && (
        <span role="alert" className="echart-error">
          Không thể tải biểu đồ: {chartError}
        </span>
      )}
    </div>
  );
};
