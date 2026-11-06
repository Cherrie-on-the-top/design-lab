"""Start a new daily issue.  Usage:  python3 engine/new.py [YYYY-MM-DD]

Creates content/daily/<date>/issue.json with one example item to overwrite.
Date defaults to today in New York time. Refuses to overwrite an existing issue.
"""
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent

EXAMPLE = {
    'line': [
        {'id': 'A1', 'text': '四到八个字的短句'},
        {'id': 'B1', 'text': '第二个短句'},
    ],
    'items': [
        {
            'id': 'A1',
            'must': True,
            'title': '一句话标题，说清这是什么',
            'handle': '作者的X用户名',
            'url': 'https://x.com/作者/status/帖子id',
            'links': [{'text': '官网 成品域名', 'url': 'https://成品的网址'}],
            'look': '看哪里：告诉读者盯住画面里的哪个动作或细节。',
            'judge': {
                'learn': '可学：做法是什么，为什么好。',
                'new': '新：哪一点以前没见过；不新就直说。',
                'cliche': '套路：哪一部分已经很常见。',
            },
        },
        {
            'id': 'B1',
            'title': '第二条',
            'handle': '作者',
            'url': 'https://x.com/作者/status/帖子id',
            'links': [],
            'look': '看哪里。',
            'judge': {'learn': '可学。', 'new': '新。', 'cliche': '套路。'},
            'note': '可选：素材说明，例如“原帖无视频，这是仓库截图”。没有就删掉这一行。',
        },
    ],
}


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else datetime.now(ZoneInfo('America/New_York')).date().isoformat()
    datetime.strptime(d, '%Y-%m-%d')
    folder = ROOT / 'content' / 'daily' / d
    p = folder / 'issue.json'
    if p.exists():
        sys.exit(f'{p.relative_to(ROOT)} 已存在，不覆盖。直接编辑它。')
    folder.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(EXAMPLE, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'已创建 {p.relative_to(ROOT)}。')
    print('下一步：把示例条目换成今天的内容；每条的素材用 engine/clip.py 放进同一个文件夹。')
    print(f'写完后复制成 {p.with_name("issue.en.json").relative_to(ROOT)}，把文字字段译成英文（缺了它校验不通过，不能发布）。')


if __name__ == '__main__':
    main()
