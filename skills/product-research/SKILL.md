---
name: product-research
description: 【产品推荐调研】横向铺量式产品调研：先铺满候选池、按缺口补搜、饱和后才对比，避免只看第一轮结果就死磕几个型号。用户问「推荐X」「X怎么选」「买什么」「A和B哪个好」「XX元以内」「帮我挑」「横评」「避雷」「选型」时使用；也适用于对比/选购决策。产出候选池、覆盖度自检、带淘汰理由的短名单。
---

# 产品推荐调研（横向铺量）

> 本技能是通用工作法 `wide-sweep`（先铺后收）的购物特化版：同样的「先铺满候选池 → 缺口驱动 → 饱和才收敛」，多了产品字段和候选池台账脚本。非购物类任务用 `wide-sweep`。

## 为什么有它
默认行为是「第一轮搜到什么就比什么」——最先出现的 3~5 个型号被当成整个市场，之后所有验证都围着它们转。本技能用**候选池台账 + 缺口驱动 + 饱和判据**强制：先铺满市场，再比较。

## 何时用 / 何时不用
- 用：购物推荐、选型、对比决策、价位段筛选、避雷、「有没有更好的」。
- 不用：闲聊、单型号查参数、有确定答案的事实查询（直接用 web_search / domain_search）。

## 三个硬机制
1. **先铺后比**：候选池未饱和，不允许给对比和推荐。
2. **缺口驱动**：每轮搜索前先 `ledger.py gaps`，只补没覆盖的品牌/价位/场景，禁止重搜已知型号。
3. **覆盖度自检**：最终答案必须报告扫了多少型号/品牌/价位、以及没覆盖到什么。

## 模式
| 模式 | 触发 | 目标 | 轮次 |
|---|---|---|---|
| quick | 「随便推荐一个」、预算极窄 | 12 型号 / 5 品牌 / 3 价位 | 2 轮 |
| standard | 默认 | 30 型号 / 8 品牌 / 4 价位 | 3–5 轮 |
| deep | 「彻底 / 全面 / 不着急」 | 50 型号 / 12 品牌 / 5 价位 | 到饱和 |

## 流程

### R0 需求锚定（一条消息内解决）
从用户话里抽：预算、场景（通勤/游戏/通话/运动/音质/办公）、硬约束（无线/降噪/佩戴/平台）、地区。
缺关键信息最多问 3 个（用 `ask_user_question` 或 dsh-ui options）；能合理推断就推断，并在最终答案写下假设——不要为了问而问。

### R1 建台账 + 品类地图（先别搜具体型号）
```bash
python3 scripts/ledger.py init \
  --file research/<slug>-ledger.json --category "降噪耳机" --mode standard \
  --budget 300-3000 --scenarios "通勤,降噪,通话" \
  --brands "Sony,Bose,Apple,森海塞尔=Sennheiser,漫步者"
```
搜索品类而非型号（`multi_search` 必须显式写 `maxResults`，默认只有 8）：
- `2026 <品类> 推荐 横评 排行榜`
- `best <category> 2026`、`<category> buying guide reddit`
- `research` 抓 1 篇横评正文（depth 3–5）抽品牌池和价位段

把抽出的候选写 batch.json，再 `ledger.py add --round 1`。（路径相对本技能目录；格式见脚本头注释）

### R2–Rn 缺口轮（核心循环）
1. `ledger.py gaps` 看缺什么
2. 按缺口生成 2–5 条 query（gaps 会打印模板）
3. 轮换搜索角度（见 `references/angles.md`，每轮至少 2 个**新**角度）
4. 抽候选 → `ledger.py add --round N`
5. `ledger.py report` 看是否 `SATURATED`
6. 未饱和回第 1 步；饱和进入 R9

### R9 收敛（只有 SATURATED 才允许）
- `ledger.py shortlist --models "..."` 检查短名单结构：第一轮型号 >70%、或非第一轮少于 2 个会被打回
- 短名单 5–8 个，跨品牌、跨价位
- 对比权重按用户需求，不按「谁名气大」
- 输出按 `assets/output-template.md`

## 工具映射（本机）
| 要什么 | 用什么 |
|---|---|
| 广度搜索（主力） | `multi_search`，maxResults 60–100，跨引擎去重 |
| 时效/新品/降价 | `advanced_search` timeRange=month |
| 国内真实价格 | `mcp__cnshop__compare_prices` / `search_jd` / `search_pdd`；同款匹配只是线索，要核对 |
| 社区口碑 | `platform_search`(reddit / v2ex / bilibili / youtube) |
| 横评正文 | `research`(depth 3–5)，或 `web_fetch` 具体 URL |
| 参数/官网 | `web_fetch` 官网 |
| 数据/论文 | `domain_search` |

## 硬规则
1. 未 SATURATED 不写「推荐 XX」。用户催就说「已扫 N 个型号，还差 X 品牌 / Y 价位，再给我一轮」。
2. 每个候选至少 1 个来源 URL；价格标平台和日期。
3. 冲突信息并列写出（有人说降噪强、有人说漏音），不许静默选一个。
4. 短名单里第一轮型号 ≤70%，且至少 2 个是后补搜轮发现的。
5. 用户说「继续扩」→ 回缺口轮，不重开流程。
6. 冷门/小众国产品牌是**目的**不是噪音；反偏见角度必须跑。
7. 别用「大家都说」代替来源。

## 输出
按 `assets/output-template.md`：覆盖度自检 → 候选池表 → 短名单对比 → 淘汰理由 → 没覆盖到什么。
