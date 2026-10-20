# 04a — Python API

> 「静态模块」：Python 实现层，无 Minecraft 依赖，多数返回直接值。
> 本表已对照上游 nemc-form-script `main` 的当前静态内置模块源码核对；旧基线 `e08d1fe` 已过时。
> 所有 API 调用使用 `{func, 模块.函数(参数...)}` 格式；签名表中省略 `{func, ...}` 外壳，写作 `模块.函数(参数...) -> 返回`。
> 句柄机制见 02_handle_system.md，容器行为约束注记于本表各函数描述列。
> ModSDK API（引擎契约层）签名与**结构别名定义**见 04b_modsdk_api.md。

## Python API 模块

> 无 Minecraft 依赖，多数返回直接值。

| 模块 | 说明 |
|------|------|
| `object` | 句柄系统核心操作 |
| `reflect` | 句柄对象的运算符（内置运算符不作用于句柄），失败返回 0 |
| `slices` | HPL 切片（底层 Python `list`） |
| `maps` | HPL 映射（底层 Python `dict`） |
| `tuple` | HPL 元组（底层 Python `tuple`） |
| `set` | HPL 集合（底层 Python `set`） |
| `strings` | 字符串 |
| `uuid` | UUID 生成与编解码 |
| `time` | 时间戳与时间元组 |
| `struct_time` | 时间元组字段访问 |
| `math` | 数学运算 |
| `random` | 随机数生成 |
| `json` | JSON |
| `binascii` | 二进制与 ASCII 码转换 |
| `base64` | Base16/32/64 编解码 |
| `datetime_datetime` | 日期时间对象 |
| `datetime_date` | 日期对象 |
| `datetime_time` | 时间对象 |
| `datetime_timedelta` | 时间差对象 |

## 惯例

> 类型标注沿用 Python 风格泛型，但容器名使用 HPL 类型：`Slice` / `Map` / `Tuple` / `Set`。签名中 `参数: 类型` 为必选，`参数: 类型 = 默认值` 为可选，`*参数: 类型` 为可变。
> 类型联合用 `/` 分隔（如 `Int / Float`），避免与 Markdown 表格分隔符冲突。
> **签名表即穷举**：仅表内列出的函数可用；未列出的 Python stdlib 同名函数不存在（如 slices 无 `index`/`count`/`extend`，maps 无 `update`/`setdefault`）。

> 描述只写用途与关键限制；不展开未暴露的引擎变体、历史沿革或可由签名推知的信息。

### 参数形式

| 标注 | 含义 |
|------|------|
| `参数: 类型` | 必选参数 |
| `参数: 类型 = 默认值` | 可选参数，省略时使用该默认值 |
| `参数: 类型 = ...` | 可选参数，默认值由接口实现决定，文档不固定具体值 |
| `*参数: 类型` | 可变参数，可传入 0 个或多个 |

> 只有带 `= 默认值` 或 `= ...` 的参数可以省略；没有默认值的参数必须显式传入，即使底层接口本身可选。

### 直接值

| 标注 | 含义 | 备注 |
|------|------|------|
| `Int` `Bool` `Float` `Str` | 基本类型的直接值 | |
| `Int / Float` | 整数或浮点数 | |
| `Raw` | `Int / Bool / Float / Str` 直接值；不接受句柄 | `object.raw_type()` 判断类型码 |
| `DirtyRaw` | `Raw / Ptr`；静态无法判断是直接值还是句柄时使用 | 不改变运行时值；句柄仍以 int 存在 |
| `Any` | 顶层类型：任意直接值、句柄或 `None` | 签名无法进一步约束时使用 |
| `None` | 空值 | 不是直接值；实际空值以 `Ptr[None]` 存在 |

> 类型层次：`Any` → `DirtyRaw = Raw / Ptr` → `Raw` / `Ptr[T]`。`Int` 永远表示干净整数，不表示句柄；句柄与整数在运行时同为 int，静态检查无法仅凭值判断。
>
> `Ptr[T]` 是 `Ptr` 的子类型；目标类型明确时写 `Ptr[T]`，未知时写裸 `Ptr`。
>
> 普通容器值接口按 `Raw` 契约；`DirtyRaw` 主要用于 `args`、ExtraData、`deref` 和动态调用等会擦除类型信息的通道。
>
> 检查器规则：`Raw ↔ Ptr` 确定报错；`DirtyRaw` 同时接受 `Raw` 与 `Ptr`（含 `Ptr[None]`）；把 `DirtyRaw` 传给 `Raw` / `Ptr` 时，因无法证明实际是哪一种而放行。

> 值接口的写参数（`append` / `set` / `insert` / `new` 等）使用 `Raw`，只接受直接值。需要把容器写入容器时，必须改用对应的 `ptr_*` 接口并传入 `Ptr`。

### 容器类型

| 标注 | HPL 语义 | 底层实现 |
|------|---------|---------|
| `Slice[T]` | HPL 切片，元素为真实对象 `T` | Python `list` |
| `Map[K, V]` | HPL 映射，键 `K`、值 `V` | Python `dict` / `OrderedDict` |
| `Tuple[...]` | HPL 元组，字段按序 | Python `tuple` |
| `Set[T]` | HPL 集合，元素为 `T` | Python `set` |

> 这些名字只用于文档标注，不表示 HPL 代码能直接使用 Python 的容器语法；容器操作仍通过 `slices.*` / `maps.*` / `tuple.*` / `set.*` 完成。


### 句柄

> 所有句柄均为 `int`，本质是 `BaseManager` 分配的唯一整数标识。`Ptr[T]` 表示指向真实对象 `T` 的句柄。

| 标注 | 指向对象 | 操作方式 |
|------|---------|---------|
| `Ptr[Int]` `Ptr[Bool]` `Ptr[Float]` `Ptr[Str]` | 基本类型值 | `object.deref()` 取出 |
| `Ptr[Slice[T]]` | HPL 切片，元素为 `T` | `slices.*` 操作 |
| `Ptr[Map[K, V]]` | HPL 映射，键 `K`、值 `V` | `maps.*` 操作 |
| `Ptr[Tuple[T1, T2, ...]]` | HPL 元组，字段按序 | `tuple.*` 操作 |
| `Ptr[Set[T]]` | HPL 集合，元素为 `T` | `set.*` 操作 |
| `Ptr[datetime]` / `Ptr[date]` / `Ptr[time]` / `Ptr[timedelta]` | 日期时间对象 | `datetime_*.*` 操作 |
| `Ptr[UUID]` | UUID 对象 | `uuid.*` 操作 |
| `Ptr[T]` | 指向 `T` 的句柄，是 `Ptr` 的子类型 | 根据 `T` 选择操作方式 |
| `Ptr` | 任意对象的句柄（省略目标类型的写法） | 根据来源判断操作方式 |

### 容器结构标注

> `Ptr[...]` 只包最外层句柄；容器内部保存的是真实对象，不写 `Ptr`。容器类型使用 HPL 容器构造器，泛型语法沿用 Python：
>
> - `Ptr[Slice[Str]]`：字符串列表句柄
> - `Ptr[Map[Str, Any]]`：字符串键、任意值的映射句柄
> - `Ptr[Tuple[Int, Bool]]`：两个字段分别为 Int 和 Bool 的元组句柄
> - `Ptr[Slice[Map[Str, Any]]]`：元素为映射的列表句柄
>
> 结构未知时可以省略泛型参数，写作 `Ptr[Slice]` / `Ptr[Map]` / `Ptr[Tuple]` / `Ptr[Set]`。需要对嵌套容器调用 `maps.*` / `slices.*` 时，先用 `object.ref()` 取得嵌套容器句柄。

### 结构别名

> 结构别名只用于 ModSDK API。Python API 的签名直接使用 `Slice` / `Map` / `Tuple` / `Set` 及上述句柄标注，不使用引擎结构别名。

---

<a id="object"></a>

## object

| 函数 | 描述 | 签名 |
|---|---|---|
| `can_deref` | 检查句柄是否指向可解引用的基本类型值。 | `object.can_deref(ptr: Ptr) -> Bool` |
| `deref` | 解引用句柄，返回基本值；指向非基本类型对象（容器、None 等）时抛异常。返回值可能是直接值或保存的句柄整数。 | `object.deref(ptr: Ptr[DirtyRaw]) -> DirtyRaw` |
| `finalise` | 终结对象的固定状态，恢复为普通句柄，当前帧结束时自动回收。 | `object.finalise(ptr: Ptr) -> Bool` |
| `is_none` | 判断句柄指向的对象是否为 None。 | `object.is_none(ptr: Ptr) -> Bool` |
| `is_ptr` | 判断给定整数是否为一个有效句柄。 | `object.is_ptr(ptr: DirtyRaw) -> Bool` |
| `make_none` | 创建一个表示空值的 None 对象。 | `object.make_none() -> Ptr[None]` |
| `pin` | 固定对象，使句柄跨执行帧存活（不被帧结束的自动回收清理）。 | `object.pin(ptr: Ptr) -> Bool` |
| `raw_type` | 获取直接值的类型码。见下表。 | `object.raw_type(obj: Raw) -> Int` |
| `ref` | 创建对象的句柄；`obj` 可为直接值或句柄，传句柄时创建指向其 int 值的句柄。 | `object.ref(obj: DirtyRaw) -> Ptr[DirtyRaw]` |
| `ref_type` | 获取句柄指向对象的类型码。见下表。 | `object.ref_type(ptr: Ptr) -> Int` |
| `release` | 释放句柄所管理的资源，句柄变为无效。 | `object.release(ptr: Ptr) -> Bool` |

**类型码**（`raw_type` 仅 INT/BOOL/FLOAT/STR，`ref_type` 为全部）

| RAW_TYPE | REF_TYPE | 值 |
|----------|----------|----|
| `INT` | `INT` | 0 |
| `BOOL` | `BOOL` | 1 |
| `FLOAT` | `FLOAT` | 2 |
| `STR` | `STR` | 3 |
| — | `NONE` | 4 |
| — | `SLICE` | 5 |
| — | `MAP` | 6 |
| — | `TUPLE` | 7 |
| — | `SET` | 8 |
| — | `UUID` | 9 |
| — | `STRUCT_TIME` | 10 |
| — | `TIMEDELTA` | 11 |
| — | `TIME` | 12 |
| — | `DATE` | 13 |
| — | `DATETIME` | 14 |
| — | `UNKNOWN` | 65535 |

> 运行时缺陷：`datetime.datetime` 句柄会被 `object.ref_type` 返回 `DATE`（13），不是 `DATETIME`（14）。

---

<a id="reflect"></a>

## reflect

> 句柄对象的运算符：HPL 内置运算符只作用于基本类型值，对句柄指向的对象做算术/比较/逻辑/位运算一律走本模块。`getattr`/`setattr`/`delattr` 拒绝 `_` 开头的属性名。

| 函数 | 描述 | 签名 |
|---|---|---|
| `abs` | 绝对值。 | `reflect.abs(self: Ptr) -> Ptr / Int` |
| `add` | 加法运算（`+`）。 | `reflect.add(self: Ptr, other: Ptr) -> Ptr / Int` |
| `and` | 对两个对象进行逻辑与运算（短路求值，返回首个假值或末值）。 | `reflect.and(self: Ptr, other: Ptr) -> Ptr / Int` |
| `bit_and` | 按位与。 | `reflect.bit_and(self: Ptr[Int], other: Ptr[Int]) -> Ptr[Int] / Int` |
| `bit_not` | 按位取反。 | `reflect.bit_not(self: Ptr[Int]) -> Ptr[Int] / Int` |
| `bit_or` | 按位或。 | `reflect.bit_or(self: Ptr[Int], other: Ptr[Int]) -> Ptr[Int] / Int` |
| `bit_xor` | 按位异或。 | `reflect.bit_xor(self: Ptr[Int], other: Ptr[Int]) -> Ptr[Int] / Int` |
| `call` | 已弃用；恒返回错误信息字符串。 | `reflect.call(self: Ptr, *args: Ptr) -> Str` |
| `callable` | 检查对象是否可调用；失败返回 False。 | `reflect.callable(self: Ptr) -> Bool` |
| `cast` | 将对象 A 转换为对象 B 的类型。 | `reflect.cast(self: Ptr, other: Ptr) -> Ptr / Int` |
| `copy` | 对象的浅拷贝。 | `reflect.copy(self: Ptr) -> Ptr / Int` |
| `deepcopy` | 对象的深拷贝。 | `reflect.deepcopy(self: Ptr) -> Ptr / Int` |
| `delattr` | 已弃用；恒返回 False。 | `reflect.delattr(self: Ptr, attr: Str) -> Bool` |
| `dir` | 已弃用；恒返回 0。 | `reflect.dir(self: Ptr) -> Int` |
| `divide` | 除法运算（`/`）；成功返回 Float 句柄。 | `reflect.divide(self: Ptr, other: Ptr) -> Ptr[Float] / Int` |
| `equal` | 相等比较。 | `reflect.equal(self: Ptr, other: Ptr) -> Ptr[Bool] / Int` |
| `floordiv` | 整数除法（`//`）。 | `reflect.floordiv(self: Ptr[Int] / Ptr[Float], other: Ptr[Int] / Ptr[Float]) -> Ptr[Int] / Ptr[Float] / Int` |
| `format` | 对象的字符串表示。 | `reflect.format(self: Ptr) -> Ptr[Str] / Int` |
| `getattr` | 已弃用；恒返回 0。 | `reflect.getattr(self: Ptr, attr: Str) -> Int` |
| `greater` | 大于比较（`>`）。 | `reflect.greater(self: Ptr, other: Ptr) -> Ptr[Bool] / Int` |
| `greater_equal` | 大于等于比较（`>=`）。 | `reflect.greater_equal(self: Ptr, other: Ptr) -> Ptr[Bool] / Int` |
| `hasattr` | 已弃用；恒返回 False。 | `reflect.hasattr(self: Ptr, attr: Str) -> Bool` |
| `in` | 检查元素是否在容器中，等同于 Python `A in B`。 | `reflect.in(element: Ptr, container: Ptr) -> Ptr[Bool] / Int` |
| `inverse` | 逻辑非运算。 | `reflect.inverse(self: Ptr) -> Ptr[Bool] / Int` |
| `left_shift` | 左移位。 | `reflect.left_shift(self: Ptr[Int], other: Ptr[Int]) -> Ptr[Int] / Int` |
| `length` | 对象的长度。 | `reflect.length(self: Ptr) -> Ptr[Int] / Int` |
| `less` | 小于比较（`<`）。 | `reflect.less(self: Ptr, other: Ptr) -> Ptr[Bool] / Int` |
| `less_equal` | 小于等于比较（`<=`）。 | `reflect.less_equal(self: Ptr, other: Ptr) -> Ptr[Bool] / Int` |
| `max` | 序列中的最大值。 | `reflect.max(self: Ptr) -> Ptr / Int` |
| `min` | 最小值。 | `reflect.min(self: Ptr) -> Ptr / Int` |
| `mod` | 取模运算（`%`）。 | `reflect.mod(self: Ptr, other: Ptr) -> Ptr / Int` |
| `negative` | 取负运算（`-x`）。 | `reflect.negative(self: Ptr) -> Ptr / Int` |
| `not_equal` | 不等比较。 | `reflect.not_equal(self: Ptr, other: Ptr) -> Ptr[Bool] / Int` |
| `or` | 逻辑或运算（短路求值，返回首个真值或末值）。 | `reflect.or(self: Ptr, other: Ptr) -> Ptr / Int` |
| `pow` | 幂运算（`**`）。 | `reflect.pow(self: Ptr, other: Ptr) -> Ptr / Int` |
| `powmod` | 模幂运算 `pow(A, B, C)`。 | `reflect.powmod(self: Ptr[Int], other: Ptr[Int], mod: Ptr[Int]) -> Ptr[Int] / Int` |
| `remove` | 减法运算（`-`）。 | `reflect.remove(self: Ptr, other: Ptr) -> Ptr / Int` |
| `right_shift` | 右移位。 | `reflect.right_shift(self: Ptr[Int], other: Ptr[Int]) -> Ptr[Int] / Int` |
| `round` | 四舍五入，可指定小数位数。 | `reflect.round(self: Ptr[Int] / Ptr[Float], ndigits: Int / None = None) -> Ptr / Int` |
| `setattr` | 已弃用；恒返回 False。 | `reflect.setattr(self: Ptr, attr: Str, value: Ptr) -> Bool` |
| `sum` | 序列的和。 | `reflect.sum(self: Ptr) -> Ptr / Int` |
| `times` | 乘法运算（`*`）。 | `reflect.times(self: Ptr, other: Ptr) -> Ptr / Int` |
| `vars` | 已弃用；恒返回 0。 | `reflect.vars(self: Ptr) -> Int` |

> `reflect` 中带 `/ Int` 的返回表示：成功返回句柄，失败返回 0。

---

<a id="slices"></a>

## slices

| 函数 | 描述 | 签名 |
|---|---|---|
| `append` | 向切片末尾追加元素。 | `slices.append(self: Ptr[Slice], value: Raw) -> Bool` |
| `binsearch` | 在升序切片中二分查找；返回 (索引, 是否命中) 元组句柄。 | `slices.binsearch(self: Ptr[Slice], value: Raw) -> Ptr[Tuple[Int, Bool]]` |
| `cast` | 将其他可迭代对象转换为切片。 | `slices.cast(obj: Ptr) -> Ptr[Slice]` |
| `concat` | 连接多个切片。 | `slices.concat(*others: Ptr[Slice]) -> Ptr[Slice]` |
| `copy` | 切片的浅拷贝。 | `slices.copy(self: Ptr[Slice]) -> Ptr[Slice]` |
| `format` | 切片的字符串表示。 | `slices.format(self: Ptr[Slice]) -> Str` |
| `get` | 获取指定索引的元素（直接值）；负索引与越界抛异常。 | `slices.get(self: Ptr[Slice], index: Int) -> Raw` |
| `in` | 检查元素是否存在于切片中。 | `slices.in(self: Ptr[Slice], value: Raw) -> Bool` |
| `insert` | 在指定位置插入元素；索引允许 0 至长度（含），否则抛异常。 | `slices.insert(self: Ptr[Slice], index: Int, value: Raw) -> Bool` |
| `length` | 切片长度。 | `slices.length(self: Ptr[Slice]) -> Int` |
| `make` | 创建指定长度和默认值的切片。 | `slices.make(length: Int, value: Raw) -> Ptr[Slice]` |
| `max` | 切片中的最大值（直接值）。 | `slices.max(self: Ptr[Slice]) -> Raw` |
| `min` | 最小值（直接值）。 | `slices.min(self: Ptr[Slice]) -> Raw` |
| `new` | 创建新切片，可传入初始元素。 | `slices.new(*elements: Raw) -> Ptr[Slice]` |
| `pop` | 移除并返回最后一个元素（直接值）。 | `slices.pop(self: Ptr[Slice]) -> Raw` |
| `ptr_append` | 追加元素（通过值句柄）。 | `slices.ptr_append(self: Ptr[Slice], value: Ptr) -> Bool` |
| `ptr_binsearch` | 二分查找（通过值句柄）；行为与返回同 `binsearch`。 | `slices.ptr_binsearch(self: Ptr[Slice], value: Ptr) -> Ptr[Tuple[Int, Bool]]` |
| `ptr_get` | 获取指向指定索引元素的句柄；负索引与越界抛异常。 | `slices.ptr_get(self: Ptr[Slice], index: Int) -> Ptr` |
| `ptr_in` | 检查元素是否存在于切片中（通过值句柄）。 | `slices.ptr_in(self: Ptr[Slice], value: Ptr) -> Bool` |
| `ptr_insert` | 插入元素（通过值句柄）；索引允许 0 至长度（含），否则抛异常。 | `slices.ptr_insert(self: Ptr[Slice], index: Int, value: Ptr) -> Bool` |
| `ptr_pop` | 移除最后一个元素（通过值句柄）。 | `slices.ptr_pop(self: Ptr[Slice]) -> Ptr` |
| `ptr_set` | 设置指定索引的元素（通过值句柄）；负索引与越界抛异常。 | `slices.ptr_set(self: Ptr[Slice], index: Int, value: Ptr) -> Bool` |
| `reverse` | 反转切片。 | `slices.reverse(self: Ptr[Slice]) -> Bool` |
| `set` | 设置指定索引的元素；负索引与越界抛异常。 | `slices.set(self: Ptr[Slice], index: Int, value: Raw) -> Bool` |
| `sort` | 对切片排序，可指定是否反向。 | `slices.sort(self: Ptr[Slice], reverse: Bool = False) -> Bool` |
| `sub` | 截取子切片；索引越界或 `end < start` 时抛异常。 | `slices.sub(self: Ptr[Slice], start: Int, end: Int) -> Ptr[Slice]` |
| `sum` | 切片中数值元素的和（直接值）；含非数值元素抛异常。 | `slices.sum(self: Ptr[Slice]) -> Int / Float` |

---

<a id="maps"></a>

## maps

| 函数 | 描述 | 签名 |
|---|---|---|
| `cast` | 将其他对象强制转换为映射。 | `maps.cast(obj: Ptr) -> Ptr[Map]` |
| `clear` | 清空映射。 | `maps.clear(self: Ptr[Map]) -> Bool` |
| `copy` | 映射的浅拷贝。 | `maps.copy(self: Ptr[Map]) -> Ptr[Map]` |
| `del` | 删除指定键值对。 | `maps.del(self: Ptr[Map], key: Raw) -> Bool` |
| `equal` | 比较两个映射是否相等；若两者均为有序映射，还比较插入顺序。 | `maps.equal(self: Ptr[Map], other: Ptr[Map]) -> Bool` |
| `exist` | 检查键是否存在。 | `maps.exist(self: Ptr[Map], key: Raw) -> Bool` |
| `format` | 映射的字符串表示（直接字符串）。 | `maps.format(self: Ptr[Map]) -> Str` |
| `get` | 获取指定键的值（直接值），键必须存在，否则异常。 | `maps.get(self: Ptr[Map], key: Raw) -> Raw` |
| `items` | 所有键值对组成的切片句柄（每个元素为二元组）。 | `maps.items(self: Ptr[Map]) -> Ptr[Slice[Tuple[Any, Any]]]` |
| `keys` | 所有键组成的切片句柄。 | `maps.keys(self: Ptr[Map]) -> Ptr[Slice[Any]]` |
| `length` | 映射中键值对数量（直接整数）。 | `maps.length(self: Ptr[Map]) -> Int` |
| `new` | 创建新映射，可指定是否有序，并可传入键值对初始化。 | `maps.new(ordered: Bool = False, *kvs: Raw) -> Ptr[Map]` |
| `pop` | 移除指定键并返回其值（直接值）；键不存在抛异常。 | `maps.pop(self: Ptr[Map], key: Raw) -> Raw` |
| `ptr_del` | 删除指定键值对（通过键句柄）。 | `maps.ptr_del(self: Ptr[Map], key: Ptr) -> Bool` |
| `ptr_exist` | 检查键是否存在（通过键句柄）。 | `maps.ptr_exist(self: Ptr[Map], key: Ptr) -> Bool` |
| `ptr_get` | 获取指向指定键值的句柄；键不存在抛异常。 | `maps.ptr_get(self: Ptr[Map], key: Ptr) -> Ptr` |
| `ptr_pop` | 移除指定键（通过键句柄）；键不存在抛异常。 | `maps.ptr_pop(self: Ptr[Map], key: Ptr) -> Ptr` |
| `ptr_set` | 设置键值对（通过键句柄和值句柄）。 | `maps.ptr_set(self: Ptr[Map], key: Ptr, value: Ptr) -> Bool` |
| `set` | 设置键值对。 | `maps.set(self: Ptr[Map], key: Raw, value: Raw) -> Bool` |
| `values` | 所有值组成的切片句柄。 | `maps.values(self: Ptr[Map]) -> Ptr[Slice[Any]]` |

---

<a id="Tuple"></a>

## tuple

| 函数 | 描述 | 签名 |
|---|---|---|
| `cast` | 将其他可迭代对象转换为元组。 | `tuple.cast(obj: Ptr) -> Ptr[Tuple]` |
| `format` | 元组的字符串表示（直接字符串）。 | `tuple.format(self: Ptr[Tuple]) -> Str` |
| `get` | 获取指定索引的元素（直接值）；负索引与越界抛异常。 | `tuple.get(self: Ptr[Tuple], index: Int) -> Raw` |
| `in` | 检查元素是否存在于元组中。 | `tuple.in(self: Ptr[Tuple], value: Raw) -> Bool` |
| `length` | 元组长度（直接整数）。 | `tuple.length(self: Ptr[Tuple]) -> Int` |
| `max` | 元组中的最大值（直接值）。 | `tuple.max(self: Ptr[Tuple]) -> Raw` |
| `min` | 最小值（直接值）。 | `tuple.min(self: Ptr[Tuple]) -> Raw` |
| `new` | 创建新元组，可传入元素。 | `tuple.new(*elements: Raw) -> Ptr[Tuple]` |
| `ptr_get` | 获取指向指定索引元素的句柄；负索引与越界抛异常。 | `tuple.ptr_get(self: Ptr[Tuple], index: Int) -> Ptr` |
| `ptr_in` | 检查元素是否存在于元组中（通过值句柄）。 | `tuple.ptr_in(self: Ptr[Tuple], value: Ptr) -> Bool` |
| `sub` | 截取子元组；索引越界或 `end < start` 时抛异常。 | `tuple.sub(self: Ptr[Tuple], start: Int, end: Int) -> Ptr[Tuple]` |
| `sum` | 元组中数值元素的和（直接值）；含非数值元素抛异常。 | `tuple.sum(self: Ptr[Tuple]) -> Int / Float` |

> 普通容器按 `Raw` 契约读写；例外是由 `function.call` 打包的 `args` 元组，其元素可能是句柄：`tuple.get(args, i)` 应按 `DirtyRaw` 处理。

---

<a id="Set"></a>

## set

| 函数 | 描述 | 签名 |
|---|---|---|
| `add` | 向集合添加元素。 | `set.add(self: Ptr[Set], value: Raw) -> Bool` |
| `cast` | 将其他可迭代对象转换为集合。 | `set.cast(obj: Ptr) -> Ptr[Set]` |
| `clear` | 清空集合。 | `set.clear(self: Ptr[Set]) -> Bool` |
| `copy` | 集合的浅拷贝。 | `set.copy(self: Ptr[Set]) -> Ptr[Set]` |
| `difference` | 两个集合的差集（新集合句柄）。 | `set.difference(self: Ptr[Set], other: Ptr[Set]) -> Ptr[Set]` |
| `discard` | 移除指定元素（不存在时忽略）。 | `set.discard(self: Ptr[Set], value: Raw) -> Bool` |
| `exist` | 检查元素是否存在于集合中。 | `set.exist(self: Ptr[Set], value: Raw) -> Bool` |
| `format` | 集合的字符串表示（直接字符串）。 | `set.format(self: Ptr[Set]) -> Str` |
| `intersection` | 交集（新集合句柄）。 | `set.intersection(self: Ptr[Set], other: Ptr[Set]) -> Ptr[Set]` |
| `isdisjoint` | 判断两个集合是否不相交。 | `set.isdisjoint(self: Ptr[Set], other: Ptr[Set]) -> Bool` |
| `issubset` | 判断一个集合是否为另一个的子集。 | `set.issubset(self: Ptr[Set], other: Ptr[Set]) -> Bool` |
| `issuperset` | 判断一个集合是否为另一个的超集。 | `set.issuperset(self: Ptr[Set], other: Ptr[Set]) -> Bool` |
| `length` | 集合中元素个数（直接整数）。 | `set.length(self: Ptr[Set]) -> Int` |
| `max` | 集合中的最大值（直接值）。 | `set.max(self: Ptr[Set]) -> Raw` |
| `min` | 最小值（直接值）。 | `set.min(self: Ptr[Set]) -> Raw` |
| `new` | 创建新集合，可传入初始元素。 | `set.new(*elements: Raw) -> Ptr[Set]` |
| `pop` | 随机移除并返回一个元素（直接值）。 | `set.pop(self: Ptr[Set]) -> Raw` |
| `ptr_add` | 添加元素（通过值句柄）。 | `set.ptr_add(self: Ptr[Set], value: Ptr) -> Bool` |
| `ptr_discard` | 移除元素（通过值句柄）。 | `set.ptr_discard(self: Ptr[Set], value: Ptr) -> Bool` |
| `ptr_exist` | 检查元素是否存在于集合中（通过值句柄）。 | `set.ptr_exist(self: Ptr[Set], value: Ptr) -> Bool` |
| `ptr_pop` | 随机移除一个元素（通过值句柄）。 | `set.ptr_pop(self: Ptr[Set]) -> Ptr` |
| `ptr_remove` | 移除元素（通过值句柄）；元素不存在抛异常。 | `set.ptr_remove(self: Ptr[Set], value: Ptr) -> Bool` |
| `remove` | 移除指定元素，若不存在则异常。 | `set.remove(self: Ptr[Set], value: Raw) -> Bool` |
| `sum` | 集合中数值元素的和（直接值）。 | `set.sum(self: Ptr[Set]) -> Int / Float` |
| `symmetric_difference` | 对称差集（新集合句柄）。 | `set.symmetric_difference(self: Ptr[Set], other: Ptr[Set]) -> Ptr[Set]` |
| `union` | 并集（新集合句柄）。 | `set.union(self: Ptr[Set], other: Ptr[Set]) -> Ptr[Set]` |

---

<a id="strings"></a>

## strings

| 函数 | 描述 | 签名 |
|---|---|---|
| `capitalize` | 首字母大写。 | `strings.capitalize(self: Str) -> Str` |
| `cast` | 将句柄指向的对象转换为字符串。 | `strings.cast(obj: Ptr) -> Str` |
| `center` | 居中填充。 | `strings.center(self: Str, width: Int, fillchar: Str = ' ') -> Str` |
| `chr` | 码点对应的字符（字符串）。 | `strings.chr(codepoint: Int) -> Str` |
| `endswith` | 判断是否以指定后缀结尾。 | `strings.endswith(self: Str, suffix: Str, start: Int / None = None, end: Int / None = None) -> Bool` |
| `equalfold` | 不区分大小写比较两个字符串。 | `strings.equalfold(self: Str, other: Str) -> Bool` |
| `find` | 查找子串首次出现位置，找不到返回 -1。 | `strings.find(self: Str, substring: Str, start: Int / None = None, end: Int / None = None) -> Int` |
| `format` | 按 Python 字符串格式规范格式化。 | `strings.format(string: Str, *args: Raw) -> Str` |
| `index` | 类似 find，但找不到时抛出异常。 | `strings.index(self: Str, substring: Str, start: Int / None = None, end: Int / None = None) -> Int` |
| `isalnum` | 判断是否全为字母或数字。 | `strings.isalnum(self: Str) -> Bool` |
| `isalpha` | 判断是否全为字母。 | `strings.isalpha(self: Str) -> Bool` |
| `isdigit` | 判断是否全为数字。 | `strings.isdigit(self: Str) -> Bool` |
| `islower` | 判断是否全小写。 | `strings.islower(self: Str) -> Bool` |
| `isspace` | 判断是否全空白。 | `strings.isspace(self: Str) -> Bool` |
| `istitle` | 判断是否为标题格式。 | `strings.istitle(self: Str) -> Bool` |
| `isupper` | 判断是否全大写。 | `strings.isupper(self: Str) -> Bool` |
| `join` | 用当前字符串连接切片中的字符串元素。 | `strings.join(self: Str, parts: Ptr[Slice]) -> Str` |
| `length` | 字符串长度（直接整数）。 | `strings.length(self: Str) -> Int` |
| `ljust` | 左对齐填充。 | `strings.ljust(self: Str, width: Int, fillchar: Str = ' ') -> Str` |
| `lower` | 转换为小写。 | `strings.lower(self: Str) -> Str` |
| `lstrip` | 去除左侧空白，可指定要去除的字符集。 | `strings.lstrip(self: Str, chars: Str / None = None) -> Str` |
| `ord` | 字符的 Unicode 码点。 | `strings.ord(char: Str) -> Int` |
| `replace` | 替换子串。 | `strings.replace(self: Str, old: Str, new: Str, count: Int = -1) -> Str` |
| `rfind` | 从右侧查找。 | `strings.rfind(self: Str, substring: Str, start: Int / None = None, end: Int / None = None) -> Int` |
| `rindex` | 类似 rfind，但找不到时抛出异常。 | `strings.rindex(self: Str, substring: Str, start: Int / None = None, end: Int / None = None) -> Int` |
| `rjust` | 右对齐填充。 | `strings.rjust(self: Str, width: Int, fillchar: Str = ' ') -> Str` |
| `rsplit` | 从右侧开始分割。 | `strings.rsplit(self: Str, sep: Str / None = None, maxsplit: Int = -1) -> Ptr[Slice[Str]]` |
| `rstrip` | 去除右侧空白，可指定要去除的字符集。 | `strings.rstrip(self: Str, chars: Str / None = None) -> Str` |
| `split` | 按分隔符分割字符串。 | `strings.split(self: Str, sep: Str / None = None, maxsplit: Int = -1) -> Ptr[Slice[Str]]` |
| `startswith` | 判断是否以指定前缀开头。 | `strings.startswith(self: Str, prefix: Str, start: Int / None = None, end: Int / None = None) -> Bool` |
| `strip` | 去除两侧空白，可指定要去除的字符集。 | `strings.strip(self: Str, chars: Str / None = None) -> Str` |
| `sub` | 截取子字符串。 | `strings.sub(self: Str, start: Int, end: Int) -> Str` |
| `swapcase` | 大小写互换。 | `strings.swapcase(self: Str) -> Str` |
| `title` | 转换为标题格式。 | `strings.title(self: Str) -> Str` |
| `upper` | 转换为大写。 | `strings.upper(self: Str) -> Str` |
| `zfill` | 左侧用零填充至指定宽度。 | `strings.zfill(self: Str, width: Int) -> Str` |

---

<a id="uuid"></a>

## uuid

| 函数 | 描述 | 签名 |
|---|---|---|
| `bytes` | UUID 的原始字节表示。 | `uuid.bytes(self: Ptr[UUID]) -> Str` |
| `bytes_le` | UUID 的小端字节序表示（同上，直接返回字符串）。 | `uuid.bytes_le(self: Ptr[UUID]) -> Str` |
| `format` | UUID 的标准字符串表示。 | `uuid.format(self: Ptr[UUID]) -> Str` |
| `from_bytes` | 从字节表示（直接字符串）创建 UUID。 | `uuid.from_bytes(data: Str) -> Ptr[UUID]` |
| `from_bytes_le` | 从小端字节序（直接字符串）创建 UUID。 | `uuid.from_bytes_le(data: Str) -> Ptr[UUID]` |
| `from_hex` | 从十六进制字符串创建 UUID。 | `uuid.from_hex(string: Str) -> Ptr[UUID]` |
| `from_string` | 从标准字符串创建 UUID。 | `uuid.from_string(string: Str) -> Ptr[UUID]` |
| `hex` | UUID 的 32 字符十六进制字符串。 | `uuid.hex(self: Ptr[UUID]) -> Str` |
| `new` | 生成一个新的随机 UUID。 | `uuid.new() -> Ptr[UUID]` |
| `string` | UUID 的标准字符串表示（不含 UUID 前缀）。 | `uuid.string(self: Ptr[UUID]) -> Str` |

---

<a id="time"></a>

## time

| 函数 | 描述 | 签名 |
|---|---|---|
| `asctime` | 将时间元组转换为字符串；`0` 表示使用当前时间。 | `time.asctime(timeTuple: Ptr[time] / Int) -> Str` |
| `ctime` | 将时间戳转换为本地时间字符串，省略时使用当前时间。 | `time.ctime(seconds: Int / Float / None = None) -> Str` |
| `gmtime` | 将时间戳转换为 UTC 时间元组，省略时使用当前时间。 | `time.gmtime(seconds: Int / Float / None = None) -> Ptr[time]` |
| `localtime` | 将时间戳转换为本地时间元组，省略时使用当前时间。 | `time.localtime(seconds: Int / Float / None = None) -> Ptr[time]` |
| `mktime` | 将本地时间元组转换为时间戳。 | `time.mktime(timeTuple: Ptr[time]) -> Float` |
| `strftime` | 按格式格式化时间元组；`timeTuple=0` 表示当前时间。 | `time.strftime(format: Str, timeTuple: Ptr[time] / Int) -> Str` |
| `strptime` | 将字符串解析为时间元组。 | `time.strptime(string: Str, format: Str = '%a %b %d %H:%M:%S %Y') -> Ptr[time]` |
| `time` | 当前时间戳。 | `time.time() -> Float` |
| `timezone` | 本地时区与 UTC 的偏移秒数。 | `time.timezone() -> Int` |
| `tzname` | 本地时区名称元组（标准时区名，夏令时名）。 | `time.tzname() -> Ptr[Tuple[Str, Str]]` |

---

<a id="struct_time"></a>

## struct_time

| 函数 | 描述 | 签名 |
|---|---|---|
| `cast` | 将其他可迭代对象转换为 struct_time。 | `struct_time.cast(obj: Ptr) -> Ptr[time]` |
| `format` | struct_time 的字符串表示。 | `struct_time.format(self: Ptr[time]) -> Str` |
| `length` | struct_time 的长度（固定9）。 | `struct_time.length(self: Ptr[time]) -> Int` |
| `tm_hour` | 获取小时（0-23）。 | `struct_time.tm_hour(self: Ptr[time]) -> Int` |
| `tm_isdst` | 获取夏令时标志（0否，1是，-1未知）。 | `struct_time.tm_isdst(self: Ptr[time]) -> Int` |
| `tm_mday` | 获取日（1-31）。 | `struct_time.tm_mday(self: Ptr[time]) -> Int` |
| `tm_min` | 获取分钟（0-59）。 | `struct_time.tm_min(self: Ptr[time]) -> Int` |
| `tm_mon` | 获取月份（1-12）。 | `struct_time.tm_mon(self: Ptr[time]) -> Int` |
| `tm_sec` | 获取秒（0-61）。 | `struct_time.tm_sec(self: Ptr[time]) -> Int` |
| `tm_wday` | 获取星期几（0-6，0为周一）。 | `struct_time.tm_wday(self: Ptr[time]) -> Int` |
| `tm_yday` | 获取一年中的第几天（1-366）。 | `struct_time.tm_yday(self: Ptr[time]) -> Int` |
| `tm_year` | 获取年份。 | `struct_time.tm_year(self: Ptr[time]) -> Int` |

---

<a id="math"></a>

## math

> 取整/舍入函数为 Py2 语义：`round`/`ceil`/`floor` 返回 `Float`；`floordiv` 即 `//`，操作数含 Float 时返回 Float（`10.0 // 5 = 2.0`）。需 Int 用 `int()` 包装。

| 函数 | 描述 | 签名 |
|---|---|---|
| `abs` | 绝对值。 | `math.abs(x: Int / Float) -> Int / Float` |
| `acos` | 反余弦（弧度）。 | `math.acos(x: Float) -> Float` |
| `acosh` | 反双曲余弦。 | `math.acosh(x: Float) -> Float` |
| `asin` | 反正弦。 | `math.asin(x: Float) -> Float` |
| `asinh` | 反双曲正弦。 | `math.asinh(x: Float) -> Float` |
| `atan` | 反正切。 | `math.atan(x: Float) -> Float` |
| `atan2` | 双参数反正切。 | `math.atan2(y: Float, x: Float) -> Float` |
| `atanh` | 反双曲正切。 | `math.atanh(x: Float) -> Float` |
| `bit_and` | 按位与。 | `math.bit_and(a: Int, b: Int) -> Int` |
| `bit_not` | 按位取反。 | `math.bit_not(a: Int) -> Int` |
| `bit_or` | 按位或。 | `math.bit_or(a: Int, b: Int) -> Int` |
| `bit_xor` | 按位异或。 | `math.bit_xor(a: Int, b: Int) -> Int` |
| `ceil` | 向上取整。 | `math.ceil(x: Float) -> Float` |
| `cos` | 余弦。 | `math.cos(x: Float) -> Float` |
| `cosh` | 双曲余弦。 | `math.cosh(x: Float) -> Float` |
| `degrees` | 弧度转角度。 | `math.degrees(x: Float) -> Float` |
| `e` | 自然常数 e（浮点数）。 | `math.e() -> Float` |
| `erf` | 误差函数。 | `math.erf(x: Float) -> Float` |
| `erfc` | 互补误差函数。 | `math.erfc(x: Float) -> Float` |
| `exp` | 指数 e^x。 | `math.exp(x: Float) -> Float` |
| `expm1` | e^x - 1。 | `math.expm1(x: Float) -> Float` |
| `fabs` | 浮点绝对值。 | `math.fabs(x: Float) -> Float` |
| `factorial` | 阶乘。 | `math.factorial(x: Int) -> Int` |
| `floor` | 向下取整。 | `math.floor(x: Float) -> Float` |
| `floordiv` | 整数除法（Py2 `//`，Float 操作数返回 Float）。 | `math.floordiv(a: Int / Float, b: Int / Float) -> Int / Float` |
| `fmod` | 浮点取模。 | `math.fmod(x: Float, y: Float) -> Float` |
| `format` | 将数字格式化为字符串，可指定精度。 | `math.format(number: Int / Float, accuracy: Int = 6) -> Str` |
| `frexp` | 将浮点数分解为尾数和指数。 | `math.frexp(x: Float) -> Ptr[Tuple[Float, Int]]` |
| `fsum` | 对句柄指向的浮点数列表精确求和。 | `math.fsum(values: Ptr[Slice[Int / Float]]) -> Float` |
| `gamma` | 伽马函数。 | `math.gamma(x: Float) -> Float` |
| `hypot` | 计算 sqrt(x^2 + y^2)。 | `math.hypot(x: Float, y: Float) -> Float` |
| `isinf` | 判断是否为无穷大。 | `math.isinf(x: Float) -> Bool` |
| `isnan` | 判断是否为非数。 | `math.isnan(x: Float) -> Bool` |
| `ldexp` | 计算 x * 2^i。 | `math.ldexp(x: Float, i: Int) -> Float` |
| `left_shift` | 左移位。 | `math.left_shift(a: Int, b: Int) -> Int` |
| `lgamma` | 伽马函数的自然对数。 | `math.lgamma(x: Float) -> Float` |
| `log` | 自然对数，可指定底数。 | `math.log(x: Float, base: Float = 2.718281828459045) -> Float` |
| `log10` | 以10为底的对数。 | `math.log10(x: Float) -> Float` |
| `log1p` | 计算 log(1+x)。 | `math.log1p(x: Float) -> Float` |
| `max` | 两个数中的较大值。 | `math.max(a: Int / Float, b: Int / Float) -> Int / Float` |
| `min` | 较小值。 | `math.min(a: Int / Float, b: Int / Float) -> Int / Float` |
| `mod` | 取模。 | `math.mod(a: Int / Float, b: Int / Float) -> Int / Float` |
| `modf` | 将浮点数分解为整数和小数部分。 | `math.modf(x: Float) -> Ptr[Tuple[Float, Float]]` |
| `pi` | 圆周率 π。 | `math.pi() -> Float` |
| `pow` | 幂运算。 | `math.pow(x: Float, y: Float) -> Float` |
| `powmod` | 模幂运算 (x^y) % mod。 | `math.powmod(x: Int, y: Int, mod: Int) -> Int` |
| `radians` | 角度转弧度。 | `math.radians(x: Float) -> Float` |
| `right_shift` | 右移位。 | `math.right_shift(a: Int, b: Int) -> Int` |
| `round` | 四舍五入。 | `math.round(number: Int / Float, ndigits: Int / None = None) -> Float` |
| `sin` | 正弦。 | `math.sin(x: Float) -> Float` |
| `sinh` | 双曲正弦。 | `math.sinh(x: Float) -> Float` |
| `sqrt` | 平方根。 | `math.sqrt(x: Float) -> Float` |
| `tan` | 正切。 | `math.tan(x: Float) -> Float` |
| `tanh` | 双曲正切。 | `math.tanh(x: Float) -> Float` |
| `trunc` | 截断取整。 | `math.trunc(x: Float) -> Int` |

---

<a id="random"></a>

## random

| 函数 | 描述 | 签名 |
|---|---|---|
| `betavariate` | Beta 分布的随机浮点数。 | `random.betavariate(alpha: Float, beta: Float) -> Float` |
| `choice` | 从序列中随机选择一个元素。 | `random.choice(seq: Ptr) -> Ptr` |
| `expovariate` | 指数分布的随机数。 | `random.expovariate(lambd: Float = 1.0) -> Float` |
| `gammavariate` | Gamma 分布的随机数。 | `random.gammavariate(alpha: Float, beta: Float) -> Float` |
| `gauss` | 高斯分布的随机数。 | `random.gauss(mu: Float = 0.0, sigma: Float = 1.0) -> Float` |
| `getstate` | 随机数生成器状态。 | `random.getstate() -> Ptr` |
| `lognormvariate` | 对数正态分布的随机数。 | `random.lognormvariate(mu: Float, sigma: Float) -> Float` |
| `normalvariate` | 正态分布的随机数。 | `random.normalvariate(mu: Float = 0.0, sigma: Float = 1.0) -> Float` |
| `paretovariate` | Pareto 分布的随机数。 | `random.paretovariate(alpha: Float) -> Float` |
| `randint` | 闭区间内的随机整数。 | `random.randint(a: Int, b: Int) -> Int` |
| `random` | [0.0, 1.0) 内的随机浮点数。 | `random.random() -> Float` |
| `randrange` | 从 range 中随机选取一个整数。 | `random.randrange(start: Int, stop: Int / None = None, step: Int = 1) -> Int` |
| `sample` | 从总体中随机抽取 k 个不重复元素。 | `random.sample(population: Ptr, k: Int) -> Ptr[Slice[Any]]` |
| `seed` | 设置随机种子。 | `random.seed(a: Int / Float / Str / None = None) -> Bool` |
| `setstate` | 恢复随机数生成器状态。 | `random.setstate(state: Ptr) -> Bool` |
| `shuffle` | 随机打乱列表（原地）。 | `random.shuffle(self: Ptr[Slice]) -> Bool` |
| `triangular` | 三角分布的随机数。 | `random.triangular(low: Float = 0.0, high: Float = 1.0, mode: Float / None = None) -> Float` |
| `uniform` | 均匀分布的随机数。 | `random.uniform(a: Float, b: Float) -> Float` |
| `vonmisesvariate` | von Mises 分布的随机数。 | `random.vonmisesvariate(mu: Float, kappa: Float) -> Float` |
| `weibullvariate` | Weibull 分布的随机数。 | `random.weibullvariate(alpha: Float, beta: Float) -> Float` |

---

<a id="json"></a>

## json

| 函数 | 描述 | 签名 |
|---|---|---|
| `dumps` | 将句柄指向的对象序列化为 JSON 字符串。除第一个参数外全部可选。 | `json.dumps(obj: Ptr, skipkeys: Bool = False, ensure_ascii: Bool = True, check_circular: Bool = True, allow_nan: Bool = True, indent: Int / Str / None = None, separators: Ptr[Tuple] / None = None, sort_keys: Bool = False) -> Str` |
| `fast_dumps` | 快速序列化直接值；仅支持基本类型，容器请用 `dumps`。 | `json.fast_dumps(obj: Raw) -> Str` |
| `fast_loads` | 快速解析 JSON 标量根；容器根会触发 VM 类型错误，请用 `loads`。⚠️ `null` 实际返回直接 `None`（而非 `Ptr[None]`），经 `{func}` 调用会触发 VM 类型错误（已知 bug）；需要空值请用 `loads` 或 `object.make_none()`。 | `json.fast_loads(string: Str) -> Raw / Ptr[None]` |
| `fix_object` | 修正 JSON 解析结果中的字符串类型，返回新句柄。 | `json.fix_object(obj: Ptr) -> Ptr` |
| `loads` | 解析 JSON，返回根对象句柄（对象/数组/标量均支持）。 | `json.loads(string: Str) -> Ptr` |

---

<a id="binascii"></a>

## binascii

| 函数 | 描述 | 签名 |
|---|---|---|
| `a2b_base64` | 将 Base64 字符串解码为原始字节串。 | `binascii.a2b_base64(string: Str) -> Str` |
| `a2b_hex` | 将十六进制字符串解码为二进制数据（同上）。 | `binascii.a2b_hex(string: Str) -> Str` |
| `b2a_base64` | 将二进制数据编码为 Base64 字符串。 | `binascii.b2a_base64(data: Str) -> Str` |
| `b2a_hex` | 将二进制数据编码为十六进制字符串。 | `binascii.b2a_hex(data: Str) -> Str` |
| `hexlify` | 同 b2a_hex。 | `binascii.hexlify(data: Str) -> Str` |

> 注：本模块输入/输出的是**原始字节串**（Py2 下即原生 `Str`），不是 UTF-8 文本——勿直接交给 `strings.*` 处理（`_force_cast` 会按 UTF-8 解码，随机字节可能抛异常）。

<a id="base64"></a>

## base64

| 函数 | 描述 | 签名 |
|---|---|---|
| `b16decode` | 将 Base16 字符串解码为二进制数据。可指定是否忽略大小写。 | `base64.b16decode(string: Str, casefold: Bool = False) -> Str` |
| `b16encode` | 将二进制数据编码为 Base16 字符串。 | `base64.b16encode(data: Str) -> Str` |
| `b32decode` | 将 Base32 字符串解码为二进制数据。 | `base64.b32decode(string: Str, casefold: Bool = False) -> Str` |
| `b32encode` | 将二进制数据编码为 Base32 字符串。 | `base64.b32encode(data: Str) -> Str` |
| `b64decode` | 将 Base64 字符串解码为二进制数据。可指定替代字符。 | `base64.b64decode(string: Str, altchars: Str = None) -> Str` |
| `b64encode` | 将二进制数据编码为 Base64 字符串。 | `base64.b64encode(data: Str) -> Str` |
| `standard_b64decode` | 按 Base64 标准解码字符串。 | `base64.standard_b64decode(string: Str) -> Str` |
| `standard_b64encode` | 按 Base64 标准编码。 | `base64.standard_b64encode(data: Str) -> Str` |
| `urlsafe_b64decode` | 解码 URL 安全的 Base64 字符串。 | `base64.urlsafe_b64decode(string: Str) -> Str` |
| `urlsafe_b64encode` | 编码为 URL 安全的 Base64 字符串。 | `base64.urlsafe_b64encode(data: Str) -> Str` |

> 注：与 `binascii` 相同，本模块输入/输出的是**原始字节串**（Py2 下即原生 `Str`），不是 UTF-8 文本——勿直接交给 `strings.*` 处理。

---

<a id="datetime_datetime"></a>

## datetime_datetime

| 函数 | 描述 | 签名 |
|---|---|---|
| `add_delta` | 加 timedelta。 | `datetime_datetime.add_delta(self: Ptr[datetime], delta: Ptr[timedelta]) -> Ptr[datetime]` |
| `combine` | 将日期和时间合并为 datetime。 | `datetime_datetime.combine(date: Ptr[date], time: Ptr[time]) -> Ptr[datetime]` |
| `ctime` | C 风格时间字符串。 | `datetime_datetime.ctime(self: Ptr[datetime]) -> Str` |
| `date` | 日期部分，date 句柄。 | `datetime_datetime.date(self: Ptr[datetime]) -> Ptr[date]` |
| `day` | 日。 | `datetime_datetime.day(self: Ptr[datetime]) -> Int` |
| `equal` | 相等。 | `datetime_datetime.equal(self: Ptr[datetime], other: Ptr[datetime]) -> Bool` |
| `format` | datetime 的字符串表示。 | `datetime_datetime.format(self: Ptr[datetime]) -> Str` |
| `fromordinal` | 从 Gregorian 序数创建 datetime。 | `datetime_datetime.fromordinal(n: Int) -> Ptr[datetime]` |
| `fromtimestamp` | 从时间戳创建本地 datetime。 | `datetime_datetime.fromtimestamp(timestamp: Float) -> Ptr[datetime]` |
| `greater` | 比较大于。 | `datetime_datetime.greater(self: Ptr[datetime], other: Ptr[datetime]) -> Bool` |
| `greater_equal` | 大于等于。 | `datetime_datetime.greater_equal(self: Ptr[datetime], other: Ptr[datetime]) -> Bool` |
| `hour` | 小时。 | `datetime_datetime.hour(self: Ptr[datetime]) -> Int` |
| `isocalendar` | ISO 日历元组 (年,周,周几) 的句柄。 | `datetime_datetime.isocalendar(self: Ptr[datetime]) -> Ptr[Tuple[Int, Int, Int]]` |
| `isoformat` | ISO 格式字符串，可指定分隔符。 | `datetime_datetime.isoformat(self: Ptr[datetime], sep: Str = 'T') -> Str` |
| `isoweekday` | ISO 星期几。 | `datetime_datetime.isoweekday(self: Ptr[datetime]) -> Int` |
| `less` | 小于。 | `datetime_datetime.less(self: Ptr[datetime], other: Ptr[datetime]) -> Bool` |
| `less_equal` | 小于等于。 | `datetime_datetime.less_equal(self: Ptr[datetime], other: Ptr[datetime]) -> Bool` |
| `max` | 最大可能的 datetime 句柄。 | `datetime_datetime.max() -> Ptr[datetime]` |
| `microsecond` | 微秒。 | `datetime_datetime.microsecond(self: Ptr[datetime]) -> Int` |
| `min` | 最小可能的 datetime 句柄。 | `datetime_datetime.min() -> Ptr[datetime]` |
| `minute` | 分钟。 | `datetime_datetime.minute(self: Ptr[datetime]) -> Int` |
| `month` | 月份。 | `datetime_datetime.month(self: Ptr[datetime]) -> Int` |
| `new` | 创建 datetime 对象，年、月、日必选，其余可选。 | `datetime_datetime.new(year: Int, month: Int, day: Int, hour: Int = 0, minute: Int = 0, second: Int = 0, microsecond: Int = 0) -> Ptr[datetime]` |
| `now` | 当前本地日期时间的句柄。 | `datetime_datetime.now() -> Ptr[datetime]` |
| `remove_datetime` | 两 datetime 相减，timedelta 句柄。 | `datetime_datetime.remove_datetime(self: Ptr[datetime], other: Ptr[datetime]) -> Ptr[timedelta]` |
| `remove_delta` | 减 timedelta。 | `datetime_datetime.remove_delta(self: Ptr[datetime], delta: Ptr[timedelta]) -> Ptr[datetime]` |
| `replace` | 替换部分字段，年、月、日必选，其余可选，默认均为 0。 | `datetime_datetime.replace(self: Ptr[datetime], year: Int, month: Int, day: Int, hour: Int = 0, minute: Int = 0, second: Int = 0, microsecond: Int = 0) -> Ptr[datetime]` |
| `second` | 秒。 | `datetime_datetime.second(self: Ptr[datetime]) -> Int` |
| `strftime` | 按格式化为字符串。 | `datetime_datetime.strftime(self: Ptr[datetime], format: Str) -> Str` |
| `strptime` | 从字符串解析为 datetime。 | `datetime_datetime.strptime(dateString: Str, format: Str) -> Ptr[datetime]` |
| `time` | 时间部分，time 句柄。 | `datetime_datetime.time(self: Ptr[datetime]) -> Ptr[time]` |
| `timetuple` | 时间元组句柄。 | `datetime_datetime.timetuple(self: Ptr[datetime]) -> Ptr[time]` |
| `today` | 今天日期（时间部分为0）的 datetime 句柄。 | `datetime_datetime.today() -> Ptr[datetime]` |
| `toordinal` | Gregorian 序数。 | `datetime_datetime.toordinal(self: Ptr[datetime]) -> Int` |
| `weekday` | 星期几（0-6）。 | `datetime_datetime.weekday(self: Ptr[datetime]) -> Int` |

---

<a id="datetime_date"></a>

## datetime_date

| 函数 | 描述 | 签名 |
|---|---|---|
| `add_delta` | 加 timedelta。 | `datetime_date.add_delta(self: Ptr[date], delta: Ptr[timedelta]) -> Ptr[date]` |
| `ctime` | C 风格日期字符串。 | `datetime_date.ctime(self: Ptr[date]) -> Str` |
| `day` | 日。 | `datetime_date.day(self: Ptr[date]) -> Int` |
| `equal` | 相等。 | `datetime_date.equal(self: Ptr[date], other: Ptr[date]) -> Bool` |
| `format` | date 的字符串表示。 | `datetime_date.format(self: Ptr[date]) -> Str` |
| `fromordinal` | 从序数创建 date。 | `datetime_date.fromordinal(n: Int) -> Ptr[date]` |
| `fromtimestamp` | 从时间戳创建 date。 | `datetime_date.fromtimestamp(timestamp: Float) -> Ptr[date]` |
| `greater` | 比较大于。 | `datetime_date.greater(self: Ptr[date], other: Ptr[date]) -> Bool` |
| `greater_equal` | 大于等于。 | `datetime_date.greater_equal(self: Ptr[date], other: Ptr[date]) -> Bool` |
| `isocalendar` | ISO 日历元组句柄。 | `datetime_date.isocalendar(self: Ptr[date]) -> Ptr[Tuple[Int, Int, Int]]` |
| `isoformat` | ISO 格式字符串。 | `datetime_date.isoformat(self: Ptr[date]) -> Str` |
| `isoweekday` | ISO 星期几。 | `datetime_date.isoweekday(self: Ptr[date]) -> Int` |
| `less` | 小于。 | `datetime_date.less(self: Ptr[date], other: Ptr[date]) -> Bool` |
| `less_equal` | 小于等于。 | `datetime_date.less_equal(self: Ptr[date], other: Ptr[date]) -> Bool` |
| `max` | 最大 date 句柄。 | `datetime_date.max() -> Ptr[date]` |
| `min` | 最小 date 句柄。 | `datetime_date.min() -> Ptr[date]` |
| `month` | 月份。 | `datetime_date.month(self: Ptr[date]) -> Int` |
| `new` | 创建 date 对象，年、月、日必选。 | `datetime_date.new(year: Int, month: Int, day: Int) -> Ptr[date]` |
| `remove_date` | 两 date 相减，timedelta 句柄。 | `datetime_date.remove_date(self: Ptr[date], other: Ptr[date]) -> Ptr[timedelta]` |
| `remove_delta` | 减 timedelta。 | `datetime_date.remove_delta(self: Ptr[date], delta: Ptr[timedelta]) -> Ptr[date]` |
| `replace` | 替换字段。 | `datetime_date.replace(self: Ptr[date], year: Int, month: Int, day: Int) -> Ptr[date]` |
| `strftime` | 格式化。 | `datetime_date.strftime(self: Ptr[date], format: Str) -> Str` |
| `timetuple` | 时间元组句柄。 | `datetime_date.timetuple(self: Ptr[date]) -> Ptr[time]` |
| `today` | 今天日期句柄。 | `datetime_date.today() -> Ptr[date]` |
| `toordinal` | 序数。 | `datetime_date.toordinal(self: Ptr[date]) -> Int` |
| `weekday` | 星期几（0-6）。 | `datetime_date.weekday(self: Ptr[date]) -> Int` |
| `year` | 年份。 | `datetime_date.year(self: Ptr[date]) -> Int` |

---

<a id="datetime_time"></a>

## datetime_time

| 函数 | 描述 | 签名 |
|---|---|---|
| `equal` | 相等比较。 | `datetime_time.equal(self: Ptr[time], other: Ptr[time]) -> Bool` |
| `format` | time 的字符串表示。 | `datetime_time.format(self: Ptr[time]) -> Str` |
| `greater` | 大于比较。 | `datetime_time.greater(self: Ptr[time], other: Ptr[time]) -> Bool` |
| `greater_equal` | 大于等于比较。 | `datetime_time.greater_equal(self: Ptr[time], other: Ptr[time]) -> Bool` |
| `hour` | 小时（整数）。 | `datetime_time.hour(self: Ptr[time]) -> Int` |
| `isoformat` | ISO 格式时间字符串。 | `datetime_time.isoformat(self: Ptr[time]) -> Str` |
| `less` | 小于比较。 | `datetime_time.less(self: Ptr[time], other: Ptr[time]) -> Bool` |
| `less_equal` | 小于等于比较。 | `datetime_time.less_equal(self: Ptr[time], other: Ptr[time]) -> Bool` |
| `max` | 最大可能的 time 句柄。 | `datetime_time.max() -> Ptr[time]` |
| `microsecond` | 微秒（整数）。 | `datetime_time.microsecond(self: Ptr[time]) -> Int` |
| `min` | 最小可能的 time 句柄。 | `datetime_time.min() -> Ptr[time]` |
| `minute` | 分钟（整数）。 | `datetime_time.minute(self: Ptr[time]) -> Int` |
| `new` | 创建 time 对象，所有参数可选，默认均为 0。 | `datetime_time.new(hour: Int = 0, minute: Int = 0, second: Int = 0, microsecond: Int = 0) -> Ptr[time]` |
| `replace` | 替换部分字段，所有参数可选，默认均为 0。 | `datetime_time.replace(self: Ptr[time], hour: Int = 0, minute: Int = 0, second: Int = 0, microsecond: Int = 0) -> Ptr[time]` |
| `second` | 秒（整数）。 | `datetime_time.second(self: Ptr[time]) -> Int` |
| `strftime` | 按格式化为字符串。 | `datetime_time.strftime(self: Ptr[time], format: Str) -> Str` |

---

<a id="datetime_timedelta"></a>

## datetime_timedelta

| 函数 | 描述 | 签名 |
|---|---|---|
| `abs` | 取绝对值。 | `datetime_timedelta.abs(self: Ptr[timedelta]) -> Ptr[timedelta]` |
| `add` | 两 timedelta 相加。 | `datetime_timedelta.add(self: Ptr[timedelta], other: Ptr[timedelta]) -> Ptr[timedelta]` |
| `days` | 天数（整数）。 | `datetime_timedelta.days(self: Ptr[timedelta]) -> Int` |
| `divide` | timedelta 除以数值。 | `datetime_timedelta.divide(self: Ptr[timedelta], divisor: Float) -> Ptr[timedelta]` |
| `equal` | 相等比较。 | `datetime_timedelta.equal(self: Ptr[timedelta], other: Ptr[timedelta]) -> Bool` |
| `format` | timedelta 的字符串表示。 | `datetime_timedelta.format(self: Ptr[timedelta]) -> Str` |
| `greater` | 大于比较。 | `datetime_timedelta.greater(self: Ptr[timedelta], other: Ptr[timedelta]) -> Bool` |
| `greater_equal` | 大于等于比较。 | `datetime_timedelta.greater_equal(self: Ptr[timedelta], other: Ptr[timedelta]) -> Bool` |
| `less` | 小于比较。 | `datetime_timedelta.less(self: Ptr[timedelta], other: Ptr[timedelta]) -> Bool` |
| `less_equal` | 小于等于比较。 | `datetime_timedelta.less_equal(self: Ptr[timedelta], other: Ptr[timedelta]) -> Bool` |
| `max` | 最大可能的 timedelta 句柄。 | `datetime_timedelta.max() -> Ptr[timedelta]` |
| `microseconds` | 微秒数（浮点）。 | `datetime_timedelta.microseconds(self: Ptr[timedelta]) -> Float` |
| `min` | 最小可能的 timedelta 句柄。 | `datetime_timedelta.min() -> Ptr[timedelta]` |
| `negative` | 取负。 | `datetime_timedelta.negative(self: Ptr[timedelta]) -> Ptr[timedelta]` |
| `new` | 创建 timedelta 对象。所有参数可选，默认均为 0.0。 | `datetime_timedelta.new(days: Float = 0.0, seconds: Float = 0.0, microseconds: Float = 0.0, milliseconds: Float = 0.0, minutes: Float = 0.0, hours: Float = 0.0, weeks: Float = 0.0) -> Ptr[timedelta]` |
| `remove` | 两 timedelta 相减。 | `datetime_timedelta.remove(self: Ptr[timedelta], other: Ptr[timedelta]) -> Ptr[timedelta]` |
| `seconds` | 秒数（浮点）。 | `datetime_timedelta.seconds(self: Ptr[timedelta]) -> Float` |
| `times` | timedelta 乘以数值。 | `datetime_timedelta.times(self: Ptr[timedelta], factor: Float) -> Ptr[timedelta]` |
| `total_seconds` | 总秒数（浮点）。 | `datetime_timedelta.total_seconds(self: Ptr[timedelta]) -> Float` |

---
