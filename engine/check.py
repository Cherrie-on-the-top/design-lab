"""Check content/ before pushing.  Usage:  python3 engine/check.py

Exit 0 = safe to push. Exit 1 = fix the lines marked ✗ first.
Lines marked ! are reminders; they do not block publishing.
The same check runs on GitHub before every deploy.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from content import load  # noqa: E402


def main():
    site, issues, topics, rep = load()
    for e in rep.errors:
        print('✗', e)
    for w in rep.warnings:
        print('!', w)
    if rep.errors:
        print(f'\n有 {len(rep.errors)} 个错误，先改完再推送。')
        sys.exit(1)
    last = issues[-1]
    print(f'通过：{len(issues)} 期日报（最新 {last["date"]}，{len(last["items"])} 条，'
          f'首页放映 {"、".join(last["reel"])}），{len(topics)} 个专题。')


if __name__ == '__main__':
    main()
