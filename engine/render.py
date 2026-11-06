"""HTML templates. Pure functions: content dicts in, HTML strings out.

Pages and their paths inside dist/ (Chinese is the default; English mirrors it under en/):
  home   index.html            en/index.html
  daily  daily/<date>.html     en/daily/<date>.html
  topic  topic/<slug>.html     en/topic/<slug>.html
All links are relative, so dist/ also works when opened with file://.
Media, CSS, scripts and icons live once at the site root; English pages reach them with one more '../'.
The language switch (#lang-switch) and <link rel="alternate" hreflang> follow Atlas talks pages.
"""
import calendar
import math
from datetime import date as Date
from html import escape as esc

FONTS = ('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300;0,9..144,500;0,9..144,600;1,9..144,300'
         '&family=Noto+Serif+SC:wght@400;600;700&family=JetBrains+Mono:wght@400;600&display=swap')
WEEK = '一二三四五六日'

# Page chrome in both languages. Content wording comes from content/*.json and *.en.json.
STRINGS = {
    'zh': dict(
        html_lang='zh-Hans', hreflang='zh-CN', week=list(WEEK), wd='周{}', month='{m} 月',
        switch_label='语言 / Language', tabs='栏目', daily='灵感日报', topic='专题小记',
        foot='本站记录阅读统计，不用 cookie，不保存原始 IP。', privacy='隐私说明 · Privacy',
        cal='选择日期', cal_prev='上一个有日报的月份 {}', cal_next='下一个有日报的月份 {}', topics_pick='选择专题',
        must='必看', all='全部', filter='按类别筛选',
        learn='可学', new='新', cliche='套路', src='原帖', look='看哪里', judge='Nigel 判断',
        line_sep='，', line_end='。', toc_sep='：',
        tl='各片的镜头切换时间线', overcount='* 频闪转场被算法多次计数，偏高。',
        rate_head=('片子', '切换', '平均镜头'), dur='时长', cuts='镜头切换', avg='平均镜头', views='浏览 · 赞',
        film_src='原帖与原片', sheet='逐秒帧表', film_n='第 {} 场',
        k_cuts='节奏', k_quotes='观众席', k_verdict='散场', k_sources='字幕',
        quotes_head=('帖子', '说了什么', '数据'), learn_list='可以学的', cliche_list='已经是陈词滥调的：',
        gap='缺口：', fair_use='片段仅作评论研究引用，版权归原作者。',
        home='首页', play='放映 {}', read_topic='读专题 →', topic_kick='专题小记 #{n} · {kick} · {date}',
        daily_kick='灵感日报 · {d} · {wd}', enter='进入今天的日报 →', now='正在放映', read_all='读完整期 →',
        daily_title='灵感日报 {}', issue_kick='灵感日报 · 第 {no:03d} 期 · {d} · {wd}', jump='页面跳转',
        back_home='← 首页', prev='上一期 · {}', next='下一期 · {}', topic_link='专题小记 · {} →',
        topic_title='专题小记：{}', all_topics='全部专题', toc='本文目录', back_daily='← 灵感日报 · {}', to_home='首页 →',
        nf_title='找不到这一页', nf_h1='这一页不存在', nf_home='回首页 →', nf_daily='今天的日报 →'),
    'en': dict(
        html_lang='en', hreflang='en', week=['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'], wd='{}', month='{name}',
        week_cell=['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su'],  # date-strip cells hold one CJK character in Chinese
        switch_label='Language / 语言', tabs='Sections', daily='Daily', topic='Notes',
        foot='This site keeps reading statistics. No cookies, and no raw IP addresses are stored. ', privacy='Privacy',
        cal='Pick a date', cal_prev='Previous month with an issue: {}', cal_next='Next month with an issue: {}',
        topics_pick='Pick a note',
        must='Must see', all='All', filter='Filter by category',
        learn='Learn', new='New', cliche='Cliché', src='Original post', look='Look at', judge='Nigel’s call',
        line_sep=', ', line_end='.', toc_sep=': ',
        tl='Cut timeline of each film', overcount='* Strobe transitions are counted several times by the detector, so this is high.',
        rate_head=('Film', 'Cuts', 'Avg. shot'), dur='Length', cuts='Cuts', avg='Avg. shot', views='Views · likes',
        film_src='Original post and film', sheet='Frame-per-second sheet', film_n='Film {}',
        k_cuts='Rhythm', k_quotes='Audience', k_verdict='Exit', k_sources='Credits',
        quotes_head=('Post', 'What they said', 'Numbers'), learn_list='Worth learning', cliche_list='Already a cliché: ',
        gap='Gaps: ', fair_use='Clips are quoted for commentary and research only. Copyright stays with the original authors.',
        home='Home', play='Play {}', read_topic='Read the note →', topic_kick='Note #{n} · {kick} · {date}',
        daily_kick='Daily · {d} · {wd}', enter='Open today’s issue →', now='Now playing', read_all='Read the full issue →',
        daily_title='Daily {}', issue_kick='Daily · No. {no:03d} · {d} · {wd}', jump='Jump to',
        back_home='← Home', prev='Previous · {}', next='Next · {}', topic_link='Note · {} →',
        topic_title='Note: {}', all_topics='All notes', toc='Contents', back_daily='← Daily · {}', to_home='Home →',
        nf_title='Page not found', nf_h1='This page does not exist', nf_home='Back home →', nf_daily='Today’s issue →'),
}
LANG_PREFIX = {'zh': '', 'en': 'en/'}


def md(d):
    return d[5:].replace('-', '·')


def attr_cur(flag, val='page'):
    return f' aria-current="{val}"' if flag else ''


class Site:
    """Everything a template needs to know about the whole site in one language, plus path helpers for one page."""

    def __init__(self, site, issues, topics, lang='zh'):
        self.site, self.issues, self.topics = site, issues, topics
        self.lang, self.t = lang, STRINGS[lang]
        self.cats = site['categories']
        self.latest = issues[-1]
        self.topic_latest = topics[-1] if topics else None

    def wd(self, d):
        return self.t['wd'].format(self.t['week'][Date.fromisoformat(d).weekday()])

    # ---- paths (relative to the page being written) ----
    def up(self, page):
        """To the top of this language's pages (dist/ for Chinese, dist/en/ for English)."""
        return '' if page == 'home' else '../'

    def root(self, page):
        """To dist/ itself: media, CSS, scripts and icons exist only there."""
        return self.up(page) + ('../' if self.lang == 'en' else '')

    def home_href(self, page):
        return self.up(page) + 'index.html'

    def daily_href(self, page, d=None):
        return f'{self.up(page)}daily/{d or self.latest["date"]}.html'

    def topic_href(self, page, slug):
        return f'{self.up(page)}topic/{slug}.html'

    def dmedia(self, page, d, name):
        return f'{self.root(page)}media/daily/{d}/{name}'

    def tmedia(self, page, slug, name):
        return f'{self.root(page)}media/topics/{slug}/{name}'


def lang_links(S, page, path):
    """<link rel=alternate> tags and the #lang-switch nav for the page at path ('' = home, 'daily/<date>', ...).

    Same markup as Atlas talks pages. Chinese is this site's default, so x-default points to the Chinese URL.
    """
    base = S.site.get('url', '').rstrip('/')
    url = {lang: f'{base}/{LANG_PREFIX[lang]}{path}' for lang in STRINGS}
    alt = ''.join(f'\n<link rel="alternate" hreflang="{STRINGS[lang]["hreflang"]}" href="{url[lang]}">' for lang in ('en', 'zh'))
    alt += f'\n<link rel="alternate" hreflang="x-default" href="{url["zh"]}">'
    file = path + '.html' if path else 'index.html'
    href = {lang: S.root(page) + LANG_PREFIX[lang] + file for lang in STRINGS}
    sw = (f'<nav class="lang-switch" id="lang-switch" aria-label="{S.t["switch_label"]}">'
          f'<a href="{href["en"]}" hreflang="en" lang="en"{attr_cur(S.lang == "en")}>EN</a>'
          f'<a href="{href["zh"]}" hreflang="zh-CN" lang="zh-CN"{attr_cur(S.lang == "zh")}>中</a></nav>')
    return alt, sw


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


def judge_dl(S, it):
    l, n, c = it['judge']
    T = S.t
    return (f'<dl class="judge"><dt>{T["learn"]}</dt><dd>{esc(l)}</dd><dt>{T["new"]}</dt><dd>{esc(n)}</dd>'
            f'<dt>{T["cliche"]}</dt><dd>{esc(c)}</dd></dl>')


def src_link(S, it):
    made = ''.join(f'<a href="{esc(u)}" target="_blank" rel="noopener">{esc(t)} ↗</a>' for t, u in it['links'])
    return (f'<p class="src"><a href="{esc(it["url"])}" target="_blank" rel="noopener">{S.t["src"]} · x.com/{esc(it["handle"])} ↗</a>'
            f'{made}</p>')


def day_line(S, iss, href_fn):
    return S.t['line_sep'].join(f'<a href="{href_fn(i)}">{esc(t)}<sup>{i}</sup></a>' for i, t in iss['line']) + S.t['line_end']


# ---------------- shared chrome ----------------

def site_bar(S, page):
    t = S.topic_latest
    T = S.t
    tab2 = (f'<a href="{S.topic_href(page, t["slug"])}"{attr_cur(page == "topic")}><i>02</i>{T["topic"]}</a>' if t else '')
    d = S.latest['date']
    return f'''<header class="gh">
<a class="gh-brand" href="{S.home_href(page)}"{attr_cur(page == 'home')}>{esc(S.site['name'])}</a>
<nav class="gh-tabs" aria-label="{T['tabs']}"><a href="{S.daily_href(page)}"{attr_cur(page == 'daily')}><i>01</i>{T['daily']}</a>{tab2}</nav>
<span class="gh-date">{md(d)} {S.wd(d)}</span>
</header>'''


def head(S, page, title, desc='', path=None):
    """path: this page's URL path without the language prefix ('' = home). None = no language switch (404)."""
    css = S.root(page)
    d = f'\n<meta name="description" content="{esc(desc)}">' if desc else ''
    alt, sw = lang_links(S, page, path) if path is not None else ('', '')
    return f'''<!doctype html>
<html lang="{S.t['html_lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · {esc(S.site['name'])}</title>{d}{alt}
<link rel="icon" href="{css}favicon.svg" type="image/svg+xml">
<link rel="icon" href="{css}favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{css}apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="{FONTS}" rel="stylesheet">
<link rel="stylesheet" href="{css}tokens.css">
<link rel="stylesheet" href="{css}style.css">
</head>
<body class="p-{page} d" id="top">
{sw + chr(10) if sw else ''}{site_bar(S, page)}'''


def foot(S, page):
    return f'''<footer class="sec ft"><p class="fine">{S.t['foot']}<a href="{S.up(page)}privacy.html">{S.t['privacy']}</a></p></footer>
<script src="{S.root(page)}lab.js"></script>
<script src="{S.root(page)}atlas.js" defer></script>
</body>
</html>
'''


# ---------------- pickers ----------------

def date_strip(S, page, sel, caption=True):
    """One month of days; days with an issue link to it. Arrows jump to the nearest month that has issues."""
    T = S.t
    y, m = int(sel[:4]), int(sel[5:7])
    have = {i['date']: i for i in S.issues}
    latest = S.latest['date']
    cells = []
    for day in range(1, calendar.monthrange(y, m)[1] + 1):
        ds = f'{y}-{m:02d}-{day:02d}'
        inner = f'<b>{day:02d}</b><i>{T.get("week_cell", T["week"])[Date(y, m, day).weekday()]}</i>'
        if ds in have:
            sm = esc(f'{md(ds)} {S.wd(ds)} · {have[ds]["line_text"]}')
            cells.append(f'<li><a href="{S.daily_href(page, ds)}" data-sum="{sm}"{attr_cur(ds == sel, "date")}>{inner}</a></li>')
        else:
            cells.append(f'<li class="{"fut" if ds > latest else "off"}"><span>{inner}</span></li>')
    ym = sel[:7]
    before = [d for d in have if d[:7] < ym]
    after = [d for d in have if d[:7] > ym]
    prev = (f'<a href="{S.daily_href(page, max(before))}" aria-label="{T["cal_prev"].format(max(before)[:7])}">‹</a>'
            if before else '<span aria-hidden="true">‹</span>')
    nxt = (f'<a href="{S.daily_href(page, min(after))}" aria-label="{T["cal_next"].format(min(after)[:7])}">›</a>'
           if after else '<span aria-hidden="true">›</span>')
    cap = esc(f'{md(sel)} {S.wd(sel)} · {have[sel]["line_text"]}') if caption else ''
    month = T['month'].format(m=m, name=calendar.month_abbr[m])
    return (f'<nav class="cal" data-cal aria-label="{T["cal"]}"><p class="cal-m">{y}<b>{month}</b>'
            f'<span class="cal-mv">{prev}{nxt}</span></p>'
            f'<ol style="--days:{len(cells)}">{"".join(cells)}</ol><p class="cal-cap" data-cap>{cap}</p></nav>')


def topic_index(S, page, sel=None):
    rows = ''.join(
        f'<li><a href="{S.topic_href(page, t["slug"])}"{attr_cur(t["slug"] == sel, "true")}>'
        f'<span class="n">{t["n"]:02d}</span><span class="t">{esc(t["short"])}</span><span class="d">{md(t["date"])}</span></a></li>'
        for t in reversed(S.topics))
    return f'<ol class="tidx" aria-label="{S.t["topics_pick"]}">{rows}</ol>'


# ---------------- daily pieces ----------------

def wall(S, page, iss, href_fn):
    cells = []
    for it in iss['items']:
        m = ' must' if it['must'] else ''
        cells.append(f'<a class="cell{m}" href="{href_fn(it)}" data-cat="{it["cat"]}">'
                     f'<span class="tag">{it["id"]}{" · " + S.t["must"] if it["must"] else ""}</span>'
                     f'{item_media(S, page, iss, it, "cell-m")}<em>{esc(it["title"])}</em></a>')
    return f'<div class="wall">{"".join(cells)}</div>'


def filter_bar(S, iss):
    cats = [c for c in S.cats if any(i['cat'] == c for i in iss['items'])]
    n = {c: sum(1 for i in iss['items'] if i['cat'] == c) for c in cats}
    btns = f'<button type="button" data-f="all" aria-pressed="true">{S.t["all"]} <i>{len(iss["items"])}</i></button>' + ''.join(
        f'<button type="button" data-f="{c}" aria-pressed="false">{c} {esc(S.cats[c]["short"])} <i>{n[c]}</i></button>' for c in cats)
    return f'<div class="flt" data-filter role="group" aria-label="{S.t["filter"]}">{btns}</div>'


# ---------------- topic pieces ----------------

def timeline_svg(S, films):
    W, L, row = 1000, 150, 40
    films = [f for f in films if f.get('cuts') is not None]
    maxd = max(10, math.ceil(max(f['dur'] for f in films)))
    H = len(films) * row
    x = lambda t: L + (W - L - 10) * t / maxd
    s = [f'<svg class="tl" viewBox="0 0 {W} {H + 28}" role="img" aria-label="{S.t["tl"]}">']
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


def rate_table(S, films):
    films = [f for f in films if f.get('cuts') is not None]
    top = max(film_stats(f)[1] for f in films)
    rows = ''.join(
        f'<tr class="{"hy" if f.get("highlight") else ""}"><th scope="row">{esc(f["short"])}</th>'
        f'<td>{film_stats(f)[0]}{"*" if f.get("overcount") else ""}</td><td>{film_stats(f)[1]:.2f}s</td>'
        f'<td><span class="bar" style="--v:{film_stats(f)[1] / top:.3f}"></span></td></tr>' for f in films)
    note = f'<p class="fine">{S.t["overcount"]}</p>' if any(f.get('overcount') for f in films) else ''
    h1, h2, h3 = S.t['rate_head']
    return (f'<table class="rate"><thead><tr><th>{h1}</th><th>{h2}</th><th>{h3}</th><th></th></tr></thead>'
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
    T = S.t
    k = b['type']
    if k == 'prose':
        return f'<section class="sec thesis">{"".join(f"<p>{esc(p)}</p>" for p in b["paras"])}</section>'
    if k == 'cuts':
        note = f'<p class="fine">{esc(b["note"])}</p>' if b.get('note') else ''
        return (f'<section class="sec" id="{esc(b.get("id") or "timeline")}">{part(b, T["k_cuts"])}'
                f'<div class="tl-wrap">{timeline_svg(S, t["films"])}</div>{note}</section>')
    if k == 'film':
        f = b
        clips = ''.join(
            f'<figure>{topic_clip(S, page, t, f["id"] + "_" + c["key"], f["clip_sizes"][c["key"]], label=f["short"] + " " + c["key"].upper())}'
            f'<figcaption><b>{esc(c["key"].upper())}</b> {esc(c.get("caption", ""))}</figcaption></figure>' for c in f['clips'])
        spec = ''
        if f.get('cuts') is not None:
            n, avg = film_stats(f)
            spec = (f'<table class="spec"><tr><th>{T["dur"]}</th><td>{f["dur"]:.1f}s</td><th>{T["cuts"]}</th><td>{n}{"*" if f.get("overcount") else ""}</td></tr>'
                    f'<tr><th>{T["avg"]}</th><td>{avg:.2f}s</td><th>{T["views"]}</th><td>{esc(f.get("views", "—"))} · {esc(f.get("likes", "—"))}</td></tr></table>')
        src = f' · <a href="{esc(f["url"])}" target="_blank" rel="noopener">{T["film_src"]} ↗</a>' if f.get('url') else ''
        side = f'<aside>{esc(f["side"])}</aside>' if f.get('side') else ''
        sheet = (f'<details class="sheet"><summary>{T["sheet"]}</summary><img loading="lazy" src="{S.tmedia(page, t["slug"], "sheet_" + f["id"] + ".jpg")}" '
                 f'alt="{esc(f["short"])} {T["sheet"]}"></details>' if f.get('sheet') else '')
        cls = ' film-sq' if f.get('square') else ''
        cls += ' film-hy' if f.get('highlight') else ''
        return f'''<section class="sec film{cls}" id="f-{f["id"]}">
<header class="film-h"><span class="n">{T["film_n"].format(i_film)}</span><h2>{esc(f["title"])}</h2><p>{esc(f.get("meta", ""))}{src}</p></header>
{spec}<div class="clips">{clips}</div>
<div class="read"><p>{esc(f["read"])}</p>{side}</div>
{sheet}
</section>'''
    if k == 'quotes':
        rows = ''.join(f'<tr><td><a href="{esc(r["url"])}" target="_blank" rel="noopener">{esc(r["who"])}</a></td>'
                       f'<td>{esc(r["quote"])}</td><td class="n">{esc(r.get("stats", ""))}</td></tr>' for r in b['rows'])
        h1, h2, h3 = T['quotes_head']
        return (f'<section class="sec" id="{esc(b.get("id") or "quotes")}">{part(b, T["k_quotes"])}'
                f'<div class="tbl-wrap"><table class="rx"><thead><tr><th>{h1}</th><th>{h2}</th><th>{h3}</th></tr></thead>'
                f'<tbody>{rows}</tbody></table></div></section>')
    if k == 'verdict':
        cards = ''.join(f'<div><h3>{esc(c["title"])}</h3><p>{esc(c["text"])}</p></div>' for c in b['cards'])
        learn = ''.join(f'<li>{esc(x)}</li>' for x in b.get('learn') or [])
        gap = ''
        if learn or b.get('cliche'):
            gap = '<div class="gap">'
            gap += f'<p><b>{T["learn_list"]}</b></p><ol>{learn}</ol>' if learn else ''
            gap += f'<p><b>{T["cliche_list"]}</b>{esc(b["cliche"])}</p>' if b.get('cliche') else ''
            gap += '</div>'
        return f'<section class="sec" id="{esc(b.get("id") or "verdict")}">{part(b, T["k_verdict"])}<div class="verdict">{cards}</div>{gap}</section>'
    if k == 'sources':
        links = ''.join(f'<li><a href="{esc(l["url"])}" target="_blank" rel="noopener">{esc(l["text"])}</a></li>' for l in b['links'])
        gap = f'<div class="gap"><b>{T["gap"]}</b>{esc(b["gap"])}</div>' if b.get('gap') else ''
        return (f'<section class="sec" id="{esc(b.get("id") or "sources")}">{part(b, T["k_sources"])}<ol class="src">{links}</ol>{gap}'
                f'<p class="fine">{T["fair_use"]}</p></section>')
    return ''


def block_toc(S, t):
    out, i = [], 0
    for b in t['blocks']:
        if b['type'] == 'film':
            i += 1
            out.append(f'<a href="#f-{b["id"]}">{i:02d} {esc(b["short"])}</a>')
        elif b['type'] in ('cuts', 'quotes', 'verdict'):
            bid = b.get('id') or {'cuts': 'timeline', 'quotes': 'quotes', 'verdict': 'verdict'}[b['type']]
            out.append(f'<a href="#{esc(bid)}">{esc(b["title"].split(S.t["toc_sep"])[0])}</a>')
    return ''.join(out)


# ---------------- pages ----------------

def home(S):
    page = 'home'
    T = S.t
    iss = S.latest
    d = iss['date']
    by = iss['by_id']
    reel = ''.join(item_media(S, page, iss, by[i], 'hero-v' + (' on' if n == 0 else '')) for n, i in enumerate(iss['reel']))
    caps = ''.join(f'<a class="now{" on" if n == 0 else ""}" href="{S.daily_href(page)}#{i}"><i>{i}</i>{esc(by[i]["title"])}</a>'
                   for n, i in enumerate(iss['reel']))
    ticks = ''.join(f'<button type="button" aria-label="{T["play"].format(i)}" aria-pressed="{"true" if n == 0 else "false"}"><span></span></button>'
                    for n, i in enumerate(iss['reel']))
    must = ''.join(f'<a href="{S.daily_href(page)}#{i["id"]}"><span class="kick">{i["id"]} · {T["must"]}</span>'
                   f'<b>{esc(i["title"])}</b><span>{esc(i["judge"][0])}</span></a>' for i in iss['items'] if i['must'])
    must_row = f'<div class="must-row">{must}</div>' if must else ''
    t = S.topic_latest
    topic_cta = topic_sec = ''
    if t:
        topic_cta = f'<a class="ghost" href="{S.topic_href(page, t["slug"])}">{T["topic"]} · {esc(t["short"])} →</a>'
        data = ''
        if has_cuts(t):
            data = (f'<div class="t-data"><div class="tl-wrap">{timeline_svg(S, t["films"])}</div>'
                    f'<div>{rate_table(S, t["films"])}<a class="btn" href="{S.topic_href(page, t["slug"])}">{T["read_topic"]}</a></div></div>')
        else:
            data = f'<p class="sec-a"><a class="btn" href="{S.topic_href(page, t["slug"])}">{T["read_topic"]}</a></p>'
        topic_sec = f'''<section class="sec band" id="topic">
<header class="part"><span class="n">02</span><h2>{T["topic"]}</h2>{topic_index(S, page)}</header>
<div class="t-screen">
{topic_cover(S, page, t, 'cover')}
<div class="scrim" aria-hidden="true"></div>
<div class="t-tx"><p class="kick">{T["topic_kick"].format(n=t["n"], kick=esc(t["kick"]), date=t["date"])}</p><h3><a href="{S.topic_href(page, t["slug"])}">{esc(t["title"])}</a></h3><p>{esc(t["dek"])}</p></div>
</div>
{data}
</section>'''
    return f'''{head(S, page, T['home'], iss['line_text'], '')}
<section class="hero" data-reel>
<div class="hero-reel" aria-hidden="true">{reel}</div>
<div class="scrim" aria-hidden="true"></div>
<div class="hero-t">
<p class="kick">{T["daily_kick"].format(d=d, wd=S.wd(d))}</p>
<h1 class="line">{day_line(S, iss, lambda i: S.daily_href(page) + '#' + i)}</h1>
<p class="hero-a"><a class="btn" href="{S.daily_href(page)}">{T["enter"]}</a>{topic_cta}</p>
</div>
<div class="now-wrap" data-now>
<p class="now-k">{T["now"]}</p>
<div class="now-caps">{caps}</div>
<div class="now-ticks">{ticks}</div>
</div>
</section>
<main>
<section class="sec" id="daily">
<header class="part"><span class="n">01</span><h2>{T["daily"]}</h2></header>
{date_strip(S, page, d)}
<div class="wall-panel">{wall(S, page, iss, lambda it: S.daily_href(page) + '#' + it['id'])}</div>
{must_row}
<p class="sec-a"><a class="btn" href="{S.daily_href(page)}">{T["read_all"]}</a></p>
</section>
{topic_sec}
</main>
{foot(S, page)}'''


def daily(S, iss):
    page = 'daily'
    T = S.t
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
            must = f' · <span class="must-t">{T["must"]}</span>' if it['must'] else ''
            arts.append(f'''<article class="it it-{it["shape"]}{flip}" id="{it["id"]}" data-cat="{c}">
<figure class="screen">{item_media(S, page, iss, it)}</figure>
<div class="it-tx">
<p class="kick">{it["id"]} · {esc(S.cats[c]["short"])}{must}</p>
<h3>{esc(it["title"])}</h3>
<p class="look"><b>{T["look"]}</b>{esc(it["look"])}</p>
<p class="lbl">{T["judge"]}</p>{judge_dl(S, it)}
{note}{src_link(S, it)}
</div>
</article>''')
        groups.append(f'''<section class="grp" data-group="{c}" id="g-{c}">
<header class="grp-h"><span class="n">{c}</span><h2>{esc(S.cats[c]["long"])}</h2></header>
{''.join(arts)}
</section>''')
    i = S.issues.index(iss)
    prev = S.issues[i - 1] if i > 0 else None
    nxt = S.issues[i + 1] if i + 1 < len(S.issues) else None
    nav = [f'<a href="{S.home_href(page)}">{T["back_home"]}</a>']
    if prev:
        nav.append(f'<a href="{S.daily_href(page, prev["date"])}">{T["prev"].format(md(prev["date"]))}</a>')
    if nxt:
        nav.append(f'<a href="{S.daily_href(page, nxt["date"])}">{T["next"].format(md(nxt["date"]))}</a>')
    t = S.topic_latest
    if t:
        nav.append(f'<a href="{S.topic_href(page, t["slug"])}">{T["topic_link"].format(esc(t["short"]))}</a>')
    return f'''{head(S, page, T['daily_title'].format(d), iss['line_text'], f'daily/{d}')}
<header class="d-top">
<p class="kick">{T["issue_kick"].format(no=iss["no"], d=d, wd=S.wd(d))}</p>
<h1 class="line">{day_line(S, iss, lambda x: '#' + x)}</h1>
{date_strip(S, page, d, caption=False)}
</header>
<div class="flt-wrap">{filter_bar(S, iss)}</div>
<div class="sec sec-wall"><div class="wall-panel">{wall(S, page, iss, lambda it: '#' + it['id'])}</div></div>
<main class="sec sec-body">
{''.join(groups)}
<nav class="issue-nav" aria-label="{T["jump"]}">{''.join(nav)}</nav>
</main>
{foot(S, page)}'''


def topic(S, t):
    page = 'topic'
    T = S.t
    body, i_film = [], 0
    for b in t['blocks']:
        if b['type'] == 'film':
            i_film += 1
        body.append(block_html(S, page, t, b, i_film))
    toc = block_toc(S, t)
    toc_nav = f'<nav class="sec toc" aria-label="{T["toc"]}">{toc}</nav>' if toc else ''
    d = S.latest['date']
    nav = (f'<nav class="sec issue-nav" aria-label="{T["jump"]}"><a href="{S.daily_href(page)}">{T["back_daily"].format(md(d))}</a>'
           f'<a href="{S.home_href(page)}">{T["to_home"]}</a></nav>')
    return f'''{head(S, page, T['topic_title'].format(t['short']), t['dek'], f'topic/{t["slug"]}')}
<header class="hero hero-topic">
{topic_cover(S, page, t, 'hero-v')}
<div class="scrim" aria-hidden="true"></div>
<div class="hero-t">
<p class="kick">{T["topic_kick"].format(n=t["n"], kick=esc(t["kick"]), date=t["date"])}</p>
<h1>{headline_html(t)}</h1>
<p class="hero-d">{esc(t["dek"])}</p>
</div>
<div class="tidx-box"><p class="kick">{T["all_topics"]}</p>{topic_index(S, page, t['slug'])}</div>
</header>
{toc_nav}
<main>
{''.join(body)}
{nav}
</main>
{foot(S, page)}'''


def not_found(S):
    page = 'home'
    T = S.t
    pre = '/' + LANG_PREFIX[S.lang]
    return f'''{head(S, page, T['nf_title'])}
<main class="sec nf"><p class="kick">404</p><h1>{T['nf_h1']}</h1>
<p class="sec-a"><a class="btn" href="{pre}index.html">{T['nf_home']}</a> <a class="ghost" href="{pre}daily/{S.latest["date"]}.html">{T['nf_daily']}</a></p></main>
{foot(S, page)}'''
