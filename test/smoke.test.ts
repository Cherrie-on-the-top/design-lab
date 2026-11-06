import { createExecutionContext, waitOnExecutionContext } from 'cloudflare:test';
import { env } from 'cloudflare:workers';
import { describe, expect, it } from 'vitest';
import worker from '../src/worker/index';

describe('scaffold', () => {
  it('applies the migrations', async () => {
    const { results } = await env.DB.prepare(
      "SELECT name FROM sqlite_master WHERE type = 'table' AND name IN ('beacons', 'salts', 'counters') ORDER BY name",
    ).all<{ name: string }>();
    expect(results.map((r) => r.name)).toEqual(['beacons', 'counters', 'salts']);
  });

  it('has no scheduled handler (the account has no free cron slot left)', () => {
    expect('scheduled' in worker).toBe(false);
  });

  it('hands every other path to the static assets', async () => {
    const ctx = createExecutionContext();
    const res = await worker.fetch(new Request('https://design-lab.example.test/version.json'), env, ctx);
    await waitOnExecutionContext(ctx);
    expect(res.status).toBe(200);
    expect(await res.json()).toHaveProperty('latest_daily');
  });

  it('serves API paths other than /api/e from the assets too', async () => {
    const ctx = createExecutionContext();
    const res = await worker.fetch(new Request('https://design-lab.example.test/api/nope'), env, ctx);
    await waitOnExecutionContext(ctx);
    expect(res.status).toBe(404); // dist/404.html
  });
});
