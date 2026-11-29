import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useOverview } from '../../data/hooks';

/**
 * Horizontal quarter axis. A click selects one quarter; dragging across
 * quarters selects a range that the charts and tables on the page follow.
 * The selected span is scrolled into view because the newest quarter sits at
 * the far end and would otherwise open off-screen.
 */
export const QuarterRuler: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const { data } = useOverview();
  const trackRef = useRef<HTMLDivElement>(null);
  const selectedRef = useRef<HTMLButtonElement>(null);
  const [drag, setDrag] = useState<{ anchor: number; current: number } | null>(null);

  const quarters = [...new Set(data?.business_comparison.MSFT.map((item) => item.calendar_key) ?? [])];
  const latestQuarter = data?.latest_quarter ?? quarters.at(-1) ?? '';
  const requestedQuarter = searchParams.get('q');
  const fromQuarter = searchParams.get('from');
  const toQuarter = searchParams.get('to');

  const rangeBounds = useMemo<[number, number] | null>(() => {
    if (!fromQuarter || !toQuarter) return null;
    const left = quarters.indexOf(fromQuarter);
    const right = quarters.indexOf(toQuarter);
    if (left < 0 || right < 0) return null;
    return [Math.min(left, right), Math.max(left, right)];
  }, [quarters, fromQuarter, toQuarter]);

  const selectedQuarter = requestedQuarter && quarters.includes(requestedQuarter)
    ? requestedQuarter
    : rangeBounds
      ? ''
      : latestQuarter;

  const activeBounds = drag
    ? [Math.min(drag.anchor, drag.current), Math.max(drag.anchor, drag.current)] as [number, number]
    : rangeBounds;

  useEffect(() => {
    const track = trackRef.current;
    const button = selectedRef.current;
    if (!track || !button) return;
    const target = button.offsetLeft - track.clientWidth / 2 + button.offsetWidth / 2;
    track.scrollTo({ left: Math.max(0, target) });
  }, [selectedQuarter, quarters.length, rangeBounds]);

  const commit = (from: string, to: string) => {
    setSearchParams((current) => {
      const next = new URLSearchParams(current);
      if (from === to) {
        next.set('q', from);
        next.delete('from');
        next.delete('to');
      } else {
        next.set('from', from);
        next.set('to', to);
        next.delete('q');
      }
      return next;
    }, { replace: true });
  };

  const clearRange = () => {
    setSearchParams((current) => {
      const next = new URLSearchParams(current);
      next.delete('from');
      next.delete('to');
      if (latestQuarter) next.set('q', latestQuarter);
      return next;
    }, { replace: true });
  };

  return (
    <nav aria-label="Thước quý thời gian" className="quarter-ruler">
      <span className="section-label quarter-ruler__label">Quý</span>

      <div
        ref={trackRef}
        className="no-scrollbar quarter-ruler__track"
        onPointerLeave={() => setDrag(null)}
        onPointerUp={() => {
          if (!drag) return;
          const from = quarters[drag.anchor];
          const to = quarters[drag.current];
          setDrag(null);
          if (!from || !to) return;
          commit(from, to);
        }}
        onPointerCancel={() => setDrag(null)}
      >
        {quarters.map((q, index) => {
          const inRange = activeBounds ? index >= activeBounds[0] && index <= activeBounds[1] : false;
          const isSelected = q === selectedQuarter;
          const isRangeEdge = activeBounds
            ? index === activeBounds[0] || index === activeBounds[1]
            : false;
          const isYearStart = q.endsWith('-Q1');
          const isActive = isSelected || inRange;

          return (
            <button
              key={q}
              ref={isSelected ? selectedRef : undefined}
              type="button"
              aria-pressed={isActive}
              data-quarter={q}
              data-year-start={isYearStart}
              data-range-edge={isRangeEdge}
              data-selected={isSelected}
              title={`Chọn ${q}. Kéo để chọn khoảng quý.`}
              onPointerDown={(event) => {
                event.preventDefault();
                setDrag({ anchor: index, current: index });
              }}
              onPointerEnter={() => {
                setDrag((current) => (current ? { ...current, current: index } : current));
              }}
              onClick={(event) => {
                // Keyboard activation has detail 0; pointer clicks are handled
                // by pointerup so a drag never collapses into a single quarter.
                if (event.detail === 0) commit(q, q);
              }}
              className="quarter-tick"
            >
              {q}
              {isSelected && <span aria-hidden="true" className="quarter-tick__marker" />}
            </button>
          );
        })}
      </div>

      {(rangeBounds || drag) && (
        <button type="button" className="text-button quarter-ruler__reset" onClick={clearRange}>
          Toàn bộ
        </button>
      )}
    </nav>
  );
};
