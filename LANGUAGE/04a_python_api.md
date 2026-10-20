# 04a — Python API

> 「静态模块」：Python 实现层，无 Minecraft 依赖，多数返回直接值。
> 本表已对照上游 nemc-form-script `e08d1fe`（2026-10-09）的静态内置模块源码核对。
> 所有 API 调用使用 `{func, 模块.函数(参数...)}` 格式；签名表中省略 `{func, ...}` 外壳，写作 `模块.函数(参数...) -> 返回`。
> 句柄机制见 02_handle_system.md，容器行为约束注记于本表各函数描述列。
> 类型标注层次（`Any` / `DirtyRaw` / `Raw` / `Ptr`）见 [08_dirty_raw.md](08_dirty_raw.md)。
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
> 类型联合用 `/` 分隔（如 `int / float`），避免与 Markdown 表格分隔符冲突。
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
| `int` `bool` `float` `str` | 基本类型的直接值 | |
| `int / float` | 整数或浮点数 | |
| `Raw` | `int / bool / float / str` 直接值；不接受句柄 | `object.raw_type()` 判断类型码 |
| `Any` | 任意对象，包括直接值和句柄；用于泛型位置或动态返回值 | |
| `None` | 空值 | 句柄指向 None 时仍按句柄标注 |

> 值接口的写参数（`append` / `set` / `insert` / `new` 等）使用 `Raw`，只接受直接值。需要把容器写入容器时，必须改用对应的 `ptr_*` 接口并传入 `Ptr[Any]`。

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
| `Ptr[int]` `Ptr[bool]` `Ptr[float]` `Ptr[str]` | 基本类型值 | `object.deref()` 取出 |
| `Ptr[Slice[T]]` | HPL 切片，元素为 `T` | `slices.*` 操作 |
| `Ptr[Map[K, V]]` | HPL 映射，键 `K`、值 `V` | `maps.*` 操作 |
| `Ptr[Tuple[T1, T2, ...]]` | HPL 元组，字段按序 | `tuple.*` 操作 |
| `Ptr[Set[T]]` | HPL 集合，元素为 `T` | `set.*` 操作 |
| `Ptr[datetime]` / `Ptr[date]` / `Ptr[time]` / `Ptr[timedelta]` | 日期时间对象 | `datetime_*.*` 操作 |
| `Ptr[UUID]` | UUID 对象 | `uuid.*` 操作 |
| `Ptr[Any]` | 任意对象 | 根据来源判断操作方式 |

### 容器结构标注

> `Ptr[...]` 只包最外层句柄；容器内部保存的是真实对象，不写 `Ptr`。容器类型使用 HPL 容器构造器，泛型语法沿用 Python：
>
> - `Ptr[Slice[str]]`：字符串列表句柄
> - `Ptr[Map[str, Any]]`：字符串键、任意值的映射句柄
> - `Ptr[Tuple[int, bool]]`：两个字段分别为 int 和 bool 的元组句柄
> - `Ptr[Slice[Map[str, Any]]]`：元素为映射的列表句柄
>
> 结构未知时可以省略泛型参数，写作 `Ptr[Slice]` / `Ptr[Map]` / `Ptr[Tuple]` / `Ptr[Set]`。需要对嵌套容器调用 `maps.*` / `slices.*` 时，先用 `object.ref()` 取得嵌套容器句柄。

### 结构别名

> 结构别名只用于 ModSDK API。Python API 的签名直接使用 `Slice` / `Map` / `Tuple` / `Set` 及上述句柄标注，不使用引擎结构别名。

---

<a id="object"></a>

## object

| 函数 | 描述 | 签名 |
|---|---|---|
| `can_deref` | 检查句柄是否指向可解引用的基本类型值。 | `object.can_deref(ptr: Ptr[Any]) -> bool` |
| `deref` | 解引用句柄，返回基本类型值；指向容器时抛异常。 | `object.deref(ptr: Ptr[Any]) -> Raw` |
| `finalise` | 终结对象的固定状态，恢复为普通句柄，当前帧结束时自动回收。 | `object.finalise(ptr: Ptr[Any]) -> bool` |
| `is_none` | 判断句柄指向的对象是否为 None。 | `object.is_none(ptr: Ptr[Any]) -> bool` |
| `is_ptr` | 判断给定整数是否为一个有效句柄。 | `object.is_ptr(ptr: int) -> bool` |
| `make_none` | 创建一个表示空值的 None 对象。 | `object.make_none() -> Ptr[Any]` |
| `pin` | 固定对象，使句柄跨执行帧存活（不被帧结束的自动回收清理）。 | `object.pin(ptr: Ptr[Any]) -> bool` |
| `raw_type` | 获取基本类型对象的类型码。见下表。 | `object.raw_type(obj: int / bool / float / str) -> int` |
| `ref` | 创建对象的句柄，用于后续通过句柄操作对象。 | `object.ref(obj: Raw) -> Ptr[Raw]` |
| `ref_type` | 获取句柄指向对象的类型码。见下表。 | `object.ref_type(ptr: Ptr[Any]) -> int` |
| `release` | 释放句柄所管理的资源，句柄变为无效。 | `object.release(ptr: Ptr[Any]) -> bool` |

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
| `abs` | 绝对值。 | `reflect.abs(self: Ptr[Any]) -> Ptr[Any]` |
| `add` | 加法运算（`+`），失败返回 0。 | `reflect.add(self: Ptr[Any], other: Ptr[Any]) -> Ptr[Any]` |
| `and` | 对两个对象进行逻辑与运算（短路求值，返回首个假值或末值），失败返回 0。 | `reflect.and(self: Ptr[Any], other: Ptr[Any]) -> Ptr[Any]` |
| `bit_and` | 按位与。 | `reflect.bit_and(self: Ptr[int], other: Ptr[int]) -> Ptr[int]` |
| `bit_not` | 按位取反。 | `reflect.bit_not(self: Ptr[int]) -> Ptr[int]` |
| `bit_or` | 按位或。 | `reflect.bit_or(self: Ptr[int], other: Ptr[int]) -> Ptr[int]` |
| `bit_xor` | 按位异或。 | `reflect.bit_xor(self: Ptr[int], other: Ptr[int]) -> Ptr[int]` |
| `call` | 调用可调用对象，成功返回指向结果的句柄，失败返回错误信息字符串。 | `reflect.call(self: Ptr[Any], *args: Ptr[Any]) -> Ptr[Any] / str` |
| `callable` | 检查对象是否可调用。 | `reflect.callable(self: Ptr[Any]) -> bool` |
| `cast` | 将对象 A 转换为对象 B 的类型，失败返回 0。 | `reflect.cast(self: Ptr[Any], other: Ptr[Any]) -> Ptr[Any]` |
| `copy` | 对象的浅拷贝，失败返回 0。 | `reflect.copy(self: Ptr[Any]) -> Ptr[Any]` |
| `deepcopy` | 对象的深拷贝，失败返回 0。 | `reflect.deepcopy(self: Ptr[Any]) -> Ptr[Any]` |
| `delattr` | 删除对象的指定属性。 | `reflect.delattr(self: Ptr[Any], attr: str) -> bool` |
| `dir` | 对象的属性名称列表，失败返回 0。 | `reflect.dir(self: Ptr[Any]) -> Ptr[Slice[str]]` |
| `divide` | 除法运算（`/`），恒返回 float。 | `reflect.divide(self: Ptr[Any], other: Ptr[Any]) -> Ptr[Any]` |
| `equal` | 相等比较。 | `reflect.equal(self: Ptr[Any], other: Ptr[Any]) -> Ptr[bool]` |
| `floordiv` | 整数除法（`//`）。 | `reflect.floordiv(self: Ptr[int] / Ptr[float], other: Ptr[int] / Ptr[float]) -> Ptr[Any]` |
| `format` | 对象的字符串表示，失败返回 0。 | `reflect.format(self: Ptr[Any]) -> Ptr[str]` |
| `getattr` | 获取对象的指定属性值，失败返回 0。 | `reflect.getattr(self: Ptr[Any], attr: str) -> Ptr[Any]` |
| `greater` | 大于比较（`>`）。 | `reflect.greater(self: Ptr[Any], other: Ptr[Any]) -> Ptr[bool]` |
| `greater_equal` | 大于等于比较（`>=`）。 | `reflect.greater_equal(self: Ptr[Any], other: Ptr[Any]) -> Ptr[bool]` |
| `hasattr` | 检查对象是否拥有指定属性。 | `reflect.hasattr(self: Ptr[Any], attr: str) -> bool` |
| `in` | 检查元素是否在容器中，等同于 Python `A in B`。 | `reflect.in(element: Ptr[Any], container: Ptr[Any]) -> Ptr[bool]` |
| `inverse` | 逻辑非运算。 | `reflect.inverse(self: Ptr[Any]) -> Ptr[bool]` |
| `left_shift` | 左移位。 | `reflect.left_shift(self: Ptr[int], other: Ptr[int]) -> Ptr[int]` |
| `length` | 对象的长度，失败返回 0。 | `reflect.length(self: Ptr[Any]) -> Ptr[int]` |
| `less` | 小于比较（`<`）。 | `reflect.less(self: Ptr[Any], other: Ptr[Any]) -> Ptr[bool]` |
| `less_equal` | 小于等于比较（`<=`）。 | `reflect.less_equal(self: Ptr[Any], other: Ptr[Any]) -> Ptr[bool]` |
| `max` | 序列中的最大值。 | `reflect.max(self: Ptr[Any]) -> Ptr[Any]` |
| `min` | 最小值。 | `reflect.min(self: Ptr[Any]) -> Ptr[Any]` |
| `mod` | 取模运算（`%`）。 | `reflect.mod(self: Ptr[Any], other: Ptr[Any]) -> Ptr[Any]` |
| `negative` | 取负运算（`-x`）。 | `reflect.negative(self: Ptr[Any]) -> Ptr[Any]` |
| `not_equal` | 不等比较。 | `reflect.not_equal(self: Ptr[Any], other: Ptr[Any]) -> Ptr[bool]` |
| `or` | 逻辑或运算（短路求值，返回首个真值或末值），失败返回 0。 | `reflect.or(self: Ptr[Any], other: Ptr[Any]) -> Ptr[Any]` |
| `pow` | 幂运算（`**`）。 | `reflect.pow(self: Ptr[Any], other: Ptr[Any]) -> Ptr[Any]` |
| `powmod` | 模幂运算 `pow(A, B, C)`。 | `reflect.powmod(self: Ptr[int], other: Ptr[int], mod: Ptr[int]) -> Ptr[int]` |
| `remove` | 减法运算（`-`），失败返回 0。 | `reflect.remove(self: Ptr[Any], other: Ptr[Any]) -> Ptr[Any]` |
| `right_shift` | 右移位。 | `reflect.right_shift(self: Ptr[int], other: Ptr[int]) -> Ptr[int]` |
| `round` | 四舍五入，可指定小数位数。 | `reflect.round(self: Ptr[int] / Ptr[float], ndigits: int / None = None) -> Ptr[Any]` |
| `setattr` | 设置对象的指定属性值。 | `reflect.setattr(self: Ptr[Any], attr: str, value: Ptr[Any]) -> bool` |
| `sum` | 序列的和。 | `reflect.sum(self: Ptr[Any]) -> Ptr[Any]` |
| `times` | 乘法运算（`*`）。 | `reflect.times(self: Ptr[Any], other: Ptr[Any]) -> Ptr[Any]` |
| `vars` | 对象的属性字典，失败返回 0。 | `reflect.vars(self: Ptr[Any]) -> Ptr[Map[str, Any]]` |

---

<a id="slices"></a>

## slices

| 函数 | 描述 | 签名 |
|---|---|---|
| `append` | 向切片末尾追加元素。 | `slices.append(self: Ptr[Slice], value: Raw) -> bool` |
| `binsearch` | 在升序切片中二分查找；返回 (索引, 是否命中) 元组句柄。 | `slices.binsearch(self: Ptr[Slice], value: Raw) -> Ptr[Tuple[int, bool]]` |
| `cast` | 将其他可迭代对象转换为切片。 | `slices.cast(obj: Ptr[Any]) -> Ptr[Slice]` |
| `concat` | 连接多个切片。 | `slices.concat(*others: Ptr[Slice]) -> Ptr[Slice]` |
| `copy` | 切片的浅拷贝。 | `slices.copy(self: Ptr[Slice]) -> Ptr[Slice]` |
| `format` | 切片的字符串表示。 | `slices.format(self: Ptr[Slice]) -> str` |
| `get` | 获取指定索引的元素（直接值）；负索引与越界抛异常。 | `slices.get(self: Ptr[Slice], index: int) -> Raw` |
| `in` | 检查元素是否存在于切片中。 | `slices.in(self: Ptr[Slice], value: Raw) -> bool` |
| `insert` | 在指定位置插入元素；索引允许 0 至长度（含），否则抛异常。 | `slices.insert(self: Ptr[Slice], index: int, value: Raw) -> bool` |
| `length` | 切片长度。 | `slices.length(self: Ptr[Slice]) -> int` |
| `make` | 创建指定长度和默认值的切片。 | `slices.make(length: int, value: Raw) -> Ptr[Slice]` |
| `max` | 切片中的最大值（直接值）。 | `slices.max(self: Ptr[Slice]) -> Raw` |
| `min` | 最小值（直接值）。 | `slices.min(self: Ptr[Slice]) -> Raw` |
| `new` | 创建新切片，可传入初始元素。 | `slices.new(*elements: Raw) -> Ptr[Slice]` |
| `pop` | 移除并返回最后一个元素（直接值）。 | `slices.pop(self: Ptr[Slice]) -> Raw` |
| `ptr_append` | 追加元素（通过值句柄）。 | `slices.ptr_append(self: Ptr[Slice], value: Ptr[Any]) -> bool` |
| `ptr_binsearch` | 二分查找（通过值句柄）；行为与返回同 `binsearch`。 | `slices.ptr_binsearch(self: Ptr[Slice], value: Ptr[Any]) -> Ptr[Tuple[int, bool]]` |
| `ptr_get` | 获取指向指定索引元素的句柄；负索引与越界抛异常。 | `slices.ptr_get(self: Ptr[Slice], index: int) -> Ptr[Any]` |
| `ptr_in` | 检查元素是否存在于切片中（通过值句柄）。 | `slices.ptr_in(self: Ptr[Slice], value: Ptr[Any]) -> bool` |
| `ptr_insert` | 插入元素（通过值句柄）；索引允许 0 至长度（含），否则抛异常。 | `slices.ptr_insert(self: Ptr[Slice], index: int, value: Ptr[Any]) -> bool` |
| `ptr_pop` | 移除最后一个元素（通过值句柄）。 | `slices.ptr_pop(self: Ptr[Slice]) -> Ptr[Any]` |
| `ptr_set` | 设置指定索引的元素（通过值句柄）；负索引与越界抛异常。 | `slices.ptr_set(self: Ptr[Slice], index: int, value: Ptr[Any]) -> bool` |
| `reverse` | 反转切片。 | `slices.reverse(self: Ptr[Slice]) -> bool` |
| `set` | 设置指定索引的元素；负索引与越界抛异常。 | `slices.set(self: Ptr[Slice], index: int, value: Raw) -> bool` |
| `sort` | 对切片排序，可指定是否反向。 | `slices.sort(self: Ptr[Slice], reverse: bool = False) -> bool` |
| `sub` | 截取子切片；索引越界或 `end < start` 时抛异常。 | `slices.sub(self: Ptr[Slice], start: int, end: int) -> Ptr[Slice]` |
| `sum` | 切片中数值元素的和（直接值）；含非数值元素抛异常。 | `slices.sum(self: Ptr[Slice]) -> int / float` |

---

<a id="maps"></a>

## maps

| 函数 | 描述 | 签名 |
|---|---|---|
| `cast` | 将其他对象强制转换为映射。 | `maps.cast(obj: Ptr[Any]) -> Ptr[Map]` |
| `clear` | 清空映射。 | `maps.clear(self: Ptr[Map]) -> bool` |
| `copy` | 映射的浅拷贝。 | `maps.copy(self: Ptr[Map]) -> Ptr[Map]` |
| `del` | 删除指定键值对。 | `maps.del(self: Ptr[Map], key: Raw) -> bool` |
| `equal` | 比较两个映射是否相等；若两者均为有序映射，还比较插入顺序。 | `maps.equal(self: Ptr[Map], other: Ptr[Map]) -> bool` |
| `exist` | 检查键是否存在。 | `maps.exist(self: Ptr[Map], key: Raw) -> bool` |
| `format` | 映射的字符串表示（直接字符串）。 | `maps.format(self: Ptr[Map]) -> str` |
| `get` | 获取指定键的值（直接值），键必须存在，否则异常。 | `maps.get(self: Ptr[Map], key: Raw) -> Raw` |
| `items` | 所有键值对组成的切片句柄（每个元素为二元组）。 | `maps.items(self: Ptr[Map]) -> Ptr[Slice[Tuple[Any, Any]]]` |
| `keys` | 所有键组成的切片句柄。 | `maps.keys(self: Ptr[Map]) -> Ptr[Slice[Any]]` |
| `length` | 映射中键值对数量（直接整数）。 | `maps.length(self: Ptr[Map]) -> int` |
| `new` | 创建新映射，可指定是否有序，并可传入键值对初始化。 | `maps.new(ordered: bool = False, *kvs: Raw) -> Ptr[Map]` |
| `pop` | 移除指定键并返回其值（直接值）；键不存在抛异常。 | `maps.pop(self: Ptr[Map], key: Raw) -> Raw` |
| `ptr_del` | 删除指定键值对（通过键句柄）。 | `maps.ptr_del(self: Ptr[Map], key: Ptr[Any]) -> bool` |
| `ptr_exist` | 检查键是否存在（通过键句柄）。 | `maps.ptr_exist(self: Ptr[Map], key: Ptr[Any]) -> bool` |
| `ptr_get` | 获取指向指定键值的句柄；键不存在抛异常。 | `maps.ptr_get(self: Ptr[Map], key: Ptr[Any]) -> Ptr[Any]` |
| `ptr_pop` | 移除指定键（通过键句柄）；键不存在抛异常。 | `maps.ptr_pop(self: Ptr[Map], key: Ptr[Any]) -> Ptr[Any]` |
| `ptr_set` | 设置键值对（通过键句柄和值句柄）。 | `maps.ptr_set(self: Ptr[Map], key: Ptr[Any], value: Ptr[Any]) -> bool` |
| `set` | 设置键值对。 | `maps.set(self: Ptr[Map], key: Raw, value: Raw) -> bool` |
| `values` | 所有值组成的切片句柄。 | `maps.values(self: Ptr[Map]) -> Ptr[Slice[Any]]` |

---

<a id="Tuple"></a>

## tuple

| 函数 | 描述 | 签名 |
|---|---|---|
| `cast` | 将其他可迭代对象转换为元组。 | `tuple.cast(obj: Ptr[Any]) -> Ptr[Tuple]` |
| `format` | 元组的字符串表示（直接字符串）。 | `tuple.format(self: Ptr[Tuple]) -> str` |
| `get` | 获取指定索引的元素（直接值）；负索引与越界抛异常。 | `tuple.get(self: Ptr[Tuple], index: int) -> Raw` |
| `in` | 检查元素是否存在于元组中。 | `tuple.in(self: Ptr[Tuple], value: Raw) -> bool` |
| `length` | 元组长度（直接整数）。 | `tuple.length(self: Ptr[Tuple]) -> int` |
| `max` | 元组中的最大值（直接值）。 | `tuple.max(self: Ptr[Tuple]) -> Raw` |
| `min` | 最小值（直接值）。 | `tuple.min(self: Ptr[Tuple]) -> Raw` |
| `new` | 创建新元组，可传入元素。 | `tuple.new(*elements: Raw) -> Ptr[Tuple]` |
| `ptr_get` | 获取指向指定索引元素的句柄；负索引与越界抛异常。 | `tuple.ptr_get(self: Ptr[Tuple], index: int) -> Ptr[Any]` |
| `ptr_in` | 检查元素是否存在于元组中（通过值句柄）。 | `tuple.ptr_in(self: Ptr[Tuple], value: Ptr[Any]) -> bool` |
| `sub` | 截取子元组；索引越界或 `end < start` 时抛异常。 | `tuple.sub(self: Ptr[Tuple], start: int, end: int) -> Ptr[Tuple]` |
| `sum` | 元组中数值元素的和（直接值）；含非数值元素抛异常。 | `tuple.sum(self: Ptr[Tuple]) -> int / float` |

---

<a id="Set"></a>

## set

| 函数 | 描述 | 签名 |
|---|---|---|
| `add` | 向集合添加元素。 | `set.add(self: Ptr[Set], value: Raw) -> bool` |
| `cast` | 将其他可迭代对象转换为集合。 | `set.cast(obj: Ptr[Any]) -> Ptr[Set]` |
| `clear` | 清空集合。 | `set.clear(self: Ptr[Set]) -> bool` |
| `copy` | 集合的浅拷贝。 | `set.copy(self: Ptr[Set]) -> Ptr[Set]` |
| `difference` | 两个集合的差集（新集合句柄）。 | `set.difference(self: Ptr[Set], other: Ptr[Set]) -> Ptr[Set]` |
| `discard` | 移除指定元素（不存在时忽略）。 | `set.discard(self: Ptr[Set], value: Raw) -> bool` |
| `exist` | 检查元素是否存在于集合中。 | `set.exist(self: Ptr[Set], value: Raw) -> bool` |
| `format` | 集合的字符串表示（直接字符串）。 | `set.format(self: Ptr[Set]) -> str` |
| `intersection` | 交集（新集合句柄）。 | `set.intersection(self: Ptr[Set], other: Ptr[Set]) -> Ptr[Set]` |
| `isdisjoint` | 判断两个集合是否不相交。 | `set.isdisjoint(self: Ptr[Set], other: Ptr[Set]) -> bool` |
| `issubset` | 判断一个集合是否为另一个的子集。 | `set.issubset(self: Ptr[Set], other: Ptr[Set]) -> bool` |
| `issuperset` | 判断一个集合是否为另一个的超集。 | `set.issuperset(self: Ptr[Set], other: Ptr[Set]) -> bool` |
| `length` | 集合中元素个数（直接整数）。 | `set.length(self: Ptr[Set]) -> int` |
| `max` | 集合中的最大值（直接值）。 | `set.max(self: Ptr[Set]) -> Raw` |
| `min` | 最小值（直接值）。 | `set.min(self: Ptr[Set]) -> Raw` |
| `new` | 创建新集合，可传入初始元素。 | `set.new(*elements: Raw) -> Ptr[Set]` |
| `pop` | 随机移除并返回一个元素（直接值）。 | `set.pop(self: Ptr[Set]) -> Raw` |
| `ptr_add` | 添加元素（通过值句柄）。 | `set.ptr_add(self: Ptr[Set], value: Ptr[Any]) -> bool` |
| `ptr_discard` | 移除元素（通过值句柄）。 | `set.ptr_discard(self: Ptr[Set], value: Ptr[Any]) -> bool` |
| `ptr_exist` | 检查元素是否存在于集合中（通过值句柄）。 | `set.ptr_exist(self: Ptr[Set], value: Ptr[Any]) -> bool` |
| `ptr_pop` | 随机移除一个元素（通过值句柄）。 | `set.ptr_pop(self: Ptr[Set]) -> Ptr[Any]` |
| `ptr_remove` | 移除元素（通过值句柄）；元素不存在抛异常。 | `set.ptr_remove(self: Ptr[Set], value: Ptr[Any]) -> bool` |
| `remove` | 移除指定元素，若不存在则异常。 | `set.remove(self: Ptr[Set], value: Raw) -> bool` |
| `sum` | 集合中数值元素的和（直接值）。 | `set.sum(self: Ptr[Set]) -> int / float` |
| `symmetric_difference` | 对称差集（新集合句柄）。 | `set.symmetric_difference(self: Ptr[Set], other: Ptr[Set]) -> Ptr[Set]` |
| `union` | 并集（新集合句柄）。 | `set.union(self: Ptr[Set], other: Ptr[Set]) -> Ptr[Set]` |

---

<a id="strings"></a>

## strings

| 函数 | 描述 | 签名 |
|---|---|---|
| `capitalize` | 首字母大写。 | `strings.capitalize(self: str) -> str` |
| `cast` | 将句柄指向的对象转换为字符串。 | `strings.cast(obj: Ptr[Any]) -> str` |
| `center` | 居中填充。 | `strings.center(self: str, width: int, fillchar: str = ' ') -> str` |
| `chr` | 码点对应的字符（字符串）。 | `strings.chr(codepoint: int) -> str` |
| `endswith` | 判断是否以指定后缀结尾。 | `strings.endswith(self: str, suffix: str, start: int / None = None, end: int / None = None) -> bool` |
| `equalfold` | 不区分大小写比较两个字符串。 | `strings.equalfold(self: str, other: str) -> bool` |
| `find` | 查找子串首次出现位置，找不到返回 -1。 | `strings.find(self: str, substring: str, start: int / None = None, end: int / None = None) -> int` |
| `format` | 按 Python 字符串格式规范格式化。 | `strings.format(string: str, *args: Raw) -> str` |
| `index` | 类似 find，但找不到时抛出异常。 | `strings.index(self: str, substring: str, start: int / None = None, end: int / None = None) -> int` |
| `isalnum` | 判断是否全为字母或数字。 | `strings.isalnum(self: str) -> bool` |
| `isalpha` | 判断是否全为字母。 | `strings.isalpha(self: str) -> bool` |
| `isdigit` | 判断是否全为数字。 | `strings.isdigit(self: str) -> bool` |
| `islower` | 判断是否全小写。 | `strings.islower(self: str) -> bool` |
| `isspace` | 判断是否全空白。 | `strings.isspace(self: str) -> bool` |
| `istitle` | 判断是否为标题格式。 | `strings.istitle(self: str) -> bool` |
| `isupper` | 判断是否全大写。 | `strings.isupper(self: str) -> bool` |
| `join` | 用当前字符串连接切片中的字符串元素。 | `strings.join(self: str, parts: Ptr[Slice]) -> str` |
| `length` | 字符串长度（直接整数）。 | `strings.length(self: str) -> int` |
| `ljust` | 左对齐填充。 | `strings.ljust(self: str, width: int, fillchar: str = ' ') -> str` |
| `lower` | 转换为小写。 | `strings.lower(self: str) -> str` |
| `lstrip` | 去除左侧空白，可指定要去除的字符集。 | `strings.lstrip(self: str, chars: str / None = None) -> str` |
| `ord` | 字符的 Unicode 码点。 | `strings.ord(char: str) -> int` |
| `replace` | 替换子串。 | `strings.replace(self: str, old: str, new: str, count: int = -1) -> str` |
| `rfind` | 从右侧查找。 | `strings.rfind(self: str, substring: str, start: int / None = None, end: int / None = None) -> int` |
| `rindex` | 类似 rfind，但找不到时抛出异常。 | `strings.rindex(self: str, substring: str, start: int / None = None, end: int / None = None) -> int` |
| `rjust` | 右对齐填充。 | `strings.rjust(self: str, width: int, fillchar: str = ' ') -> str` |
| `rsplit` | 从右侧开始分割。 | `strings.rsplit(self: str, sep: str / None = None, maxsplit: int = -1) -> Ptr[Slice[str]]` |
| `rstrip` | 去除右侧空白，可指定要去除的字符集。 | `strings.rstrip(self: str, chars: str / None = None) -> str` |
| `split` | 按分隔符分割字符串。 | `strings.split(self: str, sep: str / None = None, maxsplit: int = -1) -> Ptr[Slice[str]]` |
| `startswith` | 判断是否以指定前缀开头。 | `strings.startswith(self: str, prefix: str, start: int / None = None, end: int / None = None) -> bool` |
| `strip` | 去除两侧空白，可指定要去除的字符集。 | `strings.strip(self: str, chars: str / None = None) -> str` |
| `sub` | 截取子字符串。 | `strings.sub(self: str, start: int, end: int) -> str` |
| `swapcase` | 大小写互换。 | `strings.swapcase(self: str) -> str` |
| `title` | 转换为标题格式。 | `strings.title(self: str) -> str` |
| `upper` | 转换为大写。 | `strings.upper(self: str) -> str` |
| `zfill` | 左侧用零填充至指定宽度。 | `strings.zfill(self: str, width: int) -> str` |

---

<a id="uuid"></a>

## uuid

| 函数 | 描述 | 签名 |
|---|---|---|
| `bytes` | UUID 的原始字节表示。 | `uuid.bytes(self: Ptr[UUID]) -> str` |
| `bytes_le` | UUID 的小端字节序表示（同上，直接返回字符串）。 | `uuid.bytes_le(self: Ptr[UUID]) -> str` |
| `format` | UUID 的标准字符串表示。 | `uuid.format(self: Ptr[UUID]) -> str` |
| `from_bytes` | 从字节表示（直接字符串）创建 UUID。 | `uuid.from_bytes(data: str) -> Ptr[UUID]` |
| `from_bytes_le` | 从小端字节序（直接字符串）创建 UUID。 | `uuid.from_bytes_le(data: str) -> Ptr[UUID]` |
| `from_hex` | 从十六进制字符串创建 UUID。 | `uuid.from_hex(string: str) -> Ptr[UUID]` |
| `from_string` | 从标准字符串创建 UUID。 | `uuid.from_string(string: str) -> Ptr[UUID]` |
| `hex` | UUID 的 32 字符十六进制字符串。 | `uuid.hex(self: Ptr[UUID]) -> str` |
| `new` | 生成一个新的随机 UUID。 | `uuid.new() -> Ptr[UUID]` |
| `string` | UUID 的标准字符串表示（不含 UUID 前缀）。 | `uuid.string(self: Ptr[UUID]) -> str` |

---

<a id="time"></a>

## time

| 函数 | 描述 | 签名 |
|---|---|---|
| `asctime` | 将时间元组转换为字符串；`0` 表示使用当前时间。 | `time.asctime(timeTuple: Ptr[time] / int) -> str` |
| `ctime` | 将时间戳转换为本地时间字符串，省略时使用当前时间。 | `time.ctime(seconds: int / float / None = None) -> str` |
| `gmtime` | 将时间戳转换为 UTC 时间元组，省略时使用当前时间。 | `time.gmtime(seconds: int / float / None = None) -> Ptr[time]` |
| `localtime` | 将时间戳转换为本地时间元组，省略时使用当前时间。 | `time.localtime(seconds: int / float / None = None) -> Ptr[time]` |
| `mktime` | 将本地时间元组转换为时间戳。 | `time.mktime(timeTuple: Ptr[time]) -> float` |
| `strftime` | 按格式格式化时间元组；`timeTuple=0` 表示当前时间。 | `time.strftime(format: str, timeTuple: Ptr[time] / int) -> str` |
| `strptime` | 将字符串解析为时间元组。 | `time.strptime(string: str, format: str = '%a %b %d %H:%M:%S %Y') -> Ptr[time]` |
| `time` | 当前时间戳。 | `time.time() -> float` |
| `timezone` | 本地时区与 UTC 的偏移秒数。 | `time.timezone() -> int` |
| `tzname` | 本地时区名称元组（标准时区名，夏令时名）。 | `time.tzname() -> Ptr[Tuple[str, str]]` |

---

<a id="struct_time"></a>

## struct_time

| 函数 | 描述 | 签名 |
|---|---|---|
| `cast` | 将其他可迭代对象转换为 struct_time。 | `struct_time.cast(obj: Ptr[Any]) -> Ptr[time]` |
| `format` | struct_time 的字符串表示。 | `struct_time.format(self: Ptr[time]) -> str` |
| `length` | struct_time 的长度（固定9）。 | `struct_time.length(self: Ptr[time]) -> int` |
| `tm_hour` | 获取小时（0-23）。 | `struct_time.tm_hour(self: Ptr[time]) -> int` |
| `tm_isdst` | 获取夏令时标志（0否，1是，-1未知）。 | `struct_time.tm_isdst(self: Ptr[time]) -> int` |
| `tm_mday` | 获取日（1-31）。 | `struct_time.tm_mday(self: Ptr[time]) -> int` |
| `tm_min` | 获取分钟（0-59）。 | `struct_time.tm_min(self: Ptr[time]) -> int` |
| `tm_mon` | 获取月份（1-12）。 | `struct_time.tm_mon(self: Ptr[time]) -> int` |
| `tm_sec` | 获取秒（0-61）。 | `struct_time.tm_sec(self: Ptr[time]) -> int` |
| `tm_wday` | 获取星期几（0-6，0为周一）。 | `struct_time.tm_wday(self: Ptr[time]) -> int` |
| `tm_yday` | 获取一年中的第几天（1-366）。 | `struct_time.tm_yday(self: Ptr[time]) -> int` |
| `tm_year` | 获取年份。 | `struct_time.tm_year(self: Ptr[time]) -> int` |

---

<a id="math"></a>

## math

> 取整/舍入函数为 Py2 语义：`round`/`ceil`/`floor` 返回 `float`；`floordiv` 即 `//`，操作数含 float 时返回 float（`10.0 // 5 = 2.0`）。需 int 用 `int()` 包装。

| 函数 | 描述 | 签名 |
|---|---|---|
| `abs` | 绝对值。 | `math.abs(x: int / float) -> int / float` |
| `acos` | 反余弦（弧度）。 | `math.acos(x: float) -> float` |
| `acosh` | 反双曲余弦。 | `math.acosh(x: float) -> float` |
| `asin` | 反正弦。 | `math.asin(x: float) -> float` |
| `asinh` | 反双曲正弦。 | `math.asinh(x: float) -> float` |
| `atan` | 反正切。 | `math.atan(x: float) -> float` |
| `atan2` | 双参数反正切。 | `math.atan2(y: float, x: float) -> float` |
| `atanh` | 反双曲正切。 | `math.atanh(x: float) -> float` |
| `bit_and` | 按位与。 | `math.bit_and(a: int, b: int) -> int` |
| `bit_not` | 按位取反。 | `math.bit_not(a: int) -> int` |
| `bit_or` | 按位或。 | `math.bit_or(a: int, b: int) -> int` |
| `bit_xor` | 按位异或。 | `math.bit_xor(a: int, b: int) -> int` |
| `ceil` | 向上取整。 | `math.ceil(x: float) -> float` |
| `cos` | 余弦。 | `math.cos(x: float) -> float` |
| `cosh` | 双曲余弦。 | `math.cosh(x: float) -> float` |
| `degrees` | 弧度转角度。 | `math.degrees(x: float) -> float` |
| `e` | 自然常数 e（浮点数）。 | `math.e() -> float` |
| `erf` | 误差函数。 | `math.erf(x: float) -> float` |
| `erfc` | 互补误差函数。 | `math.erfc(x: float) -> float` |
| `exp` | 指数 e^x。 | `math.exp(x: float) -> float` |
| `expm1` | e^x - 1。 | `math.expm1(x: float) -> float` |
| `fabs` | 浮点绝对值。 | `math.fabs(x: float) -> float` |
| `factorial` | 阶乘。 | `math.factorial(x: int) -> int` |
| `floor` | 向下取整。 | `math.floor(x: float) -> float` |
| `floordiv` | 整数除法（Py2 `//`，float 操作数返回 float）。 | `math.floordiv(a: int / float, b: int / float) -> int / float` |
| `fmod` | 浮点取模。 | `math.fmod(x: float, y: float) -> float` |
| `format` | 将数字格式化为字符串，可指定精度。 | `math.format(number: int / float, accuracy: int = 6) -> str` |
| `frexp` | 将浮点数分解为尾数和指数。 | `math.frexp(x: float) -> Ptr[Tuple[float, int]]` |
| `fsum` | 对句柄指向的浮点数列表精确求和。 | `math.fsum(values: Ptr[Slice[int / float]]) -> float` |
| `gamma` | 伽马函数。 | `math.gamma(x: float) -> float` |
| `hypot` | 计算 sqrt(x^2 + y^2)。 | `math.hypot(x: float, y: float) -> float` |
| `isinf` | 判断是否为无穷大。 | `math.isinf(x: float) -> bool` |
| `isnan` | 判断是否为非数。 | `math.isnan(x: float) -> bool` |
| `ldexp` | 计算 x * 2^i。 | `math.ldexp(x: float, i: int) -> float` |
| `left_shift` | 左移位。 | `math.left_shift(a: int, b: int) -> int` |
| `lgamma` | 伽马函数的自然对数。 | `math.lgamma(x: float) -> float` |
| `log` | 自然对数，可指定底数。 | `math.log(x: float, base: float = 2.718281828459045) -> float` |
| `log10` | 以10为底的对数。 | `math.log10(x: float) -> float` |
| `log1p` | 计算 log(1+x)。 | `math.log1p(x: float) -> float` |
| `max` | 两个数中的较大值。 | `math.max(a: int / float, b: int / float) -> int / float` |
| `min` | 较小值。 | `math.min(a: int / float, b: int / float) -> int / float` |
| `mod` | 取模。 | `math.mod(a: int / float, b: int / float) -> int / float` |
| `modf` | 将浮点数分解为整数和小数部分。 | `math.modf(x: float) -> Ptr[Tuple[float, float]]` |
| `pi` | 圆周率 π。 | `math.pi() -> float` |
| `pow` | 幂运算。 | `math.pow(x: float, y: float) -> float` |
| `powmod` | 模幂运算 (x^y) % mod。 | `math.powmod(x: int, y: int, mod: int) -> int` |
| `radians` | 角度转弧度。 | `math.radians(x: float) -> float` |
| `right_shift` | 右移位。 | `math.right_shift(a: int, b: int) -> int` |
| `round` | 四舍五入。 | `math.round(number: int / float, ndigits: int / None = None) -> float` |
| `sin` | 正弦。 | `math.sin(x: float) -> float` |
| `sinh` | 双曲正弦。 | `math.sinh(x: float) -> float` |
| `sqrt` | 平方根。 | `math.sqrt(x: float) -> float` |
| `tan` | 正切。 | `math.tan(x: float) -> float` |
| `tanh` | 双曲正切。 | `math.tanh(x: float) -> float` |
| `trunc` | 截断取整。 | `math.trunc(x: float) -> int` |

---

<a id="random"></a>

## random

| 函数 | 描述 | 签名 |
|---|---|---|
| `betavariate` | Beta 分布的随机浮点数。 | `random.betavariate(alpha: float, beta: float) -> float` |
| `choice` | 从序列中随机选择一个元素。 | `random.choice(seq: Ptr[Any]) -> Ptr[Any]` |
| `expovariate` | 指数分布的随机数。 | `random.expovariate(lambd: float = 1.0) -> float` |
| `gammavariate` | Gamma 分布的随机数。 | `random.gammavariate(alpha: float, beta: float) -> float` |
| `gauss` | 高斯分布的随机数。 | `random.gauss(mu: float = 0.0, sigma: float = 1.0) -> float` |
| `getstate` | 随机数生成器状态。 | `random.getstate() -> Ptr[Any]` |
| `lognormvariate` | 对数正态分布的随机数。 | `random.lognormvariate(mu: float, sigma: float) -> float` |
| `normalvariate` | 正态分布的随机数。 | `random.normalvariate(mu: float = 0.0, sigma: float = 1.0) -> float` |
| `paretovariate` | Pareto 分布的随机数。 | `random.paretovariate(alpha: float) -> float` |
| `randint` | 闭区间内的随机整数。 | `random.randint(a: int, b: int) -> int` |
| `random` | [0.0, 1.0) 内的随机浮点数。 | `random.random() -> float` |
| `randrange` | 从 range 中随机选取一个整数。 | `random.randrange(start: int, stop: int / None = None, step: int = 1) -> int` |
| `sample` | 从总体中随机抽取 k 个不重复元素。 | `random.sample(population: Ptr[Any], k: int) -> Ptr[Slice[Any]]` |
| `seed` | 设置随机种子。 | `random.seed(a: int / float / str / None = None) -> bool` |
| `setstate` | 恢复随机数生成器状态。 | `random.setstate(state: Ptr[Any]) -> bool` |
| `shuffle` | 随机打乱列表（原地）。 | `random.shuffle(self: Ptr[Slice]) -> bool` |
| `triangular` | 三角分布的随机数。 | `random.triangular(low: float = 0.0, high: float = 1.0, mode: float / None = None) -> float` |
| `uniform` | 均匀分布的随机数。 | `random.uniform(a: float, b: float) -> float` |
| `vonmisesvariate` | von Mises 分布的随机数。 | `random.vonmisesvariate(mu: float, kappa: float) -> float` |
| `weibullvariate` | Weibull 分布的随机数。 | `random.weibullvariate(alpha: float, beta: float) -> float` |

---

<a id="json"></a>

## json

| 函数 | 描述 | 签名 |
|---|---|---|
| `dumps` | 将句柄指向的对象序列化为 JSON 字符串。除第一个参数外全部可选。 | `json.dumps(obj: Ptr[Any], skipkeys: bool = False, ensure_ascii: bool = True, check_circular: bool = True, allow_nan: bool = True, indent: int / str / None = None, separators: Ptr[Tuple] / None = None, sort_keys: bool = False) -> str` |
| `fast_dumps` | 快速序列化直接值；仅支持基本类型，容器请用 `dumps`。 | `json.fast_dumps(obj: Raw) -> str` |
| `fast_loads` | 快速解析 JSON 标量根；容器根会触发 VM 类型错误，请用 `loads`。 | `json.fast_loads(string: str) -> Raw / None` |
| `fix_object` | 修正 JSON 解析结果中的字符串类型，返回新句柄。 | `json.fix_object(obj: Ptr[Any]) -> Ptr[Any]` |
| `loads` | 解析 JSON，返回根对象句柄（对象/数组/标量均支持）。 | `json.loads(string: str) -> Ptr[Any]` |

---

<a id="binascii"></a>

## binascii

| 函数 | 描述 | 签名 |
|---|---|---|
| `a2b_base64` | 将 Base64 字符串解码为原始字节串。 | `binascii.a2b_base64(string: str) -> str` |
| `a2b_hex` | 将十六进制字符串解码为二进制数据（同上）。 | `binascii.a2b_hex(string: str) -> str` |
| `b2a_base64` | 将二进制数据编码为 Base64 字符串。 | `binascii.b2a_base64(data: str) -> str` |
| `b2a_hex` | 将二进制数据编码为十六进制字符串。 | `binascii.b2a_hex(data: str) -> str` |
| `hexlify` | 同 b2a_hex。 | `binascii.hexlify(data: str) -> str` |

> 注：本模块输入/输出的是**原始字节串**（Py2 下即原生 `str`），不是 UTF-8 文本——勿直接交给 `strings.*` 处理（`_force_cast` 会按 UTF-8 解码，随机字节可能抛异常）。

<a id="base64"></a>

## base64

| 函数 | 描述 | 签名 |
|---|---|---|
| `b16decode` | 将 Base16 字符串解码为二进制数据。可指定是否忽略大小写。 | `base64.b16decode(string: str, casefold: bool = False) -> str` |
| `b16encode` | 将二进制数据编码为 Base16 字符串。 | `base64.b16encode(data: str) -> str` |
| `b32decode` | 将 Base32 字符串解码为二进制数据。 | `base64.b32decode(string: str, casefold: bool = False) -> str` |
| `b32encode` | 将二进制数据编码为 Base32 字符串。 | `base64.b32encode(data: str) -> str` |
| `b64decode` | 将 Base64 字符串解码为二进制数据。可指定替代字符。 | `base64.b64decode(string: str, altchars: str = None) -> str` |
| `b64encode` | 将二进制数据编码为 Base64 字符串。 | `base64.b64encode(data: str) -> str` |
| `standard_b64decode` | 按 Base64 标准解码字符串。 | `base64.standard_b64decode(string: str) -> str` |
| `standard_b64encode` | 按 Base64 标准编码。 | `base64.standard_b64encode(data: str) -> str` |
| `urlsafe_b64decode` | 解码 URL 安全的 Base64 字符串。 | `base64.urlsafe_b64decode(string: str) -> str` |
| `urlsafe_b64encode` | 编码为 URL 安全的 Base64 字符串。 | `base64.urlsafe_b64encode(data: str) -> str` |

> 注：与 `binascii` 相同，本模块输入/输出的是**原始字节串**（Py2 下即原生 `str`），不是 UTF-8 文本——勿直接交给 `strings.*` 处理。

---

<a id="datetime_datetime"></a>

## datetime_datetime

| 函数 | 描述 | 签名 |
|---|---|---|
| `add_delta` | 加 timedelta。 | `datetime_datetime.add_delta(self: Ptr[datetime], delta: Ptr[timedelta]) -> Ptr[datetime]` |
| `combine` | 将日期和时间合并为 datetime。 | `datetime_datetime.combine(date: Ptr[date], time: Ptr[time]) -> Ptr[datetime]` |
| `ctime` | C 风格时间字符串。 | `datetime_datetime.ctime(self: Ptr[datetime]) -> str` |
| `date` | 日期部分，date 句柄。 | `datetime_datetime.date(self: Ptr[datetime]) -> Ptr[date]` |
| `day` | 日。 | `datetime_datetime.day(self: Ptr[datetime]) -> int` |
| `equal` | 相等。 | `datetime_datetime.equal(self: Ptr[datetime], other: Ptr[datetime]) -> bool` |
| `format` | datetime 的字符串表示。 | `datetime_datetime.format(self: Ptr[datetime]) -> str` |
| `fromordinal` | 从 Gregorian 序数创建 datetime。 | `datetime_datetime.fromordinal(n: int) -> Ptr[datetime]` |
| `fromtimestamp` | 从时间戳创建本地 datetime。 | `datetime_datetime.fromtimestamp(timestamp: float) -> Ptr[datetime]` |
| `greater` | 比较大于。 | `datetime_datetime.greater(self: Ptr[datetime], other: Ptr[datetime]) -> bool` |
| `greater_equal` | 大于等于。 | `datetime_datetime.greater_equal(self: Ptr[datetime], other: Ptr[datetime]) -> bool` |
| `hour` | 小时。 | `datetime_datetime.hour(self: Ptr[datetime]) -> int` |
| `isocalendar` | ISO 日历元组 (年,周,周几) 的句柄。 | `datetime_datetime.isocalendar(self: Ptr[datetime]) -> Ptr[Tuple[int, int, int]]` |
| `isoformat` | ISO 格式字符串，可指定分隔符。 | `datetime_datetime.isoformat(self: Ptr[datetime], sep: str = 'T') -> str` |
| `isoweekday` | ISO 星期几。 | `datetime_datetime.isoweekday(self: Ptr[datetime]) -> int` |
| `less` | 小于。 | `datetime_datetime.less(self: Ptr[datetime], other: Ptr[datetime]) -> bool` |
| `less_equal` | 小于等于。 | `datetime_datetime.less_equal(self: Ptr[datetime], other: Ptr[datetime]) -> bool` |
| `max` | 最大可能的 datetime 句柄。 | `datetime_datetime.max() -> Ptr[datetime]` |
| `microsecond` | 微秒。 | `datetime_datetime.microsecond(self: Ptr[datetime]) -> int` |
| `min` | 最小可能的 datetime 句柄。 | `datetime_datetime.min() -> Ptr[datetime]` |
| `minute` | 分钟。 | `datetime_datetime.minute(self: Ptr[datetime]) -> int` |
| `month` | 月份。 | `datetime_datetime.month(self: Ptr[datetime]) -> int` |
| `new` | 创建 datetime 对象，年、月、日必选，其余可选。 | `datetime_datetime.new(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0, microsecond: int = 0) -> Ptr[datetime]` |
| `now` | 当前本地日期时间的句柄。 | `datetime_datetime.now() -> Ptr[datetime]` |
| `remove_datetime` | 两 datetime 相减，timedelta 句柄。 | `datetime_datetime.remove_datetime(self: Ptr[datetime], other: Ptr[datetime]) -> Ptr[timedelta]` |
| `remove_delta` | 减 timedelta。 | `datetime_datetime.remove_delta(self: Ptr[datetime], delta: Ptr[timedelta]) -> Ptr[datetime]` |
| `replace` | 替换部分字段，年、月、日必选，其余可选，默认均为 0。 | `datetime_datetime.replace(self: Ptr[datetime], year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0, microsecond: int = 0) -> Ptr[datetime]` |
| `second` | 秒。 | `datetime_datetime.second(self: Ptr[datetime]) -> int` |
| `strftime` | 按格式化为字符串。 | `datetime_datetime.strftime(self: Ptr[datetime], format: str) -> str` |
| `strptime` | 从字符串解析为 datetime。 | `datetime_datetime.strptime(dateString: str, format: str) -> Ptr[datetime]` |
| `time` | 时间部分，time 句柄。 | `datetime_datetime.time(self: Ptr[datetime]) -> Ptr[time]` |
| `timetuple` | 时间元组句柄。 | `datetime_datetime.timetuple(self: Ptr[datetime]) -> Ptr[time]` |
| `today` | 今天日期（时间部分为0）的 datetime 句柄。 | `datetime_datetime.today() -> Ptr[datetime]` |
| `toordinal` | Gregorian 序数。 | `datetime_datetime.toordinal(self: Ptr[datetime]) -> int` |
| `weekday` | 星期几（0-6）。 | `datetime_datetime.weekday(self: Ptr[datetime]) -> int` |

---

<a id="datetime_date"></a>

## datetime_date

| 函数 | 描述 | 签名 |
|---|---|---|
| `add_delta` | 加 timedelta。 | `datetime_date.add_delta(self: Ptr[date], delta: Ptr[timedelta]) -> Ptr[date]` |
| `ctime` | C 风格日期字符串。 | `datetime_date.ctime(self: Ptr[date]) -> str` |
| `day` | 日。 | `datetime_date.day(self: Ptr[date]) -> int` |
| `equal` | 相等。 | `datetime_date.equal(self: Ptr[date], other: Ptr[date]) -> bool` |
| `format` | date 的字符串表示。 | `datetime_date.format(self: Ptr[date]) -> str` |
| `fromordinal` | 从序数创建 date。 | `datetime_date.fromordinal(n: int) -> Ptr[date]` |
| `fromtimestamp` | 从时间戳创建 date。 | `datetime_date.fromtimestamp(timestamp: float) -> Ptr[date]` |
| `greater` | 比较大于。 | `datetime_date.greater(self: Ptr[date], other: Ptr[date]) -> bool` |
| `greater_equal` | 大于等于。 | `datetime_date.greater_equal(self: Ptr[date], other: Ptr[date]) -> bool` |
| `isocalendar` | ISO 日历元组句柄。 | `datetime_date.isocalendar(self: Ptr[date]) -> Ptr[Tuple[int, int, int]]` |
| `isoformat` | ISO 格式字符串。 | `datetime_date.isoformat(self: Ptr[date]) -> str` |
| `isoweekday` | ISO 星期几。 | `datetime_date.isoweekday(self: Ptr[date]) -> int` |
| `less` | 小于。 | `datetime_date.less(self: Ptr[date], other: Ptr[date]) -> bool` |
| `less_equal` | 小于等于。 | `datetime_date.less_equal(self: Ptr[date], other: Ptr[date]) -> bool` |
| `max` | 最大 date 句柄。 | `datetime_date.max() -> Ptr[date]` |
| `min` | 最小 date 句柄。 | `datetime_date.min() -> Ptr[date]` |
| `month` | 月份。 | `datetime_date.month(self: Ptr[date]) -> int` |
| `new` | 创建 date 对象，年、月、日必选。 | `datetime_date.new(year: int, month: int, day: int) -> Ptr[date]` |
| `remove_date` | 两 date 相减，timedelta 句柄。 | `datetime_date.remove_date(self: Ptr[date], other: Ptr[date]) -> Ptr[timedelta]` |
| `remove_delta` | 减 timedelta。 | `datetime_date.remove_delta(self: Ptr[date], delta: Ptr[timedelta]) -> Ptr[date]` |
| `replace` | 替换字段。 | `datetime_date.replace(self: Ptr[date], year: int, month: int, day: int) -> Ptr[date]` |
| `strftime` | 格式化。 | `datetime_date.strftime(self: Ptr[date], format: str) -> str` |
| `timetuple` | 时间元组句柄。 | `datetime_date.timetuple(self: Ptr[date]) -> Ptr[time]` |
| `today` | 今天日期句柄。 | `datetime_date.today() -> Ptr[date]` |
| `toordinal` | 序数。 | `datetime_date.toordinal(self: Ptr[date]) -> int` |
| `weekday` | 星期几（0-6）。 | `datetime_date.weekday(self: Ptr[date]) -> int` |
| `year` | 年份。 | `datetime_date.year(self: Ptr[date]) -> int` |

---

<a id="datetime_time"></a>

## datetime_time

| 函数 | 描述 | 签名 |
|---|---|---|
| `equal` | 相等比较。 | `datetime_time.equal(self: Ptr[time], other: Ptr[time]) -> bool` |
| `format` | time 的字符串表示。 | `datetime_time.format(self: Ptr[time]) -> str` |
| `greater` | 大于比较。 | `datetime_time.greater(self: Ptr[time], other: Ptr[time]) -> bool` |
| `greater_equal` | 大于等于比较。 | `datetime_time.greater_equal(self: Ptr[time], other: Ptr[time]) -> bool` |
| `hour` | 小时（整数）。 | `datetime_time.hour(self: Ptr[time]) -> int` |
| `isoformat` | ISO 格式时间字符串。 | `datetime_time.isoformat(self: Ptr[time]) -> str` |
| `less` | 小于比较。 | `datetime_time.less(self: Ptr[time], other: Ptr[time]) -> bool` |
| `less_equal` | 小于等于比较。 | `datetime_time.less_equal(self: Ptr[time], other: Ptr[time]) -> bool` |
| `max` | 最大可能的 time 句柄。 | `datetime_time.max() -> Ptr[time]` |
| `microsecond` | 微秒（整数）。 | `datetime_time.microsecond(self: Ptr[time]) -> int` |
| `min` | 最小可能的 time 句柄。 | `datetime_time.min() -> Ptr[time]` |
| `minute` | 分钟（整数）。 | `datetime_time.minute(self: Ptr[time]) -> int` |
| `new` | 创建 time 对象，所有参数可选，默认均为 0。 | `datetime_time.new(hour: int = 0, minute: int = 0, second: int = 0, microsecond: int = 0) -> Ptr[time]` |
| `replace` | 替换部分字段，所有参数可选，默认均为 0。 | `datetime_time.replace(self: Ptr[time], hour: int = 0, minute: int = 0, second: int = 0, microsecond: int = 0) -> Ptr[time]` |
| `second` | 秒（整数）。 | `datetime_time.second(self: Ptr[time]) -> int` |
| `strftime` | 按格式化为字符串。 | `datetime_time.strftime(self: Ptr[time], format: str) -> str` |

---

<a id="datetime_timedelta"></a>

## datetime_timedelta

| 函数 | 描述 | 签名 |
|---|---|---|
| `abs` | 取绝对值。 | `datetime_timedelta.abs(self: Ptr[timedelta]) -> Ptr[timedelta]` |
| `add` | 两 timedelta 相加。 | `datetime_timedelta.add(self: Ptr[timedelta], other: Ptr[timedelta]) -> Ptr[timedelta]` |
| `days` | 天数（整数）。 | `datetime_timedelta.days(self: Ptr[timedelta]) -> int` |
| `divide` | timedelta 除以数值。 | `datetime_timedelta.divide(self: Ptr[timedelta], divisor: float) -> Ptr[timedelta]` |
| `equal` | 相等比较。 | `datetime_timedelta.equal(self: Ptr[timedelta], other: Ptr[timedelta]) -> bool` |
| `format` | timedelta 的字符串表示。 | `datetime_timedelta.format(self: Ptr[timedelta]) -> str` |
| `greater` | 大于比较。 | `datetime_timedelta.greater(self: Ptr[timedelta], other: Ptr[timedelta]) -> bool` |
| `greater_equal` | 大于等于比较。 | `datetime_timedelta.greater_equal(self: Ptr[timedelta], other: Ptr[timedelta]) -> bool` |
| `less` | 小于比较。 | `datetime_timedelta.less(self: Ptr[timedelta], other: Ptr[timedelta]) -> bool` |
| `less_equal` | 小于等于比较。 | `datetime_timedelta.less_equal(self: Ptr[timedelta], other: Ptr[timedelta]) -> bool` |
| `max` | 最大可能的 timedelta 句柄。 | `datetime_timedelta.max() -> Ptr[timedelta]` |
| `microseconds` | 微秒数（浮点）。 | `datetime_timedelta.microseconds(self: Ptr[timedelta]) -> float` |
| `min` | 最小可能的 timedelta 句柄。 | `datetime_timedelta.min() -> Ptr[timedelta]` |
| `negative` | 取负。 | `datetime_timedelta.negative(self: Ptr[timedelta]) -> Ptr[timedelta]` |
| `new` | 创建 timedelta 对象。所有参数可选，默认均为 0.0。 | `datetime_timedelta.new(days: float = 0.0, seconds: float = 0.0, microseconds: float = 0.0, milliseconds: float = 0.0, minutes: float = 0.0, hours: float = 0.0, weeks: float = 0.0) -> Ptr[timedelta]` |
| `remove` | 两 timedelta 相减。 | `datetime_timedelta.remove(self: Ptr[timedelta], other: Ptr[timedelta]) -> Ptr[timedelta]` |
| `seconds` | 秒数（浮点）。 | `datetime_timedelta.seconds(self: Ptr[timedelta]) -> float` |
| `times` | timedelta 乘以数值。 | `datetime_timedelta.times(self: Ptr[timedelta], factor: float) -> Ptr[timedelta]` |
| `total_seconds` | 总秒数（浮点）。 | `datetime_timedelta.total_seconds(self: Ptr[timedelta]) -> float` |

---
