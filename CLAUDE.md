# CLAUDE.md — AI 协作契约

本文件只保留**行为约束**与**必读入口**。项目规范、构建方式、目录结构、源文件写法全部在 [README.md](README.md)。

## 必读

| 需要… | 看这里 |
|---|---|
| 项目规范、构建、目录、源文件写法 | [README.md](README.md) |
| HPL 语法核心与陷阱 | [LANGUAGE/01_hpl_core.md](LANGUAGE/01_hpl_core.md) |
| 句柄系统（创建 / pin / finalise / 两套接口） | [LANGUAGE/02_handle_system.md](LANGUAGE/02_handle_system.md) |
| 引擎契约（表单流水线 / 事件 / 自定义函数 / 转义） | [LANGUAGE/03_engine_contract.md](LANGUAGE/03_engine_contract.md) |
| API 签名 | [Python API](LANGUAGE/04a_python_api.md) · [ModSDK API](LANGUAGE/04b_modsdk_api.md) · [Internal API](LANGUAGE/04c_internal_api.md) |
| 服务端事件签名与参数陷阱 | [LANGUAGE/05_events.md](LANGUAGE/05_events.md) |
| **服务端事件全量参考（177 条，按分类）** | [EVENTS/事件索引表.md](EVENTS/事件索引表.md) |
| 框架字段（文件头 / 表单 DSL / 回调字段） | [FRAMEWORK_FIELDS.md](FRAMEWORK_FIELDS.md) |
| 常用模式（驱动器 / 队列 / 自驱 / 存储 / 运行时建表） | [LANGUAGE/06_常用模式.md](LANGUAGE/06_常用模式.md) |
| 写码与审查逐句自检 | [LANGUAGE/07_审查清单.md](LANGUAGE/07_审查清单.md) |
| 类型标注与 DirtyRaw | [LANGUAGE/08_dirty_raw.md](LANGUAGE/08_dirty_raw.md) |
| 框架 Python 实现与测试 | [scripts](scripts) · console script `hpl`（`build` / `check` / `test`） |

权威依据 = `LANGUAGE/`（01–08）**加 `EVENTS/`（官方服务端事件源文档）**。未在其中记载的事件、参数、标识符，一律先查证再写，不许臆造；查不到就问用户。其中 08 是类型标注规范，落地状态见文末清单。

事件查证方式：先查 `EVENTS/事件索引表.md` 定位分类，再读对应分类文档；`LANGUAGE/05_events.md` 只补充行为陷阱与隐藏接口。分工是——

| 来源 | 定位 |
|---|---|
| `EVENTS/` | 官方**全量**服务端事件源文档（177 条），按分类保存签名与参数说明 |
| `05_events.md` | 手写的**关键事件层**：只收录常用事件，附带官方没有的**陷阱注记**（限频、时序、进出限制等）与**隐藏接口**（如 `OnSimTickServerEvent`，官方未收录） |

两者冲突时 **05 优先**（它对已收录事件做过行为补充）；但 05 是节选，它没写的参数以 `EVENTS/` 为准。事件监听骨架由 03 §5 的 `systemevent listen` 规则手写。
