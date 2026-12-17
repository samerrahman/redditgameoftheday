export const ENFORCE_SINGLE_DAILY_RUN: boolean = false;

/** Posts from this UTC date onward cannot restart today's seed mid-run. */
export const NO_RESTART_FROM_DATE = '2026-12-17';

export function canRestartSeedForDate(utcDate: string): boolean {
  return !ENFORCE_SINGLE_DAILY_RUN && utcDate < NO_RESTART_FROM_DATE;
}

export const DEV_RESET_USERNAME = 'Mental_Glove6343';

const UNBUILT_PREFIX = '__DUNGEONLE_';
export const BUILD_ID = '__DUNGEONLE_BUILD_ID__';

export function isStampedBuildId(buildId: string): boolean {
  return buildId.length > 0 && !buildId.startsWith(UNBUILT_PREFIX);
}

export function isDevResetAccount(username: string | undefined | null): boolean {
  if (!username) return false;
  return username.trim().toLowerCase() === DEV_RESET_USERNAME.toLowerCase();
}
