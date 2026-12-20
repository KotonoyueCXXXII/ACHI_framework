# CLAUDE.md — AI 协作契约

本文件只保留**行为约束**与**必读入口**。项目规范、构建方式、目录结构、源文件写法全部在 [README.md](README.md)。

## 必读

| 需要… | 看这里 |
|---|---|
| 项目规范、构建、目录、源文件写法 | [README.md](README.md) |
| 索引与术语（文件地图、术语写法） | [LANGUAGE/00_agent.md](LANGUAGE/00_agent.md) |
| HPL 语法核心与陷阱 | [LANGUAGE/01_hpl.md](LANGUAGE/01_hpl.md) |
| 运行时（运行 / 命令上下文 / 句柄 / 异常） | [LANGUAGE/02_hvm.md](LANGUAGE/02_hvm.md) |
| 回调与注册（表单流水线 / 事件 / 自定义函数 / 转义） | [LANGUAGE/03_mod.md](LANGUAGE/03_mod.md) |
| API 公共约定 | [LANGUAGE/04_conventions.md](LANGUAGE/04_conventions.md) |
| API 签名 | [Python API](LANGUAGE/04a_python_api.md) · [ModSDK API](LANGUAGE/04b_modsdk_api.md) · [Internal API](LANGUAGE/04c_internal_api.md) |
| 服务端事件（HPL 可用 147 条）与全量目录（174 条） | [LANGUAGE/EVENTS/目录.md](LANGUAGE/EVENTS/目录.md) · 分类文档 |
| 框架字段（文件头 / 表单 DSL / 回调字段 / 注释约定） | [FRAMEWORK_FIELDS.md](FRAMEWORK_FIELDS.md) |
| 实战：目标管理、ExtraData、事件与文本 | [LANGUAGE/05a_basics.md](LANGUAGE/05a_basics.md) |
| 实战：动态表单 | [LANGUAGE/05b_forms.md](LANGUAGE/05b_forms.md) |
| 实战：调度与异步（全局调度器 / gofn） | [LANGUAGE/05c_scheduling.md](LANGUAGE/05c_scheduling.md) |
| 实战：API 专题（AOI / 抛射物 / 爆炸 / 射线） | [LANGUAGE/05d_api.md](LANGUAGE/05d_api.md) |
| 框架 Python 实现与测试 | [src/achi](src/achi) · [tests](tests) · console script `achi`（`build` / `check` / `test`） |

权威依据 = `LANGUAGE/`（00–05，含 `LANGUAGE/EVENTS/` 事件源文档）。`DOCS/` 只存放归档与讨论稿，冲突时以 `LANGUAGE/` 为准。未在其中记载的事件、参数、标识符，一律先查证再写，不许臆造；查不到就问用户。

事件查证方式：直接查 `LANGUAGE/EVENTS/` 下的分类文档；HPL 特有的行为差异（限频、时序、进出限制等）已并入对应条目的描述 / 参数 / 备注。分工是——

| 来源 | 定位 |
|---|---|
| `LANGUAGE/EVENTS/` 分类文档 | HPL 可直接使用的服务端事件（147 条），按分类保存签名与参数说明 |
| [LANGUAGE/EVENTS/目录.md](LANGUAGE/EVENTS/目录.md) | 全量 174 条索引；被移除的事件（依赖 ModSDK 接口、资源包/行为包 json、特定环境）只在此保留名字 |

目录里有、分类文档里没有的事件，参数与取值查 [官方事件索引表](https://mc.163.com/newdev/docs/api/事件/事件索引表.html)。事件监听骨架由 03 §5 的 `systemevent listen` 规则手写。
