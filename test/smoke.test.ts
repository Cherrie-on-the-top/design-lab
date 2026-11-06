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

  it('serves every Chinese page and its English twin under /en/, linked by #lang-switch', async () => {
    const get = async (path: string) => {
      const ctx = createExecutionContext();
      const res = await worker.fetch(new Request(`https://design-lab.example.test${path}`), env, ctx);
      await waitOnExecutionContext(ctx);
      return res;
    };
    const v = (await (await get('/version.json')).json()) as { latest_daily: string; latest_topic: string | null };
    const paths = ['/', `/daily/${v.latest_daily}`, ...(v.latest_topic ? [`/topic/${v.latest_topic}`] : [])];
    for (const zh of paths) {
      const en = zh === '/' ? '/en/' : '/en' + zh;
      const [a, b] = [await get(zh), await get(en)];
      expect(a.status, zh).toBe(200);
      expect(b.status, en).toBe(200);
      const [za, eb] = [await a.text(), await b.text()];
      expect(za, zh).toContain('<html lang="zh-Hans">');
      expect(eb, en).toContain('<html lang="en">');
      for (const html of [za, eb]) {
        expect(html).toContain('id="lang-switch"');
        expect(html).toContain(`<link rel="alternate" hreflang="x-default" href="https://design-lab.haoli-agi.com${zh}">`);
        expect(html).toContain(`<link rel="alternate" hreflang="en" href="https://design-lab.haoli-agi.com${en}">`);
        expect(html).toMatch(/<script src="(\.\.\/)*lab\.js"><\/script>\n<script src="(\.\.\/)*atlas\.js" defer><\/script>/);
      }
    }
  });

  it('serves API paths other than /api/e from the assets too', async () => {
    const ctx = createExecutionContext();
    const res = await worker.fetch(new Request('https://design-lab.example.test/api/nope'), env, ctx);
    await waitOnExecutionContext(ctx);
    expect(res.status).toBe(404); // dist/404.html
  });
});
