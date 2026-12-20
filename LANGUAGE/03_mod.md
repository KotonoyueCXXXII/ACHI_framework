# MOD

> 文件讲述《自定义菜单》的模组层面（以下简称 “MOD”）相关内容，完整展示了 MOD 向引擎注册的自定义命令（以下简称 “MOD 命令”），并区分 HVM 在不同入口下运行的环境差异。

---

## 1. 回调模型

HPL 不是独立启动的程序。MOD 先把一段 HPL 代码注册到某个入口；代码被调用时，HVM 为这段代码启动一次新的运行。

- **注册**：注册阶段只编译并保存代码；此时不会调用它。

- **调用**：每次调用，HVM 启动一次新的运行；入口提供本次运行的命令上下文、参数和交互状态，HVM 为参数建条目并把句柄值注入变量。

- **结果**：返回值直接交给入口；是否要求返回由入口决定。

- **异常**：未捕获异常终止当前运行，处置方式随入口不同。

---

## 2. 回调契约

| 入口 | 注入变量 | `{ref}` | 返回值 | 命令上下文 |
|------|----------|:-------:|--------|------------|
| 表单属性代码 | 无 | 否 | 必须返回属性要求的类型 | `show` 命令的 `executor`、`position` 参数决定（展示者） |
| 表单 `onsubmit` / `oncancel` | 无 | 是 | 不要求，返回后忽略 | `show` 命令的 `player` 参数决定（被展示者，同时也是提交者） |
| 表单 `onErrorCode` | `error` | 是 | 不要求，返回后忽略 | `show` 命令的 `player` 参数决定（同上） |
| 系统事件 | `args` | 否 | 不要求，返回后忽略 | 空上下文 |
| 系统事件 `onErrorCode` | `error`、`args` | 否 | 不要求，返回后忽略 | 空上下文 |
| AOI 回调（`world.CreateEntityAOI`） | `args` | 否 | 不要求，返回后忽略 | 空上下文 |
| `customfunction call` | 不注入 `args` | 否 | 必须返回 | `call` 命令的 `executor`、`position` 参数决定 |
| `function.call` / `function.try` | 有实参时注入 `args` | 否 | 必须返回 | 继承调用方 |
| `gofn` | 有实参时注入 `args` | 否 | 不要求，返回后忽略 | 保存调用点执行者，唤醒后按该实体当前状态重建 |

> 注：当调用由命令发起时，维度上下文不能由参数指定，一律取自指令发起处。

---

## 3. 命令参数与转义

**参数标注**：`<name: type>` 为必填参数，`[name: type]` 为可选参数，`{name}` 为文档级展开槽，`a|b` 为枚举取值。命令层类型使用 `string`、`int`、`target`、`x y z`：

  - **`string`**：命令层接受任意文本。在内容含空格、换行、斜杠等特殊字符，或本身为纯数字的情况下，需要加双引号——否则**一定会影响命令的解析**。
  - **`int`**：整数。用作索引或容量时须落在有效范围内，越界由命令报错（见 §4.3 的批量操作）。
  - **`target`**：目标选择器，接受玩家名或选择器，部分指令要求单实体匹配。
  - **`x y z`**：三个以空格分隔的坐标分量，依次为 x、y、z；可写整数、小数或 `~` 相对坐标。

**代码参数**：所有 HPL 代码参数（如 `<propCode: string>`、`<onSubmitCode: string>`、`[onErrorCode: string]`、`<eventCode: string>`、`<functionCode: string>`）都是 **HPL 代码**，不是函数名或变量引用；键入时按 `string` 的规则使用双引号包裹。

**命令层转义**：HPL 代码作为 MOD 命令的 `"..."` 参数时，会过一层引擎解析器。引擎的转义是无条件的：`\` 后面的字符只去掉 `\`，不按 `\n` / `\t` 之类的语义解释。因此代码里的 `\` 与 `"` 都要再套一层，其余字符原样键入：

| 代码里的字符 | 命令参数里写 |
|---|---|
| `\` | `\\` |
| `"` | `\"` |

**推论**：

| 情况 | 结果 |
|---|---|
| 代码里的 `\` 只写一次 | 反斜杠被吃掉，`\n` 只剩 `n`，不是换行 |
| 代码里的 `"` 不转义 | 命令参数在此截断，后面的内容丢失 |
| 代码里的 `'` | 原样键入，命令层不处理它 |
| 代码里的换行（LF） | 在语句间作为分隔符，在字符串字面量内就是字符本身 |
| 代码里的 `\n` | 字符串字面量里要表示换行时，命令里写 `\\n`，HPL 代码里才得到 `\n` |
| 用 `\n` 充当语句分隔 | 命令解析完，语句之间留下的是一个 `n`，不属于两种分隔符，前后两句粘连成一段、编译失败；要断句只能用实际换行或半角竖线（01 §5） |

例：一个商店按钮的两行文本，标题带撇号，第二行引用了要输入的命令：

```text
源码形态：return 'Steve\'s 装备店\n输入 "/shop" 打开'
命令形态：editbutton MENU 0 text "return 'Steve\\'s 装备店\\n输入 \"/shop\" 打开'"
```

---

## 4. 表单构建流水线

**表单**是 MOD 构建并展示给玩家的界面，本质是一份可反复展示的模板：`customform add` 建立模板，`edit*` 命令往里写元素，`save` 把模板序列化进存档，`show` 把当前模板下发给指定玩家渲染。玩家在客户端上的操作，经提交或取消回调回到服务端。

表单负责“有哪些元素、什么时候展示”，内容由 HPL 决定：元素的每个属性是渲染时执行的一段 HPL 代码（§4.2），玩家提交或取消时执行的也是 HPL 回调（§4.5），两者都由 HVM 运行。反过来，HPL 也能通过 `{command, ...}` 发出 `customform` 命令来建表与展示（01 §3）。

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
| `long` | 长表单 | 一列可点的按钮，可以夹杂纯文本。 |
| `popup` | 信息表单 | 一段说明文字，自带象征“是”与“否”的两个按钮。 |
| `modal` | 模态表单 | 一组可交互的控件（输入框、开关、下拉框、滑块等），底部固定一个提交按钮。 |

三种表单的元素都纵向排列；放不下时由面板滚动。

`add` 只在内存中注册表单，不写入存档——要让表单跨重启保留，须再执行 `customform save`（见 4.6）。同名表单重复 `add` 会抛异常——重新注册须先 `customform remove` 再 `add`。

#### remove

从内存和持久化存储中删除同名表单：已 `save` 过的模板会一并从存档中移除。表单不存在时命令报错。

---

### 4.2 设定顶层元素的属性

```
# 表单标题，默认 return ''；long / popup / modal 通用
edit{type}form <formName: string> title <propCode: string>
# 表单正文，默认 return ''；仅 long / popup
edit{type}form <formName: string> content <propCode: string>
# 确定按钮文本，默认 return ''
editpopupform <formName: string> button1 <propCode: string>
# 取消按钮文本，默认 return ''
editpopupform <formName: string> button2 <propCode: string>
```

**顶层元素**：由表单框架按表单类型提供的固定元素，如 `title`、`content`、`button1`、`button2`，以及 modal 表单底部的提交按钮。每个顶层元素只有一个内容属性（提交按钮除外，它没有内容属性）。

`<propCode>` 是一段在表单渲染时执行的 HPL 代码。其返回值决定对应元素属性的最终取值，并须符合该属性的类型要求。如果某条属性未通过 edit 命令设定，MOD 会为该属性使用内置的默认返回表达式（如 return ''、return False）。

| 适用 | 元素 | 术语 | 是否可编辑 | 内容的换行 |
|------|------|------|:--:|------------|
| 全部 | `title` | 标题 | 是 | 单行，超出截断并补 `…` |
| long, popup | `content` | 正文 | 是 | 多行 |
| popup | `button1` | 按钮1（是） | 是 | 单行，超出截断并补 `…` |
| popup | `button2` | 按钮2（否） | 是 | 单行，超出截断并补 `…` |
| modal | 提交按钮 | 提交 | 否 | — |

> 顶层元素不可增删。模态表单可编辑的顶层元素只有 `title`；底部恒有一个显示为 "提交" 的按钮，它也是顶层元素，但没有内容属性。

---

### 4.3 添加条目元素

```
# {type} 取该表单的类型；<elementType> 取该表单支持的元素类型
edit{type}form <formName: string> append <elementType: button|label|header|divider|input|toggle|dropdown|slider|stepslider>
edit{type}form <formName: string> insert <index: int> <elementType: button|label|header|divider|input|toggle|dropdown|slider|stepslider>
edit{type}form <formName: string> list
edit{type}form <formName: string> pop <side: left|right>
edit{type}form <formName: string> sub <action: keep|discard> <startIndex: int> <endIndex: int>
```

**条目元素**：通过 `append` / `insert` 加入、按索引管理的元素，如 button、label、header、input、toggle 等。条目元素支持增删改查；popup 无条目元素。

**各类表单的元素支持情况**：

| 适用 | 元素 | 术语 | 属性（个） | 子项 | 交互 |
|------|--------|----------|:--:|:--:|:--:|
| long | `button` | 按钮 | 2 | 没有 | 可以 |
| long + modal | `label` | 普通文本 | 1 | 没有 | 不可以 |
| long + modal | `header` | 大字文本 | 1 | 没有 | 不可以 |
| long + modal | `divider` | 分割线 | 0 | 没有 | 不可以 |
| modal | `input` | 输入框 | 4 | 没有 | 可以 |
| modal | `toggle` | 开关 | 3 | 没有 | 可以 |
| modal | `dropdown` | 下拉框 | 3 | 有 | 可以 |
| modal | `slider` | 隐式步进滑块 | 6 | 没有 | 可以 |
| modal | `stepslider` | 显式步进滑块 | 3 | 有 | 可以 |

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

| 条目元素 | 属性 | `text` 属性换行 |
|------|----------------|------------|
| button | `text` `icon` | 支持两行，超出部分在第二行末尾截断补 `…` |
| label / header | `label` `header` | 多行 |
| input | `text` `default` `placeholder` `tooltip` | 多行 |
| toggle | `text` `default` `tooltip` | 多行 |
| dropdown | `text` `default` `tooltip` | `text` 多行；子项的内容在展开时多行显示，收起后单行截断 |
| slider | `text` `default` `min` `max` `step` `tooltip` | 多行 |
| stepslider | `text` `default` `tooltip` | 多行 |

所有文本都支持基岩版格式代码（`§a` 这类颜色、`§l` 这类格式），换行不重置颜色。

#### button

```
# 按钮上显示的文字，默认 return ''
editbutton <formName: string> <index: int> text <propCode: string>
# 按钮旁的图标材质路径，默认 return ''（无图标）
editbutton <formName: string> <index: int> icon [propCode: string]
```

文字颜色会与底色互相影响：常态是浅灰底，悬停或获得焦点时是绿底。`§a` 绿字落在绿底上几乎不可见，`§f` 白字落在灰底上几乎不可见；`§0` 黑字与 `§e` 黄字两种状态都清晰。没有格式代码时，绿底自动显示为白色字体；灰底自动显示为黑色字体。

#### label 普通文本 / header 大字文本

```
# 普通文本内容，默认 return ''
editlabel <formName: string> <index: int> label <propCode: string>
# 大字标题内容，默认 return ''
editlabel <formName: string> <index: int> header <propCode: string>
```

两种条目元素共用 `editlabel` 命令名，通过第三参数 `label` / `header` 区分。该参数须与目标索引上的条目元素类型一致：label 条目元素以 `label` 编辑，header 条目元素以 `header` 编辑，混用报错。

#### input 输入框

```
# 输入框左侧标签，默认 return ''
editinput <formName: string> <index: int> text <propCode: string>
# 预填的默认内容，默认 return ''
editinput <formName: string> <index: int> default <propCode: string>
# 空白时的占位提示，默认 return ''
editinput <formName: string> <index: int> placeholder <propCode: string>
# 悬停时显示的提示文字，默认 return ''
editinput <formName: string> <index: int> tooltip <propCode: string>
```

#### toggle 开关

```
# 开关右侧标签，默认 return ''
edittoggle <formName: string> <index: int> text <propCode: string>
# 初始状态，默认 return False
edittoggle <formName: string> <index: int> default <propCode: string>
# 悬停提示，默认 return ''
edittoggle <formName: string> <index: int> tooltip <propCode: string>
```

#### dropdown 下拉框

```
# 下拉框标签，默认 return ''
editdropdown <formName: string> <index: int> text <propCode: string>
# 默认选中选项的索引，默认 return 0
editdropdown <formName: string> <index: int> default <propCode: string>
# 悬停提示，默认 return ''
editdropdown <formName: string> <index: int> tooltip <propCode: string>
```

**options 选项**（每个子项分配独立索引，默认没有子项）：
```
editdropdown <formName: string> <index: int> append <optionCode: string>
editdropdown <formName: string> <index: int> insert <optionIndex: int> <optionCode: string>
editdropdown <formName: string> <index: int> list
editdropdown <formName: string> <index: int> pop <side: left|right>
editdropdown <formName: string> <index: int> sub <action: keep|discard> <startIndex: int> <endIndex: int>
```

`<optionCode>` 是渲染下拉框子项的内容时执行的 HPL 代码，返回值必须是 `Str`。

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
editslider <formName: string> <index: int> tooltip <propCode: string>
```

当前刻度值自动以 `: 数值` 的形式拼接在 `text` 属性末尾（形如 `调整速度: 0.5`），格式继承前文。

#### stepslider 显式步进滑块

```
# 步进滑块标签，默认 return ''
editstepslider <formName: string> <index: int> text <propCode: string>
# 默认选中步进项的索引，默认 return 0
editstepslider <formName: string> <index: int> default <propCode: string>
# 悬停提示，默认 return ''
editstepslider <formName: string> <index: int> tooltip <propCode: string>
```

当前选中子项的名字自动以 `: 名字` 的形式拼接在 `text` 属性末尾（形如 `调整攻击力: 低`），格式继承前文。步进项少于两个时无法展示。

**steps 步进项**（每个子项分配独立索引，默认没有子项）：
```
editstepslider <formName: string> <index: int> append <stepCode: string>
editstepslider <formName: string> <index: int> insert <stepIndex: int> <stepCode: string>
editstepslider <formName: string> <index: int> list
editstepslider <formName: string> <index: int> pop <side: left|right>
editstepslider <formName: string> <index: int> sub <action: keep|discard> <startIndex: int> <endIndex: int>
```

`<stepCode>` 是渲染滑块子项的内容时执行的 HPL 代码，返回值必须是 `Str`。

---

### 4.5 处理表单的响应

```
customform onsubmit <formName: string> <onSubmitCode: string> [onErrorCode: string]
customform oncancel <formName: string> <onCancelCode: string> [onErrorCode: string]
```

`customform onsubmit / oncancel` 指令能够配置表单的提交与取消的行为：
  - **提交**：指表单在获得它所期望的交互结果后，调用 `onSubmitCode` 并关闭自己的行为。
  - **取消**：指表单在尚未获得交互结果的情况下就被关闭后，调用 `onCancelCode` 的行为。

#### onsubmit

`onsubmit` 子命令用于配置表单在提交时的行为，在 `onSubmitCode` 中，可以使用 `{ref, ...}` 来获取交互结果。`onErrorCode` 在 `onSubmitCode` 抛异常后被调用，除了交互结果外，额外注入错误信息 `error`（`Str`）。

**长表单**（点击任意按钮就算作提交）：

```
{ref, type: bool/int, index: Int}
```

| type | index | 返回 |
|------|-------|------|
| `bool` | 按钮索引 | 是否点击了该按钮 |
| `int` | `-1` | 被点击按钮的索引，口径同上 |

> 长表单中，index 仅记 `button` 元素，忽略其他条目元素

**信息表单**（点击 `button1` 或 `button2` 就算作提交）：

```
{ref, bool, index: Int}
```

| index | 返回 |
|-------|------|
| `-1` | `True` = `button1`，`False` = `button2` |
| `1` | 是否点击 `button1` |
| `0` | 是否点击 `button2` |

**模态表单**（点击“提交”按钮就算作提交）：

```
{ref, type: int/bool/float/str, index: Int}
```

| 条目元素 | type | 返回 |
|------|------|------|
| label / header / divider | — | 不可获取（不可交互） |
| input | `str` | 用户输入内容 |
| toggle | `bool` | `True` = 开，`False` = 关 |
| dropdown | `int` | 选中选项的索引 |
| slider | `float` | 滑块当前刻度值 |
| stepslider | `int` | 选中步进项的索引 |

> 模态表单中，index 记所有条目元素，且不能填 `-1`

#### oncancel

`oncancel` 子命令用于配置表单在取消时的行为，在 `onCancelCode` 中，可以使用 `{ref, ...}` 来获取取消原因。`onErrorCode` 在 `onCancelCode` 抛异常后被调用，除了取消原因外，额外注入错误信息 `error`（`Str`）。

```
{ref, type: int/bool, index: Int}
```

| type | index | 返回 |
|------|-------|------|
| `int` | `-1` | `0` = 手动关闭，`1` = 玩家正忙，`2` = 退出游戏 |
| `bool` | `0` | 是否手动关闭（表单右上角的叉号） |
| `bool` | `1` | 是否因正忙而关闭（此时表单可能未成功展示） |
| `bool` | `2` | 是否因退出游戏而关闭 |

---

### 4.6 保存与展示

```
customform save <formName: string>
customform show <executor: target> <position: x y z> <player: target> <formName: string>
customform style <player: target> [style: speed_40|speed_35|speed_30|speed_25|speed_20|speed_15|speed_10|speed_05|speed_00]
customform close <player: target>
```

#### show

向玩家展示表单。

| 参数 | 语义 |
|------|------|
| `<executor: target>` | 发起命令的执行者，须唯一匹配一个实体，多匹配报错 |
| `<position: x y z>` | 发起命令的坐标 |
| `<player: target>` | 被展示的玩家；匹配多个则逐个展示，无匹配时报错 |
| `<formName: string>` | 表单名 |

表单属性代码抛异常或返回类型不符时，本次 `show` 失败、表单不展示。

**表单的展示条件**

| 层级 | 就绪条件 | 未就绪时的表现 | 处理方式 |
|------|----------|----------------|----------|
| 服务端实体 | 该玩家的实体能够被命令的选择器参数选中 | `show` 命令报错 | 先等待实体就绪（延迟或轮询） |
| 客户端 UI | 玩家客户端侧的游戏界面已加载且未被占用 | `show` 成功，但立即触发 `oncancel=1` | 延迟后重开表单 |

两层渐进：服务端能选中玩家，不代表客户端已经可以显示表单。

在聊天栏执行 `customform show` 向自己展示表单时，往往不可行——虽然执行命令会让聊天栏界面直接关闭，但是关闭本身带一段一秒左右的渐出动画，会让 MOD 认为当前玩家屏幕仍有 UI 遮挡，从而判定玩家正忙。（区别于引擎 UI，虽然表单关闭时也会有动画，但在此时接着展示其他表单是可行的）

聊天栏执行 `customform show` 时，若表单里某段属性代码（§4.2、§4.4 中的 `<propCode>`）运行时报错，错误信息会显示在执行者的聊天栏。

#### 其他子命令

| 子命令 | 效果 |
|--------|------|
| `save` | 序列化写入持久存储，重启后自动加载 |
| `style` | 弹出动画速度（默认 `speed_25`，范围 `speed_00`~`speed_40`），玩家重进游戏失效 |
| `close` | 强制关闭当前正在展示的表单（算作手动关闭，ref = 0） |

---

## 5. 侦听器

```
systemevent listen <eventName: string> <funcName: string> <eventCode: string> [onErrorCode: string]
systemevent destroy <funcName: string>
systemevent list [eventName: string]
systemevent query <funcName: string>
```

侦听器实质上是一个具名的回调函数，MOD 在引擎事件触发时调用它。同一个事件下可以挂载注册多个侦听器，用名字区分。

ModSDK 将引擎事件分为两类：

| 分类 | 触发位置 | HPL 可用性 |
|------|---------|:--:|
| **服务端事件**（`Server*Event`） | 引擎服务端逻辑线程 | ✅ 全部可用 |
| **客户端事件**（`Client*Event`） | 玩家本地客户端 | ❌ MOD 不注册客户端事件侦听器 |

部分事件通过设置 `args` 中的特定字段可阻止原行为生效。最常见的是设置 `cancel=True`，部分事件使用 `ret`、`damage=0` 等其他字段。具体事件的可取消性及取消方式，查 ModSDK 事件文档中对应事件的条目。

### listen

注册事件侦听器，直接落盘。同名侦听器重复 `listen` 会抛异常——更新侦听器须先 `destroy` 再 `listen`

| 参数 | 说明 |
|------|------|
| `<eventName: string>` | 引擎事件标识符。如 `ServerChatEvent`、`AddServerPlayerEvent` 等 |
| `<funcName: string>` | 侦听器唯一标识名。用于后续 `query` / `destroy` |
| `<eventCode: string>` | 事件处理代码。注入 `args` 变量（`Ptr[Map]`，事件回调参数字典） |
| `[onErrorCode: string]` | 异常降级代码。注入 `error`（`Str`）与 `args`（`Ptr[Map]`） |

**规则**：

- 同一事件可注册多个侦听器，但调用顺序与注册先后顺序无关，且无法推算。
- 同一事件注册多个侦听器时，注入的 `args` 为同一个对象的别名。
- 若某个侦听器把 `args['cancel']` 置为 True，剩余尚未调用的侦听器不再调用（只判定 cancel，其他键无效）；`eventCode` 与 `onErrorCode` 里的修改同等生效。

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

自定义函数是一段具名的 HPL 代码，注册后可经命令或 API 调用。

### add

注册一段 HPL 代码为自定义函数，直接落盘。同名函数重复 `add` 会抛异常——更新函数须先 `remove` 再 `add`。

> 除非必要，否则不使用 API 注册（`function.register`，04c）——注册一律走本命令。

### call

**命令调用**：

| 参数 | 说明 |
|------|------|
| `<executor: target>` | 命令执行者，必须是唯一匹配一个实体的选择器 |
| `<position: x y z>` | 命令执行点；通常用 `~ ~ ~` 继承当前位置 |
| `<name: string>` | 已注册的自定义函数名 |

聊天栏执行 `customfunction call` 时，若被调函数抛异常，用户的聊天栏将展示错误信息。

**接口调用**：

| 接口 | 描述 | 是否支持传参 |
|------|------|------|
| `function.call` | 调用自定义函数 | 是 |
| `function.try` | 调用自定义函数（安全） | 是 |
| `utils.async_run_func` | 调用自定义函数（异步） | 是 |

使用 API 调用函数，且传递至少一个参数时，注入 `args` 变量（`Ptr[Tuple]`，调用参数列表）。实参按直接值语义存入，元素都是基本值；句柄原样作为整数存入。

`function.call` 调用的函数若抛异常，则该 API 抛异常，异常信息可见被调函数出错行。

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

```
commandblockoutput <commandBlockPosition: x y z>
```

读取目标命令方块的 `LastOutput` NBT 并以长表单展示，该命令可以查看由命令方块执行的命令的完整报错。目标坐标须为命令方块实体。

### 7.3 debug

在 HPL 代码中通过 `{func, debug.xxx(...)}` 调用。完整签名见 04c_internal_api.md。
