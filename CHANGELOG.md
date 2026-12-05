# Changelog

## 0.2.0 — 2026-12-05

### 新增

- 社区文件：行为准则（`CODE_OF_CONDUCT.md`）、安全政策（`SECURITY.md`）、支持文档（`SUPPORT.md`）
- Issue 表单（bug / 功能建议）与 PR 模板，禁用空白 issue
- Dependabot：GitHub Actions 依赖每周检查
- Release 工作流：打 `v*` tag 自动构建 `wide-sweep-<tag>.zip` 并发布 Release
- 仓库 banner（`assets/banner.svg`）与 README 徽章（CI / release / license / discussions）
- `.editorconfig`、`.gitattributes`

### 变更

- README 增加「反馈与治理」入口，安装命令改为真实仓库地址
- CHANGELOG 补上 0.1.0 之后的工程提交

## 0.1.0 — 2026-12-05

首个公开版本。

### 新增

- `skills/wide-sweep`：通用「先铺后收」技能
  - 三档强度（直查 / 常规 / 深度）
  - 五步流程：界定候选空间 → 域级首轮 → 缺口轮 → 饱和判据 → 收敛输出
  - 8 类任务的候选空间与饱和判据（`references/task-types.md`）
- `skills/product-research`：购物推荐特化
  - 候选池台账 `scripts/ledger.py`（init / add / report / gaps / shortlist）
  - 12 个搜索角度（`references/angles.md`）
  - 输出模板（`assets/output-template.md`）
- `prompt-for-ai.md`：单文件版规则，无需安装即可喂给任意 AI
- `examples/`：真实跑过的降噪耳机台账（43 型号 / 26 品牌 / 4 轮）与输出示例
- GitHub Actions：Python 3.12 / 3.13 上跑单元测试
- 测试：价位分档、型号去重、饱和判定、CLI 冒烟、技能 frontmatter

### 设计说明

- 短名单阈值设为「第一轮型号 ≤70% 且至少 2 个后补型号」，而不是更严格的 50%：头部结果天然集中在第一轮，过严会误判。
- 台账用「轮次新增率」判断边际递减，而不是按时间或轮数。
