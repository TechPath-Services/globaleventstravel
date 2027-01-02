/** Global Events Travels was founded in 2016. Code fallbacks derive years from this. */
export const FOUNDED_YEAR = 2016;

export function yearsSinceFounding(now: Date = new Date()): number {
  return Math.max(0, now.getFullYear() - FOUNDED_YEAR);
}

/** Fallback "years of experience" figure, e.g. "11+" in 2027. CMS values are not rewritten. */
export function yearsOfExperienceValue(now: Date = new Date()): string {
  return `${yearsSinceFounding(now)}+`;
}
