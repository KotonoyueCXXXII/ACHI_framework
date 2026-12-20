# Achi

Achi 是 HPL 的构建与检查工具。HPL 是网易版 Minecraft 的 form_script 脚本语言；写 `.hpl`，`achi build` 把它们变成一个可导入游戏的 `install.mcfunction`。

## 快速开始

需要 Python ≥ 3.11 和 [uv](https://docs.astral.sh/uv/)。

```bash
uv sync
uv run achi check   # 静态检查
uv run achi build   # 检查并生成 install.mcfunction、uninstall.mcfunction
uv run achi test    # 运行本仓库测试
```

VSCode 里按 `Ctrl+Shift+B` 即可构建；诊断格式为 `文件(行,列): error: 消息`。

`install.mcfunction` 导入服务器执行即可安装；`uninstall.mcfunction` 按 `.data/registry.json` 卸载上次注册的内容。

在 NEMC 里导入：先在存档中安装“自定义菜单”模组（否则 `customfunction` 等指令无法执行），再安装“超级指令扩展”模组（模组码 `7090059`）。装好后执行 `/openui cmdbatch`，在弹出界面下方的输入栏填入 `install.mcfunction` 在电脑上的路径，点击路径执行。

## 写 HPL

一个 `.hpl` 文件就是一个注册项：

| 目录 | 注册为 | 名字来源 |
|---|---|---|
| `01_init/` | 初始化函数，导入时执行 | 路径 |
| `02_events/` | `systemevent listen` | 文件名（去掉 `NN_` 前缀） |
| `03_functions/` | `customfunction add` | 路径，如 `utils/showError` |
| `04_forms/` | 表单 | 路径；表单不支持 `Name:` |

普通函数按 `模块/动作` 命名。周期函数由全局调度器按函数名调度，注册名必须写成 `sched/<period>/<phase>/<action>`。

源文件只写 HPL，`achi build` 负责指令层转义和压缩，不要手写 `\"`、`\n` 之类的转义。注册元数据写在文件开头的块注释里：

```hpl
/*
Event:
  ServerChatEvent
*/
```

| 键 | 用于 | 值 |
|---|---|---|
| `Type:` | `04_forms/` | `long` / `modal` / `popup` |
| `Event:` | `02_events/` | 事件名，须存在于 `LANGUAGE/EVENTS/` |
| `Name:` | 初始化 / 事件 / 函数 | 可选，覆盖路径名 |

完整字段和表单 DSL 见 [FRAMEWORK_FIELDS.md](FRAMEWORK_FIELDS.md)。示例见 `03_functions/example/` 和 `04_forms/`。

## 检查

`achi check` 做七组检查：元数据与命名、表单文档、函数引用、表单引用、HPL 语法、API 调用、类型。任一组失败，`build` 会在写出 `install.mcfunction` 前中止。检查可以单项关闭，例如 `achi build --no-check-types`，参数见 `achi build --help`。

接口目录直接取自 `LANGUAGE/04a`–`04c` 的签名表：签名表即接口清单。

## 框架自带

- `02_events/scheduler.hpl`：全局周期函数调度器。自动发现 `sched/<period>/<phase>/<action>` 形式的函数，按 `tick % period == phase` 调用。
- `03_functions/sched/5/2/flush.hpl`：日志队列出队。`03_functions/sched/600/0/autosave.hpl`：定期把世界级数据落盘。
- `03_functions/utils/`：`escapeCmd`、`showError`、`onCancel`、`onCancelCmd`、`enqueue`、`await_player`。
- `01_init/main.hpl`：初始化。`03_functions/example/`、`04_forms/`：示例函数与示例表单。`04_forms/ERROR_REPORT.hpl`：错误报告模板。

## 文档

- [LANGUAGE/00_agent.md](LANGUAGE/00_agent.md)：文件地图与术语
- 语言：[01_hpl.md](LANGUAGE/01_hpl.md) · [02_hvm.md](LANGUAGE/02_hvm.md) · [03_mod.md](LANGUAGE/03_mod.md)
- API：[04_conventions.md](LANGUAGE/04_conventions.md) · [04a](LANGUAGE/04a_python_api.md) · [04b](LANGUAGE/04b_modsdk_api.md) · [04c](LANGUAGE/04c_internal_api.md)
- 实战：[05a 基础](LANGUAGE/05a_basics.md) · [05b 表单](LANGUAGE/05b_forms.md) · [05c 调度与异步](LANGUAGE/05c_scheduling.md) · [05d API 专题](LANGUAGE/05d_api.md)
- [LANGUAGE/EVENTS/目录.md](LANGUAGE/EVENTS/目录.md)：服务端事件
- [FRAMEWORK_FIELDS.md](FRAMEWORK_FIELDS.md)：文件头、表单 DSL、注释约定

源码在 `src/achi/`，测试在 `tests/`，构建状态与临时文件在 `.data/`。AI 协作约定见 [CLAUDE.md](CLAUDE.md)。
