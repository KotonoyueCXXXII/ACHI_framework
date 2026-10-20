# 03 — 引擎契约层

> 本层讲 HPL 与 MC/网易引擎的契约：触发源注册、表单构建、回调注入、命令面，以及 ModSDK / Internal API 的未命中约定。
> 不可从任何宿主推断，纯约定式。

---

## 1. 触发源

所有代码本质上是注册到某个触发源上的**回调**。HPL 代码通过**指令**注册。

| 触发源 | 触发时机 | 回调参数 | 主要指令 |
|--------|---------|---------|---------|
| 表单渲染 | 执行 `customform show` 时 | 无——代码返回值填入表单 | `customform add` `edit*form` `edit*` |
| 表单响应 | 玩家提交/关闭表单时 | 通过 `{ref, type, index}` 读取交互结果 | `customform onsubmit` `customform oncancel` |
| 系统事件 | 引擎事件触发时 | `args`（map 句柄，事件参数字典） | `systemevent listen` |
| 函数调用 | `function.call` 时 | `args`（tuple 句柄，调用参数列表） | `customfunction add` |
| 错误回调 | 主回调执行异常时 | `error`（Str）；事件额外注入 `args` | `onsubmit`/`oncancel`/`listen` 的 `<onerror>` |

---

## 2. 命令上下文

**命令上下文**即代码执行时所处的环境——谁在执行、在什么位置、哪个维度、朝向何方。命令上下文为空时，`{command}`、`{selector}`、`{score}` 三个内建表达式无法调用引擎 API，直接抛异常。上下文对标 `/execute` 命令模型，由四个分量构成：

| 分量 | 接口 | 影响的内建表达式 |
|------|------|------------|
| **执行者** | `get/set_executor` | 三者全部——作为引擎 API 的参考实体。`{selector}` 中所有选择器（含 `@a`、`@p`、`@r`）都以此实体为参考解析；`{score}` 中 `*` 通配符内部替换为 `@s` 后依赖此实体；`{command}` 中 `@s` 指向此实体 |
| **执行位置** | `get/set_position` | `{command}` 中 `~ ~ ~` 的基准坐标 |
| **执行维度** | `get/set_dimension` | `{command}` 执行的维度空间 |
| **执行朝向** | 无直接接口 | `{command}` 中 `^ ^ ^` 的基准朝向 |

命令上下文在不同触发源下的建立方式：

- **系统事件** — 初始为空，必须手动 `set_executor` 等建立
- **函数调用** — 继承调用方的四分量，透传无需再设
- **表单渲染** — `show` 指令的 `executor` / `position` 参数决定
- **表单响应** — 以提交者自身为执行者
- **错误回调** — 继承出错代码的命令上下文

---

## 3. 字符串边界与转义

HPL 文本可能穿过两层字符串解析。每层是一个边界；每穿过一次，就按该边界的规则重写整段内容。

| 边界 | 上下文 | 重写规则（按顺序执行） |
|---|---|---|
| HPL 字面量边界 | `'...'` | `\ → \\`，`' → \'`，LF → `\n` |
| MC 指令参数边界 | `"..."` | `\ → \\`，`" → \"` |

**书写方向**（由内向外）

```text
字符串值
  → [HPL 字面量边界] → HPL 代码
  → [MC 指令参数边界] → 指令参数文本
```

从当前形态出发，走到目标形态为止：运行时字符串值从第 1 步开始；已有 HPL 代码从第 2 步开始。

**读取方向**：反向剥离；MC 解析器先，HPL 解析器后。

**最小推导表**

| 目标内容 | HPL 字面量边界后 | 再过 MC 指令参数边界后 |
|---|---|---|
| `"` | `"` | `\"` |
| `'` | `\'` | `\\'` |
| `\` | `\\` | `\\\\` |
| LF | `\n` | `\\n` |

**不变量**

- 每个边界先处理反斜杠，再处理该层的定界符。
- 已重写内容不得手工调整；外层边界直接作用于完整内层结果。
- 嵌套第 N 层时，对完整结果再应用一次对应外层的重写规则。
- 变量拼接时，固定片段保持原样；每个动态值先按它的目标上下文单独编码，再拼入。
- 拼接后的整串若还要跨外层边界，再对整串应用外层重写规则。

### 3.1 参数含 `/` 时的双引号规则

MC 指令参数值含 `/` 时必须用双引号包裹（如 `customfunction add "sys/get_online_time" "..."`）——MC 解析器会在 `/` 处截断参数；不含 `/` 时双引号可选。

> 此规则适用于所有 MC 指令参数。

### 3.2 HPL 回调参数通用约定

所有 `<HPL_*>` 占位符参数（`<HPL_prop>`、`<HPL_onsubmit>`、`<HPL_oncancel>`、`[HPL_onerror]`、`<HPL_event>`、`<HPL_function>`）都是**双引号包裹的 HPL 代码**，不是函数名或变量引用。参数内容按本节规则嵌入；引擎将其编译为 HPL 代码执行。

回调注入的变量（事件回调的 `args`、onerror 回调的 `error`）**仅在该执行帧内直接可用**。

各指令的具体占位符语义见第 4 / 5 / 6 节。

---

## 4. 表单构建流水线

> 注: 指令参数占位标记 `<>` 必填，`[]` 可选。

**标准构建顺序**（1→8）：

1. `customform add <name> <type>`
2. `edit<type>form <name> title/content/button1/button2 <HPL_prop>`
3. `edit<type>form <formName> append <element>`
4. `edit<element> <name> <index> <prop> <HPL_prop>`
5. `customform onsubmit <formName> <HPL_onsubmit> [HPL_onerror]`
6. `customform oncancel <formName> <HPL_oncancel> [HPL_onerror]`
7. `customform save <name>`
8. `customform show <executor> <pos> <player> <name>`

> 本章是构建期静态流水线；形态在运行时才确定的表单（元素数量动态、临时表单）用制表器建（06 §6）。

---

### 4.1 创建表单

```
customform add <formName> <type>
customform remove <formName>
```

| type | 术语 | 定义 |
|------|------|------|
| `long` | 长表单 | 可滚动的按钮列表。每个元素可以是按钮或纯文本。玩家点击任意按钮后立即关闭并提交 |
| `popup` | 信息表单 | 带一段说明文字的二选一弹窗。两个按钮（确定/取消），玩家点击其一后立即关闭并提交 |
| `modal` | 模态表单 | 可包含多种控件的自定义表单——输入框、开关、下拉框、滑块等。玩家填完所有控件后手动点击"提交"关闭 |

> `remove` 同时从内存和持久化存储中删除。同名表单重复 `add` 会抛异常——重新注册须先 `customform remove` 再 `add`。

---

### 4.2 设定表单级别元素的属性

`<HPL_prop>` 是一段 HPL 代码，在表单渲染时执行，用于定义元素属性，其 return 值即该属性的最终内容。
>如果元素的某条属性未通过 edit 指令设定，引擎使用内置的默认返回表达式（如 return ''、return False）。默认值的类型即该属性要求的返回类型。

```
# 表单标题，默认 return ''
edit<type>form <formName> title <HPL_prop>
# 表单正文，默认 return ''
edit<type>form <formName> content <HPL_prop>
# 确定按钮文本，默认 return ''
editpopupform <formName> button1 <HPL_prop>
# 取消按钮文本，默认 return ''
editpopupform <formName> button2 <HPL_prop>
```

> 表单级别的元素为表单框架自带，不可删除与增加，且只有一个可编辑的属性。

| 元素 | 术语 | 适用 |
|------|------|------|
| `title` | 标题 | 全部 |
| `content` | 正文 | long, popup |
| `button1` | 按钮1（确定） | popup |
| `button2` | 按钮2（取消） | popup |

> ⚠️ **modal 表单没有 `content`、`button1`、`button2`**。`editmodalform ... content` / `editmodalform ... button1` 均无效。modal 的表单级别属性只有 `title`。

---

### 4.3 添加表单中的元素

长表单和模态表单通过以下命令添加和管理元素（popup 无元素）。这些表单内置一个元素列表，为每个元素分配独立索引（表单级别元素不计入此表）。

```
edit<type>form <formName> append <element>
edit<type>form <formName> insert <index> <element>
edit<type>form <formName> list
edit<type>form <formName> pop <side: left|right>
edit<type>form <formName> sub <keep|discard> <start> <end>
```

各表单的元素支持情况：

| 表单 | element 值 | 创建的元素 | 后续编辑指令 |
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

### 4.4 设定元素的属性

命令格式：`edit<element> <formName> <index> <prop> <HPL_prop>`

| 元素 | 属性 |
|------|----------------|
| button（仅 long） | `text` `icon` |
| label / header（long + modal） | `label` `header` |
| input（仅 modal） | `text` `default` `placeholder` `tooltip` |
| toggle（仅 modal） | `text` `default` `tooltip` |
| dropdown（仅 modal） | `text` `default` `tooltip` `options` |
| slider（仅 modal） | `text` `default` `min` `max` `step` `tooltip` |
| stepslider（仅 modal） | `text` `default` `tooltip` `steps` |

---

#### button（仅 long）

```
# 按钮上显示的文字，默认 return ''
editbutton <formName> <index> text <HPL_prop>
# 按钮旁的图标材质路径，默认 return ''（无图标）
editbutton <formName> <index> icon [HPL_prop]
```

#### label 普通文本 / header 大字文本（long + modal）

两种元素共用 `editlabel` 命令名，通过第三参数 `label` / `header` 区分。该参数须与目标索引上的元素类型一致——label 元素以 `label` 编辑，header 元素以 `header` 编辑，混用报错。

```
# 普通文本内容，默认 return ''
editlabel <formName> <index> label <HPL_prop>
# 大字标题内容，默认 return ''
editlabel <formName> <index> header <HPL_prop>
```

#### input 输入框（仅 modal）

```
# 输入框左侧标签，默认 return ''
editinput <formName> <index> text <HPL_prop>
# 预填的默认内容，默认 return ''
editinput <formName> <index> default <HPL_prop>
# 空白时的占位提示，默认 return ''
editinput <formName> <index> placeholder <HPL_prop>
# 悬停时显示的提示文字，默认 return ''
editinput <formName> <index> tooltip [HPL_prop]
```

#### toggle 开关（仅 modal）

```
# 开关右侧标签，默认 return ''
edittoggle <formName> <index> text <HPL_prop>
# 初始状态，默认 return False
edittoggle <formName> <index> default <HPL_prop>
# 悬停提示，默认 return ''
edittoggle <formName> <index> tooltip [HPL_prop]
```

#### dropdown 下拉框（仅 modal）

```
# 下拉框标签，默认 return ''
editdropdown <formName> <index> text <HPL_prop>
# 默认选中选项的索引，默认 return 0
editdropdown <formName> <index> default <HPL_prop>
# 悬停提示，默认 return ''
editdropdown <formName> <index> tooltip [HPL_prop]
```

options 选项（每个子项分配独立索引，默认空列表）：
```
editdropdown <formName> <index> append <HPL_prop>
editdropdown <formName> <index> insert <sub_index> <HPL_prop>
editdropdown <formName> <index> list
editdropdown <formName> <index> pop <side: left|right>
editdropdown <formName> <index> sub <action: keep|discard> <start> <end>
```

#### slider 隐式步进滑块（仅 modal）

```
# 滑块标签，默认 return ''
editslider <formName> <index> text <HPL_prop>
# 滑块的初始刻度值，默认 return 0.0
editslider <formName> <index> default <HPL_prop>
# 最小值，默认 return 0.0
editslider <formName> <index> min <HPL_prop>
# 最大值，默认 return 1.0
editslider <formName> <index> max <HPL_prop>
# 步进间隔，默认 return 1.0
editslider <formName> <index> step <HPL_prop>
# 悬停提示，默认 return ''
editslider <formName> <index> tooltip [HPL_prop]
```

#### stepslider 显式步进滑块（仅 modal）

```
# 步进滑块标签，默认 return ''
editstepslider <formName> <index> text <HPL_prop>
# 默认选中步进项的索引，默认 return 0
editstepslider <formName> <index> default <HPL_prop>
# 悬停提示，默认 return ''
editstepslider <formName> <index> tooltip [HPL_prop]
```

steps 步进项（每个子项分配独立索引，默认空列表）：
```
editstepslider <formName> <index> append <HPL_prop>
editstepslider <formName> <index> insert <sub_index> <HPL_prop>
editstepslider <formName> <index> list
editstepslider <formName> <index> pop <side: left|right>
editstepslider <formName> <index> sub <action: keep|discard> <start> <end>
```

---

### 4.5 设置表单的回调

#### 注册回调

```
customform onsubmit <formName> <HPL_onsubmit> [HPL_onerror]
customform oncancel <formName> <HPL_oncancel> [HPL_onerror]
```

| 回调 | 触发时机 |
|------|---------|
| `HPL_onsubmit` | 玩家提交表单时 |
| `HPL_oncancel` | 表单关闭时 |
| `HPL_onerror` | 回调代码执行出错时 |

回调代码抛异常时自动执行 `HPL_onerror`，并注入 `error`（Str）变量。

---

#### 读取表单响应

三种表单的交互模式决定了 ref 的用法不同：

- **长表单 / 信息表单**：点击按钮后表单立即提交，回调只需知道点击了哪个按钮。
- **模态表单**：用户可依次操作所有可交互元素，最后点击提交。回调中为每个元素各写一条 ref，按索引取出全部结果。

在回调的 HPL 代码中通过 `{ref, <type>, <index>}` 获取用户提交的数据。**`ref` 仅在表单 onsubmit/oncancel/onerror 回调中可用**，事件/函数回调不可用。

| 上下文 | 语法 | 参数与返回 |
|--------|------|------|
| 模态表单 onsubmit | `{ref, <type>, <elementIndex>}` | `<type>` 填返回的数据类型, `<elementIndex>` 填**元素索引**，返回用户输入的值 |
| 长表单 onsubmit | `{ref, bool, <buttonIndex>}` | `<buttonIndex>` 填**按钮索引**，返回指示是否点击了该按钮的布尔值。（仅计 `button`，跳过 `label`/`header`/`divider`） |
| 长表单 onsubmit | `{ref, int, -1}` | 返回原始 Int 值：被点击按钮的索引 |
| 信息表单 onsubmit | `{ref, bool, -1}` | 返回原始 Bool 值：`True`=`button1`（确定），`False`=`button2`（取消） |
| 信息表单 onsubmit | `{ref, bool, 1}` | 返回是否点击 `button1`（确定） |
| 信息表单 onsubmit | `{ref, bool, 0}` | 返回是否点击 `button2`（取消） |
| oncancel | `{ref, int, -1}` | 返回原始 Int 值：`0`=手动关闭, `1`=玩家正忙, `2`=退出游戏 |
| oncancel | `{ref, bool, 0}` | 返回是否手动关闭 |
| oncancel | `{ref, bool, 1}` | 返回是否因正忙而关闭 |
| oncancel | `{ref, bool, 2}` | 返回是否因退出游戏而关闭 |

**模态表单** `ref` 中 `<type>` 取决于目标元素：

| 元素 | type | 返回值 |
|------|------|--------|
| label, header, divider | — | 不可获取（占位元素无用户输入） |
| input | `str` | 用户输入内容 |
| toggle | `bool` | `True` = 开, `False` = 关 |
| dropdown | `int` | 选中选项的索引 |
| slider | `float` | 滑块当前刻度值 |
| stepslider | `int` | 选中步进项的索引 |

> `type` 是 `{ref, ...}` 的语言标记，固定写小写；类型标注才使用 `Str` / `Bool` / `Int` / `Float`。

---

### 4.6 保存与展示

```
customform save <formName>
customform show <executor> <position> <player> <formName>
customform style <player> [style: speed_40|speed_35|speed_30|speed_25|speed_20|speed_15|speed_10|speed_05|speed_00]
customform close <player>
```

#### show

向玩家展示表单

| 参数 | 角色 | 说明 |
|------|------|------|
| `<executor>` | 渲染时的执行者 | `<HPL_prop>` 代码中的 `@s`、`{selector}`、`{score}`、`{command}` 等以此实体为参考点 |
| `<position>` | 渲染时的执行坐标 | `<HPL_prop>` 代码中的命令以此为执行位置 |
| `<player>` | **展示目标** + 回调上下文 | 表单发到此玩家的客户端。提交、关闭、错误等回调也以此玩家为执行上下文 |
| `<formName>` | 表单名 | 已通过 `customform add` 创建并保存的表单 |

**show 的两层就绪**

| 层级 | 就绪条件 | 未就绪时的表现 | 处理方式 |
|------|----------|----------------|----------|
| 服务端实体 | `<player>` 已加载且可被选择器选中 | `show` 指令报错 | 先等待实体就绪（如 `whenExecutable`） |
| 客户端 UI | UI 已加载且未被占用 | `show` 成功，但立即触发 `oncancel=1` | 延迟后重开表单 |

两层相互独立：服务端能选中玩家，不代表客户端已经可以显示表单。

#### 其他子命令

| 子命令 | 效果 |
|--------|------|
| `save` | 序列化写入持久存储，重启后自动加载 |
| `style` | 弹出动画速度（默认 `speed_25`，范围 `speed_00`~`speed_40`） |
| `close` | 强制关闭玩家当前所有表单 |

---

## 5. 系统事件

> 完整事件列表及参数签名 → LANGUAGE/05_events.md。

### 5.1 事件模型

ModSDK 将引擎事件分为两类：

| 分类 | 触发位置 | HPL 可用性 |
|------|---------|:--:|
| **服务端事件**（`Server*Event`） | 服务端逻辑线程 | ✅ 全部可用 |
| **客户端事件**（`Client*Event`） | 玩家本地客户端 | ❌ form_script 不注册客户端侦听器 |

**可取消事件**：部分事件通过设置 `args` 中的特定字段可阻止原行为生效。最常见的是设置 `cancel=True`，部分事件使用 `ret`、`damage=0` 等其他字段。具体事件的可取消性及取消方式，查 ModSDK 文档镜像中对应事件的条目（路径见本节开头）。

### 5.2 指令

```
systemevent listen <event> <listener> <HPL_event> [HPL_onerror]
systemevent destroy <listener>
systemevent list [event]
systemevent query <listener>
```

### 5.3 listen

向引擎注册事件侦听器。侦听器实质上是一个具名回调函数，引擎在事件触发时调用它。

| 参数 | 说明 |
|------|------|
| `event` | 引擎事件标识符。如 `ServerChatEvent`、`AddServerPlayerEvent` 等 |
| `listener` | 侦听器唯一标识名。用于后续 `query` / `destroy` |
| `HPL_event` | 事件处理代码。引擎通过 `args` 变量（map 句柄）注入事件参数字典 |
| `HPL_onerror` | 异常降级代码。注入 `error`（Str）和 `args`（map 句柄） |

**`args` 变量**是事件参数字典（map 句柄），其键名和含义取决于具体事件类型。基本类型参数（Int/Bool/Float/Str）用 `maps.get(args, '键')` 直接取值；非基本类型参数（list、tuple 等容器）必须用 `maps.ptr_get` 先拿到句柄再操作。**系统事件中读取数据走 `args`，不是 `ref`**。

**执行规则**：

- 同一事件可注册多个侦听器，但**执行顺序不保证**
- 所有侦听器共享同一个 `args`；任一听众修改后，其余侦听器会观察到该修改
- 若某个侦听器取消了该事件，剩余尚未执行的侦听器不再执行（form_script 检测到取消后 `break` 退出循环）
- 每个侦听器的 `HPL_event` 抛异常时，自动执行其 `HPL_onerror`；`HPL_onerror` 抛异常则静默跳过
- 同名侦听器重复 `listen` 会抛异常——更新侦听器须先 `systemevent destroy` 再 `listen`

### 5.4 其他子命令

| 子命令 | 效果 |
|--------|------|
| `destroy` | 移除指定侦听器 |
| `list` | 列出指定事件下的所有侦听器名。无参数时列出所有已侦听事件及各自的侦听器列表 |
| `query` | 查询指定侦听器绑定在哪个事件上 |

---

## 6. 自定义函数

```
customfunction add <name> <HPL_function>
customfunction call <executor> <position> <name>
customfunction list [name]
customfunction remove <name>
```

> 除非必要，否则不使用运行时注册（`function.register`，04c）——注册一律走本指令（构建期声明式）。

### add

注册一段 HPL 代码为具名函数。

- `<HPL_function>` 即为函数体，执行结果作为函数返回值
- 注册时立即预编译（写入 `CompileCache`）
- 同名函数重复 `add` 会抛异常（`register: Function X is already registered`）——更新函数须先 `customfunction remove` 再 `add`
- **函数名含 `/` 时须用双引号包裹**（见 §3.1）

### call

两种调用入口：

| 入口 | 语法 | 传参方式 |
|------|------|---------|
| 指令 | `customfunction call @s ~ ~ ~ "func"` | `<executor>` 为代码执行者（最多一名实体）。函数名含 `/` 时必须引号（同上） |
| HPL 代码内 | `{func, function.call('func', *args)}` | 把所有实参原样放入 `tuple` 并注入 `args`；句柄以 int 形式存入 |
| | `{func, function.try('func', *args)}` | 同上。返回指向 `(result: DirtyRaw, error: Str)` 二元 tuple 的句柄 |

### 其他子命令

| 子命令 | 效果 |
|--------|------|
| `list` | 无参数：列出所有已注册函数名 |
| `list <name>` | 检查指定名称的函数是否存在 |
| `remove <name>` | 注销函数 |

---

## 7. 调试工具

### 7.1 编译缓存

```
compilecache compile <HPL>
compilecache query
compilecache set <size>
```

| 子命令 | 效果 |
|--------|------|
| `compile` | 预编译一段 HPL 代码并缓存（用于性能预热，避免首次 show 时的编译延迟） |
| `query` | 返回当前缓存条目数 / 最大容量 |
| `set <size>` | 调整 LRU 缓存最大容量 |

### 7.2 命令方块输出

`commandblockoutput <position>` —— 读取目标命令方块的 `LastOutput` NBT 并以长表单展示，该指令可以查看由命令方块执行的指令的完整报错。执行者须为实体（非命令方块）；目标坐标须为命令方块实体。

### 7.3 debug

在 HPL 代码中通过 `{func, debug.xxx(...)}` 调用。完整签名见 04c_internal_api.md。
