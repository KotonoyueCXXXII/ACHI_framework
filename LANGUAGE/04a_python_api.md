# 04a — Python API

> Python API 签名表，签名表即穷举，不过度暴露实现。只收与引擎无关的数据处理接口；值解释见 04 公共约定 §2，句柄与运算符见 04c。

## 模块

| 模块 | 说明 |
|------|------|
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

---

## 容器接口：句柄与两种模式

HPL 侧只有基本值，底层 Python 方法只接收和返回对象；句柄只存在于两者之间的包装层。HVM 持有一张句柄映射表，把对象与一个整数配对；包装层在边界上使用它：

```text
句柄值 (Int) ──▶ 句柄表条目 ──▶ 对象引用 (PyObject*) ──▶ 对象 (Any)
   HPL 变量持有        HVM 持有            条目持有            Python 运行时持有
```

包装层要把对象交给 HPL 时，为对象新增一个条目，把条目编号作为整数交回；要把 HPL 的整数交回底层时，按编号找回对象。

对象是不是基本类型，与它走直接值还是句柄，是两个独立的维度；四种组合里只有“非基本类型 + 直接值”不成立：

| 对象 | 直接值形式（`Raw`） | 句柄形式（`Ptr`） |
|---|---|---|
| 基本类型 | ✅ 值本身 | ✅ 句柄（如 `Ptr[Bool]`） |
| 非基本类型 | ❌ 值类型异常 | ✅ 句柄 |

表描述的是单个值；同一个接口的不同参数可以混用两种形式，以签名为准。

容器本身统一以 `Ptr[Slice]` / `Ptr[Map]` / `Ptr[Tuple]` / `Ptr[Set]` 传入。涉及元素读写的接口通常成对提供两种模式，差别在包装层——参数的解释方式与结果的输出形式——底层为相同的 Python 方法：

| 维度 | 直接值模式（`Raw`） | 句柄模式（`Ptr`） |
|---|---|---|
| 元素参数 | 声明为 `Raw` | 声明为 `Ptr` |
| 输入 | 值本身交给方法 | 解引用后把对象交给方法 |
| 输出 | 值本身交回 | 为对象新增条目，交回句柄 |
| 典型用途 | 基本类型元素 | 非基本类型元素 |

常见配对：`get` / `ptr_get`、`set` / `ptr_set`、`pop` / `ptr_pop`、`append` / `ptr_append`、`insert` / `ptr_insert`、`in` / `ptr_in`。

**语义约定**：

- **引用语义**：句柄与 `PyObject*` 之间是映射关系——每个句柄对应一个 `PyObject*`，所以可以把句柄想成 `PyObject*`。这样 HPL 变量就相当于 Python 变量——里面存的是 `PyObject*`；Python 的对象引用语义直接适用：就地修改可变对象，所有指向它的句柄都能看到。

- **别名语义**：对同一个对象反复创建句柄时，虽然得到不同句柄值，但都对应同一个 `PyObject*`——几乎与 Python 的别名语义完全相同。单次 `ptr_get` 只有一个句柄，不构成别名；别名也不等于 `==` 为真——`==` 比的是句柄值。

- **取值语义**：`get` / `pop` 返回值本身，只能取基本值；`ptr_get` / `ptr_pop` 取出对象并建一个新句柄，不复制对象；`ptr_pop` 同时从容器移除。

- **存值语义**：`set` 直接存值，只能存基本值；`ptr_set` 先解引用再存对象；`append` / `insert` 同理。容器槽位存的是对象，不是句柄；替换槽位只改变槽位指向，已取出的句柄仍指向原对象。把句柄值当直接值存进去，存的是那个整数，不是对象。

- **拷贝语义**：`copy` / `reflect.copy` 会返回指向新对象的句柄，但底层属于浅拷贝；需要深拷贝操作时使用 `reflect.deepcopy`。

- **构造语义**：`new` / `make` 用直接值构造，`cast` 转换类型，`concat` / `sub` 从现有容器生成新容器；结果都是新的 Python 对象，元素与原对象共享，不是视图。

- **索引语义**：不支持负索引；`insert` 只允许 `0..length`；遍历用计数循环。

- **变更语义**：变更类接口（`append`、`set`、`del`、`clear`、`sort`、`reverse` 等）签名写 `-> Bool`，实际恒返回 `True`；失败以抛异常表示，调用方不必检查返回值。

- **比较语义**：`in`、`exist`、`maps.equal`、`reflect.equal` 按对象值比较；`==` 按句柄值比较；HPL 没有 `is`，无法判断是否为同一对象。

> 元素读写接口按两种模式表；`binsearch`、`keys`、`values`、`items` 等结构或容器返回值以签名表为准。

---

## slices

| 函数 | 描述 | 签名 |
|---|---|---|
| `append` | 向切片末尾追加元素（直接值形式）。 | `slices.append(self: Ptr[Slice], value: Raw) -> Bool` |
| `ptr_append` | 追加元素（句柄形式）。 | `slices.ptr_append(self: Ptr[Slice], value: Ptr) -> Bool` |
| `insert` | 在指定位置插入元素（直接值形式）；索引允许 0 至长度（含），否则抛异常。 | `slices.insert(self: Ptr[Slice], index: Int, value: Raw) -> Bool` |
| `ptr_insert` | 插入元素（句柄形式）；索引允许 0 至长度（含），否则抛异常。 | `slices.ptr_insert(self: Ptr[Slice], index: Int, value: Ptr) -> Bool` |
| `pop` | 移除并返回最后一个元素（直接值形式）。 | `slices.pop(self: Ptr[Slice]) -> Raw` |
| `ptr_pop` | 移除最后一个元素（句柄形式）。 | `slices.ptr_pop(self: Ptr[Slice]) -> Ptr` |
| `get` | 获取指定索引的元素（直接值形式）；负索引与越界抛异常。 | `slices.get(self: Ptr[Slice], index: Int) -> Raw` |
| `ptr_get` | 获取指定索引元素的句柄（句柄形式）；负索引与越界抛异常。 | `slices.ptr_get(self: Ptr[Slice], index: Int) -> Ptr` |
| `set` | 设置指定索引的元素（直接值形式）；负索引与越界抛异常。 | `slices.set(self: Ptr[Slice], index: Int, value: Raw) -> Bool` |
| `ptr_set` | 设置指定索引的元素（句柄形式）；负索引与越界抛异常。 | `slices.ptr_set(self: Ptr[Slice], index: Int, value: Ptr) -> Bool` |
| `in` | 检查元素是否存在于切片中（直接值形式）。 | `slices.in(self: Ptr[Slice], value: Raw) -> Bool` |
| `ptr_in` | 检查元素是否存在于切片中（句柄形式）。 | `slices.ptr_in(self: Ptr[Slice], value: Ptr) -> Bool` |
| `binsearch` | 在升序切片中二分查找（直接值形式）；返回 (索引, 是否命中) 元组句柄。 | `slices.binsearch(self: Ptr[Slice], value: Raw) -> Ptr[Tuple[Int, Bool]]` |
| `ptr_binsearch` | 二分查找（句柄形式）；行为与返回同 `binsearch`。 | `slices.ptr_binsearch(self: Ptr[Slice], value: Ptr) -> Ptr[Tuple[Int, Bool]]` |
| `length` | 切片长度。 | `slices.length(self: Ptr[Slice]) -> Int` |
| `max` | 切片中的最大值。 | `slices.max(self: Ptr[Slice]) -> Raw` |
| `min` | 最小值。 | `slices.min(self: Ptr[Slice]) -> Raw` |
| `sum` | 切片中数值元素的和；含非数值元素抛异常。 | `slices.sum(self: Ptr[Slice]) -> Int / Float` |
| `reverse` | 反转切片。 | `slices.reverse(self: Ptr[Slice]) -> Bool` |
| `sort` | 对切片排序，可指定是否反向。 | `slices.sort(self: Ptr[Slice], reverse: Bool = False) -> Bool` |
| `sub` | 截取子切片；索引越界或 `end < start` 时抛异常。 | `slices.sub(self: Ptr[Slice], start: Int, end: Int) -> Ptr[Slice]` |
| `concat` | 连接多个切片。 | `slices.concat(*others: Ptr[Slice]) -> Ptr[Slice]` |
| `copy` | 切片的浅拷贝。 | `slices.copy(self: Ptr[Slice]) -> Ptr[Slice]` |
| `new` | 创建新切片，可传入初始元素。 | `slices.new(*elements: Raw) -> Ptr[Slice]` |
| `make` | 创建指定长度和默认值的切片。 | `slices.make(length: Int, value: Raw) -> Ptr[Slice]` |
| `cast` | 将其他可迭代对象转换为切片。 | `slices.cast(obj: Ptr) -> Ptr[Slice]` |
| `format` | 切片的字符串表示。 | `slices.format(self: Ptr[Slice]) -> Str` |

---

## maps

| 函数 | 描述 | 签名 |
|---|---|---|
| `set` | 设置键值对（直接值形式）。 | `maps.set(self: Ptr[Map], key: Raw, value: Raw) -> Bool` |
| `ptr_set` | 设置键值对（句柄形式）。 | `maps.ptr_set(self: Ptr[Map], key: Ptr, value: Ptr) -> Bool` |
| `get` | 获取指定键的值（直接值形式）；键不存在时抛异常。 | `maps.get(self: Ptr[Map], key: Raw) -> Raw` |
| `ptr_get` | 获取指定键值的句柄（句柄形式）；键不存在抛异常。 | `maps.ptr_get(self: Ptr[Map], key: Ptr) -> Ptr` |
| `exist` | 检查键是否存在（直接值形式）。 | `maps.exist(self: Ptr[Map], key: Raw) -> Bool` |
| `ptr_exist` | 检查键是否存在（句柄形式）。 | `maps.ptr_exist(self: Ptr[Map], key: Ptr) -> Bool` |
| `del` | 删除指定键值对（直接值形式）。 | `maps.del(self: Ptr[Map], key: Raw) -> Bool` |
| `ptr_del` | 删除指定键值对（句柄形式）。 | `maps.ptr_del(self: Ptr[Map], key: Ptr) -> Bool` |
| `pop` | 移除指定键并返回其值（直接值形式）；键不存在抛异常。 | `maps.pop(self: Ptr[Map], key: Raw) -> Raw` |
| `ptr_pop` | 移除指定键（句柄形式）；键不存在抛异常。 | `maps.ptr_pop(self: Ptr[Map], key: Ptr) -> Ptr` |
| `keys` | 所有键组成的切片句柄。 | `maps.keys(self: Ptr[Map]) -> Ptr[Slice[Any]]` |
| `values` | 所有值组成的切片句柄。 | `maps.values(self: Ptr[Map]) -> Ptr[Slice[Any]]` |
| `items` | 所有键值对组成的切片句柄（每个元素为二元组）。 | `maps.items(self: Ptr[Map]) -> Ptr[Slice[Tuple[Any, Any]]]` |
| `length` | 映射中键值对数量。 | `maps.length(self: Ptr[Map]) -> Int` |
| `clear` | 清空映射。 | `maps.clear(self: Ptr[Map]) -> Bool` |
| `copy` | 映射的浅拷贝。 | `maps.copy(self: Ptr[Map]) -> Ptr[Map]` |
| `new` | 创建新映射，可指定是否有序；`kvs` 是**交替的键、值**，个数为奇数时抛异常。 | `maps.new(ordered: Bool = False, *kvs: Raw) -> Ptr[Map]` |
| `cast` | 将其他对象强制转换为映射。 | `maps.cast(obj: Ptr) -> Ptr[Map]` |
| `equal` | 比较两个映射是否相等；若两者均为有序映射，还比较插入顺序。 | `maps.equal(self: Ptr[Map], other: Ptr[Map]) -> Bool` |
| `format` | 映射的字符串表示。 | `maps.format(self: Ptr[Map]) -> Str` |

---

## tuple

| 函数 | 描述 | 签名 |
|---|---|---|
| `get` | 获取指定索引的元素（直接值形式）；负索引与越界抛异常。 | `tuple.get(self: Ptr[Tuple], index: Int) -> Raw` |
| `ptr_get` | 获取指定索引元素的句柄（句柄形式）；负索引与越界抛异常。 | `tuple.ptr_get(self: Ptr[Tuple], index: Int) -> Ptr` |
| `in` | 检查元素是否存在于元组中（直接值形式）。 | `tuple.in(self: Ptr[Tuple], value: Raw) -> Bool` |
| `ptr_in` | 检查元素是否存在于元组中（句柄形式）。 | `tuple.ptr_in(self: Ptr[Tuple], value: Ptr) -> Bool` |
| `length` | 元组长度。 | `tuple.length(self: Ptr[Tuple]) -> Int` |
| `max` | 元组中的最大值。 | `tuple.max(self: Ptr[Tuple]) -> Raw` |
| `min` | 最小值。 | `tuple.min(self: Ptr[Tuple]) -> Raw` |
| `sum` | 元组中数值元素的和；含非数值元素抛异常。 | `tuple.sum(self: Ptr[Tuple]) -> Int / Float` |
| `sub` | 截取子元组；索引越界或 `end < start` 时抛异常。 | `tuple.sub(self: Ptr[Tuple], start: Int, end: Int) -> Ptr[Tuple]` |
| `new` | 创建新元组，可传入元素。 | `tuple.new(*elements: Raw) -> Ptr[Tuple]` |
| `cast` | 将其他可迭代对象转换为元组。 | `tuple.cast(obj: Ptr) -> Ptr[Tuple]` |
| `format` | 元组的字符串表示。 | `tuple.format(self: Ptr[Tuple]) -> Str` |

---

## set

| 函数 | 描述 | 签名 |
|---|---|---|
| `add` | 向集合添加元素（直接值形式）。 | `set.add(self: Ptr[Set], value: Raw) -> Bool` |
| `ptr_add` | 添加元素（句柄形式）。 | `set.ptr_add(self: Ptr[Set], value: Ptr) -> Bool` |
| `remove` | 移除指定元素（直接值形式）；元素不存在时抛异常。 | `set.remove(self: Ptr[Set], value: Raw) -> Bool` |
| `ptr_remove` | 移除元素（句柄形式）；元素不存在抛异常。 | `set.ptr_remove(self: Ptr[Set], value: Ptr) -> Bool` |
| `discard` | 移除指定元素（直接值形式）；不存在时忽略。 | `set.discard(self: Ptr[Set], value: Raw) -> Bool` |
| `ptr_discard` | 移除元素（句柄形式）；不存在时忽略。 | `set.ptr_discard(self: Ptr[Set], value: Ptr) -> Bool` |
| `pop` | 随机移除并返回一个元素（直接值形式）。 | `set.pop(self: Ptr[Set]) -> Raw` |
| `ptr_pop` | 随机移除一个元素（句柄形式）。 | `set.ptr_pop(self: Ptr[Set]) -> Ptr` |
| `exist` | 检查元素是否存在于集合中（直接值形式）。 | `set.exist(self: Ptr[Set], value: Raw) -> Bool` |
| `ptr_exist` | 检查元素是否存在于集合中（句柄形式）。 | `set.ptr_exist(self: Ptr[Set], value: Ptr) -> Bool` |
| `difference` | 两个集合的差集（新集合句柄）。 | `set.difference(self: Ptr[Set], other: Ptr[Set]) -> Ptr[Set]` |
| `intersection` | 交集（新集合句柄）。 | `set.intersection(self: Ptr[Set], other: Ptr[Set]) -> Ptr[Set]` |
| `union` | 并集（新集合句柄）。 | `set.union(self: Ptr[Set], other: Ptr[Set]) -> Ptr[Set]` |
| `symmetric_difference` | 对称差集（新集合句柄）。 | `set.symmetric_difference(self: Ptr[Set], other: Ptr[Set]) -> Ptr[Set]` |
| `isdisjoint` | 判断两个集合是否不相交。 | `set.isdisjoint(self: Ptr[Set], other: Ptr[Set]) -> Bool` |
| `issubset` | 判断一个集合是否为另一个的子集。 | `set.issubset(self: Ptr[Set], other: Ptr[Set]) -> Bool` |
| `issuperset` | 判断一个集合是否为另一个的超集。 | `set.issuperset(self: Ptr[Set], other: Ptr[Set]) -> Bool` |
| `length` | 集合中元素个数。 | `set.length(self: Ptr[Set]) -> Int` |
| `sum` | 集合中数值元素的和。 | `set.sum(self: Ptr[Set]) -> Int / Float` |
| `max` | 集合中的最大值。 | `set.max(self: Ptr[Set]) -> Raw` |
| `min` | 最小值。 | `set.min(self: Ptr[Set]) -> Raw` |
| `clear` | 清空集合。 | `set.clear(self: Ptr[Set]) -> Bool` |
| `copy` | 集合的浅拷贝。 | `set.copy(self: Ptr[Set]) -> Ptr[Set]` |
| `new` | 创建新集合，可传入初始元素。 | `set.new(*elements: Raw) -> Ptr[Set]` |
| `cast` | 将其他可迭代对象转换为集合。 | `set.cast(obj: Ptr) -> Ptr[Set]` |
| `format` | 集合的字符串表示。 | `set.format(self: Ptr[Set]) -> Str` |

---

## strings

> 注：本模块按 **Unicode 字符**处理字符串——入参先按 UTF-8 解码，`length` / `sub` / `find` 等给出的长度与索引都以字符计，不是字节；无法按 UTF-8 解码的字符串退回按原字节处理，此时长度与索引也按字节计；返回值一律为 `Str`。`binascii` / `base64` 的口径正好相反，它们把 `Str` 当原始字节串，两者互传时要显式转换。

| 函数 | 描述 | 签名 |
|---|---|---|
| `capitalize` | 首字母大写。 | `strings.capitalize(self: Str) -> Str` |
| `cast` | 将句柄指向的对象转换为字符串。 | `strings.cast(obj: Ptr) -> Str` |
| `center` | 居中填充。 | `strings.center(self: Str, width: Int, fillchar: Str = ' ') -> Str` |
| `chr` | 码点对应的字符；接受 `0`–`65535`，超出范围抛异常。 | `strings.chr(codepoint: Int) -> Str` |
| `endswith` | 判断是否以指定后缀结尾。 | `strings.endswith(self: Str, suffix: Str, start: Int / None = None, end: Int / None = None) -> Bool` |
| `equalfold` | 不区分大小写比较两个字符串。 | `strings.equalfold(self: Str, other: Str) -> Bool` |
| `find` | 查找子串首次出现位置，找不到返回 -1。 | `strings.find(self: Str, substring: Str, start: Int / None = None, end: Int / None = None) -> Int` |
| `format` | 按 `str.format` 规则格式化：用 `{}` / `{0}` 占位，`%s` 不生效。 | `strings.format(string: Str, *args: Raw) -> Str` |
| `index` | 类似 find，但找不到时抛异常。 | `strings.index(self: Str, substring: Str, start: Int / None = None, end: Int / None = None) -> Int` |
| `isalnum` | 判断是否全为字母或数字。 | `strings.isalnum(self: Str) -> Bool` |
| `isalpha` | 判断是否全为字母。 | `strings.isalpha(self: Str) -> Bool` |
| `isdigit` | 判断是否全为数字。 | `strings.isdigit(self: Str) -> Bool` |
| `islower` | 判断是否全小写。 | `strings.islower(self: Str) -> Bool` |
| `isspace` | 判断是否全空白。 | `strings.isspace(self: Str) -> Bool` |
| `istitle` | 判断是否为标题格式。 | `strings.istitle(self: Str) -> Bool` |
| `isupper` | 判断是否全大写。 | `strings.isupper(self: Str) -> Bool` |
| `join` | 用当前字符串连接切片中的字符串元素。 | `strings.join(self: Str, parts: Ptr[Slice]) -> Str` |
| `length` | 字符串长度。 | `strings.length(self: Str) -> Int` |
| `ljust` | 左对齐填充。 | `strings.ljust(self: Str, width: Int, fillchar: Str = ' ') -> Str` |
| `lower` | 转换为小写。 | `strings.lower(self: Str) -> Str` |
| `lstrip` | 去除左侧空白，可指定要去除的字符集。 | `strings.lstrip(self: Str, chars: Str / None = None) -> Str` |
| `ord` | 字符的 Unicode 码点。 | `strings.ord(char: Str) -> Int` |
| `replace` | 替换子串。 | `strings.replace(self: Str, old: Str, new: Str, count: Int = -1) -> Str` |
| `rfind` | 从右侧查找。 | `strings.rfind(self: Str, substring: Str, start: Int / None = None, end: Int / None = None) -> Int` |
| `rindex` | 类似 rfind，但找不到时抛异常。 | `strings.rindex(self: Str, substring: Str, start: Int / None = None, end: Int / None = None) -> Int` |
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

## uuid

| 函数 | 描述 | 签名 |
|---|---|---|
| `bytes` | UUID 的原始字节表示。 | `uuid.bytes(self: Ptr[UUID]) -> Str` |
| `bytes_le` | UUID 的小端字节序表示（同上，直接返回字符串）。 | `uuid.bytes_le(self: Ptr[UUID]) -> Str` |
| `format` | UUID 的标准字符串表示。 | `uuid.format(self: Ptr[UUID]) -> Str` |
| `from_bytes` | 从字节表示创建 UUID。 | `uuid.from_bytes(data: Str) -> Ptr[UUID]` |
| `from_bytes_le` | 从小端字节序创建 UUID。 | `uuid.from_bytes_le(data: Str) -> Ptr[UUID]` |
| `from_hex` | 从十六进制字符串创建 UUID。 | `uuid.from_hex(string: Str) -> Ptr[UUID]` |
| `from_string` | 从标准字符串创建 UUID。 | `uuid.from_string(string: Str) -> Ptr[UUID]` |
| `hex` | UUID 的 32 字符十六进制字符串。 | `uuid.hex(self: Ptr[UUID]) -> Str` |
| `new` | 生成一个新的随机 UUID。 | `uuid.new() -> Ptr[UUID]` |
| `string` | UUID 的标准字符串表示（不含 UUID 前缀）。 | `uuid.string(self: Ptr[UUID]) -> Str` |

---

## time

> 运行时的 `time` 模块缺少 `timezone`、`tzname`，`strptime` 依赖它们，三条均不可用。

| 函数 | 描述 | 签名 |
|---|---|---|
| `asctime` | 将时间元组转换为字符串；传 `0` 取当前时间，否则传指向时间元组的句柄。 | `time.asctime(time_tuple: Ptr[struct_time] / Int) -> Str` |
| `ctime` | 将时间戳转换为本地时间字符串，省略时使用当前时间。 | `time.ctime(seconds: Int / Float / None = None) -> Str` |
| `gmtime` | 将时间戳转换为 UTC 时间元组，省略时使用当前时间。 | `time.gmtime(seconds: Int / Float / None = None) -> Ptr[struct_time]` |
| `localtime` | 将时间戳转换为本地时间元组，省略时使用当前时间。 | `time.localtime(seconds: Int / Float / None = None) -> Ptr[struct_time]` |
| `mktime` | 将本地时间元组转换为时间戳。 | `time.mktime(time_tuple: Ptr[struct_time]) -> Float` |
| `strftime` | 按格式格式化时间元组；传 `0` 取当前时间，否则传指向时间元组的句柄。 | `time.strftime(format: Str, time_tuple: Ptr[struct_time] / Int) -> Str` |
| `strptime` | 将字符串解析为时间元组。（不可用） | `time.strptime(string: Str, format: Str = '%a %b %d %H:%M:%S %Y') -> Ptr[struct_time]` |
| `time` | 当前时间戳。 | `time.time() -> Float` |
| `timezone` | 本地时区与 UTC 的偏移秒数。（不可用） | `time.timezone() -> Int` |
| `tzname` | 本地时区名称元组（标准时区名，夏令时名）。（不可用） | `time.tzname() -> Ptr[Tuple[Str, Str]]` |

---

## struct_time

| 函数 | 描述 | 签名 |
|---|---|---|
| `cast` | 将其他可迭代对象转换为 struct_time。 | `struct_time.cast(obj: Ptr) -> Ptr[struct_time]` |
| `format` | struct_time 的字符串表示。 | `struct_time.format(self: Ptr[struct_time]) -> Str` |
| `length` | struct_time 的长度（固定9）。 | `struct_time.length(self: Ptr[struct_time]) -> Int` |
| `tm_hour` | 获取小时（0-23）。 | `struct_time.tm_hour(self: Ptr[struct_time]) -> Int` |
| `tm_isdst` | 获取夏令时标志（0否，1是，-1未知）。 | `struct_time.tm_isdst(self: Ptr[struct_time]) -> Int` |
| `tm_mday` | 获取日（1-31）。 | `struct_time.tm_mday(self: Ptr[struct_time]) -> Int` |
| `tm_min` | 获取分钟（0-59）。 | `struct_time.tm_min(self: Ptr[struct_time]) -> Int` |
| `tm_mon` | 获取月份（1-12）。 | `struct_time.tm_mon(self: Ptr[struct_time]) -> Int` |
| `tm_sec` | 获取秒（0-61）。 | `struct_time.tm_sec(self: Ptr[struct_time]) -> Int` |
| `tm_wday` | 获取星期几（0-6，0为周一）。 | `struct_time.tm_wday(self: Ptr[struct_time]) -> Int` |
| `tm_yday` | 获取一年中的第几天（1-366）。 | `struct_time.tm_yday(self: Ptr[struct_time]) -> Int` |
| `tm_year` | 获取年份。 | `struct_time.tm_year(self: Ptr[struct_time]) -> Int` |

---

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

## json

| 函数 | 描述 | 签名 |
|---|---|---|
| `dumps` | 将句柄指向的对象序列化为 JSON 字符串。除第一个参数外全部可选。 | `json.dumps(obj: Ptr, skipkeys: Bool = False, ensure_ascii: Bool = True, check_circular: Bool = True, allow_nan: Bool = True, indent: Int / Str / None = None, separators: Ptr[Tuple] / None = None, sort_keys: Bool = False) -> Str` |
| `fast_dumps` | 快速序列化直接值形式；仅支持基本类型，容器请用 `dumps`。 | `json.fast_dumps(obj: Raw) -> Str` |
| `fast_loads` | 快速解析 JSON 标量根；容器根会触发值类型异常，请用 `loads`。[bug] `null` 实际返回 `None`（而非 `Ptr[None]`），经 `{func}` 调用会触发值类型异常。 | `json.fast_loads(string: Str) -> Raw / Ptr[None]` |
| `fix_object` | 把 `json.loads` 结果里的 unicode 字符串（含映射的键）就地转成原生 `Str`；不深拷贝，返回原对象的新句柄。 | `json.fix_object(obj: Ptr) -> Ptr` |
| `loads` | 解析 JSON，返回根对象句柄（对象/数组/标量均支持）。 | `json.loads(string: Str) -> Ptr` |

---

## binascii

> 注：本模块输入/输出的是**原始字节串**（Py2 下即原生 `Str`），不是 UTF-8 文本——勿直接交给 `strings.*` 处理（`_force_cast` 会按 UTF-8 解码，随机字节可能抛异常）。

| 函数 | 描述 | 签名 |
|---|---|---|
| `a2b_base64` | 将 Base64 字符串解码为原始字节串。 | `binascii.a2b_base64(string: Str) -> Str` |
| `a2b_hex` | 将十六进制字符串解码为二进制数据（同上）。 | `binascii.a2b_hex(string: Str) -> Str` |
| `b2a_base64` | 将二进制数据编码为 Base64 字符串。 | `binascii.b2a_base64(data: Str) -> Str` |
| `b2a_hex` | 将二进制数据编码为十六进制字符串。 | `binascii.b2a_hex(data: Str) -> Str` |
| `hexlify` | 同 b2a_hex。 | `binascii.hexlify(data: Str) -> Str` |

## base64

> 注：与 `binascii` 相同，本模块输入/输出的是**原始字节串**（Py2 下即原生 `Str`），不是 UTF-8 文本——勿直接交给 `strings.*` 处理。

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

---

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
| `strptime` | 从字符串解析为 datetime。 | `datetime_datetime.strptime(date_string: Str, format: Str) -> Ptr[datetime]` |
| `time` | 时间部分，time 句柄。 | `datetime_datetime.time(self: Ptr[datetime]) -> Ptr[time]` |
| `timetuple` | 时间元组句柄。 | `datetime_datetime.timetuple(self: Ptr[datetime]) -> Ptr[struct_time]` |
| `today` | 今天日期（时间部分为0）的 datetime 句柄。 | `datetime_datetime.today() -> Ptr[datetime]` |
| `toordinal` | Gregorian 序数。 | `datetime_datetime.toordinal(self: Ptr[datetime]) -> Int` |
| `weekday` | 星期几（0-6）。 | `datetime_datetime.weekday(self: Ptr[datetime]) -> Int` |

---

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
| `timetuple` | 时间元组句柄。 | `datetime_date.timetuple(self: Ptr[date]) -> Ptr[struct_time]` |
| `today` | 今天日期句柄。 | `datetime_date.today() -> Ptr[date]` |
| `toordinal` | 序数。 | `datetime_date.toordinal(self: Ptr[date]) -> Int` |
| `weekday` | 星期几（0-6）。 | `datetime_date.weekday(self: Ptr[date]) -> Int` |
| `year` | 年份。 | `datetime_date.year(self: Ptr[date]) -> Int` |

---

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
