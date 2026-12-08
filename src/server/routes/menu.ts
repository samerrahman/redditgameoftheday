import { Hono } from 'hono';
import type { UiResponse } from '@devvit/web/shared';
import { context, redis } from '@devvit/web/server';
import { getUtcDateString } from '../../shared/rng.ts';
import { createPost } from '../core/post';

const DAILY_POST_KEY_PREFIX = 'dungeonle:daily_post:';

export const menu = new Hono();

menu.post('/post-create', async (c) => {
  try {
    const post = await createPost();

    return c.json<UiResponse>(
      {
        navigateTo: `https://reddit.com/r/${context.subredditName}/comments/${post.id}`,
      },
      200
    );
  } catch (error) {
    console.error(`Error creating post: ${error}`);
    return c.json<UiResponse>(
      {
        showToast: 'Failed to create post',
      },
      400
    );
  }
});

menu.post('/post-backfill', async (c) => {
  try {
    const now = new Date();
    const created: string[] = [];
    for (const offsetDays of [-2, -1, 0]) {
      const target = new Date(
        Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + offsetDays),
      );
      const utcDate = getUtcDateString(target.toISOString().slice(0, 10));
      const guardKey = `${DAILY_POST_KEY_PREFIX}${utcDate}`;
      if (await redis.get(guardKey)) continue;
      const post = await createPost(utcDate);
      await redis.set(guardKey, post.id);
      created.push(utcDate);
    }

    return c.json<UiResponse>(
      {
        showToast:
          created.length > 0
            ? `Created Dungeonle posts for: ${created.join(', ')}`
            : 'Posts for the past 2 days + today already exist',
      },
      200,
    );
  } catch (error) {
    console.error(`Error backfilling posts: ${error}`);
    return c.json<UiResponse>({ showToast: 'Failed to create backfill posts' }, 400);
  }
});

menu.post('/example-form', async (c) => {
  return c.json<UiResponse>(
    {
      showForm: {
        name: 'exampleForm',
        form: {
          title: 'Example form',
          fields: [{ name: 'message', label: 'Message', type: 'string' }],
        },
      },
    },
    200
  );
});
