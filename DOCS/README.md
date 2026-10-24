# DOCS — 归档

> 本目录存放**非规范**的设计提案、评估报告、任务笔记和一次性说明。
> 语言/API/事件规范仍在 `LANGUAGE/` 与 `EVENTS/`；项目入口仍是 `README.md` / `CLAUDE.md`。

## 归档文件

| 文件 | 内容 | 状态 |
|---|---|---|
| [COROUTINE.md](<COROUTINE.md>) | HPL 协程设计提案：`await` / `or` / `BuiltinTickEvent` / `BuiltinErrorEvent`、`args`、任务模型、`for` 中的 `await`、打地鼠与区块加载示例 | 提案，未实现；已向开发者提出 |
| [DIRTY_RAW_ASSESSMENT（已经落实）.md](<DIRTY_RAW_ASSESSMENT（已经落实）.md>) | DirtyRaw 类型标注评估报告 | 已落实 |
| [对于HPL语言的协程实现建议（给上游开发者）](<对于HPL语言的协程实现建议（给上游开发者）>) | 协程语法的原始建议（`await time as tick` 片段）；[COROUTINE.md](<COROUTINE.md>) 是展开版 | 已展开为提案 |
| [06文档重构--现阶段任务](<06文档重构--现阶段任务>) | 06 常用模式文档拆分任务笔记 | 未完成/暂缓 |

## 归档规则

- 设计提案、评估报告、任务笔记、一次性说明 → `DOCS/`
- 语言/API/事件规范 → `LANGUAGE/` / `EVENTS/`
- 项目入口与协作契约 → `README.md` / `CLAUDE.md`
- 框架字段与表单 DSL → `FRAMEWORK_FIELDS.md`
