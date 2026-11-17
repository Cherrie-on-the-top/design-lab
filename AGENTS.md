# Design Lab · 更新手册

网站：https://design-lab.haoli-agi.com （Nigel Design Lab）
仓库：https://github.com/Cherrie-on-the-top/design-lab （私有，`main` 分支就是线上）

本仓库只放内容和生成网站的脚本。推送到 `main` 后，GitHub Actions 自动做三件事：校验、生成网页、部署到 Cloudflare。约 1–2 分钟后网站更新。你不需要 Cloudflare 账号或密钥。

## 你每天要做的事（灵感日报）

前提：本机有 `git`、`python3`（3.11 以上）、`ffmpeg`。第一次先 `git clone`，并设好提交身份（不设的话第一次 commit 会失败）：
`git config user.name "Nigel (Grok Bot)"`；`git config user.email "240439114+Cherrie-on-the-top@users.noreply.github.com"`。之后每次开始前先 `git pull`。

1. 新建当天的一期：`python3 engine/new.py 2026-11-05`。不写日期就默认取纽约时间的今天。
2. 打开 `content/daily/2026-11-05/issue.json`，把示例换成今天的条目（字段见下一节）。每条都要查一次成品链接，填进 `links`（做法见「成品链接」一节）。
   **同时写英文版 `content/daily/2026-11-05/issue.en.json`**（见下面「英文版」一节）。没有它，校验不通过，`ship.py` 不会发布，中文也上不了线。
3. 每条准备素材。先把原帖视频下载到任意位置：用 X 工具查帖子时带上 `expansions=attachments.media_keys` 和 `media.fields=variants`，从 `variants` 里挑码率最高的 mp4 地址，用 `curl -sSL -o 文件名.mp4 "<地址>"` 下载（拿不到时用 `yt-dlp <帖子链接>`）。不知道从第几秒剪，先出一张逐秒缩略图：`python3 engine/clip.py 下载的文件 --sheet`（第 N 格就是第 N 秒，从 0 数）。缩略图写在下载文件旁边（`<原文件名>_sheet.jpg`），不进 `content/`；下载的原片也不要放进仓库。然后运行：
   `python3 engine/clip.py 下载的文件 --day 2026-11-05 --id A1 --start 3 --dur 5`
   这一步会在同一文件夹里生成 `A1.mp4` 和 `A1.jpg`。原帖只有图片时，给图片路径即可，只生成 `A1.jpg`，页面显示静态图。
4. 发布：`python3 engine/ship.py "日报 2026-11-05"`。这一步会先校验，有错误就停下并告诉你改哪里；通过后只提交 `content/`，然后推送。
5. 确认：约 1–2 分钟后打开 https://design-lab.haoli-agi.com/version.json，看到 `latest_daily` 是今天就完成了。英文版同时上线：https://design-lab.haoli-agi.com/en/daily/2026-11-05 。没变就看仓库 Actions 页的报错（`gh run list -R Cherrie-on-the-top/design-lab -L 3`）。

首页、日期条、往期切换、上一期 / 下一期都会自动更新，不用改任何页面。

## 发布后给豪力的汇报（固定格式）

每次发布后，直接在你和豪力的对话里发下面这几行（routine 跑完就发，不经别的 bot 转达），不贴命令和日志。结论放第一行；没有的项写「无」，不要删行。

```text
【Design Lab · 11-05 周四】已上线
今天一句话：404 页也能是一场戏，滚动条偷偷转球，形体一点就融化。
链接：https://design-lab.haoli-agi.com/daily/2026-11-05
本期：4 条，必看 1 条（A1 黑客帝国式的 404 页面概念）；首页放映 A1、A2、F2
需要你决定：无
出的问题：无
核对：version.json 的 latest_daily = 2026-11-05，commit 5960ba7
```

- 第一行的日期是这一期的日期（文件夹名），不是发布时刻。一期的日期 = 纽约时间跑日报的那一天。
- 第一行只有三种结论：「已上线」「未上线」「已上线，有问题」。
- 「需要你决定」：只写真正要豪力拍板的事，一件一行：是什么、你的推荐、不决定会怎样。
- 「出的问题」：哪一步、原文报错的一行、你已经怎么处理。没解决的写清楚卡在哪。
- 「核对」的日期和 commit 都从实际运行 `curl -s https://design-lab.haoli-agi.com/version.json` 的输出里抄，不凭推断写。
- 豪力问细节时，再贴完整命令和输出。

## issue.json 字段

```json
{
  "line": [{"id": "A1", "text": "交互先等用户点头"}, {"id": "B2", "text": "设计系统住进产品"}],
  "reel": ["B2", "F2", "A2"],
  "items": [
    {
      "id": "A1",
      "must": true,
      "title": "触屏点一下才进入交互",
      "handle": "emilkowalski",
      "url": "https://x.com/emilkowalski/status/2117955432438469085",
      "links": [{"text": "demo · aiforui.dev/lab", "url": "https://aiforui.dev/lab"}],
      "look": "看下方点阵：手指一点，「Aa」立刻融化成迷宫纹样。",
      "judge": {"learn": "可学……", "new": "新在哪……", "cliche": "套路……"},
      "note": "可选：素材说明"
    }
  ]
}
```

| 字段 | 必填 | 写什么 |
|---|---|---|
| `line` | 是 | 2–4 个短句，合起来是首页大标题“今天的一句话”。每个短句指向一条，点了跳过去。只写内容，不写“今天 N 条”这类计数。 |
| `reel` | 否 | 首页放映的 3 条（必须有 mp4）。不写时自动取：先必看，再其他有视频的。 |
| `id` | 是 | 分类字母 + 序号：`A1`、`B3`。字母必须在 `content/site.json` 的 `categories` 里。 |
| `must` | 否 | 必看写 `true`，其余可省略。 |
| `title` | 是 | 一句话标题，说清是什么。 |
| `handle` | 是 | `url` 那条帖子的发帖人 X 用户名，不带 @。转发或介绍别人的作品时，原作者写进 `note`。 |
| `url` | 是 | 原帖链接，`https://` 开头。 |
| `links` | 是 | 这条帖子在聊的那个成品本身的链接，显示在「原帖」下面。查过确实没有就写 `[]`。见下面「成品链接」。 |
| `look` | 是 | 看哪里：读者该盯住画面里的哪个动作。 |
| `judge` | 是 | Nigel 判断三栏：`learn` 可学、`new` 新、`cliche` 套路。不新就直说不新。 |
| `note` | 否 | 素材说明，例如原帖无视频、片段来自引用帖。 |

条目在页面上自动按分类排序，`issue.json` 里的顺序无所谓。素材文件名必须是“条目 id + .jpg / .mp4”，放在当天文件夹里。

### 成品链接（`links`）

帖子在聊的东西如果有能直接打开的成品（网站、demo、产品、app、游戏页、开源仓库、完整演讲视频），就把它的链接写进 `links`。读者看完片段，能一键去看真东西。

- 只放**这条帖子在聊的那个东西**。不放评论区里别人的链接、广告、教程课程、新闻报道，也不放 X 帖子（原帖已经在 `url` 里，校验会拦）。
- 按这个顺序找，找到就停：① 帖子正文里的链接（X 工具返回的 `entities.urls` 用 `expanded_url`，不要 `t.co`）；② 帖子的链接卡片；③ 作者自己在帖子下的回复（常见「链接在评论区」「GitHub👇」），用 X 搜索 `conversation_id:<帖子id> from:<作者>`，同一作者的几条合成一次 `(conversation_id:A OR conversation_id:B) from:<作者>`，概念稿、客户项目不用搜；④ 作者主页的网址栏（只在帖子明显在讲作者自己的那个项目时用）。
- 概念稿、客户项目、内部工具、还没发布的作品，没有公开成品，写 `[]`。不确定是不是同一个东西，就不填，写进 `note`。
- 填之前打开一次链接，确认能打开、确实是那个东西。
- `text` 写「类型 · 名字或域名」，例如 `产品 · tldraw.com`、`demo · Codevember 04`、`GitHub · jdilla1277/agentcad`、`游戏试玩 · Kosmograd（itch.io）`、`完整演讲 · YouTube`。有多个就写多个，官网放前面。

```json
"links": [
  {"text": "官网 · agentcad.dev", "url": "https://agentcad.dev"},
  {"text": "GitHub · jdilla1277/agentcad", "url": "https://github.com/jdilla1277/agentcad"}
]
```

新分类：在 `content/site.json` 的 `categories` 里加一行 `"C": {"short": "短名", "long": "全名"}`，`content/site.en.json` 里加同一个字母的英文名。分类顺序就是页面上分组的顺序。

写 Notion 备份时：分类一律填库里的选项名。D 类在网站 site.json 显示为「品牌视觉与字体」，写 Notion 时分类一律填「品牌视觉」。不要把网站长名填进 Notion。

### 英文版（`issue.en.json`）

中文是默认版本，网址不变（`/daily/2026-11-05`）。英文版是平行页面，网址前加 `/en/`（`/en/daily/2026-11-05`），页面右上角的「EN / 中」可以来回切换。`build.py` 每次同时生成两套页面。

- 每份中文内容旁边都要有英文对照文件：`content/site.en.json`、`content/daily/<日期>/issue.en.json`、`content/topics/<短名>/topic.en.json`。
- 做法：中文 `issue.json` 写完后，复制一份改名为 `issue.en.json`，只翻译文字：`line` 的 `text`、`title`、`look`、`judge` 三栏、`note`、`links` 的 `text`。
- 不改的字段：`id`、`url`、`handle`、`must`、`reel`、`links` 的 `url`。条目数和顺序与中文版一致。
- 语气：短句、有判断的设计评论，不写营销腔。专有名词和 handle 原样保留（Figma、Claude、Codevember、Blender、mrdoob 等）。
- 校验会拦住这些情况：缺英文文件、两版条目或字段对不上、不该改的字段被改了、英文版里还有汉字。报错会写明文件和字段。
- 素材不用复制，两种语言共用同一份 `<id>.jpg / .mp4`。

## 素材规则
- 每条都要有 `<id>.jpg`；有动态就再加 `<id>.mp4`。截取原片最关键的 4–6 秒，不放声音。
- 单个文件不超过 20 MB（校验会拦）；超过 8 MB 会提醒，因为首页会变慢。
- 自己剪好的 mp4 也可以直接放进去。封面 jpg 用视频第一帧，否则开始播放时画面会跳一下。

## 专题小记（不定期）
- 一个专题是一个文件夹：`content/topics/<英文短名>/topic.json` + `media/`。可参考 `content/topics/launch-video-teardown/`。
- `topic.json` 顶层字段：`date`、`short`（目录里的短标题）、`kick`（类型，如“发布片”）、`title`、`headline`（可选，`*强调*`、`|` 换行）、`dek`（导语）、`cover`（`media/` 里的片段名，不带扩展名）、`blocks`。
- `blocks` 按顺序排版。可用类型：
  - `prose`：正文段落 `paras`。
  - `film`：一支片子的拆解，字段为 `id`、`title`、`short`、`meta`、`url`、`read`、`side`、`clips`，以及可选的 `dur` + `cuts`（切换时刻秒数）、`views`、`likes`、`sheet`。片段文件名是 `<id>_<key>.mp4/.jpg`。
  - `cuts`：所有带 `cuts` 的片子画成剪辑时间线。
  - `quotes`：口碑表 `rows`，每行有 `url`、`who`、`quote`、`stats`。
  - `verdict`：判断卡 `cards`，以及 `learn`、`cliche`。
  - `sources`：来源 `links` 和 `gap`。
- 专题片段：`python3 engine/clip.py 文件 --topic <短名> --name <id>_a --start 12 --dur 6`。
- 英文版写在同一文件夹的 `topic.en.json`：复制 `topic.json`，只翻译文字（`short`、`kick`、`title`、`headline`、`dek`、各 block 的标题和正文、`caption`、`views`/`likes` 的写法）；`id`、`url`、`cover`、`date`、`dur`、`cuts`、`key` 等不改。缺了它校验不通过。
- 发布同样用 `engine/ship.py`。最新的专题自动出现在首页和顶栏的“专题小记”里。

## 本地预览（可选）
`python3 engine/build.py` 生成 `dist/`，直接打开 `dist/index.html` 即可看（file:// 可用）。`dist/` 不提交。

## 网站图标
- 图标是 Nigel 头像（调色板）的奶白版，按 `pal_C.py` 的原色（顶面 `#eee6d6`、侧面 `#c4b69c`）重绘成矢量，豪力 2026-11-04 选定。
- 文件在 `engine/assets/`：`favicon.svg`（主文件）、`favicon-32.png`、`apple-touch-icon.png`（180，深色底）、`favicon.ico`（16/32/48）。换图标时 4 个一起换，`render.py` 的 `head()` 不用改。

## 阅读统计（去哪看）

本站有两套统计，都不用你在日报里做任何事：

- **阅读统计后台**：https://design-lab.haoli-agi.com/admin 。从 Atlas 移植：每页浏览、访客、阅读时长、读到多深、各分区停留、点击、外链、复制的文字、来源、地区和设备，以及 NDJSON 导出（`/admin/export.ndjson`）。由 Cloudflare Access 保护，只有豪力的邮箱能进；其他人看到 302 登录页或 401/403。没配好 Access 时一律返回 503，不会漏数据。
- **Cloudflare Web Analytics**：Cloudflare 后台 → Web Analytics → `design-lab.haoli-agi.com`。zone 自动注入，页面里不要再手动加它的 beacon。

**发日报不需要额外步骤。** 照旧 `python3 engine/ship.py "日报 …"`。每次部署，GitHub Actions 会先检查 Worker（`npm run typecheck`、`npm test`），再跑 D1 migrations（`wrangler d1 migrations apply DB --remote`），然后 `wrangler deploy`。

改统计相关代码时才需要知道的事：
- 页面统计脚本 `engine/assets/atlas.js`，`render.py` 的 `foot()` 在 `lab.js` 后面加载它。服务端在 `src/worker/`：`ingest.ts` 收 `POST /api/e` 写 D1 表 `beacons`，`admin.ts` 渲染后台，`access.ts` 校验 `Cf-Access-Jwt-Assertion`。表结构在 `migrations/`，改表只能加新的 migration 文件，不改旧的。
- 只有 `/api/e`、`/admin`、`/admin/*` 经过 Worker 代码（`wrangler.jsonc` 的 `run_worker_first`），其他请求直接走 `dist/` 静态文件。
- 本地试：先 `npm ci`、`python3 engine/build.py`、`npx wrangler d1 migrations apply DB --local`，再 `npm run dev`。要在本地看后台，建 `.dev.vars` 写 `DEV_ADMIN_OPEN=1`（只对 localhost 生效，已在 `.gitignore`）。
- 豪力自己的浏览器：在 `/admin` 点「标记」，这个浏览器之后不计入统计。
- 英文页面在 `/en/...`，统计照常记录真实路径，所以 `/en/daily/...` 和中文 `/daily/...` 在后台分开计数；`lang` 字段分别是 `en` 和 `zh-Hans`。
- 隐私说明在 https://design-lab.haoli-agi.com/privacy （`engine/assets/privacy.html`，每页页脚有链接）；英文版 https://design-lab.haoli-agi.com/en/privacy （`engine/assets/privacy.en.html`，`build.py` 把它放到 `dist/en/privacy.html`）。两页要一起改，`test/privacy.test.ts` 会对照两页列出的字段。做法与 Atlas 相同：不用 cookie，不存原始 IP，欧盟/英国/瑞士和开了 GPC、DNT 的访客不留浏览器 id；原始记录保留 730 天。清理不用 cron（账号的 5 个免费 cron 已用满，加了会让部署失败，错误码 10072），由 `POST /api/e` 顺带触发：每个 isolate 每个 UTC 日的第一条统计必触发，其余按 1% 概率触发。不要在 `wrangler.jsonc` 里加 `triggers`。改了 `atlas.js` 发送的字段、`beacons` 表或 `RETENTION_DAYS`，要同时改这一页；`test/privacy.test.ts` 会拦住没对上的情况。

## 权限与边界
- Nigel 对本站有全部权限：内容、模板和样式（`engine/`）、部署配置（`.github/`、`wrangler.jsonc`）都可以改。
- 推送到 `main` 就是上线。改了 `engine/` 先跑 `python3 engine/check.py` 和 `python3 engine/build.py`，再打开 `dist/` 看一眼；大改先推到别的分支（只有 `main` 会部署）。
- `ship.py` 默认只提交 `content/`；连 `engine/` 等一起提交用 `python3 engine/ship.py "说明" --all`。
- 部署失败时线上一般保持上一版，不会坏站；看 `gh run list -R Cherrie-on-the-top/design-lab -L 3` 找原因。例外：如果 `wrangler deploy` 在「Uploaded design-lab」之后才失败（例如 2026-11-05 设置 cron 时报 10072），新版其实已经上线。是否上线以 `version.json` 的 `commit` 为准。
- 不删历史日报。要撤下某条，从 `issue.json` 删掉那一条和它的素材。
- 素材只做评论研究引用，`url` 必须指向原帖，作者署名不能省。
