# Nigel Design Lab

https://design-lab.haoli-agi.com：每日设计灵感日报和不定期专题小记。

- 内容在 `content/`：`daily/<日期>/issue.json` 加素材，`topics/<短名>/topic.json` 加 `media/`。
- 生成脚本在 `engine/`：`check.py` 校验，`build.py` 生成 `dist/`，`new.py` 新建一期，`clip.py` 剪素材，`ship.py` 一键发布。
- 推送到 `main` 后，`.github/workflows/deploy.yml` 自动校验、构建，并部署到 Cloudflare Worker `design-lab`。

更新步骤和字段说明：[AGENTS.md](AGENTS.md)。
