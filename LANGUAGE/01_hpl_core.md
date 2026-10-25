# 01 — HPL 语言参考

> 本层讲 HPL 这门语言自身的语法与语义。不与 Python 经验互推——块界定、字符串、运算求值均为独立规定。

---

## 1. 概述

HPL 是嵌入 Minecraft 网易版的动态 DSL，源码依靠斜杠命令写入存档，由 form_script 栈式 VM 解析执行。

## 2. 数据类型

**基本类型**——四种，有字面量：

| 类型 | 字面量 | 备注 |
|------|--------|------|
| `Int` | `42`、`-7`、`0` | 范围 32 位有符号整数 |
| `Bool` | `True`、`False` | |
| `Float` | `3.14`、`-0.5` | |
| `Str` | `'hi'`、`'你好'` | 仅单引号。转义见 03 §3 |

**复杂类型**——`Slice` / `Map` / `Tuple` / `Set`，及 datetime、uuid 一族。无字面量，全部通过 `{func, ...}` 内建表达式调用容器接口操作（见 02）。

## 3. 表达式基础

表达式的最小单元有四类：

| 形式 | 语法 | 求值结果 |
|------|------|---------|
| 字面量 | `42`、`'hi'`、`True` | 本身 |
| 变量引用 | `foo` | 已赋的值 |
| 强制类型转换 | `int(expr)`、`str(expr)` 等 | 转换后的值 |
| 内建表达式 | *见下表* | - |

内建表达式共五类，统一写成 `{kind, ...}`。参数槽本身是表达式，标注约束求值结果类型——引擎强检查，类型不符直接报错：

| 类型 | 语法 | 返回 | 语义 |
|------|------|------|------|
| `command` | `{command, <cmd_text: Str>}` | Int (0/1) | 以当前命令上下文环境执行 MC 命令。无文本输出 |
| `selector` | `{selector, <selector_text: Str>}` | Str | 解析目标选择器，输出实体名字，以逗号分隔。无匹配返 `''` |
| `score` | `{score, <target: Str>, <scoreboard: Str>}` | Int | 读记分板。`target` 为目标选择器（不支持虚拟实体），`'*'` = 执行者自身。不存在返 0 |
| `ref` | `{ref, <type: int/bool/float/str>, <index: Int>}` | Raw | 读表单响应。`index` 为 -1 时读原始响应值，见 03 §4.5。仅表单回调可用 |
| `func` | `{func, module.name(<*arg: expr>)}` | DirtyRaw | 调用内置接口。`module.name` 为字面标识符；只支持位置传参，不支持关键字传参；各实参类型依函数签名（见 04a/04b/04c） |

> 类型标注使用 PascalCase（`Int` / `Bool` / `Float` / `Str`）；但 `{ref, <type>, <index>}` 的 `<type>` 是语言标记，仍写小写 `int` / `bool` / `float` / `str`。`int()`、`str()` 等转换函数也保持小写。

求值结果类型符合标注即可——字面量、变量引用、拼接、嵌套内建表达式均合法：

```hpl
str({func, maps.ptr_exist(mp, {func, object.ref('key')})})
{func, entity.SetExtraData(worldId, 'k', {func, maps.new(False)}, True, False)}
```

## 4. 运算符与表达式

| 类别 | 运算符 | 返回 | 特性 |
|------|--------|------|---------|
| 算术 | `+` `-` `*` `/` | Int/Float | Python 原生语义 |
| 比较 | `>` `<` `>=` `<=` `==` `!=` | Bool | **不可连用**, `>` → `<` → `>=` → `<=` → `==` → `!=` |
| 逻辑 | `and` `or` `not` `in` | 短路值/Bool | Python 原生语义 |
| 字符串 | `+`（拼接）、`*`（重复）、`in`（子串） | Str/Bool | `'a' + 'b'`→`'ab'`；`'ab' * 2`→`'abab'`；`'ba' in 'abab'`→`True` |

## 5. 语句

**有且仅此两种语句分隔符——物理换行与 `|`**。字符串字面量可以物理跨行，行内换行也可用 `\n` 转义。

| 类别 | 形式 | 说明 |
|------|------|------|
| 赋值 | `var = expr` | 值被 `=` 消费，不进入返回值 |
| 裸语句 | `expr` | 值隐式设为返回值 |
| return | `return <expr>` | 显式设返回值并终止。expr 不可省略——裸 `return` 是语法错误 |
| continue/break | `continue` / `break` | 仅循环内 |


## 6. 控制块

**条件分支**——`<cond>` 走标准 Python truthiness，`else` 和 `elif` 可选：

```
if <cond: expr>:
    ...
elif <cond: expr>:
    ...
else:
    ...
fi

if <cond: expr>: | ... | elif <cond: expr>: | ... | else: | ... | fi
```

**循环**——`<count>` 必须是 Int，表示循环次数；≤0 则零次。循环变量为 0 起始索引，常写作 `_`：

```
for var, <count: Int>:
    ...
    continue
    break
rof

for var, <count: Int>: | ... | continue | break | rof
```

## 7. 错误处理

无 `try/except`。三条替代路径：

- **onerror 回调**：表单/事件注册时可附 `<onerror>` 参数。注入 `error`(Str)
- **`function.try`**：安全调用，返回指向 `(result, error_str)` 二元 tuple 的句柄。成功时 error 为空串，失败时 result 为 0
- **`function.panic`**：主动抛恐慌，向上传播至 `function.try` 捕获

```
r = {func, function.try('riskyFunc', *args)}
val = {func, tuple.get(r, 0)}
err = {func, tuple.get(r, 1)}
```

**`error` 形态**：多行文本

```
Runtime Error in Condition.

- Error -
panic: 单引号: it's broken

- Condition -
if {ref, bool, 0}:

- Code -
_ = {func, function.panic('单引号: it\'s broken')}
```

| 段 | 内容 |
|---|---|
| 首行 | 摘要：`Runtime Error.`；条件求值出错时为 `Runtime Error in Condition.` |
| `- Error -` | 异常类型与消息，如 `panic: <msg>` |
| `- Condition -` | 出错的条件行，仅条件求值出错时出现 |
| `- Code -` | 出错的代码行 |

所以把 `error` 交给聊天栏或表单之前，要按多行文本处理（换行、引号、花括号都得转义）。

## 8. 注释

HPL 无注释语法——`//`、`#`、`/* */` 均不是注释符，写入即编译失败。注释用**裸语句**（§5）实现：字符串字面量独立成语句，求值只隐式设置返回值，无其他副作用：

```
'==== 这是一条注释 ===='
```

规则：

- 注释内容避免单引号、双引号、反斜杠——含它们就要按 03 §3 转义，多层嵌套时不可读
- 字面量可物理跨行（§5），长说明直接写：

```
'utils/get_score_private(
  target: Str,
  scoreboard: Str,
  as_str: Bool,
) -> Int / Str

该函数用于查找实体或虚拟实体在指定计分板下的分数
'
```
