import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  applyTextSize,
  isTextSize,
  nextTextSize,
  readSavedTextSize,
  textSizeLabel,
} from './text-size';

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('text size preference', () => {
  it('cycles through the three supported sizes', () => {
    expect(nextTextSize('normal')).toBe('large');
    expect(nextTextSize('large')).toBe('xlarge');
    expect(nextTextSize('xlarge')).toBe('normal');
  });

  it('uses Vietnamese labels for the controls', () => {
    expect(textSizeLabel('normal')).toBe('Chuẩn');
    expect(textSizeLabel('large')).toBe('Lớn');
    expect(textSizeLabel('xlarge')).toBe('Rất lớn');
  });

  it('rejects unsupported values', () => {
    expect(isTextSize('huge')).toBe(false);
    expect(isTextSize(null)).toBe(false);
    expect(isTextSize('large')).toBe(true);
  });

  it('applies the attribute and persists the choice', () => {
    const attributes = new Map<string, string>();
    const root = {
      setAttribute: (name: string, value: string) => attributes.set(name, value),
    } as unknown as HTMLElement;
    const storage = new Map<string, string>();
    vi.stubGlobal('localStorage', {
      getItem: (key: string) => storage.get(key) ?? null,
      setItem: (key: string, value: string) => storage.set(key, value),
    });

    applyTextSize('large', root);

    expect(attributes.get('data-text-size')).toBe('large');
    expect(storage.get('aicor-text-size')).toBe('large');
    expect(readSavedTextSize()).toBe('large');
  });
});
