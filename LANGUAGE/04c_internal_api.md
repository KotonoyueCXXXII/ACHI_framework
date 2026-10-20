# 04c — Internal API（运行时内部）

> 不属于 ModSDK 公开 API。`function.call` / `function.try` / `function.panic` 是公开语言原语；其余接口供框架、构建管线和运行时内部使用。
> Python API 见 04a_python_api.md，ModSDK API 见 04b_modsdk_api.md。

**阅读约定**

| 标记 | 含义 |
|------|------|
| `Ptr[T]` | 指向 `T` 的句柄，只包最外层 |
| `Slice` / `Map` / `Tuple` / `Set` | HPL 容器类型，不是 Python 内建类型 |
| `= 默认值` | 可省略参数；无默认值必须显式传入 |

> 描述只写用途与关键限制；不展开未暴露的引擎变体、历史沿革或可由签名推知的信息。

## 内部模块

| 模块 | 说明 |
|------|------|
| `command` | 命令执行上下文 |
| `compile` | 编译缓存管理 |
| `debug` | 调试与性能测试 |
| `event` | 系统事件监听管理 |
| `form` | 表单结构查询 |
| `function` | 自定义函数调用与运行时管理 |
| `utils` | 材质贴图搜索、附魔操作、延迟执行（`gofn`/`gocmd`） |

---

<a id="command"></a>

## command

| 函数 | 描述 | 签名 |
|---|---|---|
| `dimension_name` | 获取当前命令执行维度的英文名称。 | `command.dimension_name() -> Str` |
| `fast_set` | 快速将命令执行上下文切换到指定实体（同时设置位置与维度），禁止匹配复数实体。 | `command.fast_set(selectorOrEntityId: Str, isSelector: Bool = True) -> Bool` |
| `get_dimension` | 获取当前命令执行的维度ID。 | `command.get_dimension() -> Int` |
| `get_executor` | 获取当前命令执行者的实体ID。 | `command.get_executor() -> Str` |
| `get_position` | 获取当前命令执行点的坐标。 | `command.get_position() -> Ptr[Pos]` |
| `set_dimension` | 设置命令执行的维度ID。 | `command.set_dimension(dimensionId: Int) -> Bool` |
| `set_executor` | 设置命令执行者，不改变位置；完整上下文切换用 `fast_set`。 | `command.set_executor(entityId: Str) -> Bool` |
| `set_position` | 设置命令执行点的三维坐标。 | `command.set_position(x: Float, y: Float, z: Float) -> Bool` |

---

<a id="event"></a>

## event

| 函数 | 描述 | 签名 |
|---|---|---|
| `destroy` | 销毁指定名称的事件侦听器。 | `event.destroy(funcName: Str) -> Bool` |
| `list` | 无参返回 事件→侦听器集合；传事件名时只返回该集合。 | `event.list(eventName: Str = '') -> Ptr[Map[Str, Set[Str]]] / Ptr[Set[Str]]` |
| `listen` | 注册事件侦听器；`onError` 为异常回调代码。 | `event.listen(eventName: Str, funcName: Str, funcCode: Str, onError: Str) -> Bool` |

---

<a id="function"></a>

## function

| 函数 | 描述 | 签名 |
|---|---|---|
| `call` | 调用函数；名称不存在或执行异常时向上抛出。 | `function.call(funcName: Str, *args: DirtyRaw) -> DirtyRaw` |
| `list` | 无参返回函数名 `Set`；传名返回该名称是否存在。 | `function.list(funcName: Str = '') -> Ptr[Set[Str]] / Ptr[Bool]` |
| `panic` | 抛出恐慌；由 `function.try` 捕获。 | `function.panic(error: Str) -> None` |
| `register` | 注册具名函数；重名或编译失败时抛异常。 | `function.register(funcName: Str, funcCode: Str) -> Bool` |
| `try` | 安全调用；异常或未命中时返回 `(0, error)` 二元组句柄。 | `function.try(funcName: Str, *args: DirtyRaw) -> Ptr[Tuple[DirtyRaw, Str]]` |
| `unregister` | 注销函数；名称不存在时抛异常。 | `function.unregister(funcName: Str) -> Bool` |

---

<a id="form"></a>

## form

| 函数 | 描述 | 签名 |
|---|---|---|
| `custom_form_type` | 查询指定表单的类型（long / popup / modal）。 | `form.custom_form_type(formName: Str) -> Int` |
| `dropdown_length` | 下拉框的选项数量（仅模态表单）。 | `form.dropdown_length(formName: Str, index: Int) -> Int` |
| `list_all_form` | 列出所有表单及其类型。 | `form.list_all_form() -> Ptr[Map[Str, Int]]` |
| `list_long_form_button_icon_type` | 列出长表单中所有按钮的图标类型；非按钮位置为 `None`。 | `form.list_long_form_button_icon_type(formName: Str) -> Ptr[Slice[Int / None]]` |
| `list_long_form_element_type` | 列出长表单中所有元素的类型。 | `form.list_long_form_element_type(formName: Str) -> Ptr[Slice[Int]]` |
| `list_modal_form_element_type` | 列出模态表单中所有元素的类型。 | `form.list_modal_form_element_type(formName: Str) -> Ptr[Slice[Int]]` |
| `long_form_button_icon_type` | 查询长表单指定按钮的图标类型。 | `form.long_form_button_icon_type(formName: Str, index: Int) -> Int` |
| `long_form_element_type` | 查询长表单指定索引处元素的类型。 | `form.long_form_element_type(formName: Str, index: Int) -> Int` |
| `long_form_length` | 长表单中元素的数量。 | `form.long_form_length(formName: Str) -> Int` |
| `modal_form_element_type` | 查询模态表单指定索引处元素的类型。 | `form.modal_form_element_type(formName: Str, index: Int) -> Int` |
| `modal_form_length` | 模态表单中元素的数量。 | `form.modal_form_length(formName: Str) -> Int` |
| `step_slider_length` | 显式步进滑块的选项数量（仅模态表单）。 | `form.step_slider_length(formName: Str, index: Int) -> Int` |

---

<a id="utils"></a>

## utils

| 函数 | 描述 | 签名 |
|---|---|---|
| `add_ench` | 向实体特定槽位的物品添加原版附魔（无视互斥；已存在则仅设置等级）。 | `utils.add_ench(entityId: Str, posType: Int, slotPos: Int, enchantType: Int, level: Int) -> Bool` |
| `async_run_cmd`（别名 `gocmd`） | 延迟 `delay` tick 执行命令；`tick=0` 同步，否则异步。恒返回 True。 | `utils.async_run_cmd(delay: Int, command: Str) -> Bool` |
| `async_run_func`（别名 `gofn`） | 延迟 `delay` tick 调用函数；`tick=0` 同步，否则异步。恒返回 True。 | `utils.async_run_func(delay: Int, funcName: Str, *args: DirtyRaw) -> Bool` |
| `del_ench` | 从实体特定槽位的物品移除原版附魔。 | `utils.del_ench(entityId: Str, posType: Int, slotPos: Int, enchantType: Int) -> Bool` |
| `texture_by_keyword` | 按关键字搜索材质路径；`pageSplit=True` 时元素为（高亮路径, 原路径）。 | `utils.texture_by_keyword(keyword: Str, pageSplit: Bool = True) -> Ptr[Slice[Tuple[Str, Str]]]` |

---

<a id="debug"></a>

## debug

| 函数 | 描述 | 签名 |
|---|---|---|
| `clean_compile_cache` | 清空编译缓存。 | `debug.clean_compile_cache() -> Bool` |
| `collect_compile_garbage` | 强制触发编译缓存 GC。 | `debug.collect_compile_garbage() -> Bool` |
| `precompile_all_codes` | 预热编译所有已持久化的代码（秒）。 | `debug.precompile_all_codes() -> Float` |
| `test_code_compile_time` | 测试代码编译耗时（秒），`repeats` 为重复次数取平均。 | `debug.test_code_compile_time(code: Str, repeats: Int) -> Float` |
| `test_function_call_time` | 测试函数调用耗时（秒），可传入参数。 | `debug.test_function_call_time(repeats: Int, funcName: Str, *args: DirtyRaw) -> Float` |

---

<a id="compile"></a>

## compile

| 函数 | 描述 | 签名 |
|---|---|---|
| `get_current_cache_size` | 获取当前已用缓存条目数。 | `compile.get_current_cache_size() -> Int` |
| `get_max_cache_size` | 获取缓存最大容量。 | `compile.get_max_cache_size() -> Int` |
| `register_cache` | 预编译一段代码并注册到缓存（命中则不操作）。 | `compile.register_cache(code: Str) -> Bool` |
| `set_max_cache_size` | 设置缓存最大容量。若新容量小于当前已用，触发 GC。 | `compile.set_max_cache_size(size: Int) -> Bool` |

---
