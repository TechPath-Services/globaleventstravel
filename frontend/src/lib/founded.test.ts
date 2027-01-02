import { describe, expect, it } from 'vitest';

import { FOUNDED_YEAR, yearsOfExperienceValue, yearsSinceFounding } from './founded';

describe('founding year', () => {
  it('is 2016', () => {
    expect(FOUNDED_YEAR).toBe(2016);
  });

  it('derives the fallback years-of-experience figure from 2016', () => {
    const now = new Date('2027-01-02T00:00:00Z');
    expect(yearsSinceFounding(now)).toBe(11);
    expect(yearsOfExperienceValue(now)).toBe('11+');
  });
});
