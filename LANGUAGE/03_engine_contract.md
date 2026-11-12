# 03 — 引擎契约层

> 引擎契约，完整展示了 form_script 向 ModSDK 注册的自定义指令，并区分 HPL 代码在不同回调场景下的运行环境差异。

---

## 1. 触发源

所有 HPL 代码都以回调函数的形式存在。form_script 支持对多种触发源的注册：

| 触发源 | 触发时机 | 回调参数 | 主要指令 |
|--------|---------|---------|---------|
| 表单渲染 | 向玩家展示表单时 | 无 | `customform add` `edit*form` `edit*` |
| 表单响应 | 玩家提交/关闭表单时 | 可通过 `{ref, type, index}` 读取交互结果 | `customform onsubmit` `customform oncancel` |
| 系统事件 | 引擎事件触发时 | `args`（指向 Map 的句柄，事件参数字典） | `systemevent listen` |
| 函数调用 | 调用 HPL 自定义函数时 | `args`（指向 Tuple 的句柄，调用参数列表） | `customfunction add` |
| 错误回调 | 主回调执行异常时 | `error`（Str 字符串，异常信息文本）； `args`（指向 Map 的句柄，事件回调独有） | `onsubmit`/`oncancel`/`listen` 的 `[onErrorCode: string]` |

---

## 2. 命令上下文

**命令上下文**即代码执行时所处的环境——谁在执行、在什么位置、哪个维度、朝向何方。命令上下文为空时，`{command}`、`{selector}`、`{score}` 三个内建表达式直接抛异常。上下文对标 `/execute` 命令模型，由四个分量构成：

| 分量 | 接口 | 影响的内建表达式 |
|------|------|------------|
| **执行者** | `get/set_executor` | 三者全部——该实体将作为目标选择器的种子实体 |
| **执行位置** | `get/set_position` | `{command}` 中 `~ ~ ~` 的基准坐标 |
| **执行维度** | `get/set_dimension` | `{command}` 执行的维度空间 |
| **执行朝向** | 无直接接口 | `{command}` 中 `^ ^ ^` 的基准朝向 |

命令上下文在不同触发源下的建立方式：

- **系统事件** — 初始为空，必须手动 `set_executor` 等建立
- **函数调用** — 继承调用方的四分量，透传无需再设
- **表单渲染** — `show` 指令的 `executor` / `position` 参数决定
- **表单响应** — `show` 指令的 `player` 参数决定
- **错误回调** — 继承出错代码中断处的命令上下文

---

## 3. 指令参数与转义

**参数标注**：`<name: type>` 为必填参数，`[name: type]` 为可选参数，`{name}` 为文档级展开槽，`a|b` 为枚举取值。命令层类型使用 `string`、`int`、`target`、`x y z`；`{type}` 展开为 `long` / `popup` / `modal`。

**字符串参数**：类型为 `string` 的参数在实际键入时尽量用双引号包裹，避免空格、换行、斜杠等特殊字符影响引擎对参数的解析。纯数字字符串参数在不包双引号时，也会解析失败。

**代码参数**：所有 HPL 代码参数（如 `<propCode: string>`、`<onSubmitCode: string>`、`[onErrorCode: string]`、`<eventCode: string>`、`<functionCode: string>`）都是 **HPL 代码**，不是函数名或变量引用；键入时按上述规则使用双引号包裹。

**代码转义**：HPL 代码作为 MC 指令的字符串参数时，代码内部还可能包含字符串字面量；前者受 "..." 边界约束，后者受 '...' 边界约束。书写时由内向外逐层转义，最终得到可直接键入的指令文本。

| 边界 | 上下文 | 重写规则（按顺序执行） |
|---|---|---|
| HPL 字面量边界 | `'...'` | `\ → \\`，`' → \'`，LF → `\n` |
| MC 指令参数边界 | `"..."` | `\ → \\`，`" → \"` |

> 每个边界先处理反斜杠，再处理该层的定界符——每个边界都作用于内层边界的完整结果。

**书写方向**（由内向外）：

```text
字符串值
  → [HPL 字面量边界] → 进入 HPL 代码
  → [MC 指令参数边界] → 进入 指令参数文本
```

| 目标内容 | HPL 字面量边界后 | 再过 MC 指令参数边界后 |
|---|---|---|
| `"` | `"` | `\"` |
| `'` | `\'` | `\\'` |
| `\` | `\\` | `\\\\` |
| LF | `\n` | `\\n` |

**读取方向**：按照解析顺序反向剥离——MC 解析器先，form_script 解析器后。

---

## 4. 表单构建流水线

**标准构建顺序**（1→8）：

1. `customform add <name: string> <formType: long|popup|modal>`
2. `edit{type}form <formName: string> {prop} <propCode: string>`
3. `edit{type}form <formName: string> append <elementType: button|label|header|divider|input|toggle|dropdown|slider|stepslider>`
4. `edit{element} <formName: string> <index: int> {prop} <propCode: string>`
5. `customform onsubmit <formName: string> <onSubmitCode: string> [onErrorCode: string]`
6. `customform oncancel <formName: string> <onCancelCode: string> [onErrorCode: string]`
7. `customform save <formName: string>`
8. `customform show <executor: target> <position: x y z> <player: target> <formName: string>`

`<propCode: string>` 是一段在表单渲染时执行的 HPL 代码。其返回值决定对应元素属性的最终取值，并须符合该属性的类型要求。如果某条属性未通过 edit 指令设定，form_script 使用内置的默认返回表达式（如 return ''、return False）。

---

### 4.1 创建表单

```
customform add <formName: string> <formType: long|popup|modal>
customform remove <formName: string>
```

| type | 术语 | 定义 |
|------|------|------|
| `long` | 长表单 | 可滚动的条目元素列表。条目元素可以是按钮或纯文本。玩家点击任意按钮后立即关闭并提交 |
| `popup` | 信息表单 | 带一段说明文字的二选一弹窗。只有顶层元素（title、content、button1、button2），无条目元素。玩家点击按钮后立即关闭并提交 |
| `modal` | 模态表单 | 顶层为 title 与固定提交按钮；条目元素可包含输入框、开关、下拉框、滑块等。玩家填完条目后点击提交关闭 |

> `remove` 同时从内存和持久化存储中删除。同名表单重复 `add` 会抛异常——重新注册须先 `customform remove` 再 `add`。

---

### 4.2 设定顶层元素的属性

```
# 表单标题，默认 return ''
edit{type}form <formName: string> title <propCode: string>
# 表单正文，默认 return ''
edit{type}form <formName: string> content <propCode: string>
# 确定按钮文本，默认 return ''
editpopupform <formName: string> button1 <propCode: string>
# 取消按钮文本，默认 return ''
editpopupform <formName: string> button2 <propCode: string>
```

**顶层元素**：由表单框架按表单类型提供的固定元素，如 `title`、`content`、`button1`、`button2`，以及 modal 表单底部的提交按钮。不可增删；除提交按钮外，每个顶层元素只有一个可编辑属性。

| 顶层元素 | 术语 | 适用 | 可编辑属性 |
|----------|------|------|------------|
| `title` | 标题 | 全部 | `title` |
| `content` | 正文 | long, popup | `content` |
| `button1` | 按钮1（确定） | popup | `button1` |
| `button2` | 按钮2（取消） | popup | `button2` |
| 提交按钮 | 提交 | modal | 固定显示 "提交"，不可编辑 |

> ⚠️ **modal 表单没有 `content`、`button1`、`button2`**。`editmodalform ... content` / `editmodalform ... button1` 均无效。modal 的可编辑顶层元素只有 `title`；底部恒有一个显示为 "提交" 的按钮，它也是顶层元素，但没有可编辑属性。

---

### 4.3 添加条目元素

```
edit{type}form <formName: string> append <elementType: button|label|header|divider|input|toggle|dropdown|slider|stepslider>
edit{type}form <formName: string> insert <index: int> <elementType: button|label|header|divider|input|toggle|dropdown|slider|stepslider>
edit{type}form <formName: string> list
edit{type}form <formName: string> pop <side: left|right>
edit{type}form <formName: string> sub <action: keep|discard> <startIndex: int> <endIndex: int>
```

**条目元素**：通过 `append` / `insert` 加入、按索引管理的元素，如 button、label、header、input、toggle 等。条目元素支持增删改查；popup 无条目元素。

**各类表单的元素支持情况**：

| 表单 | element 值 | 创建的条目元素 | 后续编辑指令 |
|------|--------|----------|------------|
| long | `button` | 按钮 | `editbutton` |
| long + modal | `label` | 普通文本 | `editlabel` |
| long + modal | `header` | 大字文本 | `editlabel` |
| long + modal | `divider` | 分割线 | — |
| modal | `input` | 输入框 | `editinput` |
| modal | `toggle` | 开关 | `edittoggle` |
| modal | `dropdown` | 下拉框 | `editdropdown` |
| modal | `slider` | 隐式步进滑块 | `editslider` |
| modal | `stepslider` | 显式步进滑块 | `editstepslider` |

---

### 4.4 设定条目元素的属性

```
edit{element} <formName: string> <index: int> {prop} <propCode: string>
```

| 条目元素 | 属性 |
|------|----------------|
| button | `text` `icon` |
| label / header | `label` `header` |
| input | `text` `default` `placeholder` `tooltip` |
| toggle | `text` `default` `tooltip` |
| dropdown | `text` `default` `tooltip` `options` |
| slider | `text` `default` `min` `max` `step` `tooltip` |
| stepslider | `text` `default` `tooltip` `steps` |

#### button

```
# 按钮上显示的文字，默认 return ''
editbutton <formName: string> <index: int> text <propCode: string>
# 按钮旁的图标材质路径，默认 return ''（无图标）
editbutton <formName: string> <index: int> icon [propCode: string]
```

#### label 普通文本 / header 大字文本

两种条目元素共用 `editlabel` 命令名，通过第三参数 `label` / `header` 区分。该参数须与目标索引上的条目元素类型一致：label 条目元素以 `label` 编辑，header 条目元素以 `header` 编辑，混用报错。

```
# 普通文本内容，默认 return ''
editlabel <formName: string> <index: int> label <propCode: string>
# 大字标题内容，默认 return ''
editlabel <formName: string> <index: int> header <propCode: string>
```

#### input 输入框

```
# 输入框左侧标签，默认 return ''
editinput <formName: string> <index: int> text <propCode: string>
# 预填的默认内容，默认 return ''
editinput <formName: string> <index: int> default <propCode: string>
# 空白时的占位提示，默认 return ''
editinput <formName: string> <index: int> placeholder <propCode: string>
# 悬停时显示的提示文字，默认 return ''
editinput <formName: string> <index: int> tooltip [propCode: string]
```

#### toggle 开关

```
# 开关右侧标签，默认 return ''
edittoggle <formName: string> <index: int> text <propCode: string>
# 初始状态，默认 return False
edittoggle <formName: string> <index: int> default <propCode: string>
# 悬停提示，默认 return ''
edittoggle <formName: string> <index: int> tooltip [propCode: string]
```

#### dropdown 下拉框

```
# 下拉框标签，默认 return ''
editdropdown <formName: string> <index: int> text <propCode: string>
# 默认选中选项的索引，默认 return 0
editdropdown <formName: string> <index: int> default <propCode: string>
# 悬停提示，默认 return ''
editdropdown <formName: string> <index: int> tooltip [propCode: string]
```

options 选项（每个子项分配独立索引，默认空列表）：
```
editdropdown <formName: string> <index: int> append <optionCode: string>
editdropdown <formName: string> <index: int> insert <optionIndex: int> <optionCode: string>
editdropdown <formName: string> <index: int> list
editdropdown <formName: string> <index: int> pop <side: left|right>
editdropdown <formName: string> <index: int> sub <action: keep|discard> <startIndex: int> <endIndex: int>
```

#### slider 隐式步进滑块

```
# 滑块标签，默认 return ''
editslider <formName: string> <index: int> text <propCode: string>
# 滑块的初始刻度值，默认 return 0.0
editslider <formName: string> <index: int> default <propCode: string>
# 最小值，默认 return 0.0
editslider <formName: string> <index: int> min <propCode: string>
# 最大值，默认 return 1.0
editslider <formName: string> <index: int> max <propCode: string>
# 步进间隔，默认 return 1.0
editslider <formName: string> <index: int> step <propCode: string>
# 悬停提示，默认 return ''
editslider <formName: string> <index: int> tooltip [propCode: string]
```

#### stepslider 显式步进滑块

```
# 步进滑块标签，默认 return ''
editstepslider <formName: string> <index: int> text <propCode: string>
# 默认选中步进项的索引，默认 return 0
editstepslider <formName: string> <index: int> default <propCode: string>
# 悬停提示，默认 return ''
editstepslider <formName: string> <index: int> tooltip [propCode: string]
```

steps 步进项（每个子项分配独立索引，默认空列表）：
```
editstepslider <formName: string> <index: int> append <stepCode: string>
editstepslider <formName: string> <index: int> insert <stepIndex: int> <stepCode: string>
editstepslider <formName: string> <index: int> list
editstepslider <formName: string> <index: int> pop <side: left|right>
editstepslider <formName: string> <index: int> sub <action: keep|discard> <startIndex: int> <endIndex: int>
```

---

### 4.5 设置表单的回调

#### 注册回调

```
customform onsubmit <formName: string> <onSubmitCode: string> [onErrorCode: string]
customform oncancel <formName: string> <onCancelCode: string> [onErrorCode: string]
```

| 回调代码 | 触发时机 |
|------|---------|
| `<onSubmitCode: string>` | 玩家提交表单时 |
| `<onCancelCode: string>` | 表单关闭时 |
| `[onErrorCode: string]` | 回调代码执行出错时 |

回调代码抛异常时自动执行 `onErrorCode`，并注入 `error`（Str）变量。

#### 读取表单响应

在 onsubmit/oncancel/onerror 回调中，可用 `{ref}` 获取表单交互结果。

三种表单的交互模式决定了 ref 的用法不同：

- **长表单 / 信息表单**：点击按钮后表单立即提交，回调只需知道点击了哪个按钮。
- **模态表单**：用户可依次操作所有可交互条目元素，最后再点击提交按钮。回调中为每个可交互条目元素各写一条 ref，按条目索引取出全部结果。

| 上下文 | 语法 | 参数与返回 |
|--------|------|------|
| 模态表单 onsubmit | `{ref, <type>, <entryIndex>}` | `<type>` 填返回的数据类型，`<entryIndex>` 填**条目元素索引**，返回用户输入的值。 |
| 长表单 onsubmit | `{ref, bool, <buttonIndex>}` | `<buttonIndex>` 填**按钮索引**，返回指示是否点击了该按钮的布尔值。（`<buttonIndex>` 仅计 `button`，跳过 `label`/`header`/`divider`） |
| 长表单 onsubmit | `{ref, int, -1}` | 返回直接 Int 值：被点击按钮的索引 |
| 信息表单 onsubmit | `{ref, bool, -1}` | 返回直接 Bool 值：`True`=`button1`（确定），`False`=`button2`（取消） |
| 信息表单 onsubmit | `{ref, bool, 1}` | 返回是否点击 `button1`（确定） |
| 信息表单 onsubmit | `{ref, bool, 0}` | 返回是否点击 `button2`（取消） |
| oncancel | `{ref, int, -1}` | 返回直接 Int 值：`0`=手动关闭, `1`=玩家正忙, `2`=退出游戏 |
| oncancel | `{ref, bool, 0}` | 返回是否手动关闭 |
| oncancel | `{ref, bool, 1}` | 返回是否因正忙而关闭 |
| oncancel | `{ref, bool, 2}` | 返回是否因退出游戏而关闭 |

**模态表单** `ref` 中 `<type>` 取决于目标条目元素：

| 条目元素 | type | 返回值 |
|------|------|--------|
| label, header, divider | — | 不可获取（无用户输入） |
| input | `str` | 用户输入内容 |
| toggle | `bool` | `True` = 开, `False` = 关 |
| dropdown | `int` | 选中选项的索引 |
| slider | `float` | 滑块当前刻度值 |
| stepslider | `int` | 选中步进项的索引 |

---

### 4.6 保存与展示

```
customform save <formName: string>
customform show <executor: target> <position: x y z> <player: target> <formName: string>
customform style <player: target> [style: speed_40|speed_35|speed_30|speed_25|speed_20|speed_15|speed_10|speed_05|speed_00]
customform close <player: target>
```

#### show

向玩家展示表单

| 参数 | 语义 |
|------|------|
| `<executor: target>` | 发起指令的执行者 |
| `<position: x y z>` | 发起指令的坐标 |
| `<player: target>` | 被展示的玩家 |
| `<formName: string>` | 表单名 |

**表单的展示条件**

| 层级 | 就绪条件 | 未就绪时的表现 | 处理方式 |
|------|----------|----------------|----------|
| 服务端实体 | `<player: target>` 已加载且可被选择器选中 | `show` 指令报错 | 先等待实体就绪（延迟或轮询） |
| 客户端 UI | UI 已加载且未被占用 | `show` 成功，但立即触发 `oncancel=1` | 延迟后重开表单 |

两层相互独立：服务端能选中玩家，不代表客户端已经可以显示表单。

#### 其他子命令

| 子命令 | 效果 |
|--------|------|
| `save` | 序列化写入持久存储，重启后自动加载 |
| `style` | 弹出动画速度（默认 `speed_25`，范围 `speed_00`~`speed_40`），玩家重进游戏失效 |
| `close` | 强制关闭玩家当前所有表单 |

---

## 5. 系统事件

```
systemevent listen <eventName: string> <funcName: string> <eventCode: string> [onErrorCode: string]
systemevent destroy <funcName: string>
systemevent list [eventName: string]
systemevent query <funcName: string>
```

> 完整事件列表及参数签名 → `LANGUAGE/EVENTS/`；行为注解与参数陷阱内嵌在对应事件条目中。

### 事件模型

ModSDK 将引擎事件分为两类：

| 分类 | 触发位置 | HPL 可用性 |
|------|---------|:--:|
| **服务端事件**（`Server*Event`） | 服务端逻辑线程 | ✅ 全部可用 |
| **客户端事件**（`Client*Event`） | 玩家本地客户端 | ❌ form_script 不注册客户端侦听器 |

**可取消事件**：部分事件通过设置 `args` 中的特定字段可阻止原行为生效。最常见的是设置 `cancel=True`，部分事件使用 `ret`、`damage=0` 等其他字段。具体事件的可取消性及取消方式，查 ModSDK 事件文档中对应事件的条目。

### listen

向引擎注册事件侦听器。侦听器实质上是一个具名回调函数，引擎在事件触发时调用它。

| 参数 | 说明 |
|------|------|
| `<eventName: string>` | 引擎事件标识符。如 `ServerChatEvent`、`AddServerPlayerEvent` 等 |
| `<funcName: string>` | 侦听器唯一标识名。用于后续 `query` / `destroy` |
| `<eventCode: string>` | 事件处理代码。引擎通过 `args` 变量（指向 Map 的句柄）注入事件参数字典 |
| `[onErrorCode: string]` | 异常降级代码。注入 `error`（Str）和 `args`（指向 Map 的句柄） |

**`args` 变量**是事件参数字典（指向 Map 的句柄），其键名和含义取决于具体事件类型。

**执行规则**：

- 同一事件可注册多个侦听器，但**执行顺序不保证**
- 所有侦听器共享同一个 `args`；任一侦听器修改后，其余侦听器会观察到该修改
- 若某个侦听器取消了该事件，剩余尚未执行的侦听器不再执行（form_script 检测到取消后 `break` 退出循环）
- 每个侦听器的 `eventCode` 抛异常时，自动执行其 `onErrorCode`；`onErrorCode` 抛异常则静默跳过
- 同名侦听器重复 `listen` 会抛异常——更新侦听器须先 `systemevent destroy` 再 `listen`

### 其他子命令

| 子命令 | 效果 |
|--------|------|
| `destroy` | 移除指定侦听器 |
| `list` | 列出指定事件下的所有侦听器名。无参数时列出所有已侦听事件及各自的侦听器列表 |
| `query` | 查询指定侦听器绑定在哪个事件上 |

---

## 6. 自定义函数

```
customfunction add <name: string> <functionCode: string>
customfunction call <executor: target> <position: x y z> <name: string>
customfunction list [name: string]
customfunction remove <name: string>
```

### add

注册一段 HPL 代码为具名函数。同名函数重复 `add` 会抛异常——更新函数须先 `customfunction remove` 再 `add`

> 除非必要，否则不使用运行时注册（`function.register`，04c）——注册一律走本指令。

### call

**指令调用**

| 参数 | 说明 |
|------|------|
| `<executor: target>` | 命令执行者，必须是唯一匹配一个实体的选择器 |
| `<position: x y z>` | 命令执行点；通常用 `~ ~ ~` 继承当前位置 |
| `<name: string>` | 已注册的自定义函数名 |

指令调用只能提供命令执行上下文，不能传递函数参数，也不会注入 `args`。

**接口调用**

| 接口 | 描述 | 是否支持传参 |
|------|------|------|
| `function.call` | 调用自定义函数 | 是 |
| `function.try` | 调用自定义函数（安全） | 是 |
| `utils.async_run_func` | 调用自定义函数（异步） | 是 |

**`args` 变量**是调用参数列表（指向 Tuple 的句柄），其元素取决于调用方传入的实参。

> 走接口调用时，如果不传参数，同样不会注入 `args`

### 其他子命令

| 子命令 | 效果 |
|--------|------|
| `list` | 检查指定名称的函数是否存在；省略 `name` 时列出所有已注册函数名 |
| `remove` | 注销函数 |

---

## 7. 调试工具

### 7.1 编译缓存

```
compilecache compile <code: string>
compilecache query
compilecache set [size: int]
```

HPL 源码执行前需要解析并编译为字节码。编译缓存保存编译产物，后续执行同一段代码时可跳过解析与编译。缓存容量有限，默认最大容量为 2048。

| 子命令 | 效果 |
|--------|------|
| `compile` | 解析并编译一段 HPL 代码，将产物写入缓存；form_script 会自动编译，一般不需要手动使用 |
| `query` | 查询当前缓存条目数与最大容量；输出会显示已用条目数与最大容量 |
| `set` | 调整最大容量；省略 `size` 时恢复默认值 2048 |

> 除非有明确需要，不要手动调整容量。容量过小会降低缓存命中与执行效率，过大则增加服务器内存占用。

### 7.2 命令方块输出

`commandblockoutput <commandBlockPosition: x y z>` —— 读取目标命令方块的 `LastOutput` NBT 并以长表单展示，该指令可以查看由命令方块执行的指令的完整报错。目标坐标须为命令方块实体。

### 7.3 debug

在 HPL 代码中通过 `{func, debug.xxx(...)}` 调用。完整签名见 04c_internal_api.md。
