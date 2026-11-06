"""HTML templates. Pure functions: content dicts in, HTML strings out.

Pages and their paths inside dist/:
  home   index.html
  daily  daily/<date>.html
  topic  topic/<slug>.html
All links are relative, so dist/ also works when opened with file://.
"""
import calendar
import math
from datetime import date as Date
from html import escape as esc

FONTS = ('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300;0,9..144,500;0,9..144,600;1,9..144,300'
         '&family=Noto+Serif+SC:wght@400;600;700&family=JetBrains+Mono:wght@400;600&display=swap')
WEEK = '一二三四五六日'


def wd(d):
    return '周' + WEEK[Date.fromisoformat(d).weekday()]


def md(d):
    return d[5:].replace('-', '·')


def attr_cur(flag, val='page'):
    return f' aria-current="{val}"' if flag else ''


class Site:
    """Everything a template needs to know about the whole site, plus path helpers for one page."""

    def __init__(self, site, issues, topics):
        self.site, self.issues, self.topics = site, issues, topics
        self.cats = site['categories']
        self.latest = issues[-1]
        self.topic_latest = topics[-1] if topics else None

    # ---- paths (relative to the page being written) ----
    def up(self, page):
        return '' if page == 'home' else '../'

    def home_href(self, page):
        return self.up(page) + 'index.html'

    def daily_href(self, page, d=None):
        return f'{self.up(page)}daily/{d or self.latest["date"]}.html'

    def topic_href(self, page, slug):
        return f'{self.up(page)}topic/{slug}.html'

    def dmedia(self, page, d, name):
        return f'{self.up(page)}media/daily/{d}/{name}'

    def tmedia(self, page, slug, name):
        return f'{self.up(page)}media/topics/{slug}/{name}'


def video(src_noext, w, h, cls='', label=''):
    c = f' class="{cls}"' if cls else ''
    a = f' aria-label="{esc(label)}"' if label else ''
    return (f'<video{c} src="{src_noext}.mp4" poster="{src_noext}.jpg" width="{w}" height="{h}" '
            f'muted autoplay loop playsinline preload="metadata"{a}></video>')


def item_media(S, page, iss, it, cls=''):
    w, h = it['size']
    base = S.dmedia(page, iss['date'], it['id'])
    if not it['video']:
        c = f' class="{cls}"' if cls else ''
        return f'<img{c} src="{base}.jpg" width="{w}" height="{h}" alt="{esc(it["title"])}" loading="lazy">'
    return video(base, w, h, cls, it['title'])


def topic_clip(S, page, t, name, size, cls='', label=''):
    return video(S.tmedia(page, t['slug'], name), *size, cls, label)


def topic_cover(S, page, t, cls):
    base = S.tmedia(page, t['slug'], t['cover'])
    w, h = t['cover_size']
    if t['cover_video']:
        return video(base, w, h, cls, t['short'])
    return f'<img class="{cls}" src="{base}.jpg" width="{w}" height="{h}" alt="">'


def judge_dl(it):
    l, n, c = it['judge']
    return f'<dl class="judge"><dt>可学</dt><dd>{esc(l)}</dd><dt>新</dt><dd>{esc(n)}</dd><dt>套路</dt><dd>{esc(c)}</dd></dl>'


def src_link(it):
    made = ''.join(f'<a href="{esc(u)}" target="_blank" rel="noopener">{esc(t)} ↗</a>' for t, u in it['links'])
    return (f'<p class="src"><a href="{esc(it["url"])}" target="_blank" rel="noopener">原帖 · x.com/{esc(it["handle"])} ↗</a>'
            f'{made}</p>')


def day_line(iss, href_fn):
    return '，'.join(f'<a href="{href_fn(i)}">{esc(t)}<sup>{i}</sup></a>' for i, t in iss['line']) + '。'


# ---------------- shared chrome ----------------

def site_bar(S, page):
    t = S.topic_latest
    tab2 = (f'<a href="{S.topic_href(page, t["slug"])}"{attr_cur(page == "topic")}><i>02</i>专题小记</a>' if t else '')
    d = S.latest['date']
    return f'''<header class="gh">
<a class="gh-brand" href="{S.home_href(page)}"{attr_cur(page == 'home')}>{esc(S.site['name'])}</a>
<nav class="gh-tabs" aria-label="栏目"><a href="{S.daily_href(page)}"{attr_cur(page == 'daily')}><i>01</i>灵感日报</a>{tab2}</nav>
<span class="gh-date">{md(d)} {wd(d)}</span>
</header>'''


def head(S, page, title, desc=''):
    css = S.up(page)
    d = f'\n<meta name="description" content="{esc(desc)}">' if desc else ''
    return f'''<!doctype html>
<html lang="zh-Hans">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · {esc(S.site['name'])}</title>{d}
<link rel="icon" href="{css}favicon.svg" type="image/svg+xml">
<link rel="icon" href="{css}favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{css}apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="{FONTS}" rel="stylesheet">
<link rel="stylesheet" href="{css}tokens.css">
<link rel="stylesheet" href="{css}style.css">
</head>
<body class="p-{page} d" id="top">
{site_bar(S, page)}'''


def foot(S, page):
    return f'''<footer class="sec ft"><p class="fine">本站记录阅读统计，不用 cookie，不保存原始 IP。<a href="{S.up(page)}privacy.html">隐私说明 · Privacy</a></p></footer>
<script src="{S.up(page)}lab.js"></script>
<script src="{S.up(page)}atlas.js" defer></script>
</body>
</html>
'''


# ---------------- pickers ----------------

def date_strip(S, page, sel, caption=True):
    """One month of days; days with an issue link to it. Arrows jump to the nearest month that has issues."""
    y, m = int(sel[:4]), int(sel[5:7])
    have = {i['date']: i for i in S.issues}
    latest = S.latest['date']
    cells = []
    for day in range(1, calendar.monthrange(y, m)[1] + 1):
        ds = f'{y}-{m:02d}-{day:02d}'
        inner = f'<b>{day:02d}</b><i>{WEEK[Date(y, m, day).weekday()]}</i>'
        if ds in have:
            sm = esc(f'{md(ds)} {wd(ds)} · {have[ds]["line_text"]}')
            cells.append(f'<li><a href="{S.daily_href(page, ds)}" data-sum="{sm}"{attr_cur(ds == sel, "date")}>{inner}</a></li>')
        else:
            cells.append(f'<li class="{"fut" if ds > latest else "off"}"><span>{inner}</span></li>')
    ym = sel[:7]
    before = [d for d in have if d[:7] < ym]
    after = [d for d in have if d[:7] > ym]
    prev = (f'<a href="{S.daily_href(page, max(before))}" aria-label="上一个有日报的月份 {max(before)[:7]}">‹</a>'
            if before else '<span aria-hidden="true">‹</span>')
    nxt = (f'<a href="{S.daily_href(page, min(after))}" aria-label="下一个有日报的月份 {min(after)[:7]}">›</a>'
           if after else '<span aria-hidden="true">›</span>')
    cap = esc(f'{md(sel)} {wd(sel)} · {have[sel]["line_text"]}') if caption else ''
    return (f'<nav class="cal" data-cal aria-label="选择日期"><p class="cal-m">{y}<b>{m} 月</b>'
            f'<span class="cal-mv">{prev}{nxt}</span></p>'
            f'<ol style="--days:{len(cells)}">{"".join(cells)}</ol><p class="cal-cap" data-cap>{cap}</p></nav>')


def topic_index(S, page, sel=None):
    rows = ''.join(
        f'<li><a href="{S.topic_href(page, t["slug"])}"{attr_cur(t["slug"] == sel, "true")}>'
        f'<span class="n">{t["n"]:02d}</span><span class="t">{esc(t["short"])}</span><span class="d">{md(t["date"])}</span></a></li>'
        for t in reversed(S.topics))
    return f'<ol class="tidx" aria-label="选择专题">{rows}</ol>'


# ---------------- daily pieces ----------------

def wall(S, page, iss, href_fn):
    cells = []
    for it in iss['items']:
        m = ' must' if it['must'] else ''
        cells.append(f'<a class="cell{m}" href="{href_fn(it)}" data-cat="{it["cat"]}">'
                     f'<span class="tag">{it["id"]}{" · 必看" if it["must"] else ""}</span>'
                     f'{item_media(S, page, iss, it, "cell-m")}<em>{esc(it["title"])}</em></a>')
    return f'<div class="wall">{"".join(cells)}</div>'


def filter_bar(S, iss):
    cats = [c for c in S.cats if any(i['cat'] == c for i in iss['items'])]
    n = {c: sum(1 for i in iss['items'] if i['cat'] == c) for c in cats}
    btns = f'<button type="button" data-f="all" aria-pressed="true">全部 <i>{len(iss["items"])}</i></button>' + ''.join(
        f'<button type="button" data-f="{c}" aria-pressed="false">{c} {esc(S.cats[c]["short"])} <i>{n[c]}</i></button>' for c in cats)
    return f'<div class="flt" data-filter role="group" aria-label="按类别筛选">{btns}</div>'


# ---------------- topic pieces ----------------

def timeline_svg(films):
    W, L, row = 1000, 150, 40
    films = [f for f in films if f.get('cuts') is not None]
    maxd = max(10, math.ceil(max(f['dur'] for f in films)))
    H = len(films) * row
    x = lambda t: L + (W - L - 10) * t / maxd
    s = [f'<svg class="tl" viewBox="0 0 {W} {H + 28}" role="img" aria-label="各片的镜头切换时间线">']
    for t in range(0, maxd, 10):
        s.append(f'<line class="tl-grid" x1="{x(t):.1f}" x2="{x(t):.1f}" y1="0" y2="{H}"/>'
                 f'<text class="tl-ax" x="{x(t):.1f}" y="{H + 20}" text-anchor="middle">{t}s</text>')
    for i, f in enumerate(films):
        y = i * row + 6
        hy = ' hy' if f.get('highlight') else ''
        s.append(f'<text class="tl-lb{hy}" x="0" y="{y + 18}">{esc(f["short"])}</text>'
                 f'<rect class="tl-track" x="{L}" y="{y}" width="{x(f["dur"]) - L:.1f}" height="26"/>')
        for t in f['cuts']:
            s.append(f'<line class="tl-cut{hy}" x1="{x(t):.1f}" x2="{x(t):.1f}" y1="{y}" y2="{y + 26}"><title>{t}s</title></line>')
    s.append('</svg>')
    return ''.join(s)


def film_stats(f):
    n = len(f['cuts'])
    return n, f['dur'] / (n + 1)


def rate_table(films):
    films = [f for f in films if f.get('cuts') is not None]
    top = max(film_stats(f)[1] for f in films)
    rows = ''.join(
        f'<tr class="{"hy" if f.get("highlight") else ""}"><th scope="row">{esc(f["short"])}</th>'
        f'<td>{film_stats(f)[0]}{"*" if f.get("overcount") else ""}</td><td>{film_stats(f)[1]:.2f}s</td>'
        f'<td><span class="bar" style="--v:{film_stats(f)[1] / top:.3f}"></span></td></tr>' for f in films)
    note = '<p class="fine">* 频闪转场被算法多次计数，偏高。</p>' if any(f.get('overcount') for f in films) else ''
    return (f'<table class="rate"><thead><tr><th>片子</th><th>切换</th><th>平均镜头</th><th></th></tr></thead>'
            f'<tbody>{rows}</tbody></table>{note}')


def has_cuts(t):
    return any(b['type'] == 'cuts' for b in t['blocks']) and any(f.get('cuts') is not None for f in t['films'])


def headline_html(t):
    h = t.get('headline') or t['title']
    out, em = [], False
    for part in esc(h).split('*'):
        out.append(part)
        em = not em
        out.append('<em>' if em else '</em>')
    html = ''.join(out[:-1])
    return html.replace('|', '<br>')


def part(b, n_default):
    aside = f'<p class="part-r">{esc(b["aside"])}</p>' if b.get('aside') else ''
    return f'<header class="part"><span class="n">{esc(b.get("kicker") or n_default)}</span><h2>{esc(b["title"])}</h2>{aside}</header>'


def block_html(S, page, t, b, i_film):
    k = b['type']
    if k == 'prose':
        return f'<section class="sec thesis">{"".join(f"<p>{esc(p)}</p>" for p in b["paras"])}</section>'
    if k == 'cuts':
        note = f'<p class="fine">{esc(b["note"])}</p>' if b.get('note') else ''
        return (f'<section class="sec" id="{esc(b.get("id") or "timeline")}">{part(b, "节奏")}'
                f'<div class="tl-wrap">{timeline_svg(t["films"])}</div>{note}</section>')
    if k == 'film':
        f = b
        clips = ''.join(
            f'<figure>{topic_clip(S, page, t, f["id"] + "_" + c["key"], f["clip_sizes"][c["key"]], label=f["short"] + " " + c["key"].upper())}'
            f'<figcaption><b>{esc(c["key"].upper())}</b> {esc(c.get("caption", ""))}</figcaption></figure>' for c in f['clips'])
        spec = ''
        if f.get('cuts') is not None:
            n, avg = film_stats(f)
            spec = (f'<table class="spec"><tr><th>时长</th><td>{f["dur"]:.1f}s</td><th>镜头切换</th><td>{n}{"*" if f.get("overcount") else ""}</td></tr>'
                    f'<tr><th>平均镜头</th><td>{avg:.2f}s</td><th>浏览 · 赞</th><td>{esc(f.get("views", "—"))} · {esc(f.get("likes", "—"))}</td></tr></table>')
        src = f' · <a href="{esc(f["url"])}" target="_blank" rel="noopener">原帖与原片 ↗</a>' if f.get('url') else ''
        side = f'<aside>{esc(f["side"])}</aside>' if f.get('side') else ''
        sheet = (f'<details class="sheet"><summary>逐秒帧表</summary><img loading="lazy" src="{S.tmedia(page, t["slug"], "sheet_" + f["id"] + ".jpg")}" '
                 f'alt="{esc(f["short"])} 逐秒帧表"></details>' if f.get('sheet') else '')
        cls = ' film-sq' if f.get('square') else ''
        cls += ' film-hy' if f.get('highlight') else ''
        return f'''<section class="sec film{cls}" id="f-{f["id"]}">
<header class="film-h"><span class="n">第 {i_film} 场</span><h2>{esc(f["title"])}</h2><p>{esc(f.get("meta", ""))}{src}</p></header>
{spec}<div class="clips">{clips}</div>
<div class="read"><p>{esc(f["read"])}</p>{side}</div>
{sheet}
</section>'''
    if k == 'quotes':
        rows = ''.join(f'<tr><td><a href="{esc(r["url"])}" target="_blank" rel="noopener">{esc(r["who"])}</a></td>'
                       f'<td>{esc(r["quote"])}</td><td class="n">{esc(r.get("stats", ""))}</td></tr>' for r in b['rows'])
        return (f'<section class="sec" id="{esc(b.get("id") or "quotes")}">{part(b, "观众席")}'
                f'<div class="tbl-wrap"><table class="rx"><thead><tr><th>帖子</th><th>说了什么</th><th>数据</th></tr></thead>'
                f'<tbody>{rows}</tbody></table></div></section>')
    if k == 'verdict':
        cards = ''.join(f'<div><h3>{esc(c["title"])}</h3><p>{esc(c["text"])}</p></div>' for c in b['cards'])
        learn = ''.join(f'<li>{esc(x)}</li>' for x in b.get('learn') or [])
        gap = ''
        if learn or b.get('cliche'):
            gap = '<div class="gap">'
            gap += f'<p><b>可以学的</b></p><ol>{learn}</ol>' if learn else ''
            gap += f'<p><b>已经是陈词滥调的：</b>{esc(b["cliche"])}</p>' if b.get('cliche') else ''
            gap += '</div>'
        return f'<section class="sec" id="{esc(b.get("id") or "verdict")}">{part(b, "散场")}<div class="verdict">{cards}</div>{gap}</section>'
    if k == 'sources':
        links = ''.join(f'<li><a href="{esc(l["url"])}" target="_blank" rel="noopener">{esc(l["text"])}</a></li>' for l in b['links'])
        gap = f'<div class="gap"><b>缺口：</b>{esc(b["gap"])}</div>' if b.get('gap') else ''
        return (f'<section class="sec" id="{esc(b.get("id") or "sources")}">{part(b, "字幕")}<ol class="src">{links}</ol>{gap}'
                f'<p class="fine">片段仅作评论研究引用，版权归原作者。</p></section>')
    return ''


def block_toc(t):
    out, i = [], 0
    for b in t['blocks']:
        if b['type'] == 'film':
            i += 1
            out.append(f'<a href="#f-{b["id"]}">{i:02d} {esc(b["short"])}</a>')
        elif b['type'] in ('cuts', 'quotes', 'verdict'):
            bid = b.get('id') or {'cuts': 'timeline', 'quotes': 'quotes', 'verdict': 'verdict'}[b['type']]
            out.append(f'<a href="#{esc(bid)}">{esc(b["title"].split("：")[0])}</a>')
    return ''.join(out)


# ---------------- pages ----------------

def home(S):
    page = 'home'
    iss = S.latest
    d = iss['date']
    by = iss['by_id']
    reel = ''.join(item_media(S, page, iss, by[i], 'hero-v' + (' on' if n == 0 else '')) for n, i in enumerate(iss['reel']))
    caps = ''.join(f'<a class="now{" on" if n == 0 else ""}" href="{S.daily_href(page)}#{i}"><i>{i}</i>{esc(by[i]["title"])}</a>'
                   for n, i in enumerate(iss['reel']))
    ticks = ''.join(f'<button type="button" aria-label="放映 {i}" aria-pressed="{"true" if n == 0 else "false"}"><span></span></button>'
                    for n, i in enumerate(iss['reel']))
    must = ''.join(f'<a href="{S.daily_href(page)}#{i["id"]}"><span class="kick">{i["id"]} · 必看</span>'
                   f'<b>{esc(i["title"])}</b><span>{esc(i["judge"][0])}</span></a>' for i in iss['items'] if i['must'])
    must_row = f'<div class="must-row">{must}</div>' if must else ''
    t = S.topic_latest
    topic_cta = topic_sec = ''
    if t:
        topic_cta = f'<a class="ghost" href="{S.topic_href(page, t["slug"])}">专题小记 · {esc(t["short"])} →</a>'
        data = ''
        if has_cuts(t):
            data = (f'<div class="t-data"><div class="tl-wrap">{timeline_svg(t["films"])}</div>'
                    f'<div>{rate_table(t["films"])}<a class="btn" href="{S.topic_href(page, t["slug"])}">读专题 →</a></div></div>')
        else:
            data = f'<p class="sec-a"><a class="btn" href="{S.topic_href(page, t["slug"])}">读专题 →</a></p>'
        topic_sec = f'''<section class="sec band" id="topic">
<header class="part"><span class="n">02</span><h2>专题小记</h2>{topic_index(S, page)}</header>
<div class="t-screen">
{topic_cover(S, page, t, 'cover')}
<div class="scrim" aria-hidden="true"></div>
<div class="t-tx"><p class="kick">专题小记 #{t["n"]} · {esc(t["kick"])} · {t["date"]}</p><h3><a href="{S.topic_href(page, t["slug"])}">{esc(t["title"])}</a></h3><p>{esc(t["dek"])}</p></div>
</div>
{data}
</section>'''
    return f'''{head(S, page, '首页', iss['line_text'])}
<section class="hero" data-reel>
<div class="hero-reel" aria-hidden="true">{reel}</div>
<div class="scrim" aria-hidden="true"></div>
<div class="hero-t">
<p class="kick">灵感日报 · {d} · {wd(d)}</p>
<h1 class="line">{day_line(iss, lambda i: S.daily_href(page) + '#' + i)}</h1>
<p class="hero-a"><a class="btn" href="{S.daily_href(page)}">进入今天的日报 →</a>{topic_cta}</p>
</div>
<div class="now-wrap" data-now>
<p class="now-k">正在放映</p>
<div class="now-caps">{caps}</div>
<div class="now-ticks">{ticks}</div>
</div>
</section>
<main>
<section class="sec" id="daily">
<header class="part"><span class="n">01</span><h2>灵感日报</h2></header>
{date_strip(S, page, d)}
<div class="wall-panel">{wall(S, page, iss, lambda it: S.daily_href(page) + '#' + it['id'])}</div>
{must_row}
<p class="sec-a"><a class="btn" href="{S.daily_href(page)}">读完整期 →</a></p>
</section>
{topic_sec}
</main>
{foot(S, page)}'''


def daily(S, iss):
    page = 'daily'
    d = iss['date']
    groups, k = [], 0
    for c in S.cats:
        its = [i for i in iss['items'] if i['cat'] == c]
        if not its:
            continue
        arts = []
        for it in its:
            flip = ' flip' if k % 2 else ''
            k += 1
            note = f'<p class="note">{esc(it["note"])}</p>' if it['note'] else ''
            must = ' · <span class="must-t">必看</span>' if it['must'] else ''
            arts.append(f'''<article class="it it-{it["shape"]}{flip}" id="{it["id"]}" data-cat="{c}">
<figure class="screen">{item_media(S, page, iss, it)}</figure>
<div class="it-tx">
<p class="kick">{it["id"]} · {esc(S.cats[c]["short"])}{must}</p>
<h3>{esc(it["title"])}</h3>
<p class="look"><b>看哪里</b>{esc(it["look"])}</p>
<p class="lbl">Nigel 判断</p>{judge_dl(it)}
{note}{src_link(it)}
</div>
</article>''')
        groups.append(f'''<section class="grp" data-group="{c}" id="g-{c}">
<header class="grp-h"><span class="n">{c}</span><h2>{esc(S.cats[c]["long"])}</h2></header>
{''.join(arts)}
</section>''')
    i = S.issues.index(iss)
    prev = S.issues[i - 1] if i > 0 else None
    nxt = S.issues[i + 1] if i + 1 < len(S.issues) else None
    nav = [f'<a href="{S.home_href(page)}">← 首页</a>']
    if prev:
        nav.append(f'<a href="{S.daily_href(page, prev["date"])}">上一期 · {md(prev["date"])}</a>')
    if nxt:
        nav.append(f'<a href="{S.daily_href(page, nxt["date"])}">下一期 · {md(nxt["date"])}</a>')
    t = S.topic_latest
    if t:
        nav.append(f'<a href="{S.topic_href(page, t["slug"])}">专题小记 · {esc(t["short"])} →</a>')
    return f'''{head(S, page, f'灵感日报 {d}', iss['line_text'])}
<header class="d-top">
<p class="kick">灵感日报 · 第 {iss["no"]:03d} 期 · {d} · {wd(d)}</p>
<h1 class="line">{day_line(iss, lambda x: '#' + x)}</h1>
{date_strip(S, page, d, caption=False)}
</header>
<div class="flt-wrap">{filter_bar(S, iss)}</div>
<div class="sec sec-wall"><div class="wall-panel">{wall(S, page, iss, lambda it: '#' + it['id'])}</div></div>
<main class="sec sec-body">
{''.join(groups)}
<nav class="issue-nav" aria-label="页面跳转">{''.join(nav)}</nav>
</main>
{foot(S, page)}'''


def topic(S, t):
    page = 'topic'
    body, i_film = [], 0
    for b in t['blocks']:
        if b['type'] == 'film':
            i_film += 1
        body.append(block_html(S, page, t, b, i_film))
    toc = block_toc(t)
    toc_nav = f'<nav class="sec toc" aria-label="本文目录">{toc}</nav>' if toc else ''
    d = S.latest['date']
    nav = (f'<nav class="sec issue-nav" aria-label="页面跳转"><a href="{S.daily_href(page)}">← 灵感日报 · {md(d)}</a>'
           f'<a href="{S.home_href(page)}">首页 →</a></nav>')
    return f'''{head(S, page, '专题小记：' + t['short'], t['dek'])}
<header class="hero hero-topic">
{topic_cover(S, page, t, 'hero-v')}
<div class="scrim" aria-hidden="true"></div>
<div class="hero-t">
<p class="kick">专题小记 #{t["n"]} · {esc(t["kick"])} · {t["date"]}</p>
<h1>{headline_html(t)}</h1>
<p class="hero-d">{esc(t["dek"])}</p>
</div>
<div class="tidx-box"><p class="kick">全部专题</p>{topic_index(S, page, t['slug'])}</div>
</header>
{toc_nav}
<main>
{''.join(body)}
{nav}
</main>
{foot(S, page)}'''


def not_found(S):
    page = 'home'
    return f'''{head(S, page, '找不到这一页')}
<main class="sec nf"><p class="kick">404</p><h1>这一页不存在</h1>
<p class="sec-a"><a class="btn" href="/index.html">回首页 →</a> <a class="ghost" href="/daily/{S.latest["date"]}.html">今天的日报 →</a></p></main>
{foot(S, page)}'''
