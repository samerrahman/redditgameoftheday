import { reddit } from '@devvit/web/server';
import { getUtcDateString } from '../../shared/rng.ts';
import { syncPinnedLeaderboardComment } from './leaderboardComment.ts';

export const createPost = async (dateOverride?: string) => {
  const utcDate = getUtcDateString(dateOverride);
  const post = await reddit.submitCustomPost({
    title: `DUNGEONLE — ${utcDate}`,
    postData: { utcDate },
  });
  await syncPinnedLeaderboardComment(post.id, utcDate, []);
  return post;
};
