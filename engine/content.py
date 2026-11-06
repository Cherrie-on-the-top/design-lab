"""Read content/ into plain dicts and check it. Shared by check.py and build.py.

Every problem message says which file and which field is wrong, in Chinese,
so a bot can fix it without reading this code.

Chinese is the default language. Every published file has an English twin next to it:
site.en.json, daily/<date>/issue.en.json, topics/<slug>/topic.en.json. The twin has the same
structure; only the wording changes (ids, urls, handles, numbers and flags must be identical).
A missing or mismatched twin is an error, so nothing ships in Chinese only.
"""
import json
import re
import struct
from datetime import date as Date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / 'content'
MAX_MEDIA_MB = 20  # Cloudflare serves at most 25 MiB per file
ID_RE = re.compile(r'^([A-Z])([0-9]{1,2})$')
SLUG_RE = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')
NAME_RE = re.compile(r'^[a-z0-9_]+$')
DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
LANGS = ('zh', 'en')
HAN_RE = re.compile(r'[㐀-䶿一-鿿]')
# Fields an English twin must copy unchanged; every other string is wording to translate.
SAME_KEYS = {'id', 'url', 'handle', 'must', 'reel', 'type', 'cover', 'date', 'dur', 'cuts', 'key',
             'sheet', 'square', 'highlight', 'overcount'}

ITEM_KEYS = {'id', 'must', 'title', 'handle', 'url', 'links', 'look', 'judge', 'note'}
X_POST_RE = re.compile(r'^https://(www\.)?(x|twitter)\.com/')
ISSUE_KEYS = {'line', 'reel', 'items'}
TOPIC_KEYS = {'date', 'short', 'kick', 'title', 'headline', 'dek', 'cover', 'blocks'}
BLOCK_KEYS = {
    'prose': {'paras'},
    'cuts': {'id', 'kicker', 'title', 'aside', 'note'},
    'film': {'id', 'title', 'short', 'meta', 'url', 'views', 'likes', 'dur', 'cuts', 'read', 'side', 'clips',
             'sheet', 'square', 'highlight', 'overcount'},
    'quotes': {'id', 'kicker', 'title', 'aside', 'rows'},
    'verdict': {'id', 'kicker', 'title', 'cards', 'learn', 'cliche'},
    'sources': {'id', 'kicker', 'title', 'links', 'gap'},
}


def _example_strings():
    try:
        from new import EXAMPLE
    except ImportError:
        return set()
    out = set()

    def walk(v):
        if isinstance(v, str):
            out.add(v)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(EXAMPLE)
    return out - {'A1', 'B1'}


EXAMPLE_TEXT = _example_strings()


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, where, msg):
        self.errors.append(f'{where}: {msg}')

    def warn(self, where, msg):
        self.warnings.append(f'{where}: {msg}')


def rel(p):
    return str(Path(p).relative_to(ROOT))


def jpeg_size(p):
    """(width, height) from a JPEG header, or None."""
    with open(p, 'rb') as f:
        if f.read(2) != b'\xff\xd8':
            return None
        while True:
            b = f.read(1)
            while b and b != b'\xff':
                b = f.read(1)
            while b == b'\xff':
                b = f.read(1)
            if not b:
                return None
            m = b[0]
            if m == 0x01 or 0xd0 <= m <= 0xd8:
                continue
            seg = f.read(2)
            if len(seg) < 2:
                return None
            n = struct.unpack('>H', seg)[0]
            if m in (0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf):
                f.read(1)
                h, w = struct.unpack('>HH', f.read(4))
                return w, h
            f.seek(n - 2, 1)


def read_json(p, rep):
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except FileNotFoundError:
        rep.err(rel(p), '文件不存在')
    except json.JSONDecodeError as e:
        rep.err(rel(p), f'JSON 格式错误，第 {e.lineno} 行第 {e.colno} 列：{e.msg}（常见原因：多了或少了逗号、引号没闭合）')
    return None


def text(obj, key, where, rep, required=True):
    v = obj.get(key)
    if v is None or (isinstance(v, str) and not v.strip()):
        if required:
            rep.err(where, f'缺少字段 "{key}"，或内容为空')
        return ''
    if not isinstance(v, str):
        rep.err(where, f'字段 "{key}" 应该是文字（带引号的字符串）')
        return ''
    return v.strip()


def unknown_keys(obj, allowed, where, rep):
    for k in obj:
        if k not in allowed:
            rep.warn(where, f'不认识的字段 "{k}"（拼写错了？允许的字段：{"、".join(sorted(allowed))}）')


def media_file(p, where, rep):
    """Check a media file's size. Returns True when it exists."""
    if not p.exists():
        return False
    mb = p.stat().st_size / 1024 / 1024
    if mb > MAX_MEDIA_MB:
        rep.err(where, f'{p.name} 有 {mb:.1f} MB，超过 {MAX_MEDIA_MB} MB 上限；用 engine/clip.py 重新压缩或剪短')
    return True


def poster(base, where, rep):
    """Load <base>.jpg (required) and <base>.mp4 (optional) next to each other."""
    jpg, mp4 = base.with_suffix('.jpg'), base.with_suffix('.mp4')
    size = None
    if media_file(jpg, where, rep):
        size = jpeg_size(jpg)
        if not size:
            rep.err(where, f'{rel(jpg)} 不是有效的 JPEG（PNG/WebP 改了扩展名不行，用 engine/clip.py 转换）')
    else:
        rep.err(where, f'缺少封面图 {rel(jpg)}（每条都要有 jpg；视频的第一帧就行，engine/clip.py 会自动生成）')
    return size or (1280, 720), media_file(mp4, where, rep)


def shape(w, h):
    return 'tall' if h > w * 1.1 else ('sq' if h > w * 0.9 else 'wide')


def en_name(name):
    """issue.json -> issue.en.json"""
    stem, ext = name.rsplit('.', 1)
    return f'{stem}.en.{ext}'


def twin(zh_path, zh_raw, rep):
    """Read the English twin of zh_path and check it has the same shape. Returns the raw English data or None."""
    p = zh_path.with_name(en_name(zh_path.name))
    if not p.exists():
        rep.err(rel(p), f'缺少英文对照文件。每份中文内容都要同时写英文版：复制 {zh_path.name} 为 {p.name}，'
                        '只翻译文字字段（title、look、judge、line 的 text、links 的 text、note 等），id、url、handle、must、reel 不变')
        return None
    en_raw = read_json(p, rep)
    if en_raw is not None and zh_raw is not None:
        same_shape(zh_raw, en_raw, rel(p), rep)
    return en_raw


def same_shape(zh, en, where, rep, path=''):
    at = f'{where} {path}'.rstrip()
    if isinstance(zh, dict) and isinstance(en, dict):
        for k in zh.keys() - en.keys():
            rep.err(at, f'缺少字段 "{k}"（中文版有它）')
        for k in en.keys() - zh.keys():
            rep.err(at, f'多了字段 "{k}"（中文版没有它）')
        for k in zh.keys() & en.keys():
            sub = f'{path}.{k}' if path else k
            if k in SAME_KEYS and zh[k] != en[k]:
                rep.err(f'{where} {sub}', f'应与中文版完全相同（{json.dumps(zh[k], ensure_ascii=False)[:80]}），只翻译文字字段')
            else:
                same_shape(zh[k], en[k], where, rep, sub)
    elif isinstance(zh, list) and isinstance(en, list):
        if len(zh) != len(en):
            rep.err(at, f'有 {len(en)} 项，中文版有 {len(zh)} 项；两版要一一对应')
        for n, (a, b) in enumerate(zip(zh, en)):
            same_shape(a, b, where, rep, f'{path}[{n}]')
    elif isinstance(zh, str) and isinstance(en, str):
        if HAN_RE.search(en):
            rep.err(at, f'英文版里还有中文，没有翻译：{en[:60]}')
    elif type(zh) is not type(en) or zh != en:
        rep.err(at, f'应与中文版相同：{json.dumps(zh, ensure_ascii=False)[:80]}')


def load_site(rep, lang='zh'):
    p = CONTENT / 'site.json'
    s = read_json(p, rep) or {}
    if lang == 'en':
        s = twin(p, s, rep) or {}
        p = p.with_name(en_name(p.name))
    cats = s.get('categories') or {}
    for c, v in cats.items():
        if not re.fullmatch(r'[A-Z]', c) or not isinstance(v, dict) or not v.get('short') or not v.get('long'):
            rep.err(rel(p), f'分类 "{c}" 格式不对，应为 "大写字母": {{"short": "短名", "long": "全名"}}')
    s.setdefault('name', 'Nigel Design Lab')
    s['categories'] = cats
    return s


def item_links(it, w, rep):
    """Links to the finished thing itself (site, demo, product, app, repo).

    The key is required so every item is a conscious choice: [] means "checked, nothing to link".
    """
    if 'links' not in it:
        rep.err(w, '缺少 "links"：作品有能直接打开的成品（网站、demo、产品、app、仓库）就写 '
                   '[{"text": "官网 agentcad.dev", "url": "https://agentcad.dev"}]；查过确实没有就写 []')
        return []
    raw = it['links']
    if not isinstance(raw, list):
        rep.err(w, '"links" 应该是列表：[{"text": "说明", "url": "https://..."}]，没有就写 []')
        return []
    out = []
    for k, link in enumerate(raw):
        lw = f'{w} links[{k}]'
        if not isinstance(link, dict) or not str(link.get('text', '')).strip() or not str(link.get('url', '')).strip():
            rep.err(lw, '每个链接写成 {"text": "说明", "url": "https://..."}')
            continue
        t, u = str(link['text']).strip(), str(link['url']).strip()
        if t in EXAMPLE_TEXT or u in EXAMPLE_TEXT:
            rep.err(lw, '还是 new.py 的示例链接：换成真的成品链接；没有成品就写 "links": []')
        elif not u.startswith('https://'):
            rep.err(lw, f'url 应以 https:// 开头：{u}')
        elif X_POST_RE.match(u):
            rep.err(lw, '这里放成品本身的链接，不放 X 帖子；原帖已经写在 "url" 里')
        out.append((t, u))
    return out


def load_issue(d, cats, rep, lang='zh'):
    p = d / 'issue.json'
    raw = read_json(p, rep)
    if lang == 'en':
        raw = twin(p, raw, rep)
        p = p.with_name(en_name(p.name))
    if raw is None:
        return None
    where = rel(p)
    if not isinstance(raw, dict):
        rep.err(where, '最外层应该是 { ... } 对象')
        return None
    unknown_keys(raw, ISSUE_KEYS, where, rep)
    items, seen = [], set()
    for n, it in enumerate(raw.get('items') or []):
        w = f'{where} items[{n}]'
        if not isinstance(it, dict):
            rep.err(w, '每一条应该是 { ... } 对象')
            continue
        unknown_keys(it, ITEM_KEYS, w, rep)
        iid = str(it.get('id', ''))
        m = ID_RE.match(iid)
        if not m:
            rep.err(w, f'id "{iid}" 格式不对，应为 分类字母 + 序号，例如 A1、B3、F2')
            continue
        w = f'{where} {iid}'
        if iid in seen:
            rep.err(w, 'id 重复')
        seen.add(iid)
        cat = m.group(1)
        if cat not in cats:
            rep.err(w, f'分类 "{cat}" 不在 content/site.json 的 categories 里；先在那里加上它的短名和全名')
        judge = it.get('judge') if isinstance(it.get('judge'), dict) else {}
        if not judge:
            rep.err(w, '缺少 "judge"：{"learn": 可学, "new": 新在哪, "cliche": 套路}')
        url = text(it, 'url', w, rep)
        if url and not url.startswith('https://'):
            rep.err(w, f'url 应以 https:// 开头：{url}')
        links = item_links(it, w, rep)
        left = [k for k, v in list(it.items()) + list(judge.items()) if isinstance(v, str) and v in EXAMPLE_TEXT]
        if left:
            rep.err(w, f'还是 new.py 的示例文字，没有换成真内容：{"、".join(left)}')
        size, has_video = poster(d / iid, w, rep)
        must = it.get('must', False)
        if not isinstance(must, bool):
            rep.err(w, '"must" 只能写 true 或 false（不带引号）')
        items.append(dict(
            id=iid, cat=cat, must=must is True, title=text(it, 'title', w, rep), handle=text(it, 'handle', w, rep).lstrip('@'),
            url=url, links=links, look=text(it, 'look', w, rep), note=text(it, 'note', w, rep, required=False),
            judge=tuple(text(judge, k, w + ' judge', rep) for k in ('learn', 'new', 'cliche')) if judge else ('', '', ''),
            size=size, shape=shape(*size), video=has_video))
    if not items:
        rep.err(where, '"items" 为空：至少要有一条')
    order = {c: i for i, c in enumerate(cats)}
    items.sort(key=lambda x: (order.get(x['cat'], 99), int(x['id'][1:])))
    by_id = {x['id']: x for x in items}

    line = []
    for n, c in enumerate(raw.get('line') or []):
        if not isinstance(c, dict) or c.get('id') not in by_id or not str(c.get('text', '')).strip():
            rep.err(f'{where} line[{n}]', '每个短句写成 {"id": "A1", "text": "短句"}，id 必须是本期已有的条目')
            continue
        if c['text'] in EXAMPLE_TEXT:
            rep.err(f'{where} line[{n}]', '还是示例短句，换成今天的内容')
        line.append((c['id'], c['text'].strip()))
    if not line:
        rep.err(where, '"line" 为空：写 2–4 个短句，合起来就是今天的一句话，每个短句指向一条')

    reel = raw.get('reel')
    if reel is None:
        cand = [x for x in items if x['must'] and x['video']] + [x for x in items if not x['must'] and x['video']]
        reel = [x['id'] for x in cand[:3]]
    else:
        bad = [i for i in reel if i not in by_id or not by_id[i]['video']]
        if bad:
            rep.err(f'{where} reel', f'{"、".join(map(str, bad))} 不存在或没有 mp4；首页放映只能放有视频的条目')
        reel = [i for i in reel if i not in bad]
    if not reel:
        rep.err(where, '本期没有任何带 mp4 的条目，首页放映没有画面')

    for f in sorted(d.iterdir()):
        stem = f.stem
        if f.name in ('issue.json', 'issue.en.json') or f.name.startswith('.'):
            continue
        if f.suffix not in ('.jpg', '.mp4') or stem not in by_id:
            rep.warn(rel(f), '没有被任何条目用到（文件名应为 条目id.jpg / 条目id.mp4）')
    return dict(date=d.name, items=items, by_id=by_id, line=line, reel=reel,
                line_text=', '.join(t for _, t in line) + '.' if lang == 'en' else '，'.join(t for _, t in line) + '。')


def load_issues(cats, rep, lang='zh'):
    issues = []
    base = CONTENT / 'daily'
    for d in sorted(base.iterdir()) if base.exists() else []:
        if d.name.startswith(('.', '_')):
            continue
        if not d.is_dir() or not DATE_RE.match(d.name):
            rep.err(rel(d), '日报文件夹名应为日期，例如 2026-11-05')
            continue
        try:
            Date.fromisoformat(d.name)
        except ValueError:
            rep.err(rel(d), '不是有效日期')
            continue
        iss = load_issue(d, cats, rep, lang)
        if iss:
            issues.append(iss)
    for n, iss in enumerate(issues):
        iss['no'] = n + 1
    return issues


def check_block(b, n, where, media, rep):
    w = f'{where} blocks[{n}]'
    t = b.get('type') if isinstance(b, dict) else None
    if t not in BLOCK_KEYS:
        rep.err(w, f'type 应为 {"、".join(BLOCK_KEYS)} 之一')
        return None
    unknown_keys(b, BLOCK_KEYS[t] | {'type'}, w, rep)
    b = dict(b)
    if t == 'prose':
        if not b.get('paras'):
            rep.err(w, 'prose 需要 "paras": ["段落", ...]')
    elif t == 'film':
        fid = str(b.get('id', ''))
        if not NAME_RE.match(fid):
            rep.err(w, 'film 的 id 只用小写字母、数字、下划线，例如 kimi_k3')
        for k in ('title', 'short', 'read'):
            text(b, k, w, rep)
        b.setdefault('clips', [])
        b['clip_sizes'] = {}
        for c in b['clips']:
            name = f'{fid}_{c.get("key", "")}'
            size, has_video = poster(media / name, f'{w} clip {c.get("key")}', rep)
            b['clip_sizes'][c.get('key')] = size
            if not has_video:
                rep.err(w, f'缺少片段视频 media/{name}.mp4')
        if b.get('sheet') and not (media / f'sheet_{fid}.jpg').exists():
            rep.err(w, f'"sheet": true 但缺少 media/sheet_{fid}.jpg')
        cuts = b.get('cuts')
        if cuts is not None and (not isinstance(cuts, list) or not isinstance(b.get('dur'), (int, float))):
            rep.err(w, '"cuts" 是切换时刻（秒）的数组，同时需要数字 "dur"（总时长秒数）')
    elif t == 'quotes':
        for r in b.get('rows') or []:
            if not r.get('url') or not r.get('who') or not r.get('quote'):
                rep.err(w, '每行需要 url、who、quote（stats 可选）')
    elif t == 'verdict':
        if not b.get('cards'):
            rep.err(w, 'verdict 需要 "cards": [{"title": ..., "text": ...}]')
    elif t == 'sources':
        if not b.get('links'):
            rep.err(w, 'sources 需要 "links": [{"url": ..., "text": ...}]')
    b['type'] = t
    return b


def load_topics(rep, lang='zh'):
    topics = []
    base = CONTENT / 'topics'
    for d in sorted(base.iterdir()) if base.exists() else []:
        if d.name.startswith(('.', '_')):
            continue
        if not d.is_dir() or not SLUG_RE.match(d.name):
            rep.err(rel(d), '专题文件夹名只用小写英文、数字和连字符，例如 launch-video-teardown')
            continue
        p = d / 'topic.json'
        raw = read_json(p, rep)
        if lang == 'en':
            raw = twin(p, raw, rep)
            p = p.with_name(en_name(p.name))
        if not isinstance(raw, dict):
            continue
        where = rel(p)
        unknown_keys(raw, TOPIC_KEYS, where, rep)
        t = {k: text(raw, k, where, rep, required=k not in ('headline',)) for k in TOPIC_KEYS - {'blocks', 'cover'}}
        if t['date'] and not DATE_RE.match(t['date']):
            rep.err(where, '"date" 格式应为 2026-11-04')
        media = d / 'media'
        cover = str(raw.get('cover', ''))
        t['cover'] = cover
        t['cover_size'], has_video = poster(media / cover, f'{where} cover', rep)
        t['cover_video'] = has_video
        t['blocks'] = [b for b in (check_block(b, n, where, media, rep) for n, b in enumerate(raw.get('blocks') or [])) if b]
        if not t['blocks']:
            rep.err(where, '"blocks" 为空')
        t['films'] = [b for b in t['blocks'] if b['type'] == 'film']
        t['slug'] = d.name
        topics.append(t)
    topics.sort(key=lambda x: (x['date'], x['slug']))
    for n, t in enumerate(topics):
        t['n'] = n + 1
    return topics


def load(lang='zh'):
    """One language. lang='en' reads the English twins and checks them against the Chinese files."""
    rep = Report()
    site = load_site(rep, lang)
    issues = load_issues(site['categories'], rep, lang)
    topics = load_topics(rep, lang)
    if not issues:
        rep.err('content/daily', '还没有任何一期日报')
    return site, issues, topics, rep


def load_all():
    """Both languages: ({'zh': (site, issues, topics), 'en': (...)}, rep). rep holds the problems of both, once each."""
    out, rep = {}, Report()
    for lang in LANGS:
        site, issues, topics, r = load(lang)
        out[lang] = (site, issues, topics)
        rep.errors += [e for e in r.errors if e not in rep.errors]
        rep.warnings += [w for w in r.warnings if w not in rep.warnings]
    return out, rep
