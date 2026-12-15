import { describe, expect, it } from 'vitest';
import { difficultyLabel, formatAltitude, formatDistance, formatInr, formatSeason } from './home';

describe('homepage formatters', () => {
  it('abbreviates season months from the API', () => {
    expect(formatSeason(['December', 'January', 'February'])).toBe('Dec · Jan · Feb');
    expect(formatSeason(['Spring (Mar-May)'])).toBe('Spring (Mar-May)');
    expect(formatSeason([])).toBe('');
  });

  it('formats rupees, altitude and distance without inventing values', () => {
    expect(formatInr(6999)).toBe('₹6,999');
    expect(formatAltitude(3886)).toBe('3,886 m');
    expect(formatAltitude(0)).toBe('—');
    expect(formatDistance(16.5)).toBe('16.5 km');
    expect(formatDistance(null)).toBe('—');
  });

  it('labels difficulty from the stored value', () => {
    expect(difficultyLabel('moderate')).toBe('Moderate');
    expect(difficultyLabel('difficult')).toBe('Difficult');
  });
});
