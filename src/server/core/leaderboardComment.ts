import { reddit, redis } from '@devvit/web/server';
import type { DailyLeaderboardEntry } from '../../shared/types.ts';
import { formatDuration } from '../../shared/share.ts';

const LB_COMMENT_KEY_PREFIX = 'dungeonle:lbcomment:';

export function formatLeaderboardCommentMarkdown(
  utcDate: string,
  entries: DailyLeaderboardEntry[],
): string {
  const lines = [
    `**DUNGEONLE — Daily Leaderboard (${utcDate})**`,
    '',
  ];
  if (entries.length === 0) {
    lines.push('*No runs recorded yet today. Enter the dungeon to claim #1!*');
  } else {
    lines.push('| Rank | Player | Floor | Rooms | Score | Time |');
    lines.push('| :---: | :--- | :---: | :---: | :---: | :---: |');
    entries.forEach((entry, idx) => {
      const rank = idx + 1;
      const floorLabel = `F${entry.floorReached}`;
      const scoreLabel = entry.score.toLocaleString('en-US');
      const timeLabel = formatDuration(entry.elapsedSec);
      lines.push(
        `| #${rank} | ${entry.player} | ${floorLabel} | ${entry.roomsCleared} | ${scoreLabel} | ${timeLabel} |`,
      );
    });
  }
  lines.push('');
  lines.push('*One shared daily seed — one attempt per day. Updates automatically.*');
  return lines.join('\n');
}

export async function syncPinnedLeaderboardComment(
  postId: string,
  utcDate: string,
  entries: DailyLeaderboardEntry[],
): Promise<void> {
  const key = `${LB_COMMENT_KEY_PREFIX}${postId}`;
  const text = formatLeaderboardCommentMarkdown(utcDate, entries);
  try {
    const existingId = await redis.get(key);
    if (existingId && existingId.startsWith('t1_')) {
      const comment = await reddit.getCommentById(existingId as `t1_${string}`);
      await comment.edit({ text });
      return;
    }

    const created = await reddit.submitComment({
      id: postId as `t3_${string}`,
      text,
    });
    await redis.set(key, created.id);
    try {
      await created.distinguish(true);
    } catch {
      /* Distinguishing/stickying requires mod perms; keep the comment even if not sticky. */
    }
  } catch (error) {
    console.warn(`Pinned leaderboard comment sync failed for ${postId}:`, error);
  }
}
