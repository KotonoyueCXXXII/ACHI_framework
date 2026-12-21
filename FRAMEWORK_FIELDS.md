# 框架字段参考

> 本文只说明 Achi 自己定义的字段：文件头元数据与表单缩进文档。HPL 语法、API 语义见 [LANGUAGE/](LANGUAGE/)。

## 注释约定

框架源码统一用斜杠注释，不用字符串语句充当注释。

- 文件顶部用 `/* ... */`：先写签名或 `Event:` / `Name:` / `Type:` 元数据，空一行后写描述；描述始终放在块注释末尾。
- 正文中的分节说明用 `// 标题`，不加 `====` 之类的装饰线。

```hpl
/*
utils/enqueue(
  msg: Str
) -> Bool

向日志缓冲队列追加一条消息，附 HH:MM:SS 时间前缀。
*/
```

## 1. 元数据字段

注册信息写在 `.hpl` 文件开头的块注释中。键独占一行，值写在下一行并缩进。下面示例列出全部可用字段，按目录只写适用的。

```hpl
/*
Type:
  long

Event:
  ServerChatEvent

Name:
  custom_name

用途说明。
*/
```

| 字段 | 适用目录 | 必填 | 作用 |
|---|---|---|---|
| `Event:` | `02_events/` | 是 | 指定 `systemevent listen` 的事件名 |
| `Type:` | `04_forms/` | 是 | 表单类型：`long` / `modal` / `popup` |
| `Name:` | `01_init/`、`02_events/`、`03_functions/`、`04_forms/` | 否 | 覆盖默认注册名 |

补充规则：

- 只解析文件开头的第一个块注释
- 默认注册名：`01_init/`、`02_events/` 取文件名，`03_functions/`、`04_forms/` 取相对路径；写了 `Name:` 就用 `Name:` 的值
`02_events/` 的侦听器由构建**自动补默认 onerror**，源码里不用写。模板中的 `EVENT`、`LISTENER` 会替换为事件名和侦听器名：

```hpl
_ = {func, command.fast_set('@p', True)}
msg = '§aEVENT - §bLISTENER\n§c' + error
cmd = 'tellraw @a {"rawtext":[{"text":' + {func, json.fast_dumps(msg)} + '}]}'
_ = {command, cmd}
return True
```

表单的 `OnError:` 不会自动补，需要自己在表单源文件里写。

## 2. 表单顶层字段

字段名必须使用规范拼写：首字母大写，多词使用驼峰，如 `OnSubmit:`、`StepSlider:`。

| 字段 | 适用表单 | 生成内容 | 说明 |
|---|---|---|---|
| `Title:` | 全部 | `title` 属性 | 省略时默认返回表单名 |
| `Content:` | `long` / `popup` | `content` 属性 | `modal` 不支持 |
| `Button1:` | `popup` | `button1` 属性 | 确定按钮文本，代码块直接返回文本 |
| `Button2:` | `popup` | `button2` 属性 | 取消按钮文本，代码块直接返回文本 |
| `OnSubmit:` | 全部 | `customform onsubmit` | 提交回调 |
| `OnCancel:` | 全部 | `customform oncancel` | 关闭回调 |
| `OnError:` | 全部 | `customform onsubmit` 的第三参数 | 提交回调异常处理；注入 `error` |

### OnSubmit

全局 `OnSubmit:` 是表单提交时执行的代码块，所有表单都可写。它用 `{ref, ...}` 读取提交结果；返回值会被忽略，示例通常仍写 `return True`。

```hpl
OnSubmit:
  if {ref, bool, 1}:
    _ = {command, 'say 确定'}
  else:
    _ = {command, 'say 取消'}
  fi
  return True
```

这段代码位于整个提交体的最后：在它之前，模态表单各元素的 `OnSubmit:`（见 §4.2）和 `long` 表单按钮的 `OnSelect:` 分发链（见 §4.3）已经按顺序拼入。`{ref, ...}` 的完整写法见 [03 §4.5](LANGUAGE/03_mod.md)。

### OnCancel

`OnCancel:` 中可读取关闭原因：

```hpl
reason = {ref, int, -1}
```

- `0`：玩家手动关闭
- `1`：玩家正忙或 UI 被占用
- `2`：退出游戏

### OnError

`OnError:` 只在提交回调抛异常时执行，自动注入 `error`（Str）。常见写法：

```hpl
OnError:
  _ = {func, function.call('utils/showError', error)}
```

## 3. 表单条目元素

各类表单支持的条目元素（能力与限制见 [03 §4.3](LANGUAGE/03_mod.md)）：

| 适用表单 | 元素 | 术语 | 有值 | 交互 |
|---|---|---|---|---|
| `long` | `Button` | 按钮 | 否 | 可以 |
| `long` / `modal` | `Label` | 普通文本 | 否 | 不可以 |
| `long` / `modal` | `Header` | 大字文本 | 否 | 不可以 |
| `long` / `modal` | `Divider` | 分割线 | 否 | 不可以 |
| `modal` | `Input` | 输入框 | 是（str） | 可以 |
| `modal` | `Toggle` | 开关 | 是（bool） | 可以 |
| `modal` | `Dropdown` | 下拉框 | 是（int） | 可以 |
| `modal` | `Slider` | 隐式步进滑块 | 是（float） | 可以 |
| `modal` | `StepSlider` | 显式步进滑块 | 是（int） | 可以 |

> 表中“取值类型”是 `{ref, <type>, <index>}` 的语言标记，仍写小写 `str` / `bool` / `int` / `float`；它与类型标注的 PascalCase 是两套写法。

`popup` 没有条目元素；它的两个按钮是顶层元素，见 §2。

## 4. 表单元素属性字段

各元素的属性支持情况（属性行为与限制见 [03 §4.4](LANGUAGE/03_mod.md)）：

| 元素 | 属性 | 回调 | 子项 |
|---|---|---|---|
| `Button` | `Text:` / `Icon:` | `OnSelect:` | 无 |
| `Label` | `Text:` | 无 | 无 |
| `Header` | `Text:` | 无 | 无 |
| `Divider` | 无 | 无 | 无 |
| `Input` | `Text:` / `Default:` / `Placeholder:` / `Tooltip:` | `OnSubmit:` | 无 |
| `Toggle` | `Text:` / `Default:` / `Tooltip:` | `OnSubmit:` | 无 |
| `Dropdown` | `Text:` / `Default:` / `Tooltip:` | `OnSubmit:` | `Option:` |
| `Slider` | `Text:` / `Default:` / `Min:` / `Max:` / `Step:` / `Tooltip:` | `OnSubmit:` | 无 |
| `StepSlider` | `Text:` / `Default:` / `Tooltip:` | `OnSubmit:` | `Step:` |

> `Label` 和 `Header` 的显示文本属性都写 `Text:`；底层分别生成 `editlabel ... label` 和 `editlabel ... header`。

### 4.1 元素子项

`Dropdown` 的 `Option:` 和 `StepSlider` 的 `Step:` 是可以重复的子项，每出现一次追加一项，返回值必须是 `Str`。其他属性每个元素只能出现一次。`Slider` 的 `Step:` 是数值属性，不是子项。

```hpl
Dropdown:
  Text:
    return '难度'
  Option:
    return '简单'
  Option:
    return '困难'

StepSlider:
  Text:
    return '速度'
  Step:
    return '慢'
  Step:
    return '快'
```

每个 `Option:` 生成一条 `editdropdown ... append`，每个 `Step:` 生成一条 `editstepslider ... append`。

### 4.2 元素级 OnSubmit

模态表单里，编译器会在每个元素的 `OnSubmit:` 开头自动拼一行 `arg = {ref, <type>, <元素索引>}`，然后按元素顺序接上用户代码。`<元素索引>` 按元素段顺序计算（含 `Divider` / `Label` / `Header`）。

源文件：

```hpl
Input:
  Text:
    return '名字'
  OnSubmit:
    name = arg

Divider:

Toggle:
  Text:
    return '加前缀'
  OnSubmit:
    withPrefix = arg

OnSubmit:
  return name + ':' + str(withPrefix)
```

写进 `install.mcfunction` 的实际一行（表单名 `f`）：

```text
customform onsubmit "f" "arg = {ref, str, 0} | name = arg | arg = {ref, bool, 2} | withPrefix = arg | return name + ':' + str(withPrefix)"
```

`arg` 在拼接后的回调里是普通变量，会被后面元素依次覆盖；想要其他元素的值，在全局 `OnSubmit:` 里写完整的 `{ref, <type>, <索引>}`。

### 4.3 按钮分发链

`long` 表单的 `Button:` 可以写 `OnSelect:`。所有按钮的 `OnSelect:` 会被拼成一条 `if / elif {ref, bool, <按钮索引>}` 分发链，放在全局 `OnSubmit:` 之前。

源文件：

```hpl
Button:
  Text:
    return '确认'
  OnSelect:
    result = 'confirm'

Button:
  Text:
    return '取消'
  OnSelect:
    result = 'cancel'

OnSubmit:
  return result
```

写进 `install.mcfunction` 的实际一行（表单名 `f`）：

```text
customform onsubmit "f" "if {ref, bool, 0}: | result = 'confirm' | elif {ref, bool, 1}: | result = 'cancel' | fi | return result"
```

`popup` 的 `Button1:` / `Button2:` 是顶层字段，没有 `OnSelect:`，不会生成分发链。点击结果在全局 `OnSubmit:` 中读取：`{ref, bool, 1}` 是 `Button1`，`{ref, bool, 0}` 是 `Button2`。

`OnSelect:` 和元素级 `OnSubmit:` 都不是独立回调，而是拼进同一个提交体的代码块。不要在它们里面 `return`，否则会直接结束整个提交，跳过后面的分发链或全局 `OnSubmit:`。
