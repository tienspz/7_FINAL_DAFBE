export const TEXT_SIZES = ['normal', 'large', 'xlarge'] as const;
export type TextSize = (typeof TEXT_SIZES)[number];

export const TEXT_SIZE_STORAGE_KEY = 'aicor-text-size';

const LABELS: Record<TextSize, string> = {
  normal: 'Chuẩn',
  large: 'Lớn',
  xlarge: 'Rất lớn',
};

export function isTextSize(value: unknown): value is TextSize {
  return typeof value === 'string' && (TEXT_SIZES as readonly string[]).includes(value);
}

export function nextTextSize(current: TextSize): TextSize {
  const index = TEXT_SIZES.indexOf(current);
  return TEXT_SIZES[(index + 1) % TEXT_SIZES.length];
}

export function textSizeLabel(size: TextSize): string {
  return LABELS[size];
}

export function readSavedTextSize(): TextSize {
  try {
    const saved = localStorage.getItem(TEXT_SIZE_STORAGE_KEY);
    if (isTextSize(saved)) return saved;
  } catch {
    // localStorage may be unavailable in private modes.
  }
  return 'normal';
}

export function applyTextSize(
  size: TextSize,
  root: HTMLElement = document.documentElement,
): void {
  root.setAttribute('data-text-size', size);
  try {
    localStorage.setItem(TEXT_SIZE_STORAGE_KEY, size);
  } catch {
    // Persisting the preference is best-effort.
  }
}
