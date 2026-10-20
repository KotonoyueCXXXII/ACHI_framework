# 08 — 类型标注与 DirtyRaw

> 本文件定义 HPL 文档/签名里使用的类型标注层次，重点说明 `DirtyRaw`。
> 它是**静态检查用**的规范：不改变运行时，只约束检查器如何判断兼容性。
> 现有实现尚未加入 `DirtyRaw`，落地清单见文末。

## 1. 为什么需要 DirtyRaw

HPL 的句柄在运行时就是 `int`：

```text
object.ref(x)        → int
maps.new(False)      → int
entity.GetExtraData  → int
```

因此同一个 `int` 可能是：

- 普通整数（计数、索引、类型码、分数）
- 句柄整数（指向 Map / Slice / Tuple / 实体对象…）

**静态检查无法仅凭 `int` 判断它是不是句柄。** 如果直接把 `int` 当成“可能是句柄”，会让所有整数参数都失去检查能力；如果直接当成“普通整数”，又无法表达“这个位置允许传句柄”。

`DirtyRaw` 就是为这个灰区准备的：

```text
DirtyRaw = Raw / Ptr[Any]
```

- `Raw`：干净的标量，确定不是句柄
- `Ptr[T]`：句柄，语义上不是普通标量
- `DirtyRaw`：两者皆有可能，静态不可判定

## 2. 运行时表示与语义类型

| 语义类型 | 运行时是什么 | 说明 |
|---|---|---|
| `Any` | 任意运行时值 | 顶层类型；包含 `DirtyRaw`、`None` 等 |
| `DirtyRaw` | `int / bool / float / str` | 可能是干净标量，也可能是句柄 int |
| `Raw` | `int / bool / float / str` | 干净标量，**确定不是句柄** |
| `Ptr[T]` | `int` | 句柄，指向 `T`；语义上不是普通整数 |
| `None` | `None` | 空值 |

关系：

```text
Raw      ⊂ DirtyRaw
Ptr[T]   ⊂ DirtyRaw
DirtyRaw ⊂ Any
None     ⊂ Any

Raw ∩ Ptr = ∅        （语义上互斥）
```

注意：

- `DirtyRaw` 不是新的运行时值，只是 `Raw / Ptr[Any]` 的联合
- `Ptr[T]` 的目标类型来自接口签名或函数签名，**检查器相信这个标注**
- 静态检查不做指向分析，无法证明一个 `DirtyRaw` 到底指向什么

## 3. 为什么 int 不特殊

`int` 就是 `Raw` 的一个成员：

```text
Raw = int / bool / float / str
```

- 普通整数、索引、计数、分数、类型码：`int`
- 句柄整数：`Ptr[T]`
- 不知道是哪种：`DirtyRaw`

所以：

- `int → Ptr` 报错：普通整数不是句柄
- `Ptr → int` 报错：句柄不是普通整数
- `DirtyRaw → Ptr` / `DirtyRaw → int` 放行：无法证明

如果某个接口确实“既接受普通整数，也接受句柄”，应把参数标成 `DirtyRaw`，而不是依赖“int 可能是句柄”。

## 4. 兼容规则

`✓` = 确定兼容；`✗` = 确定不兼容；`?` = 无法证明，检查器放行。

| expected ↓ / actual → | Raw | DirtyRaw | int | str | bool | float | Ptr[T] | None | Any |
|---|---|---|---|---|---|---|---|---|---|
| `Raw` | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ |
| `DirtyRaw` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ |
| `int` | ? | ? | ✓ | ✗ | ? | ✗ | ✗ | ✗ | ✓ |
| `str` | ? | ? | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ |
| `bool` | ? | ? | ? | ✗ | ✓ | ✗ | ✗ | ✗ | ✓ |
| `float` | ? | ? | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ |
| `Ptr[T]` | ✗ | ? | ✗ | ✗ | ✗ | ✗ | 比较 T | ✗ | ✓ |
| `None` | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ |
| `Any` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

补充：

- `float` 接受 `int`：数值拓宽
- `bool` 与 `int`：`?`（Python 中 bool 是 int 子类，HPL 类型层保留区分；避免误报）
- `Ptr[Any]` 接受任意 `Ptr[T]`
- `Ptr[T]` 接受 `Ptr[Any]`：目标未知，放行
- `Ptr[Map]` vs `Ptr[Slice]`：两侧目标都明确时，`✗`
- `DirtyRaw` 不含 `None`；位置可能为空时写 `DirtyRaw / None`

## 5. 对 API 的影响

### 5.1 明确接受“整数或句柄”的接口

```text
object.is_ptr(ptr: DirtyRaw) -> bool
```

它本来就是用来测试“这个整数是不是句柄”，所以应接受 `Raw` 或 `Ptr`。

其余 `int` 参数仍保持 `int`：索引、数量、计分板值、类型码等。把 `Ptr` 传进去应报错。

### 5.2 只接受干净值的接口

以下参数应保持 `Raw`，检查器会对 `Ptr` 实参报错：

```text
maps.set(value: Raw)
slices.append(value: Raw)
slices.set(value: Raw)
object.ref(obj: Raw)
json.fast_dumps(obj: Raw)
```

这是语义约定：容器里应存直接值；存句柄应改用 `ptr_*`。运行时可能接受句柄 int，但会静默丢失句柄语义，检查器应尽量拦住确定的 `Ptr`。

### 5.3 只接受句柄的接口

```text
object.deref(ptr: Ptr[Any])
object.pin(ptr: Ptr[Any])
maps.ptr_get(self: Ptr[Map], ...)
slices.ptr_get(self: Ptr[Slice], ...)
```

传入 `Raw` / `int` / `str` 等干净值应报错；传入 `DirtyRaw` 放行（无法证明）。

### 5.4 转换函数

```hpl
n = int(handle)
```

- `int(干净标量)` → `int`
- `int(Ptr)` / `int(DirtyRaw)` / `int(Any)` → `DirtyRaw`
- `str(Ptr)` / `float(Ptr)` / `bool(Ptr)` → 对应干净类型

只有 `int()` 会保留“可能是句柄整数”的语义；其他转换产生干净值。

## 6. function.call 与 args

```text
function.call(funcName: str, *args: Any) -> Any
function.try(funcName: str, *args: Any) -> Ptr[Tuple[Any, str]]
```

- `*args: Any`：参数可能是干净值、句柄、`None`
- 返回 `Any`：被调函数可能返回直接值、pinned 句柄、`None`
- `function.try` 的 `(result, error)` 中，`result` 为 `Any`

函数体里：

```hpl
target = {func, tuple.get(args, 1)}
```

- 有函数签名：`tuple.get(args, i)` 返回第 i 个参数的声明类型
- 无函数签名：返回 `DirtyRaw`（可能含句柄）
- 普通元组 `tuple.get(t, i)`：仍返回 `Raw`

`args` 本身是 `Ptr[Tuple]`，元素不保留运行时类型信息；签名是恢复语义的唯一依据。

## 7. Signature 写法

在函数文件头块注释里使用单行 `Signature:`：

```hpl
/*
给玩家发消息。

Signature:
  (playerId: str, target: DirtyRaw, *cmds: str) -> bool
*/
```

规则：

- 只写参数与返回类型，不写函数名
- 只支持位置参数，与 `function.call` 一致
- `= 默认值` 只表示可省略，运行时不会注入默认值
- `*rest: T` 只能是最后一个参数
- 返回类型必写；不确定时用 `Any` 或 `DirtyRaw`

标注选择：

| 标注 | 含义 | 示例 |
|---|---|---|
| `Raw` | 干净直接值 | 字符串、数字、布尔 |
| `DirtyRaw` | 直接值或句柄 | `args` 元素、上下文参数 |
| `Ptr[T]` | 句柄 | 容器、实体数据、pinned 返回 |
| `Any` | 完全未知 | 动态返回、暂无签名 |

示例：

```hpl
/*
Signature:
  (playerId: str, target: DirtyRaw) -> bool
*/
```

```hpl
/*
Signature:
  (code: Raw) -> str
*/
```

```hpl
/*
Signature:
  (playerId: str) -> Ptr[Map[str, Any]]
*/
```

## 8. 检查器行为

检查器只报**确定不兼容**：

```text
Raw  → Ptr       报错
Ptr  → Raw       报错
str  → Ptr       报错
Ptr  → str       报错
Ptr[Map] → Ptr[Slice]  报错
None → Raw/Ptr/DirtyRaw  报错
DirtyRaw → Raw/Ptr/int/str  放行（无法证明）
Any → 任意        放行
```

`Raw ↔ DirtyRaw` 两个方向都放行：`DirtyRaw` 可能是干净的，也可能不是；静态无法证明。

## 9. 文档审计清单

| 位置 | 现状 | 目标 |
|---|---|---|
| `LANGUAGE/01_hpl_core.md` `{func}` | 返回“基本类型” | 返回 `Any` |
| `LANGUAGE/04c_internal_api.md` `function.call` | `-> Raw` | `-> Any` |
| `LANGUAGE/04a_python_api.md` | 只有 `Raw` / `Any` | 增加 `DirtyRaw`；明确 `Raw` 干净、`int` 无特殊 |
| `LANGUAGE/04a_python_api.md` `object.is_ptr` | `ptr: int` | `ptr: DirtyRaw` |
| `LANGUAGE/04a_python_api.md` `tuple.get` | `-> Raw` | 保持 `Raw`，注明 `args` 例外 |
| `LANGUAGE/07_审查清单.md` §10 | “参数全部视为基本类型打包” | “运行时值打包；句柄以 int 存在；用 `DirtyRaw` 表达两者皆可” |
| `LANGUAGE/02_handle_system.md` | 句柄是 int | 补充 `args` 可携带句柄 int |
| `LANGUAGE/03_engine_contract.md` §6 | 参数包装 tuple | 补充句柄以 int 存入，类型信息不保留 |
| `object.deref` | `-> Raw` | 待核实 None 句柄；可能需要 `Raw / None` |

## 10. 未决项

1. `tuple.get(args, i)` 无签名时返回 `DirtyRaw` 还是 `DirtyRaw / None`？
2. `function.call` 返回 `Any` 还是 `DirtyRaw / None`？
3. `object.deref` 对 None 句柄返回直接 `None` 还是别的？
4. `object.raw_type` 等“检查原始类型”的接口是否应接受 `DirtyRaw`？
5. `bool` 作为 `int` 参数是否放行（Python 语义 vs HPL 类型严格性）？

## 11. 落地清单

- [ ] `scripts/lang/types.py` 增加 `DIRTY_RAW`、`DirtyRaw` 解析
- [ ] 兼容表按本文实现，删除 `int` 特判
- [ ] `int()` 转换规则
- [ ] `function.call` 无签名返回 `Any`
- [ ] `tuple.get(args, i)` 特判
- [ ] `Signature:` 解析与调用侧参数检查
- [ ] 文档审计表逐项修正
- [ ] 测试：`Raw↔Ptr`、`DirtyRaw↔Ptr`、`int↔Ptr`、`str↔Ptr`、`Ptr[T]↔Ptr[U]`、`None` 边界
- [ ] 可选：`--require-signatures` / `doctor` 覆盖率报告
