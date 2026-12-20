# 框架字段参考

> 本文只说明 Achi 自己定义的字段：文件头元数据与表单缩进文档。HPL 语法、API 语义见 [LANGUAGE/](LANGUAGE/)。

## 注释约定

框架源码统一用斜杠注释，不用字符串语句充当注释。

- 文件顶部用 `/* ... */`：先写签名或 `Event:` / `Name:` / `Type:` 元数据，空一行后写描述；描述始终放在块注释末尾，不再单列 `Args:` / `Returns:`。
- 正文中的分节说明用 `// 标题`，不加 `====` 之类的装饰线。

```hpl
/*
utils/enqueue(
  msg: Str
) -> Bool

向日志缓冲队列追加一条消息，附 HH:MM:SS 时间前缀。
*/
```

## 1. 文件头元数据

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
- 默认注册名取路径（如 `04_forms/admin/panel.hpl` → `admin/panel`）；写了 `Name:` 就用 `Name:` 的值，表单也一样
- `Args:`、`Returns:` 等只作为源码注释，不参与构建
- `02_events/` 的侦听器由构建**自动补默认 onerror**（[07 §1](DOCS/07_审查清单.md) 模板：`§4事件 - 侦听器` + `error` 文本打到聊天栏），源码里不用写
- 表单的 `OnError:` 不会自动补，需要自己在表单源文件里写

## 2. 表单缩进层级

| 缩进 | 内容 |
|---|---|
| 0 | 顶层字段或元素段，如 `Title:`、`Button:` |
| 2 | 元素段内的子键，如 `Text:`、`OnSubmit:` |
| ≥4 | 子键对应的 HPL 代码行 |

字段名必须使用规范拼写：首字母大写，多词使用驼峰，如 `OnSubmit:`、`StepSlider:`。

## 3. 表单顶层字段

| 字段 | 适用表单 | 生成内容 | 说明 |
|---|---|---|---|
| `Title:` | 全部 | `title` 属性 | 省略时默认返回表单名 |
| `Content:` | `long` / `popup` | `content` 属性 | `modal` 不支持 |
| `OnSubmit:` | 全部 | `customform onsubmit` | 提交回调 |
| `OnCancel:` | 全部 | `customform oncancel` | 关闭回调 |
| `OnError:` | 全部 | `customform onsubmit` 的第三参数 | 提交回调异常处理；注入 `error` |

### OnSubmit 的执行顺序

表单提交体按固定顺序拼接：

```text
各元素自己的 OnSubmit（按元素顺序）
→ 按钮分发链（long Button / popup Button1/2）
→ 全局 OnSubmit
```

因此：

- 元素级 `OnSubmit:` 负责读取自己的值、校验和归一化
- 全局 `OnSubmit:` 负责最后的组装、发送和返回
- `OnSelect:` 由解析器生成 `if / elif` 分发链，是内联分支而不是独立回调
- `OnSelect:` 中禁止 `return`；否则会提前结束整个提交回调，跳过全局 `OnSubmit`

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

## 4. 表单元素

| 元素 | 可用表单 | 有值 | 子键 |
|---|---|---|---|
| `Button` | `long` | 否 | `Text` / `Icon` / `OnSelect` |
| `Button1` | `popup` | 否 | `Text` / `OnSelect` |
| `Button2` | `popup` | 否 | `Text` / `OnSelect` |
| `Label` | `long` / `modal` | 否 | `Label` |
| `Header` | `long` / `modal` | 否 | `Header` |
| `Divider` | `long` / `modal` | 否 | 无 |
| `Input` | `modal` | 是（str） | `Text` / `Default` / `Placeholder` / `Tooltip` / `OnSubmit` |
| `Toggle` | `modal` | 是（bool） | `Text` / `Default` / `Tooltip` / `OnSubmit` |
| `Dropdown` | `modal` | 是（int） | `Text` / `Default` / `Tooltip` / `Option` / `OnSubmit` |
| `Slider` | `modal` | 是（float） | `Text` / `Default` / `Min` / `Max` / `Step` / `Tooltip` / `OnSubmit` |
| `StepSlider` | `modal` | 是（int） | `Text` / `Default` / `Tooltip` / `Step` / `OnSubmit` |

> 表中“取值类型”是 `{ref, <type>, <index>}` 的语言标记，仍写小写 `str` / `bool` / `int` / `float`；它与类型标注的 PascalCase 是两套写法。

`popup` 使用两个固定按钮元素 `Button1` / `Button2`，不使用通用 `Button` 元素。每个按钮必须写 `Text:`，可选写 `OnSelect:`。

```hpl
Type:
  popup

Title:
  return '确认'

Content:
  return '要执行吗？'

Button1:
  Text:
    return '确定'
  OnSelect:
    _ = {func, function.call('some/confirm')}

Button2:
  Text:
    return '取消'

OnSubmit:
  if {ref, bool, 1}:
    // Button1 被点击
  else:
    // Button2 被点击
  fi
  return True
```


## 5. 元素子键

| 子键 | 含义 | 生成指令 |
|---|---|---|
| `Text:` | 元素显示文本 | `edit<type> ... text` |
| `Label:` | 纯文本标签内容 | `editlabel ... label` |
| `Header:` | 标题文本 | `editlabel ... label` |
| `Default:` | 默认值 | `edit<type> ... default` |
| `Placeholder:` | 输入框占位文本 | `editinput ... placeholder` |
| `Tooltip:` | 悬停提示 | `edit<type> ... tooltip` |
| `Icon:` | 按钮图标 | `editbutton ... icon` |
| `Min:` / `Max:` | 滑块最小/最大值 | `editslider ... min/max` |
| `Step:`（Slider） | 滑块步进间隔 | `editslider ... step` |
| `Step:`（StepSlider） | 一个步进选项 | `editstepslider ... append` |
| `Option:` | 下拉框选项 | `editdropdown ... append` |
| `OnSelect:` | 按钮分支代码 | 进入按钮分发链；禁止 `return`，否则跳过全局 `OnSubmit` |
| `OnSubmit:` | 有值元素的取值/校验代码 | 拼入提交体；禁止 `return`，否则跳过全局 `OnSubmit` |

只有 `Option:` 与 `StepSlider` 的 `Step:` 可以重复；其他字段每处只能出现一次。

## 6. `ref` 在元素 OnSubmit 中

元素级 `OnSubmit:` 读取表单值时，`ref` 必须写完整形式：

```hpl
{ref, <type>, <元素索引>}
```

- 索引 = 元素段顺序，包含 `Divider` / `Label` / `Header`
- 类型必须与元素值类型一致
- 只能读取有值元素；指向无值元素会报错
- 元素级 `OnSubmit:` 可用多行代码完成取值、判空、范围和格式处理

## 7. 禁止 return 的拼接字段

有些字段不是独立回调，而是被框架拼进同一个提交回调。它们内部一旦 `return`，会直接结束整个提交，后面的提交代码不再执行。

| 字段 | 表单 | 原因 |
|---|---|---|
| `OnSelect:` | `long` / `popup` | 被拼进按钮分发链，后面还有全局 `OnSubmit` |
| 元素级 `OnSubmit:` | `modal` | 被拼在各元素提交段中，后面还有按钮链和全局 `OnSubmit` |

规则：

- 这两个字段只做取值、校验、归一化和变量赋值，不要 `return`
- 需要提前结束逻辑时，用 `if / fi` 控制，把最终结果留给全局 `OnSubmit`

信息表单的 `Button1:` / `Button2:` 中，`Text:` 是按钮文本的渲染属性，必须返回文本；`OnSelect:` 则会被拼进提交体，同样禁止 `return`。
