# 干净的上下文 · clean-context

让 AI 自己判断**什么时候该换新会话**，并写一份**不跑偏的交接**。

支持 Claude Code、Codex、Antigravity，以及其他能读 `SKILL.md` 的 AI 工具。

> **English:** An agent skill that tells you when a fresh session is actually worth it (new task, polluted context, or a next step that needs a clean slate), not just because the chat got long or was compacted. It then writes a handoff built on your own verbatim words, so the next session picks up the right thread. The skill is written in Chinese.

## 一键安装

**把这句话发给你的 AI：**

```text
帮我安装这个 skill：https://github.com/fengjunchengCode/clean-context-skill ，按仓库里的 INSTALL.md 一步步做。
```

它会放好文件、加上常驻规则，并检查有没有打架的旧规则。装完新开一个会话生效。

<details>
<summary>用命令行安装</summary>

任选一种：

```bash
# 通用，需要 Node.js 22.20 以上
npx skills add fengjunchengCode/clean-context-skill -g
```

```bash
# Claude Code 插件
claude plugin marketplace add fengjunchengCode/clean-context-skill
claude plugin install clean-context@clean-context-skill
```

命令行只装 skill。想让 AI 主动留意，还要把 [RULES.md](RULES.md) 的内容贴进你的全局规则文件。

</details>

## 它解决什么

- 会话聊久了，AI 变笨、越改越乱，你却说不清是哪里出了问题。
- 装了"快压缩了"的提醒，结果事情没做完就一直催你新开。
- 写了交接，新会话还是接不上你们刚才在聊的事。

## 它怎么判断

只有这三种情况会建议你换，而且要举出这次对话里的具体例子：

| 情况 | 例子 |
|---|---|
| 换任务了 | 改完简历，接下来写周报 |
| 上下文脏了 | 越改越乱；你重复说过的话；AI 又用回你否掉的方案 |
| 下一步需要干净 | 要写稿、做创意，或者找人独立评审 |

会话长、压缩过，都不算理由。同一个理由只提一次，你不理它就不再提。

提醒大概长这样：

> 建议换个新会话再做封面。这里堆了 6 版被否的配色，我刚才第 5 版又用回了你第 2 版否掉的绿色。交接已写好，把下面这句发到新会话就行：……

## 交接怎么不跑偏

很多交接单只记了 AI 做过什么，没记你想往哪走。这个 skill 的写法是：

1. 先用脚本**逐字摘出你最近说的话**，不让 AI 转述。
2. 再写正聊到哪、定了什么、否了什么。越改越乱的，先找出病根。
3. 下一步要引用你的原话。你没说过，就写"用户还没定"。
4. 新会话先说清聊到哪、接下来做什么，等你确认再动手。

## 怎么用

装好后正常聊天就行，它会自己判断。也可以直接问：

- 现在要不要换个新会话？
- 上下文是不是脏了？
- 写个交接。

## 隐私

`last_words.py` 只读你本机的聊天记录来摘原话，不联网，也不修改聊天记录。交接单里会有你的原话，发给别人或提交到公开仓库之前，先看一眼。

## 局限

- 什么时候算"脏"，由模型判断，会有看走眼的时候。
- 摘原话的脚本目前支持 Claude Code、Codex 和 Antigravity。其他工具由 AI 从对话里抄。
- 这些工具的聊天记录格式没有公开承诺，更新后脚本可能需要跟着改。遇到问题欢迎提 issue。

## License

[MIT](LICENSE)
