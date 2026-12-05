# 先铺后收 · wide-sweep

![wide-sweep banner](assets/banner.svg)

[![tests](https://github.com/KUFW834/wide-sweep/actions/workflows/test.yml/badge.svg)](https://github.com/KUFW834/wide-sweep/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/KUFW834/wide-sweep?label=release)](https://github.com/KUFW834/wide-sweep/releases)
[![license](https://img.shields.io/github/license/KUFW834/wide-sweep)](LICENSE)
[![discussions](https://img.shields.io/github/discussions/KUFW834/wide-sweep?label=discussions)](https://github.com/KUFW834/wide-sweep/discussions)

> 让 AI 先把可能的答案铺满，再下结论——而不是抓到第一轮结果就死磕。
>
> An agent skill that stops the model from treating its first search results as the whole answer.

`wide-sweep` 是一个可移植的 [Agent Skill](https://agentskills.io/)：调研、选型、排障、写方案、做对比、推荐产品时，强制「先枚举候选空间 → 缺口驱动补搜 → 饱和后再收敛 → 收尾给覆盖度自检」。

```
默认行为 ✗
  搜 → 找到 3 个结果 → 反复比较这 3 个 → 结束

先铺后收 ✓
  界定候选空间 → 铺满第一轮 → 按缺口补 → 饱和 → 收敛 + 覆盖度自检
```

## 它治什么

模型的默认失效模式不是「搜得少」，是**把第一轮看到的东西当成全集**：

| 失效模式 | 典型表现 |
|---|---|
| 锚定 | 问「推荐耳机」只比第一轮搜到的 3 款，后面全在验证这 3 款 |
| 单因 | 排障只验证第一个假设，找到一个可疑点就宣布根因 |
| 锁死 | 方案设计只做一个方向，之后全在给这个方向微调 |

## 30 秒上手

**方式一：零安装，把规则喂给任何 AI**

把 [`prompt-for-ai.md`](prompt-for-ai.md) 拖进对话框（或复制全文），说一句「以后按这个文件里的规则做事」。ChatGPT / Claude / DeepSeek / 豆包都行，不需要联网工具也能生效。

**方式二：装成技能**

```bash
git clone https://github.com/KUFW834/wide-sweep.git
cp -r wide-sweep/skills/wide-sweep ~/.dsh/skills/            # DeepSeek Harness
cp -r wide-sweep/skills/product-research ~/.dsh/skills/      # 购物特化版
# Claude Code 用 ~/.claude/skills/，Codex 用 ~/.codex/skills/，OpenCode 用 ~/.config/opencode/skills/
```

装完新开一个对话，技能会被自动发现。

**方式三：把仓库丢给 AI 让它自己装**

> 按 README 把这两个技能装到你的技能目录里。

## 仓库结构

```
wide-sweep/
├── README.md                     ← 你正在读的
├── prompt-for-ai.md              ← 单文件版规则，任何 AI 聊天可用
├── skills/
│   ├── wide-sweep/               ← 通用技能
│   │   ├── SKILL.md
│   │   └── references/task-types.md     （8 类任务的候选空间与饱和判据）
│   └── product-research/         ← 购物特化示例
│       ├── SKILL.md
│       ├── references/angles.md         （12 个搜索角度）
│       ├── assets/output-template.md    （输出模板）
│       └── scripts/ledger.py            （候选池台账，纯标准库）
├── examples/
│   ├── nc-headphones-ledger.json （真实跑过的 43 型号台账）
│   └── output-sample.md          （按模板产出的报告示例）
├── tests/test_ledger.py
├── assets/banner.svg
├── .github/
│   ├── workflows/test.yml        （CI：push / PR 跑测试）
│   ├── workflows/release.yml     （打 tag 自动构建 zip + 发布 Release）
│   ├── ISSUE_TEMPLATE/           （bug / 功能建议表单）
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── dependabot.yml
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── SUPPORT.md
├── CONTRIBUTING.md
├── CHANGELOG.md
├── Makefile
└── LICENSE
```

## 工作方式

**S1 界定候选空间**——先回答一句：这个任务的「候选」是什么？调研=来源/口径，选型=方案，排障=根因假设清单，设计=可行路径，创意=角度。再定 3–5 个评估维度。

**S2 第一轮从「域」入手**——搜「有哪些」，不搜「X 好不好」。

**S3 缺口轮**——每轮写「已覆盖 / 未覆盖」，下一轮只补缺口；换角度（同义词、中英双语、反方/失败案例、上一代、邻近领域）。排除掉的也记原因。

**S4 饱和判据**——数量够、多样性够、连续两轮新增 <20%、反方角度跑过。各任务类型的细则见 [`task-types.md`](skills/wide-sweep/references/task-types.md)。

**S5 收敛**——结论先行 + 覆盖度自检 + 淘汰理由 + 冲突/未覆盖。

### 三档强度（避免过度）

| 档 | 触发 | 做法 |
|---|---|---|
| 直查 | 有唯一确定答案 | 1 次搜索，直接回答 |
| 常规 | 多解、要判断 | 2–4 轮，≥15 个候选，3+ 角度 |
| 深度 | 重大决策、复杂排障 | 到饱和（≥30 个候选） |

事实查询、闲聊、明确的小改不套用——过度套用也是另一种错误。

## 效果

真实跑过的一轮「降噪耳机」调研：

- 4 轮：横评 → 游戏低延迟 + 国产/避雷 → 500 元档 → 运动骨传导
- 第一轮 24 型号 / 12 品牌 → 最终 **43 型号 / 26 品牌 / 5 价位段**
- 短名单 9 个，其中第一轮型号 5 个（56%），其余来自后补搜
- 每轮新增率 46% → 11% → 10%，连续两轮 <20%，判定饱和

```bash
make demo   # 打印这份真实台账
```

## 测试

```bash
make test
# 或
python3 -m unittest discover -s tests -v
```

覆盖：价位分档、型号去重、饱和判定、CLI 冒烟、技能 frontmatter 合法性；兼容 Python 3.9–3.13；CI 覆盖 3.12 / 3.13。

## 设计取舍

- **用台账而不是靠自觉**：覆盖度可计算，才骗不了自己。
- **阈值 70% 而不是 50%**：头部产品天然集中在第一轮；真正要防的是「一个后补都没捞到」。
- **排除也要记**：不记原因，下一轮会重复把同一个候选捞回来。
- **分三档**：方法成本不低，套在事实查询上是净损失。

## 局限

- 搜索工具因宿主而异：技能里给了 `web_search` / `multi_search` / `platform_search` / `research` 的映射，换宿主时按实际工具名调整。
- 台账只面向可量化任务（产品、方案对比）；排障/方案类用清单即可。
- 价格、时效数据需二次核对；「没搜到」不等于「不存在」。
- `ledger.py` 只用 Python 3 标准库，无第三方依赖、无需 API key。

## 贡献

欢迎加新的任务类型、搜索角度和真实案例。见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 反馈与治理

| 想做什么 | 去哪里 |
|---|---|
| 问用法、讨论方法 | [Discussions](https://github.com/KUFW834/wide-sweep/discussions) |
| 报可复现的 bug | [新建 issue](https://github.com/KUFW834/wide-sweep/issues/new/choose)（表单会引导） |
| 提功能建议 | 同上，选「功能建议」 |
| 报安全漏洞 | [SECURITY.md](SECURITY.md)：走私密通告，不要公开提交 |
| 参与贡献 | [CONTRIBUTING.md](CONTRIBUTING.md)，一个 PR 一件事 |
| 行为准则 | [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) |
| 版本变化 | [CHANGELOG.md](CHANGELOG.md) / [Releases](https://github.com/KUFW834/wide-sweep/releases) |

维护者利用业余时间处理，尽力而为，没有 SLA。安全问题优先响应。

## License

MIT，见 [LICENSE](LICENSE)。

## 致谢

方法论受这些项目启发，代码为原创：

- [personal-shopper-skill](https://github.com/Abdullah4AI/personal-shopper-skill) 的 Diamond Search（反偏见搜索、多角度铺量）
- [samber/deep-research](https://github.com/samber/cc-skills/tree/main/skills/deep-research)（多源验证与引用纪律）
- [Weizhena/Deep-Research-skills](https://github.com/Weizhena/deep-research-skills)（先大纲后深挖）
- [Agent Skills](https://agentskills.io/) 规范

---

## English

**wide-sweep** is a portable agent skill that fixes premature convergence: instead of treating the first few search results as the whole answer, the agent enumerates the candidate space, fills gaps round by round, and converges only when coverage is saturated — then reports what it covered and what it missed.

Three ways to use it:

1. **No install** — paste [`prompt-for-ai.md`](prompt-for-ai.md) into any chat and say "follow this from now on".
2. **As a skill** — copy `skills/wide-sweep` into `~/.dsh/skills/`, `~/.claude/skills/`, `~/.codex/skills/` or `~/.config/opencode/skills/`.
3. **As a package** — hand the repository (or a zip of it) to your agent and tell it to read this README.

Works for research, technical selection, debugging, design, ideation and product recommendation. No API keys; the optional ledger script uses the Python standard library only.
