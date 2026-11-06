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
  it('is served at /privacy with the Atlas sections in both languages', async () => {
    expect((await get('/privacy')).status).toBe(200);
    const zh = /<section id="zh">([\s\S]*?)<\/section>/.exec(page)?.[1] ?? '';
    const en = /<section id="en" lang="en">([\s\S]*?)<\/section>/.exec(page)?.[1] ?? '';
    const h2 = (s: string) => [...s.matchAll(/<h2>([^<]*)<\/h2>/g)].map((m) => m[1]);
    expect(h2(zh)).toEqual(['记录的内容', '不记录的内容', '回访识别', '存储', '联系']);
    expect(h2(en)).toEqual(['WHAT IS RECORDED', 'WHAT IS NOT RECORDED', 'RETURN VISITS', 'STORAGE', 'CONTACT']);
    for (const s of [zh, en]) expect(s).toContain('href="https://x.com/steamedbun1111"');
    // No promise without code behind it (decided 2026-11-05): the page does not claim the data is never sold or shared.
    expect(page).not.toMatch(/不出售|不分享|not sold|not shared/);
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

  it('names every event kind atlas.js sends on this site', async () => {
    const kinds = new Set([...script.matchAll(/k: '([a-z]+)'/g)].map((m) => m[1]));
    // 'sv' needs an in-page slide viewer (#sv). The site has none, so the page does not list it;
    // if one is added, this check fails and the privacy page must name it.
    const v = (await (await get('/version.json')).json()) as { latest_daily: string; latest_topic: string | null };
    const pages = ['/', `/daily/${v.latest_daily}`, ...(v.latest_topic ? [`/topic/${v.latest_topic}`] : []), '/privacy'];
    for (const p of pages) expect(await (await get(p)).text(), p).not.toMatch(/id="sv"/);
    kinds.delete('sv');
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
    const enHome = await (await get('/en/')).text();
    expect(enHome).toMatch(/<footer class="sec ft">[\s\S]*href="privacy\.html"/); // -> /en/privacy
  });

  it('has an English twin at /en/privacy that lists the same data and retention', async () => {
    const res = await get('/en/privacy');
    expect(res.status).toBe(200);
    const en = await res.text();
    expect(en).toContain('<html lang="en">');
    expect(en).toContain('id="lang-switch"');
    for (const attr of ['data-cols', 'data-meta', 'data-ev']) expect(sorted(listed(en, attr)), attr).toEqual(sorted(listed(page, attr)));
    expect(/data-retention-days="(\d+)"/.exec(en)?.[1]).toBe(env.RETENTION_DAYS);
    expect(en).toContain(`${env.RETENTION_DAYS} days`);
    const enSection = /<section id="en" lang="en">([\s\S]*?)<\/section>/.exec(page)?.[1] ?? '';
    const h2 = (s: string) => [...s.matchAll(/<h2>([^<]*)<\/h2>/g)].map((m) => m[1]);
    expect(h2(en)).toEqual(h2(enSection));
    expect(en).not.toMatch(/not sold|not shared/);
  });
});
