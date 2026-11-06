"""Check, commit and push content in one step.  Usage:  python3 engine/ship.py "日报 2026-11-05" [--all]

1. Runs the same check as engine/check.py; stops on any error (including a missing English twin, issue.en.json / topic.en.json).
2. Builds once locally to catch template errors.
3. Commits content/ (with --all: every change in the repo), pulls with rebase, pushes.
GitHub then rebuilds and deploys; the site updates in about 2 minutes.
Check it at <site url>/version.json (latest_daily should be your date).
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(*args, check=True):
    r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode:
        sys.exit(f'git {" ".join(args)} 失败：\n{r.stderr or r.stdout}')
    return r.stdout.strip()


def main():
    args = [a for a in sys.argv[1:] if a != '--all']
    everything = '--all' in sys.argv[1:]
    msg = args[0] if args else '更新内容'
    branch = git('rev-parse', '--abbrev-ref', 'HEAD')
    if branch != 'main':
        sys.exit(f'当前在分支 {branch}，ship.py 只在 main 上发布（推 main 就是上线）。试验分支请用 git push origin {branch}。')
    py = sys.executable
    if subprocess.run([py, 'engine/check.py'], cwd=ROOT).returncode:
        sys.exit(1)
    if subprocess.run([py, 'engine/build.py'], cwd=ROOT, stdout=subprocess.DEVNULL).returncode:
        sys.exit('本地构建失败，没有推送。')
    git('add', '--all', '.' if everything else 'content')
    if not git('diff', '--cached', '--name-only'):
        print('没有新改动，不需要推送。')
        return
    git('commit', '-m', msg)
    git('pull', '--rebase', '--autostash', 'origin', 'main')
    git('push', 'origin', 'HEAD:main')
    url = json.loads((ROOT / 'content' / 'site.json').read_text(encoding='utf-8')).get('url', '')
    print(f'已推送 {git("rev-parse", "--short", "HEAD")}。约 2 分钟后上线：{url}/version.json')


if __name__ == '__main__':
    main()
