# 01 — HPL 语言参考

> HPL 语言参考，只讲语法与语义，也不展开宿主或 API 的实现与特性。不将 HPL 视为 Python 子集，而作为全新语言讲解。

---

## 1. 概述

HPL 是模组**自定义菜单**内置的动态类型命令式 DSL，用于向宿主定义响应与逻辑。

> [模组详情见 Github](https://github.com/Happy2018new/nemc-form-script)

## 2. 数据类型

**基本类型**——四种，有字面量：

| 类型 | 字面量 | 备注 |
|------|--------|------|
| `Int` | `42`、`-7`、`0` | 范围 32 位有符号整数 |
| `Bool` | `True`、`False` | |
| `Float` | `3.14`、`-0.5` | |
| `Str` | `'hi'`、`'你好'` | 仅单引号。转义见 03 §3 |

**宿主侧对象**——`Slice` / `Map` / `Tuple` / `Set`，及 datetime、uuid 一族，无字面量，HPL 通过宿主暴露的句柄间接持有（详见 02）。

## 3. 表达式基础

表达式的最小单元有四类：

| 形式 | 语法 | 求值结果 |
|------|------|---------|
| 字面量 | `42`、`'hi'`、`True` | 本身 |
| 变量引用 | `foo` | 已赋的值 |
| 强制类型转换 | `int(expr)`、`str(expr)` 等 | 转换后的值 |
| 内建表达式 | *见下表* | - |

内建表达式是 HPL 访问运行时能力的唯一语法入口。内建表达式共五类，统一写成 `{kind, ...}`（详见 03）。

| 类型 | 语法 | 返回 | 语义 |
|------|------|------|------|
| `command` | `{command, <cmd: Str>}` | Int (0/1) | 执行 MC 命令。返回结果（成功与否） |
| `selector` | `{selector, <selector: Str>}` | Str | 解析目标选择器，输出实体名字，以逗号分隔。无匹配返 `''` |
| `score` | `{score, <target: Str>, <scoreboard: Str>}` | Int | 读记分板。`target` 为目标选择器（不支持虚拟实体），`'*'` = 执行者自身。不存在返 0 |
| `ref` | `{ref, <type: int/bool/float/str>, <index: Int>}` | Raw | 读表单响应。`index` 为 -1 时读响应的直接值，见 03 §4.5。仅表单回调可用 |
| `func` | `{func, module.name(<*arg: expr>)}` | 由被调接口决定 | 调用内置接口。`module.name` 为字面标识符；只支持位置传参；可调接口见签名 04 |

> 类型标注使用 PascalCase（`Int` / `Bool` / `Float` / `Str`）；但 `{ref, <type>, <index>}` 的 `<type>` 是语法标记，仍写小写 `int` / `bool` / `float` / `str`。`int()`、`str()` 等转换函数也保持小写。

参数槽本身是表达式，求值结果类型符合标注即可——字面量、变量引用、拼接、嵌套内建表达式均合法：

```hpl
str({func, maps.ptr_exist(mp, {func, object.ref('key')})})
{func, entity.SetExtraData(worldId, 'k', {func, maps.new(False)}, True, False)}
```

## 4. 运算符与表达式

| 类别 | 运算符 | 返回 | 特性 |
|------|--------|------|---------|
| 算术 | `+` `-` `*` `/` | Int/Float | Python 原生语义 |
| 比较 | `>` `<` `>=` `<=` `==` `!=` | Bool | 遵循 Python 规则，但不可连用 |
| 逻辑 | `and` `or` `not` `in` | 短路值/Bool | Python 原生语义 |
| 字符串 | `+`（拼接）、`*`（重复）、`in`（子串） | Str/Bool | Python 原生语义 |

**类型契约**——`-`、`/` 仅接受 `Int/Float`；`+` 接受 `Int/Float` 或 `Str + Str`；`*` 接受 `Int/Float` 或 `Str * Int`；比较、`and`、`or`、`not`、`in` 沿用 Python 的操作数规则。

## 5. 语句

**有且仅此两种语句分隔符——物理换行与 `|`**。字符串字面量可以物理跨行，行内换行也可用 `\n` 转义。

| 类别 | 形式 | 说明 |
|------|------|------|
| 赋值 | `var = expr` | 值被 `=` 消费，赋值即声明，引用未赋值的变量抛异常 |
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

> 无块级作用域

## 7. 错误与异常

HPL 的运行期报错会直接导致执行终止，并携带错误信息沿调用链向上传递；也可能直接执行降级代码（对于部分运行环境）。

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
| 首行 | 运行时错误为 `Runtime Error.`；注册期错误为 `Syntax Error` |
| `- Error -` | 错误详情 |
| `- Condition -` | 出错的条件分支，仅条件分支内部代码出错时显示；循环结构内出错为 `- For Loop -` |
| `- Code -` | 出错的代码行 |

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
