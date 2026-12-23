# 给 AI 看的安装步骤

用户让你安装这个仓库时，按下面做。只动这里写到的文件，已有内容一律保留。

## 1. 放好 skill 文件夹

把仓库里的 `skills/clean-context/` 整个复制到你所在工具的全局 skills 目录：

| 工具 | skills 目录 | 全局规则文件 |
|---|---|---|
| Claude Code | `~/.claude/skills/` | `~/.claude/CLAUDE.md` |
| Codex | `~/.codex/skills/` | `~/.codex/AGENTS.md` |
| Antigravity | `~/.gemini/config/skills/` | `~/.gemini/GEMINI.md` |
| 其他 | 该工具文档写的 skills 目录 | 该工具的全局规则文件 |

只装你自己所在的工具；用户点名要装别的，再一起装。用户设置过 `CLAUDE_CONFIG_DIR` 或 `CODEX_HOME` 的，以那个目录为准。

macOS / Linux 示例（Claude Code，换工具就改 `DEST`）：

```bash
DEST="$HOME/.claude/skills"
TMP="$(mktemp -d)"
git clone --depth 1 https://github.com/fengjunchengCode/clean-context-skill.git "$TMP/repo"
mkdir -p "$DEST/clean-context"
cp -R "$TMP/repo/skills/clean-context/." "$DEST/clean-context/"
```

目标位置已有 `clean-context` 时，先看内容：是本 skill 的旧版就覆盖更新，用户自己改过或是别的东西，先问用户。

## 2. 加上常驻规则

有了这段，AI 才会自己留意，不用用户每次提醒。

把仓库里 `RULES.md` 的全部内容（连同首尾两行标记）追加到上表的全局规则文件末尾。文件不存在就新建；已有 `clean-context:begin` 标记，就只替换两个标记之间的内容。改之前先在同目录备份原文件（文件名加时间），追加时和原内容之间空一行。

## 3. 检查冲突

在同一个规则文件里（两个标记之外的内容）找有没有"对话长了 / 压缩过就提醒我新开会话"这类旧规则。有的话，把原句给用户看，问要不要删，不要自己删。用户还没答复就先保留，并在最后的回复里把这个问题放在最前面。

## 4. 验证并告诉用户

运行 `python3 <skills 目录>/clean-context/scripts/last_words.py --help`，能显示帮助就行（需要 Python 3.8+；Windows 上可能是 `python`）。没有 Python 也能用，只是写交接时改成由 AI 从对话里抄原话。

最后告诉用户：装到了哪、改了哪个规则文件、备份在哪，新开一个会话后生效。

## 卸载

删掉 `clean-context` 文件夹，再删掉规则文件里两个 `clean-context` 标记之间的内容。
