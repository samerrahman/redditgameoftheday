import { Hono } from 'hono';
import { context, redis } from '@devvit/web/server';
import { getUtcDateString } from '../../shared/rng.ts';
import { createPost } from '../core/post.ts';

const DAILY_POST_KEY_PREFIX = 'dungeonle:daily_post:';

export const scheduler = new Hono();

scheduler.post('/daily-post', async (c) => {
  const utcDate = getUtcDateString();
  const guardKey = `${DAILY_POST_KEY_PREFIX}${utcDate}`;
  try {
    const alreadyPosted = await redis.get(guardKey);
    if (alreadyPosted) {
      return c.json(
        { status: 'skipped', reason: `Daily post already created for ${utcDate}`, postId: alreadyPosted },
        200,
      );
    }

    const post = await createPost(utcDate);
    await redis.set(guardKey, post.id);

    return c.json(
      {
        status: 'success',
        message: `Daily post created in r/${context.subredditName} for ${utcDate} (id ${post.id})`,
      },
      200,
    );
  } catch (error) {
    console.error(`Error creating scheduled daily post for ${utcDate}:`, error);
    return c.json({ status: 'error', message: 'Failed to create scheduled daily post' }, 500);
  }
});
