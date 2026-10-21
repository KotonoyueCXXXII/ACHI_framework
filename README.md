# Achi 框架

在桌面 IDE 里写 HPL，由 Achi 构建成单个 `install.mcfunction` 导入 Minecraft 服务器。

> **命名**：HPL 是语言（`.hpl`、`LANGUAGE/` 里的语法与 API 签名）；Achi 是本框架与工具链（CLI、构建、检查、生成物）。旧名「HPL 框架」指的就是现在的 Achi。

```text
.hpl 源码  →  achi build  →  install.mcfunction  →  游戏内导入
```

HPL 仍然是网易 Minecraft 的 form_script 脚本；Achi 不新增运行时能力，只改变**编写、注册和发布方式**。

## 与手写命令方块的区别

| 项目 | 手写命令方块 | Achi |
|---|---|---|
| 源码 | 一整段代码塞进一条指令参数 | 一个功能一个 `.hpl` 文件 |
| 注册 | 手写 `customfunction add` / `systemevent listen` / `customform` 流水线 | 按目录结构和文件头自动生成 |
| 转义与压缩 | 手动处理指令层转义、换行和压缩 | `achi build` 自动处理 |
| 检查 | 导入游戏后才发现函数名、表单名写错 | 构建前检查引用、命名、接口、类型和元数据 |
| 发布 | 分条粘贴或导入多条指令 | 一个 `install.mcfunction` |
| 卸载 | 手动 remove / destroy | 一个 `uninstall.mcfunction` |

## 快速开始

需要 Python ≥ 3.11 和 `uv`。

```bash
uv sync            # 在仓库根创建 .venv/

# 在 01_init / 02_events / 03_functions / 04_forms 下写 .hpl
uv run achi build   # 构建并检查，产出 install.mcfunction
# 上传 install.mcfunction 到服务器执行

uv run achi check   # 只检查，不构建
uv run achi test    # 运行框架自身的单元测试
```

`pyproject.toml` 与 `.venv/` 都在仓库根，VSCode 打开即自动选中解释器；实现代码在 `src/achi/`，`setuptools` 按 src 布局自动发现包。

VSCode 已配置 `Ctrl+Shift+B` 构建任务；诊断会带 `文件(行,列)`。

## 目录结构

```text
ACHI_framework/
├── 01_init/                 ← 初始化，导入时自动调用一次
├── 02_events/               ← 系统事件监听，一个文件一个侦听器
├── 03_functions/            ← 自定义函数，路径即函数名
│   ├── example/             ← 示例
│   └── util/                ← 框架工具函数
├── 04_forms/                ← 表单，路径即表单名
├── src/achi/                 ← Python 实现（包）
│   ├── cli/                 ← 命令行入口（console script: achi）
│   ├── build/               ← 构建管线、清单、注册表
│   ├── forms/               ← 表单 DSL
│   ├── checks/              ← 七组静态检查
│   ├── lang/                ← HPL 词法 / 语法 / 类型
│   ├── api.py / events.py   ← 文档目录
│   └── paths.py / source.py / text.py / errors.py
├── tests/                   ← unittest + 黄金产物
├── pyproject.toml           ← 工程配置（console script / pyright）
├── uv.lock
├── .venv/                   ← 虚拟环境（uv sync 生成）
├── .data/                    ← 构建状态与临时文件（build_count / registry.json / tmp）
├── EVENTS/                  ← 服务端事件源文档
├── LANGUAGE/                ← HPL 语言与 API 参考
├── FRAMEWORK_FIELDS.md      ← 框架字段与表单 DSL
├── CLAUDE.md
└── README.md
```

根目录放 HPL 源码、文档、构建产物与工程配置；实现收在 `src/achi/`，测试在 `tests/`，构建状态与临时文件统一收在 `.data/`，虚拟环境由 `uv sync` 建在 `.venv/`。

## 源文件规则

- 一个文件对应一个注册项
- 源文件写**纯 HPL**，不手写 `\"`、`\\n` 等指令层转义
- 文件开头的块注释承载注册元数据：

```hpl
/*
用途说明。

Event:
  ServerChatEvent
*/
```

| 目录 | 生成内容 | 名字来源 |
|---|---|---|
| `01_init/` | 初始化函数，导入时自动调用 | 路径 |
| `02_events/` | `systemevent listen` | 文件名，去掉 `NN_` 前缀 |
| `03_functions/` | `customfunction add` | 路径 |
| `04_forms/` | `customform` 系列 | 路径；表单不支持 `Name:` |

元数据键：

| 键 | 适用 | 说明 |
|---|---|---|
| `Type:` | `04_forms/` | `long` / `modal` / `popup` |
| `Event:` | `02_events/` | MC 事件名（须在 `EVENTS/` 或 `05_events.md` 中） |
| `Name:` | 初始化 / 事件 / 函数 | 可选，覆盖路径名 |

表单注册名恒等于 `04_forms/` 下的相对路径，例如 `04_forms/admin/panel.hpl` → `admin/panel`。

完整字段与表单 DSL 说明见 [FRAMEWORK_FIELDS.md](FRAMEWORK_FIELDS.md)。

## 最小写法

### 函数

`03_functions/example/hello.hpl` → `example/hello`

```hpl
playerId = {func, command.get_executor()}
name = {func, object.deref({func, entity.GetName(playerId)})}
cmd = 'tellraw @s {"rawtext":[{"text":"§aHello, ' + name + '!"}]}'
_ = {func, world.SetCommand(cmd, playerId)}
return True
```

### 事件

`02_events/chat.hpl` → 侦听器 `chat`

```hpl
/*
Event:
  ServerChatEvent
*/

playerId = {func, maps.get(args, 'playerId')}
_ = {func, maps.set(args, 'cancel', True)}
return True
```

### 表单

`04_forms/root.hpl` → `root`

```hpl
/*
Type:
  long
*/

Content:
  return '欢迎'

Button:
  Text:
    return '开始'
  OnSelect:
    _ = {func, function.call('some/action')}

OnSubmit:
  return True

OnError:
  _ = {func, function.call('util/showError', error)}
```

完整表单能力见 [LANGUAGE/03_engine_contract.md](LANGUAGE/03_engine_contract.md) 和 `04_forms/modal.hpl`。

## 构建

```bash
uv run achi build          # 构建并检查
uv run achi check          # 只检查

uv run achi build --no-check-func-refs
uv run achi build --no-check-form-refs
uv run achi build --no-check-syntax
uv run achi build --no-check-api
uv run achi build --no-check-types
```

产物：

- `install.mcfunction`：注册全部函数、事件和表单
- `uninstall.mcfunction`：按 `.data/registry.json` 清理历史注册项

构建顺序固定为 init → 事件 → 函数 → 表单 → init 调用。`install.mcfunction` 与 `uninstall.mcfunction` 由 `tests/golden/` 的黄金产物逐字节锁定；改名 Achi 时已同步重新生成基线。

## 静态检查

检查按组执行，任意一组失败都会中止构建：

| 组 | 检查内容 | 关闭参数 |
|---|---|---|
| 元数据与命名 | `Type:` / `Event:` / `Name:` 完整性、事件名是否存在、重名 | — |
| 表单文档 | 缩进结构、元素属性、`{ref}` 索引与类型 | — |
| 函数引用 | `function.call('...')` 目标是否存在 | `--no-check-func-refs` |
| 表单引用 | `customform show` 引用的表单是否存在 | `--no-check-form-refs` |
| HPL 语法 | 语句分隔、`if/fi`、`for/rof`、裸 `return`、多值返回、链式比较、`continue/break` 位置 | `--no-check-syntax` |
| API 调用 | `{func, ...}` 接口是否存在、参数个数是否正确 | `--no-check-api` |
| 类型 | 实参类型、运算类型、属性返回类型、`{ref}` 使用上下文、变量先赋值后使用 | `--no-check-types` |

几条实现约定：

- **接口目录来自文档**：`src/achi/api.py` 直接解析 `LANGUAGE/04a–04c` 的签名表；签名表即穷举，未列出的接口视为不存在。文档更新后检查自动跟随。
- **类型检查是保守的**：`Any` / `Raw` / 结构别名 / 未知值一律放行，只报告两侧都具体且确定不兼容的情况，避免误伤运行期动态值。
- **`{ref}` 索引语义**：模态表单按元素顺序（含分割线）；长表单只计按钮；信息表单为 `0` / `1` / `-1`；取消回调为 `0` / `1` / `2` / `-1`。
- 诊断格式为 `文件(行,列): error: 消息`，可直接被 `.vscode/tasks.json` 的 problem matcher 解析。

## 测试与回归

```bash
uv run achi test
```

测试使用标准库 `unittest`，不新增依赖：

- `tests/golden/`：重构前的 `install.mcfunction`、`uninstall.mcfunction` 与注册清单
- `test_build.py`：用固定编译次序/时间戳重放构建，逐字节比对黄金产物
- `test_text.py` / `test_source.py` / `test_forms.py`：解析与生成的边界行为
- `test_lang.py` / `test_checks.py`：语法、API、类型与表单上下文检查
- `test_api.py`：断言 `LANGUAGE/` 的每一行签名都能被解析

黄金产物只在**有意改变生成结果**时重新生成，并在提交说明里写明差异。

## 框架自带

| 内容 | 作用 |
|---|---|
| `01_init/main.hpl` | 建世界级数据根、发送安装提示、打开示例表单 |
| `02_events/00_tick_driver.hpl` | 推进共享时钟 `tick_count` |
| `02_events/autosave.hpl` | 定期 `SaveExtraData` |
| `02_events/log_sender.hpl` | 限频发送日志队列 |
| `03_functions/util/` | `escapeCmd` / `showError` / `whenExecutable` / `logEnqueue` |
| `03_functions/example/` | 最小函数与完整示例 |
| `04_forms/` | 长表单与模态表单示例 |

## 框架实现（Python）

实现位于 `src/achi/`，包根即 `achi`，模块按职责划分：

| 模块 | 职责 |
|---|---|
| `paths.py` / `source.py` | 项目定位、文件头解析 |
| `build/` | 构建清单、五步管线、注册清单与卸载脚本 |
| `text.py` | 字符串/注释扫描、遮蔽、指令层转义、压缩 |
| `forms/` | 表单 DSL：解析 → 校验 → 指令生成 |
| `lang/` | HPL 词法/语法分析、AST、类型系统与推断 |
| `api.py` / `events.py` | 从文档生成接口目录与事件目录 |
| `checks/` | 七组静态检查与诊断汇总 |
| `cli/` | console script `achi` 的参数解析与子命令分发 |

构建与检查都只依赖标准库；对外入口是根目录 `pyproject.toml` 注册的 console script `achi`（`achi.cli.main:main`），`setuptools` 按 `src` 布局自动发现包。

`pyproject.toml` 内含 `[tool.pyright]` 配置：使用 Pylance / pyright 时按 Python 3.11 检查 `src/` 与 `tests/`（不纳入构建运行依赖）。

## 文档入口

| 需要… | 看这里 |
|---|---|
| HPL 语法与陷阱 | [LANGUAGE/01_hpl_core.md](LANGUAGE/01_hpl_core.md) |
| 句柄系统 | [LANGUAGE/02_handle_system.md](LANGUAGE/02_handle_system.md) |
| 引擎契约与表单流水线 | [LANGUAGE/03_engine_contract.md](LANGUAGE/03_engine_contract.md) |
| Python API | [LANGUAGE/04a_python_api.md](LANGUAGE/04a_python_api.md) |
| ModSDK API | [LANGUAGE/04b_modsdk_api.md](LANGUAGE/04b_modsdk_api.md) |
| Internal API | [LANGUAGE/04c_internal_api.md](LANGUAGE/04c_internal_api.md) |
| 事件签名与陷阱 | [LANGUAGE/05_events.md](LANGUAGE/05_events.md) |
| 服务端事件全量索引 | [EVENTS/事件索引表.md](EVENTS/事件索引表.md) |
| 常用模式 | [LANGUAGE/06_常用模式.md](LANGUAGE/06_常用模式.md) |
| 框架字段与表单 DSL | [FRAMEWORK_FIELDS.md](FRAMEWORK_FIELDS.md) |
| 写码自检清单 | [LANGUAGE/07_审查清单.md](LANGUAGE/07_审查清单.md) |

AI 协作约束见 [CLAUDE.md](CLAUDE.md)。
