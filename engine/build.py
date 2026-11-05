"""Build the whole site into dist/.  Usage:  python3 engine/build.py

Reads content/, writes dist/ from scratch (dist/ is never committed).
Stops with the same messages as check.py when content has errors.
"""
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402
from content import CONTENT, ROOT, load  # noqa: E402

DIST = ROOT / 'dist'
ASSETS = ROOT / 'engine' / 'assets'


def commit():
    try:
        return subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError:
        return ''


def main():
    site, issues, topics, rep = load()
    if rep.errors:
        print('内容有错误，没有生成网站：', file=sys.stderr)
        for e in rep.errors:
            print('  ✗', e, file=sys.stderr)
        sys.exit(1)
    S = render.Site(site, issues, topics)

    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / 'daily').mkdir(parents=True)
    (DIST / 'topic').mkdir()
    out = {'index.html': render.home(S), '404.html': render.not_found(S)}
    for iss in issues:
        out[f'daily/{iss["date"]}.html'] = render.daily(S, iss)
    for t in topics:
        out[f'topic/{t["slug"]}.html'] = render.topic(S, t)
    for rel, html in out.items():
        (DIST / rel).write_text(html, encoding='utf-8')
    for f in ASSETS.iterdir():
        shutil.copy2(f, DIST / f.name)

    # media: daily/<date>/<id>.{jpg,mp4} and topics/<slug>/media/* -> dist/media/...
    for iss in issues:
        dst = DIST / 'media' / 'daily' / iss['date']
        dst.mkdir(parents=True)
        for it in iss['items']:
            for ext in ('jpg', 'mp4'):
                src = CONTENT / 'daily' / iss['date'] / f'{it["id"]}.{ext}'
                if src.exists():
                    shutil.copy2(src, dst / src.name)
    for t in topics:
        shutil.copytree(CONTENT / 'topics' / t['slug'] / 'media', DIST / 'media' / 'topics' / t['slug'])

    version = {'latest_daily': issues[-1]['date'], 'issues': len(issues),
               'latest_topic': topics[-1]['slug'] if topics else None, 'commit': commit(),
               'built_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}
    (DIST / 'version.json').write_text(json.dumps(version, ensure_ascii=False, indent=1), encoding='utf-8')
    for w in rep.warnings:
        print('  ! 提醒', w)
    print(f'已生成 dist/：{len(issues)} 期日报，{len(topics)} 个专题，最新日报 {issues[-1]["date"]}')


if __name__ == '__main__':
    main()
