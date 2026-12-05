# 贡献指南

感谢你愿意改进 `wide-sweep`。这个项目很小，规则也很简单。

## 可以贡献什么

1. **新的任务类型判据** —— 在 [`skills/wide-sweep/references/task-types.md`](skills/wide-sweep/references/task-types.md) 里加一节：候选是什么、饱和判据、常见危险。
2. **新的搜索角度** —— 在 [`skills/product-research/references/angles.md`](skills/product-research/references/angles.md) 里加角度和示例 query。
3. **真实案例** —— 在 `examples/` 放一份脱敏的候选池台账或输出示例，说明跑了多少轮、怎么判断饱和。
4. **工具适配** —— 其他宿主的工具名映射（例如不同的搜索工具），更新对应 `SKILL.md` 的工具表。
5. **Bug** —— 尤其是 `ledger.py` 的边界情况：价位分档、型号去重、饱和判定。

## 本地检查

```bash
git clone https://github.com/<your-name>/wide-sweep.git
cd wide-sweep
make test
```

要求：

- Python 3.9+，只用标准库。
- 测试必须全绿（`python3 -m unittest discover -s tests -v`）。
- 修改 `SKILL.md` 时保持 frontmatter 的 `name` / `description` 合法——description 决定触发，写清「何时用 / 何时不用」。
- 不要把个人路径（`~/.dsh/...` 之类）写死进技能文件；用相对技能目录的路径。

## 提交

- 一个 PR 只做一件事。
- 提交信息用现在时，简短说明改了什么、为什么。
- 新增行为请附带测试或示例。

## 行为准则

- 只讨论方法，不针对人。
- 案例数据请脱敏，不要放个人隐私或未公开信息。
- 引用外部项目时注明出处。

## License

贡献即表示同意以 [MIT](LICENSE) 许可发布。
