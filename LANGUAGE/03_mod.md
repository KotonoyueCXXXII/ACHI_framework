# MOD

> 文件讲述《自定义菜单》的模组层面（以下简称 “MOD”）相关内容，完整展示了 MOD 向引擎注册的自定义命令（以下简称 “MOD 命令”），并区分 HVM 在不同入口下运行的环境差异。

---

## 1. 回调模型

HPL 不是独立启动的程序。MOD 先把一段 HPL 代码注册到某个入口；代码被调用时，HVM 为这段代码启动一次新的运行。

- **注册**：注册阶段只编译并保存代码；此时不会调用它。

- **调用**：每次调用，HVM 启动一次新的运行；入口提供本次运行的命令上下文、参数和交互状态，HVM 为参数建条目并把句柄值注入变量。

- **结果**：返回值按直接值形式交给入口；是否要求返回由入口决定。

- **异常**：未捕获异常终止当前运行，处置方式随入口不同。

## 2. 回调契约

| 入口 | 注入变量 | `{ref}` | 返回值 | 命令上下文 |
|------|----------|:-------:|--------|------------|
| 表单属性代码 | 无 | 否 | 必须返回属性要求的类型 | `show` 提供的执行者、位置、维度 |
| 表单 `onsubmit` / `oncancel` | 无 | 是 | 不要求，返回后忽略 | 执行者 = 提交者 ID，位置 = 其脚部坐标，维度 = 其所在维度 |
| 表单 `onErrorCode` | `error` | 是 | 不要求，返回后忽略 | 与对应响应回调相同 |
| 系统事件 | `args` | 否 | 不要求，返回后忽略 | 空上下文 |
| 系统事件 `onErrorCode` | `error`、`args` | 否 | 不要求，返回后忽略 | 空上下文 |
| `customfunction call` | 不注入 `args` | 否 | 必须返回 | 命令提供 |
| `function.call` / `function.try` | 有实参时注入 `args` | 否 | 必须返回 | 继承调用方 |
| `gofn` | 有实参时注入 `args` | 否 | 不要求，返回后忽略 | 保存调用点执行者，唤醒后按该实体当前状态重建 |

表单属性代码抛异常或返回类型不符时，本次 `show` 失败、表单不展示；事件与函数体的异常是否可见，取决于上表的 `onErrorCode` / `function.try`。

表单、事件和自定义函数的进一步规则分别见后续章节。

---

## 3. 命令参数与转义

**参数标注**：`<name: type>` 为必填参数，`[name: type]` 为可选参数，`{name}` 为文档级展开槽，`a|b` 为枚举取值。命令层类型使用 `string`、`int`、`target`、`x y z`；`{type}` 展开为 `long` / `popup` / `modal`。`{element}` 展开为条目元素的编辑命令名（如 `editbutton`、`editlabel`，见 §4.4）；`{prop}` 展开为该命令可编辑的属性名（见 §4.2、§4.4 的表）。

**字符串参数**：类型为 `string` 的参数在实际键入时尽量用双引号包裹，避免空格、换行、斜杠等特殊字符影响 MC 解析器对参数的解析。纯数字字符串参数在不包双引号时，也会解析失败。

**代码参数**：所有 HPL 代码参数（如 `<propCode: string>`、`<onSubmitCode: string>`、`[onErrorCode: string]`、`<eventCode: string>`、`<functionCode: string>`）都是 **HPL 代码**，不是函数名或变量引用；键入时按上述规则使用双引号包裹。

**命令层转义**：HPL 代码作为 MOD 命令的 `"..."` 参数时，会过一层引擎解析器，代码里的 `\` 与 `"` 都要再套一层，其余字符原样键入：

| 代码里的字符 | 命令参数里写 |
|---|---|
| `\` | `\\` |
| `"` | `\"` |

**推论**：

| 情况 | 结果 |
|---|---|
| 代码里的 `\` 只写一次 | 反斜杠被解析器吃掉（`\n` 变成 `n`） |
| 代码里的 `"` 不转义 | 命令参数在此截断，后面的内容丢失 |
| 代码里的 `'` | 原样键入，命令层不处理它 |
| 代码里的换行（LF） | 在语句间作为分隔符，在字符串字面量内就是字符本身 |
| 代码里的 `\n` | 命令里写 `\\n`；写 `\n` 只会得到 `n` |
| 代码里把 `\n` 当语句分隔 | 只剩 `n`，语句粘连即编译失败；改用换行或 `\|`（01 §5） |

例：一个商店按钮的两行文本，标题带撇号，第二行引用了要输入的命令：

```text
源码形态：return 'Steve\'s 装备店\n输入 "/shop" 打开'
命令形态：editbutton MENU 0 text "return 'Steve\\'s 装备店\\n输入 \"/shop\" 打开'"
```

**读取方向**：解析时先剥离命令参数边界——MC 解析器还原 `\"` 与 `\\`，剩下的文本即交给 HPL 的代码。

---

## 4. 表单构建流水线

**表单**是 MOD 构建并展示给玩家的界面，本质是一份可反复展示的模板：`customform add` 建立模板，`edit*` 命令往里写元素，`save` 把模板序列化进存档，`show` 把当前模板下发给指定玩家渲染。玩家在客户端上的操作，经提交或取消回调回到服务端。

表单负责“有哪些元素、什么时候展示”，内容由 HPL 决定：元素的每个属性是渲染时执行的一段 HPL 代码（§4.2），玩家提交或取消时执行的也是 HPL 回调（§4.5），两者都由 HVM 运行。反过来，HPL 也能通过 `{command, ...}` 发出 `customform` 命令来建表与展示（06a §5）。

**标准构建顺序**（1→8）：

1. `customform add <name: string> <formType: long|popup|modal>`
2. `edit{type}form <formName: string> {prop} <propCode: string>`
3. `edit{type}form <formName: string> append <elementType: button|label|header|divider|input|toggle|dropdown|slider|stepslider>`
4. `edit{element} <formName: string> <index: int> {prop} <propCode: string>`
5. `customform onsubmit <formName: string> <onSubmitCode: string> [onErrorCode: string]`
6. `customform oncancel <formName: string> <onCancelCode: string> [onErrorCode: string]`
7. `customform save <formName: string>`
8. `customform show <executor: target> <position: x y z> <player: target> <formName: string>`

---

### 4.1 创建表单

```
customform add <formName: string> <formType: long|popup|modal>
customform remove <formName: string>
```

#### add

| type | 术语 | 定义 |
|------|------|------|
| `long` | 长表单 | 一列可点的按钮，可以夹杂纯文本。玩家点击任意按钮后立即关闭并提交 |
| `popup` | 信息表单 | 一段说明文字，加确定 / 取消两个按钮。玩家点击任一按钮后立即关闭并提交 |
| `modal` | 模态表单 | 一组可填写的控件（输入框、开关、下拉框、滑块等），底部固定一个提交按钮。玩家填完点提交才关闭 |

三种表单的元素都纵向排列；放不下时由面板滚动。

`add` 只在内存中注册表单，不写入存档——要让表单跨重启保留，须再执行 `customform save`（见 4.6）。同名表单重复 `add` 会抛异常——重新注册须先 `customform remove` 再 `add`。

#### remove

从内存和持久化存储中删除同名表单：已 `save` 过的模板会一并从存档中移除。表单不存在时命令报错。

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

`<propCode: string>` 是一段在表单渲染时执行的 HPL 代码。其返回值决定对应元素属性的最终取值，并须符合该属性的类型要求。如果某条属性未通过 edit 命令设定，MOD 会为该属性使用内置的默认返回表达式（如 return ''、return False）。

| 顶层元素 | 术语 | 适用 | 可编辑属性 | 文本属性的换行 |
|----------|------|------|------------|------------|
| `title` | 标题 | 全部 | `title` | 单行，超出截断并补 `…` |
| `content` | 正文 | long, popup | `content` | 多行 |
| `button1` | 按钮1（确定） | popup | `button1` | 单行，超出截断并补 `…` |
| `button2` | 按钮2（取消） | popup | `button2` | 单行，超出截断并补 `…` |
| 提交按钮 | 提交 | modal | 固定显示 "提交"，不可编辑 | — |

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

| 表单 | element 值 | 创建的条目元素 | 后续编辑命令 |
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

**批量操作**：

| 子命令 | 效果 |
|--------|------|
| `list` | 逐项列出每个条目元素的类型；长表单的按钮另标有无图标 |
| `pop left` / `pop right` | 删除第一个 / 最后一个元素 |
| `sub keep <startIndex> <endIndex>` | 保留 `[startIndex, endIndex)` |
| `sub discard <startIndex> <endIndex>` | 删除 `[startIndex, endIndex)` |

区间为半开，与 Python 切片一致；索引越界或 `endIndex < startIndex` 时命令报错。

---

### 4.4 设定条目元素的属性

```
edit{element} <formName: string> <index: int> {prop} <propCode: string>
```

| 条目元素 | 属性 | 文本属性的换行 |
|------|----------------|------------|
| button | `text` `icon` | 最多两行，超出部分在第二行末尾补 `…` |
| label / header | `label` `header` | 多行 |
| input | `text` `default` `placeholder` `tooltip` | 多行 |
| toggle | `text` `default` `tooltip` | 多行 |
| dropdown | `text` `default` `tooltip` | `text` 多行；选项展开时多行，收起后选中值单行截断 |
| slider | `text` `default` `min` `max` `step` `tooltip` | 多行；值接在末行 |
| stepslider | `text` `default` `tooltip` | 多行；值接在末行 |

文本属性的换行可以直接键入、也可以写 `\n`，两种等价；所有文本都支持基岩版格式代码（`§a` 这类颜色、`§l` 这类格式），换行不重置颜色。

#### button

```
# 按钮上显示的文字，默认 return ''
editbutton <formName: string> <index: int> text <propCode: string>
# 按钮旁的图标材质路径，默认 return ''（无图标）
editbutton <formName: string> <index: int> icon [propCode: string]
```

文字颜色会与底色互相影响：常态是浅灰底，悬停或获得焦点时是绿底。`§a` 绿字落在绿底上几乎不可见，`§f` 白字落在灰底上几乎不可见；`§0` 黑字与 `§e` 黄字两种状态都清晰。不写颜色时控件按状态自行取色，最稳妥。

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

`<optionCode>` 是渲染时执行的 HPL 代码，返回值必须是 `Str`。选项只能逐项增删，没有整体赋值的属性命令；`list` 只报告选项数量，`pop` / `sub` 的语义同 §4.3。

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

值的颜色随最后一行；写多行标签时最后一行会被值占用，别把整句放在末行。

#### stepslider 显式步进滑块

```
# 步进滑块标签，默认 return ''
editstepslider <formName: string> <index: int> text <propCode: string>
# 默认选中步进项的索引，默认 return 0
editstepslider <formName: string> <index: int> default <propCode: string>
# 悬停提示，默认 return ''
editstepslider <formName: string> <index: int> tooltip [propCode: string]
```

值是选中的步进项名字，颜色随最后一行。步进项少于两个时，`show` 会失败。

steps 步进项（每个子项分配独立索引，默认空列表）：
```
editstepslider <formName: string> <index: int> append <stepCode: string>
editstepslider <formName: string> <index: int> insert <stepIndex: int> <stepCode: string>
editstepslider <formName: string> <index: int> list
editstepslider <formName: string> <index: int> pop <side: left|right>
editstepslider <formName: string> <index: int> sub <action: keep|discard> <startIndex: int> <endIndex: int>
```

`<stepCode>` 同样是渲染时执行的 HPL 代码，返回值必须是 `Str`。步进项只能逐项增删；`list` 只报告数量，`pop` / `sub` 的语义同 §4.3。

---

### 4.5 处理表单的响应

#### 注册回调

```
customform onsubmit <formName: string> <onSubmitCode: string> [onErrorCode: string]
customform oncancel <formName: string> <onCancelCode: string> [onErrorCode: string]
```

| 回调代码 | 调用时机 |
|------|---------|
| `<onSubmitCode: string>` | 玩家提交表单时 |
| `<onCancelCode: string>` | 表单关闭时 |
| `[onErrorCode: string]` | 回调代码出错时 |

回调代码抛异常时自动调用 `onErrorCode`，并把 `error`（Str）交给 HVM 注入。

#### 读取表单响应

在 onsubmit/oncancel/onerror 回调中，可用 `{ref}` 获取表单交互结果。

三种表单的交互模式决定了 ref 的用法不同：

- **长表单 / 信息表单**：点击按钮后表单立即提交，回调只需知道点击了哪个按钮。
- **模态表单**：用户可依次操作所有可交互条目元素，最后再点击提交按钮。回调中为每个可交互条目元素各写一条 ref，按条目索引取出全部结果。

| 上下文 | 语法 | 参数与返回 |
|--------|------|------|
| 模态表单 onsubmit | `{ref, type, index}` | `type` 填返回的数据类型，`index` 填**条目元素索引**，返回用户输入的值。 |
| 长表单 onsubmit | `{ref, bool, index}` | `index` 填**按钮索引**，返回指示是否点击了该按钮的布尔值。（`index` 仅计 `button`，跳过 `label`/`header`/`divider`） |
| 长表单 onsubmit | `{ref, int, -1}` | 以直接值形式返回 Int：被点击按钮的**按钮索引**，从 `0` 起，仅计 `button`（跳过 `label`/`header`/`divider`），与 `{ref, bool, index}` 同一口径 |
| 信息表单 onsubmit | `{ref, bool, -1}` | 以直接值形式返回 Bool：`True`=`button1`（确定），`False`=`button2`（取消） |
| 信息表单 onsubmit | `{ref, bool, 1}` | 返回是否点击 `button1`（确定） |
| 信息表单 onsubmit | `{ref, bool, 0}` | 返回是否点击 `button2`（取消） |
| oncancel | `{ref, int, -1}` | 以直接值形式返回 Int：`0`=手动关闭, `1`=玩家正忙, `2`=退出游戏 |
| oncancel | `{ref, bool, 0}` | 返回是否手动关闭 |
| oncancel | `{ref, bool, 1}` | 返回是否因正忙而关闭 |
| oncancel | `{ref, bool, 2}` | 返回是否因退出游戏而关闭 |

> `-1` 只用于长表单、信息表单和 oncancel：模态表单的响应是按条目索引的列表，取 `-1` 会越界报错。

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
| `<executor: target>` | 发起命令的执行者，须唯一匹配一个实体，多匹配报错 |
| `<position: x y z>` | 发起命令的坐标 |
| `<player: target>` | 被展示的玩家；匹配多个则逐个展示，无匹配时报错 |
| `<formName: string>` | 表单名 |

**表单的展示条件**

| 层级 | 就绪条件 | 未就绪时的表现 | 处理方式 |
|------|----------|----------------|----------|
| 服务端实体 | 该玩家的实体能够被命令的选择器参数选中 | `show` 命令报错 | 先等待实体就绪（延迟或轮询） |
| 客户端 UI | 玩家客户端侧的游戏界面已加载且未被占用 | `show` 成功，但立即触发 `oncancel=1` | 延迟后重开表单 |

两层渐进：服务端能选中玩家，不代表客户端已经可以显示表单。

在聊天栏执行 `customform show` 向自己展示表单时，往往不可行——虽然执行命令会让聊天栏界面直接关闭，但是关闭本身带一段一秒左右的渐出动画，会让 MOD 认为当前玩家屏幕仍有 UI 遮挡，从而判定玩家正忙。（自定义菜单本身的 UI 弹入弹出动画不会影响其他菜单的展示，可以直接在提交菜单的逻辑中写展示其他菜单的命令）

聊天栏执行 `customform show` 时，若表单里某段属性代码（§4.2、§4.4 中的 `<propCode>`）运行时报错，错误信息会显示在执行者的聊天栏。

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
| **服务端事件**（`Server*Event`） | 引擎服务端逻辑线程 | ✅ 全部可用 |
| **客户端事件**（`Client*Event`） | 玩家本地客户端 | ❌ MOD 不注册客户端事件侦听器 |

**可取消事件**：部分事件通过设置 `args` 中的特定字段可阻止原行为生效。最常见的是设置 `cancel=True`，部分事件使用 `ret`、`damage=0` 等其他字段。具体事件的可取消性及取消方式，查 ModSDK 事件文档中对应事件的条目。

### listen

向 MOD 注册事件侦听器，直接落盘。侦听器实质上是一个具名回调函数，MOD 在事件触发时调用它。同名侦听器重复 `listen` 会抛异常——更新侦听器须先 `systemevent destroy` 再 `listen`

| 参数 | 说明 |
|------|------|
| `<eventName: string>` | 引擎事件标识符。如 `ServerChatEvent`、`AddServerPlayerEvent` 等 |
| `<funcName: string>` | 侦听器唯一标识名。用于后续 `query` / `destroy` |
| `<eventCode: string>` | 事件处理代码。HVM 通过 `args` 变量（指向 Map 的句柄）注入事件参数字典 |
| `[onErrorCode: string]` | 异常回调代码。注入错误信息 `error`（Str）并继承 `args` |

省略 `[onErrorCode]` 时不注册异常回调，`eventCode` 抛出的异常被静默吞掉，用户端没有任何输出（06a §4.4）。

**`args` 变量**是事件参数字典（指向 Map 的句柄），其键名和含义取决于具体事件类型。

**调用规则**：

- 同一事件可注册多个侦听器，但**调用顺序不保证**
- 所有侦听器共享同一个 `args`；任一侦听器修改后，其余侦听器会观察到该修改
- 若某个侦听器把 `args['cancel']` 置为 True，剩余尚未调用的侦听器不再调用；`eventCode` 与 `onErrorCode` 里的修改同等生效。判定只看 `cancel`——用 `ret` 等其它字段取消的事件不会中断后续侦听器
- 每个侦听器的 `eventCode` 抛异常时，自动调用其 `onErrorCode`；`onErrorCode` 抛异常则静默跳过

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

注册一段 HPL 代码为具名函数，直接落盘。同名函数重复 `add` 会抛异常——更新函数须先 `customfunction remove` 再 `add`

> 除非必要，否则不使用运行时注册（`function.register`，04c）——注册一律走本命令。

### call

**命令调用**

| 参数 | 说明 |
|------|------|
| `<executor: target>` | 命令执行者，必须是唯一匹配一个实体的选择器 |
| `<position: x y z>` | 命令执行点；通常用 `~ ~ ~` 继承当前位置 |
| `<name: string>` | 已注册的自定义函数名 |

命令调用只能提供命令执行上下文（执行者、位置、维度都取自发起命令者），不能传递函数参数，也不会注入 `args`。

聊天栏执行 `customfunction call` 时，若被调函数运行时报错，用户的聊天栏将展示错误信息。

**接口调用**

每次 `function.call` / `function.try` 都会向 HVM 启动一次新的完整运行。被调函数使用新的局部变量空间，不能直接访问调用方局部变量；被调函数返回后，调用方继续执行。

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
| `compile` | 解析并编译一段 HPL 代码，将产物写入缓存；HVM 会自动编译，一般不需要手动使用 |
| `query` | 查询当前缓存条目数与最大容量；输出会显示已用条目数与最大容量 |
| `set` | 调整最大容量；省略 `size` 时恢复默认值 2048 |

> 除非有明确需要，不要手动调整容量。容量过小会降低缓存命中与执行效率，过大则增加服务器内存占用。

### 7.2 命令方块输出

`commandblockoutput <commandBlockPosition: x y z>` —— 读取目标命令方块的 `LastOutput` NBT 并以长表单展示，该命令可以查看由命令方块执行的命令的完整报错。目标坐标须为命令方块实体。

### 7.3 debug

在 HPL 代码中通过 `{func, debug.xxx(...)}` 调用。完整签名见 04c_internal_api.md。