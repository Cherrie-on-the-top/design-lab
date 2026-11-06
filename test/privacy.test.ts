import { createExecutionContext, waitOnExecutionContext } from 'cloudflare:test';
import { env } from 'cloudflare:workers';
import { beforeAll, describe, expect, it } from 'vitest';
import worker from '../src/worker/index';

// The privacy page (engine/assets/privacy.html) must name everything atlas.js sends and the beacons table stores.
// Reads the built site through the ASSETS binding, so run python3 engine/build.py first.

async function get(path: string): Promise<Response> {
  const ctx = createExecutionContext();
  const res = await worker.fetch(new Request(`https://design-lab.example.test${path}`), env, ctx);
  await waitOnExecutionContext(ctx);
  return res;
}

const listed = (html: string, attr: string) =>
  new Set([...html.matchAll(new RegExp(`${attr}="([^"]*)"`, 'g'))].flatMap((m) => m[1].split(/\s+/).filter(Boolean)));
const sorted = (s: Iterable<string>) => [...s].sort();

let page = '';
let script = '';
beforeAll(async () => {
  page = await (await get('/privacy')).text();
  script = await (await get('/atlas.js')).text();
});

describe('privacy page', () => {
  it('is served at /privacy in both languages', async () => {
    expect((await get('/privacy')).status).toBe(200);
    expect(page).toContain('隐私说明');
    expect(page).toContain('lang="en"');
  });

  it('names every stored beacons column', async () => {
    const cols = (await env.DB.prepare('PRAGMA table_info(beacons)').all<{ name: string }>()).results
      .map((c) => c.name).filter((c) => c !== 'id');
    expect(sorted(listed(page, 'data-cols'))).toEqual(sorted(cols));
  });

  it('names every page-context field atlas.js sends', () => {
    const body = /function meta\(\) \{[\s\S]*?return \{([\s\S]*?)\};/.exec(script)?.[1] ?? '';
    const keys = [...body.matchAll(/(?:^|[\s{,])([a-z]+): /g)].map((m) => m[1]);
    expect(keys.length).toBeGreaterThan(10);
    expect(sorted(listed(page, 'data-meta'))).toEqual(sorted(new Set(keys)));
  });

  it('names every event kind atlas.js sends', () => {
    const kinds = new Set([...script.matchAll(/k: '([a-z]+)'/g)].map((m) => m[1]));
    expect(sorted(listed(page, 'data-ev'))).toEqual(sorted(kinds));
  });

  it('states the configured retention', () => {
    expect(/data-retention-days="(\d+)"/.exec(page)?.[1]).toBe(env.RETENTION_DAYS);
    expect(page).toContain(`${env.RETENTION_DAYS} 天`);
    expect(page).toContain(`${env.RETENTION_DAYS} days`);
  });

  it('is linked from the footer of the generated pages', async () => {
    const home = await (await get('/')).text();
    expect(home).toMatch(/<footer class="sec ft">[\s\S]*href="privacy\.html"/);
  });
});
