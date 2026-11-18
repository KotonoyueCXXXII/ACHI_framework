# 04c — 运行时接口

> HVM 运行时接口签名表，签名表即穷举：句柄与运算符、调用发起、运行环境控制、脚本调试。

## 模块

| 模块 | 说明 |
|------|------|
| `object` | 句柄系统核心操作 |
| `reflect` | 句柄对象的运算符（内置运算符不作用于句柄），失败返回 0 |
| `command` | 命令执行上下文 |
| `event` | 系统事件侦听管理 |
| `function` | 自定义函数调用与运行时管理 |
| `form` | 表单结构查询 |
| `utils` | 材质贴图搜索、附魔操作、延迟执行（`gofn`/`gocmd`） |
| `debug` | 调试与性能测试 |
| `compile` | 编译缓存管理 |

---

## object

| 函数 | 描述 | 签名 |
|---|---|---|
| `can_deref` | 检查句柄是否指向可解引用的基本类型值。 | `object.can_deref(ptr: Ptr) -> Bool` |
| `deref` | 解引用句柄，返回基本类型值；指向非基本类型对象（容器、Python None 等）时抛异常。返回值可能是直接值形式，也可能是容器中保存的句柄值。 | `object.deref(ptr: Ptr[Raw]) -> Raw` |
| `finalise` | 取消句柄的固定状态，使其重新参与本次运行结束时的回收；对空句柄调用会抛异常。 | `object.finalise(ptr: Ptr) -> Bool` |
| `is_none` | 判断句柄指向的对象是否为 Python None。 | `object.is_none(ptr: Ptr) -> Bool` |
| `is_ptr` | 判断给定值是否为一个有效句柄。 | `object.is_ptr(value: Raw) -> Bool` |
| `make_none` | 创建一个指向 Python None 的句柄。 | `object.make_none() -> Ptr[None]` |
| `pin` | 将句柄标记为固定，使其句柄映射表条目不参与运行结束时的自动回收。 | `object.pin(ptr: Ptr) -> Bool` |
| `raw_type` | 获取直接值形式的类型码。见下表。 | `object.raw_type(obj: Raw) -> Int` |
| `ref` | 创建对象的句柄；`obj` 可为直接值形式或句柄；传句柄时，创建指向该句柄值本身的句柄。 | `object.ref(obj: Raw) -> Ptr[Raw]` |
| `ref_type` | 获取句柄指向对象的类型码。见下表。 | `object.ref_type(ptr: Ptr) -> Int` |
| `release` | 立即释放句柄，使其成为空句柄；对固定中的句柄调用会抛异常。 | `object.release(ptr: Ptr) -> Bool` |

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

## reflect

> 句柄对象的运算符：HPL 内置运算符只作用于基本类型值，对句柄指向的对象做算术/比较/逻辑/位运算一律走本模块。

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

## command

| 函数 | 描述 | 签名 |
|---|---|---|
| `dimension_name` | 获取当前命令执行维度的英文名称。 | `command.dimension_name() -> Str` |
| `fast_set` | 快速将命令执行上下文切换到指定实体（同时设置位置与维度），禁止匹配复数实体。 | `command.fast_set(selectorOrEntityId: Str, isSelector: Bool = True) -> Bool` |
| `get_dimension` | 获取当前命令执行的维度ID。 | `command.get_dimension() -> Int` |
| `get_executor` | 获取当前命令执行者的实体ID。 | `command.get_executor() -> Str` |
| `get_position` | 获取当前命令执行点的坐标。 | `command.get_position() -> Ptr[Tuple[Float, Float, Float]]` |
| `set_dimension` | 设置命令执行的维度ID。 | `command.set_dimension(dimensionId: Int) -> Bool` |
| `set_executor` | 设置命令执行者，不改变位置；完整上下文切换用 `fast_set`。 | `command.set_executor(entityId: Str) -> Bool` |
| `set_position` | 设置命令执行点的三维坐标。 | `command.set_position(x: Float, y: Float, z: Float) -> Bool` |

---

## event

| 函数 | 描述 | 签名 |
|---|---|---|
| `destroy` | 销毁指定名称的事件侦听器。 | `event.destroy(funcName: Str) -> Bool` |
| `list` | 无参返回 事件→侦听器集合；传事件名时只返回该集合。 | `event.list(eventName: Str = '') -> Ptr[Map[Str, Set[Str]]] / Ptr[Set[Str]]` |
| `listen` | 注册事件侦听器；`onError` 为异常回调代码，**没有默认值**——不需要异常回调时传 `''`。 | `event.listen(eventName: Str, funcName: Str, funcCode: Str, onError: Str) -> Bool` |

---

## function

| 函数 | 描述 | 签名 |
|---|---|---|
| `call` | 调用自定义函数，返回直接值。 | `function.call(funcName: Str, *args: Raw) -> Raw` |
| `list` | 无参返回函数名 `Set`；传名返回该名称是否存在。 | `function.list(funcName: Str = '') -> Ptr[Set[Str]] / Ptr[Bool]` |
| `panic` | 主动抛出异常；按运行期异常处理。签名中的 `-> None` 表示不返回正常值（恒抛异常），不是指向 `None` 的句柄。 | `function.panic(error: Str) -> None` |
| `register` | 注册具名函数；重名或编译失败时抛异常。 | `function.register(funcName: Str, funcCode: Str) -> Bool` |
| `try` | 安全调用。返回指向 `(result, error)` 二元组的句柄。成功时 `result` 为被调函数的返回值（`Raw`，可能是句柄值）、`error` 为空串；异常或未命中时 `result` 为 `Int` 0、`error` 为非空错误信息。 | `function.try(funcName: Str, *args: Raw) -> Ptr[Tuple[Raw, Str]]` |
| `unregister` | 注销函数；名称不存在时抛异常。 | `function.unregister(funcName: Str) -> Bool` |

---

## form

| 函数 | 描述 | 签名 |
|---|---|---|
| `custom_form_type` | 查询指定表单的类型（long / popup / modal）。 | `form.custom_form_type(formName: Str) -> Int` |
| `dropdown_length` | 下拉框的选项数量（仅模态表单）。 | `form.dropdown_length(formName: Str, index: Int) -> Int` |
| `list_all_form` | 列出所有表单及其类型。 | `form.list_all_form() -> Ptr[Map[Str, Int]]` |
| `list_long_form_button_icon_type` | 列出长表单中所有条目元素的按钮图标类型；非按钮条目为 `None`。 | `form.list_long_form_button_icon_type(formName: Str) -> Ptr[Slice[Int / None]]` |
| `list_long_form_element_type` | 列出长表单中所有条目元素的类型。 | `form.list_long_form_element_type(formName: Str) -> Ptr[Slice[Int]]` |
| `list_modal_form_element_type` | 列出模态表单中所有条目元素的类型。 | `form.list_modal_form_element_type(formName: Str) -> Ptr[Slice[Int]]` |
| `long_form_button_icon_type` | 查询长表单指定按钮的图标类型。 | `form.long_form_button_icon_type(formName: Str, index: Int) -> Int` |
| `long_form_element_type` | 查询长表单指定索引处条目元素的类型。 | `form.long_form_element_type(formName: Str, index: Int) -> Int` |
| `long_form_length` | 长表单中条目元素的数量。 | `form.long_form_length(formName: Str) -> Int` |
| `modal_form_element_type` | 查询模态表单指定索引处条目元素的类型。 | `form.modal_form_element_type(formName: Str, index: Int) -> Int` |
| `modal_form_length` | 模态表单中条目元素的数量。 | `form.modal_form_length(formName: Str) -> Int` |
| `step_slider_length` | 显式步进滑块的选项数量（仅模态表单）。 | `form.step_slider_length(formName: Str, index: Int) -> Int` |

返回值都是类型码：

| 来源 | 类型码 |
|---|---|
| `custom_form_type`、`list_all_form` | `0` long、`1` popup、`2` modal |
| `long_form_element_type`、`list_long_form_element_type` | `0` button、`1` label、`2` header、`3` divider |
| `long_form_button_icon_type`、`list_long_form_button_icon_type` | `0` 无图标、`1` 材质贴图；非按钮条目为 `None` |
| `modal_form_element_type`、`list_modal_form_element_type` | `0` label、`1` header、`2` divider、`3` input、`4` toggle、`5` dropdown、`6` slider、`7` stepslider |

---

## utils

| 函数 | 描述 | 签名 |
|---|---|---|
| `add_ench` | 向实体特定槽位的物品添加原版附魔（无视互斥；已存在则仅设置等级）；`posType`→[ItemPosType](https://dev.mc.163.com/dev/mcmanual/mc-dev/mcdocs/1-ModAPI/枚举值/ItemPosType.html)；`enchantType`→[EnchantType](https://dev.mc.163.com/dev/mcmanual/mc-dev/mcdocs/1-ModAPI/枚举值/EnchantType.html)。 | `utils.add_ench(entityId: Str, posType: Int, slotPos: Int, enchantType: Int, level: Int) -> Bool` |
| `async_run_cmd`（别名 `gocmd`） | 延迟 `delay` 个 tick 执行命令；`delay=0` 同步，否则异步。恒返回 True。 | `utils.async_run_cmd(delay: Int, command: Str) -> Bool` |
| `async_run_func`（别名 `gofn`） | 延迟 `delay` 个 tick 调用函数，独立变量作用域；实参按 `Raw` 传递；`delay=0` 同步，否则异步。恒返回 True。 | `utils.async_run_func(delay: Int, funcName: Str, *args: Raw) -> Bool` |
| `del_ench` | 从实体特定槽位的物品移除原版附魔；`posType`→[ItemPosType](https://dev.mc.163.com/dev/mcmanual/mc-dev/mcdocs/1-ModAPI/枚举值/ItemPosType.html)；`enchantType`→[EnchantType](https://dev.mc.163.com/dev/mcmanual/mc-dev/mcdocs/1-ModAPI/枚举值/EnchantType.html)。 | `utils.del_ench(entityId: Str, posType: Int, slotPos: Int, enchantType: Int) -> Bool` |
| `texture_by_keyword` | 按关键字搜索材质路径；`pageSplit=True` 时元素为（高亮路径, 原路径）。 | `utils.texture_by_keyword(keyword: Str, pageSplit: Bool = True) -> Ptr[Slice[Tuple[Str, Str]]]` |

---

## debug

| 函数 | 描述 | 签名 |
|---|---|---|
| `clean_compile_cache` | 清空编译缓存。 | `debug.clean_compile_cache() -> Bool` |
| `collect_compile_garbage` | 强制触发编译缓存 GC。 | `debug.collect_compile_garbage() -> Bool` |
| `precompile_all_codes` | 预热编译所有已持久化的代码（秒）。 | `debug.precompile_all_codes() -> Float` |
| `test_code_compile_time` | 测试代码编译耗时（秒），`repeats` 为重复次数取平均。 | `debug.test_code_compile_time(code: Str, repeats: Int) -> Float` |
| `test_function_call_time` | 测试函数调用耗时（秒），可传入参数。 | `debug.test_function_call_time(repeats: Int, funcName: Str, *args: Raw) -> Float` |

---

## compile

| 函数 | 描述 | 签名 |
|---|---|---|
| `get_current_cache_size` | 获取当前已用缓存条目数。 | `compile.get_current_cache_size() -> Int` |
| `get_max_cache_size` | 获取缓存最大容量。 | `compile.get_max_cache_size() -> Int` |
| `register_cache` | 预编译一段代码并注册到缓存（命中则不操作）。 | `compile.register_cache(code: Str) -> Bool` |
| `set_max_cache_size` | 设置缓存最大容量。若新容量小于当前已用，触发 GC。 | `compile.set_max_cache_size(size: Int) -> Bool` |

---
