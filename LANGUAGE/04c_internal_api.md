# 04c — 运行时接口

> HVM 内置接口签名表，签名表即穷举：句柄、调用发起、运行环境控制、脚本调试。

---

## 模块

| 模块 | 说明 |
|------|------|
| `object` | 句柄系统核心操作 |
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
| `ref` | 创建映射指定值的句柄。 | `object.ref(obj: Raw) -> Ptr[Raw]` |
| `make_none` | 创建一个指向 Python None 的句柄。 | `object.make_none() -> Ptr[None]` |
| `deref` | 解引用句柄，返回句柄所映射的对象。 | `object.deref(ptr: Ptr[Raw]) -> Raw` |
| `can_deref` | 检查句柄所映射的对象是否为可以直接解引用的基本值。 | `object.can_deref(ptr: Ptr) -> Bool` |
| `is_none` | 判断句柄指向的对象是否为 Python None。 | `object.is_none(ptr: Ptr) -> Bool` |
| `is_ptr` | 判断给定值是否为一个非空句柄。 | `object.is_ptr(value: Raw) -> Bool` |
| `ref_type` | 获取句柄指向对象的类型码。见下表。 | `object.ref_type(ptr: Ptr) -> Int` |
| `raw_type` | 获取直接值的类型码。见下表。 | `object.raw_type(obj: Raw) -> Int` |
| `pin` | 固定该句柄所映射的句柄条目。 | `object.pin(ptr: Ptr) -> Bool` |
| `finalise` | 取消句柄的固定状态。 | `object.finalise(ptr: Ptr) -> Bool` |
| `release` | 立即释放句柄，删除该句柄所映射的句柄条目；对已固定的句柄使用会抛异常，须先 `finalise`。 | `object.release(ptr: Ptr) -> Bool` |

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

> HVM bug：`object.ref_type` 对 `datetime.datetime` 返回 `DATE`（13），不是 `DATETIME`（14）。

---

## command

| 函数 | 描述 | 签名 |
|---|---|---|
| `fast_set` | 快速将命令执行上下文切换到指定实体（同时设置位置与维度），禁止匹配复数实体。 | `command.fast_set(selectorOrEntityId: Str, isSelector: Bool = True) -> Bool` |
| `get_executor` | 获取当前命令执行者的实体ID。 | `command.get_executor() -> Str` |
| `set_executor` | 设置命令上下文的执行者。 | `command.set_executor(entityId: Str) -> Bool` |
| `get_position` | 获取当前命令执行点的坐标。 | `command.get_position() -> Ptr[Tuple[Float, Float, Float]]` |
| `set_position` | 设置命令上下文的执行点坐标。 | `command.set_position(x: Float, y: Float, z: Float) -> Bool` |
| `get_dimension` | 获取当前命令执行的维度ID。 | `command.get_dimension() -> Int` |
| `set_dimension` | 设置命令上下文的维度ID。 | `command.set_dimension(dimensionId: Int) -> Bool` |
| `dimension_name` | 获取当前命令执行维度的英文名称。 | `command.dimension_name() -> Str` |

---

## event

| 函数 | 描述 | 签名 |
|---|---|---|
| `listen` | 注册事件侦听器；`onError` 为异常回调代码，**没有默认值**——不需要异常回调时传 `''`。 | `event.listen(eventName: Str, funcName: Str, funcCode: Str, onError: Str) -> Bool` |
| `list` | 无参返回 事件→侦听器集合；传事件名时只返回该集合。 | `event.list(eventName: Str = '') -> Ptr[Map] / Ptr[Set]` |
| `destroy` | 销毁指定名称的事件侦听器。 | `event.destroy(funcName: Str) -> Bool` |

---

## function

| 函数 | 描述 | 签名 |
|---|---|---|
| `register` | 注册具名函数，直接落盘；重名或编译失败时抛异常。 | `function.register(funcName: Str, funcCode: Str) -> Bool` |
| `unregister` | 注销函数；名称不存在时抛异常。 | `function.unregister(funcName: Str) -> Bool` |
| `call` | 调用自定义函数，返回运行结果。 | `function.call(funcName: Str, *args: Raw) -> Raw` |
| `try` | 安全调用。返回指向 `(result, error)` 二元组的句柄。成功时 `result` 为运行结果、`error` 为空串；异常或未命中时 `result` 为 `Int` 0、`error` 为非空错误信息。 | `function.try(funcName: Str, *args: Raw) -> Ptr[Tuple[Raw, Str]]` |
| `panic` | 主动抛出运行期异常，这将直接终止运行并在报错中展示自定义异常内容。 | `function.panic(error: Str) -> None` |
| `list` | 无参返回函数名 `Set`；传名返回该名称是否存在。 | `function.list(funcName: Str = '') -> Ptr[Set[Str]] / Ptr[Bool]` |

---

## form

| 函数 | 描述 | 签名 |
|---|---|---|
| `custom_form_type` | 查询指定表单的类型（long / popup / modal）。 | `form.custom_form_type(formName: Str) -> Int` |
| `list_all_form` | 列出所有表单及其类型。 | `form.list_all_form() -> Ptr[Map]` |
| `long_form_element_type` | 查询长表单指定索引处条目元素的类型。 | `form.long_form_element_type(formName: Str, index: Int) -> Int` |
| `modal_form_element_type` | 查询模态表单指定索引处条目元素的类型。 | `form.modal_form_element_type(formName: Str, index: Int) -> Int` |
| `list_long_form_element_type` | 列出长表单中所有条目元素的类型。 | `form.list_long_form_element_type(formName: Str) -> Ptr[Slice[Int]]` |
| `list_modal_form_element_type` | 列出模态表单中所有条目元素的类型。 | `form.list_modal_form_element_type(formName: Str) -> Ptr[Slice[Int]]` |
| `long_form_button_icon_type` | 查询长表单指定按钮的图标类型。目标元素不是按钮时抛异常。 | `form.long_form_button_icon_type(formName: Str, index: Int) -> Int` |
| `list_long_form_button_icon_type` | 列出长表单中所有条目元素的按钮图标类型；非按钮条目为 `None`。 | `form.list_long_form_button_icon_type(formName: Str) -> Ptr[Slice[Int / None]]` |
| `long_form_length` | 长表单中条目元素的数量。 | `form.long_form_length(formName: Str) -> Int` |
| `modal_form_length` | 模态表单中条目元素的数量。 | `form.modal_form_length(formName: Str) -> Int` |
| `dropdown_length` | 下拉框的选项数量（仅模态表单）。 | `form.dropdown_length(formName: Str, index: Int) -> Int` |
| `step_slider_length` | 显式步进滑块的选项数量（仅模态表单）。 | `form.step_slider_length(formName: Str, index: Int) -> Int` |

返回值都是类型码：

| 来源 | 类型码 |
|---|---|
| `custom_form_type`、`list_all_form` | `0` long、`1` popup、`2` modal |
| `long_form_element_type`、`list_long_form_element_type` | `0` button、`1` label、`2` header、`3` divider |
| `long_form_button_icon_type` | `0` 无图标、`1` 材质贴图；非按钮条目抛异常 |
| `list_long_form_button_icon_type` | `0` 无图标、`1` 材质贴图；非按钮条目为 `None` |
| `modal_form_element_type`、`list_modal_form_element_type` | `0` label、`1` header、`2` divider、`3` input、`4` toggle、`5` dropdown、`6` slider、`7` stepslider |

---

## utils

| 函数 | 描述 | 签名 |
|---|---|---|
| `async_run_func`（别名 `gofn`） | 延迟 `delay` 个 tick 调用函数；`delay=0` 同步，否则异步。恒返回 True。 | `utils.async_run_func(delay: Int, funcName: Str, *args: Raw) -> Bool` |
| `async_run_cmd`（别名 `gocmd`） | 延迟 `delay` 个 tick 执行命令；`delay=0` 同步，否则异步。恒返回 True。 | `utils.async_run_cmd(delay: Int, command: Str) -> Bool` |
| `add_ench` | 向实体特定槽位的物品添加原版附魔（无视互斥；已存在则仅设置等级）。 | `utils.add_ench(entityId: Str, ItemPosType: Int, slotPos: Int, EnchantType: Int, level: Int) -> Bool` |
| `del_ench` | 从实体特定槽位的物品移除原版附魔。 | `utils.del_ench(entityId: Str, ItemPosType: Int, slotPos: Int, EnchantType: Int) -> Bool` |
| `texture_by_keyword` | 按关键字搜索材质路径；`pageSplit=True` 时元素为（高亮路径, 原路径）。 | `utils.texture_by_keyword(keyword: Str, pageSplit: Bool = True) -> Ptr[Slice[Tuple[Str, Str]]]` |

> utils.async_run_func 与 utils.async_run_cmd 的别名 gofn 与 gocmd 是所有 API 中唯一不要求以全限定名调用的特例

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
| `register_cache` | 预编译一段代码并注册到缓存（命中则不操作）。 | `compile.register_cache(code: Str) -> Bool` |
| `get_current_cache_size` | 获取当前已用缓存条目数。 | `compile.get_current_cache_size() -> Int` |
| `get_max_cache_size` | 获取缓存最大容量。 | `compile.get_max_cache_size() -> Int` |
| `set_max_cache_size` | 设置缓存最大容量。若新容量小于当前已用，触发 GC。 | `compile.set_max_cache_size(size: Int) -> Bool` |

---
