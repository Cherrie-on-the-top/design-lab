"""Check content/ before pushing.  Usage:  python3 engine/check.py

Checks the Chinese files and their English twins (*.en.json); a missing twin is an error.
Exit 0 = safe to push. Exit 1 = fix the lines marked ✗ first.
Lines marked ! are reminders; they do not block publishing.
The same check runs on GitHub before every deploy.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from content import load_all  # noqa: E402


def main():
    langs, rep = load_all()
    site, issues, topics = langs['zh']
    for e in rep.errors:
        print('✗', e)
    for w in rep.warnings:
        print('!', w)
    if rep.errors:
        print(f'\n有 {len(rep.errors)} 个错误，先改完再推送。')
        sys.exit(1)
    last = issues[-1]
    print(f'通过：{len(issues)} 期日报（最新 {last["date"]}，{len(last["items"])} 条，'
          f'首页放映 {"、".join(last["reel"])}），{len(topics)} 个专题；每份都有英文对照。')


if __name__ == '__main__':
    main()
