# DirtyRaw 类型模型评估报告

> 状态：**评估报告，不是规范**。本报告不修改 `LANGUAGE/`、代码或构建行为，只评估现状、方案与影响，供决策使用。
> 评估对象：HPL 文档标注类型 `Raw` / `Any` / `Ptr` 与自定义函数签名。
> 相关实现：[src/achi/lang/types.py](src/achi/lang/types.py)、[src/achi/lang/infer.py](src/achi/lang/infer.py)、[src/achi/api.py](src/achi/api.py)。

## 1. 结论摘要

**推荐方案：`Raw` 保持干净，新增 `DirtyRaw = Raw / Ptr[Any]`，`Int` 不承担“可能是句柄”的特殊语义。**

核心理由：

1. 运行时句柄是 `Int`，静态检查无法仅凭 `Int` 判断它是不是句柄。
2. 但“无法判断”不应让所有 `Int` 失去检查能力；歧义应集中在**一个显式类型**上。
3. `DirtyRaw` 正好表达“干净直接值或句柄，二者皆有可能”，让签名可以区分：
   - 只接受干净值 → `Raw`
   - 只接受句柄 → `Ptr[T]`
   - 两者都接受 → `DirtyRaw`
   - 完全未知 → `Any`

**不推荐**：

- 把 `Raw` 本身改成“脏 raw”：会失去“干净值”的表达能力，签名无法再约束 `Ptr → Raw`
- 让 `Int` 表示“可能是句柄”：会污染所有整数参数，且与用户此前的纠正冲突
- 全部用 `Any`：等于放弃类型检查

**代价**：需要修改文档类型表、检查器兼容规则、少量 API 签名（如 `object.is_ptr`）；不改变运行时，不影响构建产物。

## 2. 背景

HPL 的句柄在运行时就是整数：

```text
object.ref(x)        → int
maps.new(False)      → int
entity.GetExtraData  → int
```

同一位置可能收到：

- 普通整数：计数、索引、类型码、分数
- 句柄整数：指向 `Map` / `Slice` / `Tuple` / 实体对象

静态类型系统无法仅凭 `Int` 判断二者。当前文档用 `Raw` 表示“直接值，不接受句柄”，但运行时并不强制；检查器又把 `Raw` 当作“不具体类型”放行。结果是：**语义上想区分，静态上既不区分也不报错**。

## 3. 现状核查

### 3.1 文档

| 位置 | 现状 | 评估 |
|---|---|---|
| [01_hpl_core.md](LANGUAGE/01_hpl_core.md) §3 | `{func}` 返回“基本类型” | ❌ 内置接口大量返回 `Ptr[Map]` / `Ptr[Slice]`，应为 `Any` |
| [04c_internal_api.md](LANGUAGE/04c_internal_api.md) `function.call` | `-> Raw` | ❌ 自定义函数可返回 pinned 句柄或直接值，应为 `Any` |
| [04a_python_api.md](LANGUAGE/04a_python_api.md) `Raw` | “直接值；不接受句柄” | ⚠️ 语义正确，但没有解释“句柄运行时是 Int，静态无法验证” |
| [04a_python_api.md](LANGUAGE/04a_python_api.md) `Any` | “任意对象，包括直接值和句柄” | ⚠️ 没有给出与 `Raw` / `Ptr` 的层次关系 |
| [04a_python_api.md](LANGUAGE/04a_python_api.md) `object.is_ptr` | `ptr: Int` | ⚠️ 该接口本意是“测试整数是否为句柄”，应接受 `Raw` 或 `Ptr` |
| [04a_python_api.md](LANGUAGE/04a_python_api.md) `tuple.get` | `-> Raw` | ⚠️ 普通元组可以，`args` 元组可能含句柄 |
| [07_审查清单.md](LANGUAGE/07_审查清单.md) §10 | “参数全部视为基本类型打包” | ⚠️ 句柄也是 Int，args 可以合法携带句柄，表述不完整 |
| [02_handle_system.md](LANGUAGE/02_handle_system.md) | 句柄是 Int | ⚠️ 缺“args 跨帧携带句柄、类型信息丢失”的说明 |
| [03_engine_contract.md](LANGUAGE/03_engine_contract.md) §6 | 参数包装为 tuple | ⚠️ 缺“句柄以 int 存入”的说明 |

### 3.2 检查器

| 位置 | 现状 | 结果 |
|---|---|---|
| `types.py` `compatible` | `Raw` 只接受 `Int/Bool/Float/Str` 实参 | `Raw` 作为**实参**时几乎总是放行，因为没有具体化 |
| `types.py` `is_concrete` | `Raw` 返回 `False` | `Ptr ↔ Raw` 永远不会被判定为“确定不兼容” |
| `types.py` `compatible` | `Int` 接受 `Ptr` | `object.is_ptr(handle)` 能通过 |
| `types.py` `compatible` | `Ptr` 不接受 `Int` | `Int` 传给 `Ptr` 会报错；语义上正确，但与“Int 可能是句柄”的直觉冲突 |
| `infer.py` `_type_category` | `Raw` 归为 unknown | `Raw + 1`、`Raw < 2` 等不报错 |
| `infer.py` `function.call` | 使用 04c 的 `-> Raw` | 调用结果丢失句柄/直接值信息 |
| `infer.py` `args` | 预定义为 `Any` | `tuple.get(args, i)` 取参后不报错，但也不精确 |

### 3.3 当前行为与问题

1. **`{func}` 返回值被文档描述得过窄**：实际 API 大量返回 `Ptr[...]`，而 01 写“基本类型”。
2. **`function.call` 返回值过窄**：自定义函数可以 `pin` 后返回句柄，文档却写 `Raw`。
3. **`Raw` 的语义与静态能力不一致**：文档说“不接受句柄”，但检查器不报 `Ptr → Raw`，因为 `Raw` 不具体。
4. **`Ptr → Int` 被允许，`Int → Ptr` 被拒绝**：不对称。前者对 `object.is_ptr` 是必要的，后者对“Int 可能是句柄”又显得过严。
5. **`tuple.get(args, i)` 的返回类型被低估**：`args` 可以含句柄，`Raw` 无法表达。
6. **`object.is_ptr` 参数类型不准确**：它需要同时接受普通整数和句柄，`Int` 无法表达“两者皆可”。

## 4. 方案对比

| 方案 | 做法 | 优点 | 缺点 |
|---|---|---|---|
| A. `Raw` 变脏 | `Raw` = 运行时标量（可能含句柄） | 模型最简单，一处修改 | 无法表达“只要干净值”；签名无法约束 `Ptr → Raw`；检查能力下降 |
| B. `Raw` 干净 + `DirtyRaw` | `DirtyRaw = Raw / Ptr[Any]` | 语义清晰；签名可精确表达三种意图；保留确定错误检查 | 新增类型与兼容规则；需要审计少量 API |
| C. 全部 `Any` | 所有未知位置用 `Any` | 零误报，零改动 | 等于放弃类型检查 |
| D. `Int` 承担歧义 | `Int` 视为“可能是句柄” | 表面省事 | 所有整数参数失去检查；与“Int 是干净整数”的语义冲突；不可取 |

**推荐 B。**

## 5. 推荐模型

### 5.1 类型层次

```text
Any
├── DirtyRaw          = Raw / Ptr[Any]
│   ├── Raw           = Int / Bool / Float / Str（干净，确定不是句柄）
│   └── Ptr[T]        = 句柄（运行时是 Int，指向 T）
└── None
```

关系：

```text
Raw      ⊂ DirtyRaw
Ptr[T]   ⊂ DirtyRaw
DirtyRaw ⊂ Any
None     ⊂ Any

Raw ∩ Ptr = ∅        （语义上互斥）
```

`DirtyRaw` 不是新的运行时值，只是 **`Raw / Ptr[Any]` 的联合**，用于静态无法区分的位置。

### 5.2 兼容矩阵（建议）

`✓` = 确定兼容；`✗` = 确定不兼容；`?` = 无法证明，放行。

| expected ↓ / actual → | Raw | DirtyRaw | Int | Str | Bool | Float | Ptr[T] | None | Any |
|---|---|---|---|---|---|---|---|---|---|
| `Raw` | ✓ | ? | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ |
| `DirtyRaw` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ |
| `Int` | ? | ? | ✓ | ✗ | ? | ✗ | ✗ | ✗ | ✓ |
| `Str` | ? | ? | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ |
| `Bool` | ? | ? | ? | ✗ | ✓ | ✗ | ✗ | ✗ | ✓ |
| `Float` | ? | ? | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ |
| `Ptr[T]` | ✗ | ? | ✗ | ✗ | ✗ | ✗ | 比较 T | ✗ | ✓ |
| `None` | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ |
| `Any` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

关键点：

- `Int` 不特殊：`Int → Ptr` 和 `Ptr → Int` 都报错
- `Raw ↔ Ptr` 报错：干净值 vs 句柄
- `DirtyRaw → Raw / Ptr / Int / Str` 放行：可能是任何一种
- `Str / Float / Bool → Ptr` 报错：不可能是句柄
- `Ptr[Map] ↔ Ptr[Slice]` 报错：目标都明确时仍可检查
- `None` 只与 `None` / `Any` 兼容

### 5.3 API 影响

明确“既接受普通整数、也接受句柄”的接口应改为 `DirtyRaw`，典型：

```text
object.is_ptr(ptr: DirtyRaw) -> Bool
```

其余 `Int` 参数（索引、数量、计分板值、类型码）保持 `Int`。

只接受干净值的接口保持 `Raw`，并开始利用检查器拦截确定的 `Ptr`：

```text
maps.set(value: Raw)
slices.append(value: Raw)
object.ref(obj: Raw)
json.fast_dumps(obj: Raw)
```

只接受句柄的接口保持 `Ptr`，`Raw` / `Int` / `Str` 实参应报错。

### 5.4 转换

`int()` 是唯一会保留“可能是句柄整数”的转换：

- `int(干净标量)` → `Int`
- `int(Ptr / DirtyRaw / Any)` → `DirtyRaw`
- `str(Ptr)` / `float(Ptr)` / `bool(Ptr)` → 对应干净类型

### 5.5 function.call / args

```text
function.call(funcName: Str, *args: Any) -> Any
function.try(funcName: Str, *args: Any) -> Ptr[Tuple[Any, Str]]
```

- `args` 元素是 `Any`：可能是干净值、句柄、`None`
- 返回值是 `Any`：可能是直接值、pinned 句柄、`None`
- 有函数签名时用签名覆盖
- 无签名时 `tuple.get(args, i)` 返回 `DirtyRaw`；普通 `tuple.get(t, i)` 仍返回 `Raw`

### 5.6 签名示例

```hpl
Signature:
  (playerId: Str, target: DirtyRaw, *cmds: Str) -> Bool
```

`target` 是 `playerId` 字符串或 `ctx` 句柄，`DirtyRaw` 正好表达。

```hpl
Signature:
  (code: Raw) -> Str
```

只接受干净字符串；传句柄报错。

```hpl
Signature:
  (playerId: Str) -> Ptr[Map[Str, Any]]
```

明确返回 pinned 句柄。

## 6. 影响评估

### 6.1 检查器

需要改动：

- `src/achi/lang/types.py`：新增 `DIRTY_RAW`、`DirtyRaw` 解析、兼容矩阵
- `src/achi/lang/infer.py`：`function.call` 无签名返回 `Any`；`tuple.get(args, i)` 特判；`int()` 转换规则
- `tests/`：新增兼容矩阵、签名、`function.call`、`tuple.get` 用例
- `src/achi/api.py`：文档改动后自动生效，无需解析器改动（除非新增 `DirtyRaw` 类型名）

新增可检出的错误类型：

- `maps.set(..., ptr)` / `slices.append(..., ptr)` / `object.ref(ptr)`：原本静默，现在报错
- `Ptr` 传给 `Str` / `Float` / `Bool` 参数：报错
- `Ptr[Map]` 传给 `Ptr[Slice]`：报错
- `Int` 传给 `Ptr`：报错（`object.is_ptr` 改为 `DirtyRaw` 后不影响）

### 6.2 文档

- `01`：`{func}` 返回 `Any`
- `04a`：新增 `DirtyRaw`；明确 `Raw` 干净、`Any` 顶层、`Int` 无特殊
- `04c`：`function.call -> Any`
- `07 §10`：参数打包说明
- `02` / `03`：args 可携带句柄 Int
- 审计 `object.is_ptr`、`object.raw_type`、`tuple.get`、`object.deref`

### 6.3 用户代码

**运行时零影响**；只影响构建期检查。

可能新增的报错大多是真实误用，例如：

```hpl
_ = {func, maps.set(root, 'key', somePtr)}   // 应改用 ptr_set
_ = {func, object.ref(somePtr)}              // 句柄的句柄
_ = {func, slices.append(sl, somePtr)}       // 应改用 ptr_append
```

但也可能误伤“把句柄当 Int 用”的合法场景；这类场景应显式改标注为 `DirtyRaw` / `Any`，或改接口签名。

## 7. 风险与未决项

| 项 | 风险 | 建议 |
|---|---|---|
| `Raw` 干净契约 | 运行时可能因误用塞入句柄，契约被破坏 | 检查器信任契约；上游误用由 `ptr_*` 规则负责 |
| `Ptr` 目标 | 静态只相信签名，不做指向分析 | 文档明确“标签由接口/签名提供” |
| `DirtyRaw` 放行 | 可能掩盖部分错误 | 接受；这是无法判定时的必要代价 |
| `tuple.get(args)` | 可能含 `None` | 决定 `DirtyRaw` 还是 `DirtyRaw / None` |
| `object.deref(None)` | None 句柄的返回值未核实 | 可能需要 `Raw / None` |
| `object.is_ptr` | 改签名会影响 catalog | 与文档改动一起做 |
| `Bool` vs `Int` | Python 语义 vs HPL 严格类型 | 暂定 `?` 放行 |

## 8. 建议决策

1. **采用方案 B**：`Raw` 干净、`Ptr` 句柄、`DirtyRaw` 联合、`Any` 顶层。
2. **先改文档模型**（01/04a/04c/07/02/03），再改检查器兼容矩阵；避免两边规则打架。
3. **Phase 1**：`DirtyRaw` + 兼容矩阵 + `function.call -> Any` + `object.is_ptr` 签名 + 测试。
4. **Phase 2**：`Signature:` 解析、调用侧参数检查、函数体 `args`/返回检查。
5. **Phase 3**：`--require-signatures` / `doctor` 覆盖率报告。
6. **实施前**：用新规则跑一遍框架自身源码与一个真实项目，量化新增诊断，确认没有大面积误报。

## 9. 附：一句话版本

> `Int` 是干净整数，`Ptr[T]` 是句柄，`DirtyRaw = Raw / Ptr[Any]` 是“不知道是哪种”的显式类型；静态检查只对 `Raw ↔ Ptr`、`Str/Float/Bool ↔ Ptr`、`Ptr[T] ↔ Ptr[U]` 这类确定冲突报错，对 `DirtyRaw` 一律放行。
