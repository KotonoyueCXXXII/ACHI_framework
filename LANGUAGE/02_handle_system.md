# 02 — 句柄系统

> 句柄系统的完整契约：句柄映射、生命周期规则、两套 API 接口。

---

## 1. 句柄概述

HPL 变量只能存储四种基本类型（`Int | Bool | Float | Str`）；容器（list/dict/tuple/set、datetime/uuid 一族）存在于宿主 Python 侧的全局映射表，HPL 侧持有的是**句柄**——指向映射表条目的整数。API 前缀 `ptr_` 与类型标记 `*_ptr` 沿用指针旧称，中文叙述统一用句柄。

**与 Python 引用语义的关系**——句柄系统不改变任何 Python 引用规则，只在其上叠加一层整数命名：

- **对象层就是 Python 原生语义，原封不动**：容器存的是对象引用，赋值即共享，对象由引用计数保活，浅拷/深拷就是 Python 的拷贝语义——HPL 不参与、不修改。
- **句柄层只管理映射表条目**：`ref` 为对象登记一个整数名，`deref` 凭名字取回对象；帧回收 / `pin` / `finalise` 决定**条目（句柄）**何时删除——从不触及对象本身。
- **推论：句柄死 ≠ 对象死**。对象只要还有 Python 引用就活着（有句柄指向它，或有存活容器持有它）；反过来，条目被删也不影响对象与其他引用。

**句柄公理**：

- **形态**：有符号 32 位范围内的随机整数，非零、全局唯一。句柄只能经 API 调用获取，HPL 代码**不能编造**句柄值。指向对象可以是容器，也可以是基本类型值（`object.ref('data')`）。
- **行为**：句柄不透明、不携带类型信息，赋值、比较、传参均为纯整数行为。类型经 `object.ref_type(ptr)` 运行时查询（类型码见 04a object 节）。
- **通道**：`{func, ...}` 内建表达式是进出句柄系统的唯一通道——创建、读写、类型查询、生命周期管理全走 `{func, 模块.函数(...)}`。
- **引用语义**：多个变量持有同一句柄即指向同一对象，任一方修改对全部持有者可见：

```
h1 = {func, slices.new(1, 2, 3)}
h2 = h1
_ = {func, slices.set(h2, 0, 999)}
'==== v = 999，经 h2 的修改对 h1 可见 ===='
v = {func, slices.get(h1, 0)}
```

- **独立副本**：`slices.copy(ptr)`/`maps.copy(ptr)` 等浅拷贝——即 Python 浅拷语义：仅顶层容器与原对象独立（顶层增删互不影响），嵌套的值仍是共享引用，经任何一方修改对另一方可见；需各层完全独立用 `reflect.deepcopy(ptr)`（深拷贝，递归复制）。均返回新句柄。

---

## 2. 生命周期

**帧回收**：每次 HPL 执行（一次 `run_code`）构成一个**执行帧**；帧结束时宿主回收本帧新建的全部句柄。帧内临时句柄因此**无需任何手动操作**（`finalise`/`release` 均不需要）。

**嵌套帧**：`function.call`/`function.try` 各自开启一个新的嵌套执行帧：被调函数内新建的未固定句柄在**调用返回时即被回收**，不会活到调用方帧末。递归同理：每层递归都是独立帧，各层回收只影响该层新建的句柄；调用方已有的句柄（含注入的 `args` 元组）不受影响。

> `function.call` / `customfunction call` 的 `args` 元组保存实参的原始值；传入的句柄也以 int 形式存入，静态类型信息在该通道中丢失。取参后按调用约定使用，必要时用 `object.is_ptr` / `object.ref_type` 判定。

**创建**：`object.ref(obj)` 在映射表新增条目并返回全新句柄；返回句柄的容器 API（`slices.new`/`maps.new`/`slices.sub`/`maps.keys` 等）内部都走 `ref`。`ref` 不查重——相同值每次调用得到不同句柄，指向各自独立的对象。

**跨帧固定**：需跨帧存活的句柄用 `object.pin(h)` 标记固定，不再计入帧末回收；`object.finalise(h)` 取消固定，句柄于当前帧结束时被回收。跨帧既指跨越当前执行帧，也指跨越嵌套帧——函数要向调用方返回句柄必须先 `pin`，否则句柄随被调帧在返回时回收。`pin` 可重复调用；`finalise` 只用于取消固定——对未固定的帧内临时句柄调用无害但多余。

> ⚠️ **自定义函数返回 pinned 句柄时，调用方承担 finalise 责任。** 函数内部 `pin` 后返回的句柄，每次 `function.call` 都产生一个新的固定句柄，调用方用完必须 `finalise`，否则每次调用泄漏一个：
>
> ```
> buf = {func, function.call('make_buffer')}
> _ = {func, object.finalise(buf)}
> ```

**显式释放**：`object.release(h)` 立即释放；固定中的句柄不可释放（抛异常，须先 `finalise`）。容器句柄通常无需显式释放。

---

## 3. 类型映射与嵌套容器

类型映射：`slice`→`list`，`map`→`dict`（`maps.new(ordered=True)` 为 `OrderedDict`），`tuple`→`tuple`，`set`→`set`，datetime/uuid 一族→对应 Python 类型。

**存储规则：容器存储的是值，不是句柄——存入时先解引用，取出时重新创建句柄。** 存入的是对象层实体（Python 引用），与传入的句柄本身不再有任何关联。`ptr_set` 总是先 `deref` 参数、存入所得对象；`ptr_get` 返回**全新句柄**，与存入时的句柄值不同，但指向同一底层对象（经任一方修改内容对另一方可见）。

```
mp = {func, maps.new()}
sl = {func, slices.new(1, 2, 3)}
'==== 基本类型键必须先 ref ===='
key_h = {func, object.ref('data')}
'==== 存入的是 {data: [1, 2, 3]} ===='
_ = {func, maps.ptr_set(mp, key_h, sl)}
'==== retrieved 是新句柄，与 sl 同一底层 list ===='
retrieved = {func, maps.ptr_get(mp, key_h)}
```

**参数约束**：`ptr_` 函数的每个参数都经过 `deref`——容器 API 返回的句柄直接传；**基本类型值（如字符串键）必须先 `object.ref` 制造句柄**。传裸字符串键会报 `deref: Invalid address or nil pointer dereference`。

> ⚠️ 对已是句柄的值再 `ref` 会产生"指向句柄的句柄"——`ptr_set` 解引用后存入的是句柄整数而非对象。

**所有权独立**：存入的是解引用后的对象，两容器句柄的回收互不影响对方已存入的数据。

---

## 4. 两套 API 接口：按元素类型选

每个容器模块（`slices.*`、`maps.*`、`tuple.*`、`set.*`）都提供两套平行函数：**值接口**（无前缀）与**句柄接口**（`ptr_` 前缀）。选哪套只由读写元素的类型决定：

| 读写容器中的元素 | 接口 | 读 | 写 |
|---|---|---|---|
| 基本类型（Int/Bool/Float/Str） | 值接口 | `get`/`pop` 直接返回值 | `set`/`append` 直接传值 |
| 复杂类型（嵌套容器） | 句柄接口 | `ptr_get`/`ptr_pop` 返回句柄 | `ptr_set`/`ptr_append` 传句柄 |

句柄接口自身两条规则：

- 写入的**是解引用后的对象**——句柄接口会将传入的参数作为指针解引用后，把复杂类型对象存入容器
- 参数**全部是句柄**——字符串键等基本类型须先 `object.ref` 成句柄（传裸值报 `deref: Invalid address or nil pointer dereference`，见 §3）
- 返回值**永远是新句柄**——即使元素是基本类型，取回后也须 `object.deref` 才得到值

选错的后果都发生在"用值接口碰容器"时：

- **读嵌套容器 → 抛异常**：`get` 只能返回基本类型，遇到容器元素报错 `The data type of return value from func slices.get must be int/bool/float/str`
- **写嵌套容器 → 静默错误**：不报错，存入的是句柄的整数值，与句柄层的关联就此丢失——原对象不因它保活，读回也只是无意义整数

```
'==== 值接口：读写基本类型元素 ===='
sl = {func, slices.new(10, 20, 30)}
'==== first = 10，直接返回值 ===='
first = {func, slices.get(sl, 0)}
'==== 将索引 0 设为 99 ===='
_ = {func, slices.set(sl, 0, 99)}
'==== maps 同理：基本类型键值直传 ===='
cfg = {func, maps.new()}
_ = {func, maps.set(cfg, 'mode', 'survival')}
mode = {func, maps.get(cfg, 'mode')}

'==== 句柄接口：参数是句柄，返回值也是句柄 ===='
inner = {func, slices.new(1, 2, 3)}
outer = {func, slices.new()}
'==== inner 被 deref 后存入 ===='
_ = {func, slices.ptr_append(outer, inner)}
'==== retrieved 是新创建的句柄 ===='
retrieved = {func, slices.ptr_get(outer, 0)}
'==== maps 同理：键必须先 ref ===='
key_h = {func, object.ref('nested')}
_ = {func, maps.ptr_set(cfg, key_h, inner)}
'==== got 是新句柄，与 inner 同一底层对象 ===='
got = {func, maps.ptr_get(cfg, key_h)}
```
