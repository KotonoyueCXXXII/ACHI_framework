# 04 — API 公共约定

> 文件讲述《自定义菜单》的接口层面（以下简称 “API”）相关内容。MOD 跑在 ModSDK 上，HVM 跑在 MOD 里，HPL 跑在 HVM 里；HPL 不直接接入 ModSDK，而是经 HVM/ModSDK 间接获得 Python 能力和 Minecraft 宿主能力。

---

## 1. 模块

HPL 的接口分布在 32 个模块里，分成 04a / 04b / 04c 三张签名表，对应静态、动态 · 外部、动态 · 内部三层；分层依据是接口操作的对象：参数本身、引擎世界、HVM 状态。

| 签名表 | 层 | 操作对象 | 模块 |
|---|---|---|---|
| 04a | 静态 | 参数本身 | `slices` `maps` `tuple` `set` `strings` `math` `reflect` `random` `json` `time` `struct_time` `datetime_datetime` `datetime_date` `datetime_time` `datetime_timedelta` `binascii` `base64` `uuid` |
| 04b | 动态 · 外部 | 引擎世界 | `general` `world` `entity` `player` `block` `item` |
| 04c | 动态 · 内部 | HVM 状态 | `object` `command` `event` `function` `form` `utils` `debug` `compile` |

---

## 2. 签名

表内省略 `{func, ...}` 外壳，只写括号与返回值；实际写码要带外壳（01 §3）。

**API 签名格式**：

```text
module.name(name: type, ...) -> type
```

### 2.1 参数标注

API 参数的标注由描述、类型、默认值（若有）构成：

| 写法 | 含义 |
|---|---|
| `name: type` | 必选 |
| `name: type = value` | 可选，省略时取该值 |
| `*name: type` | 可变，可传 0 个或多个 |

参数名只是说明，调用时按顺序给；必选在前，可选与可变在后，`*` 至多一个。省略只能从尾部开始，中间的空缺不能跳（01 §3）。

**默认值 `None`**——`= None` 表示参数可省略，省略时按默认值 `None` 处理：不提供实参，由接口按自己的缺省规则解释空值。它描述的是省略后接口侧的状态，不是调用方可以传入的值：

- `None` 是签名记号，不是 HPL 字面量，也不改变参数的类型标注。`start: Int = None` 仍只接受 `Int`；调用方写不出 `None`。
- 对直接值语义的参数，缺省只有省略一条路：`object.make_none()` 返回的是句柄值，按直接值语义只会被当作普通整数，不会被认作 `None`（§3）。
- 对句柄值语义的参数，显式传入空值要用 `object.make_none()` 取得指向 `None` 的句柄（`Ptr[None]`）；它是实参，与省略触发默认值是两回事。是否接受这样的实参，由具体接口的描述决定（例见 `world.CreateProjectileEntity` 的 `param`）。

---

### 2.2 类型描述

参数类型标注由类型名和方括号组成：

| 写法 | 含义 |
|---|---|
| `Int` `Bool` `Float` `Str` | 基本类型 |
| `Raw` | 直接值，取任意基本值 |
| `Any` | 任意值，元素类型不限定 |
| `Ptr[T]` | 句柄，指向 `T`；不写 `[T]` 则不限定 |
| `Slice[T]` | 序列，元素 `T` |
| `Map[K, V]` | 映射，键 `K`、值 `V` |
| `Tuple[...]` | 元组，按序的字段 |
| `Set[T]` | 集合，元素 `T` |
| `A / B` | 多选，两者之一 |
| `Name[Name[T]]` | 嵌套，里层是结构就再写一层 |
| `None` | 空值：非基本类型，无 HPL 字面量，在 HPL 中只能以 `Ptr[None]` 句柄值存在 |

同一参数可按直接值或句柄值两种方式解释时，写普通联合 `Raw / Ptr`。

`None` 不是基本值，不能直接作为参数传入或由接口直接交回（§3、§4）。签名里裸写 `None` 另有两种记号用法，不要与 `Ptr[None]` 混淆：

- `= None`：该参数可省略，省略时按默认值 `None` 处理（§2.1）；不表示该参数能接受 `None`。
- `-> None`：接口不交回可用值；`function.panic` 总是抛出异常，故如此标注。

`Str` 存的是 UTF-8 字节串，字节长度与字符长度不是一回事——“中文”是 6 个字节、2 个字符。

- `strings` 模块按字符处理，长度与下标都按字符计；输入不是合法 UTF-8 时退回按字节计。
- `binascii`、`base64` 按字节处理。

---

### 2.3 描述

每张签名表的第二列是描述。

- 只写行为与失败：做什么、边界在哪、什么时候失败；签名只标正常路径。
- 不复述签名：类型与参数名不重复；已登记的结构写「返回 X 字典」或「返回 X 列表」，字段留在 6.2。
- 枚举：参数位置的写进签名，返回值的在描述里点名。
- 版本：依赖解释器版本或平台差异的，单独标。

---

## 3. 参数传递

HPL 将 API 的参数传递分为**直接值与句柄值**两个语义：

| 参数语义 | 参数标注 | 期望类型 | 接口行为 |
|---|---|---|---|
| 直接值 | `Raw`、`Int`、`Str`… | 任意或指定基本值 | 直接将该值作为参数 |
| 句柄值 | `Ptr`、`Ptr[T]` | 整数值，非空的句柄 | 找到该句柄所映射的对象，将对象作为参数 |

> 一个接口的每个参数都可能按照不同的语义解释你传入的值，没有一致性约束。

一个参数被按什么语义解释，与它是不是基本类型互不相干：

| 对象 | 直接值语义 | 句柄值语义 |
|---|---|---|
| 基本类型值 | ✅ 值本身 | ✅ 映射基本值的句柄 |
| 非基本类型值 | ❌ 没有直接值形态，不存在 | ✅ 映射非基本值的句柄 |

- 一般情况下，接口会要求你以句柄值传入非基本参数值，以直接值传入基本参数值。
- 非基本值只能由 HVM 托管，HPL 本身无法直接持有。
- 句柄可以指向任何值，包括基本值。

一个整数恰巧为一个有效句柄值，只是**运行时巧合**，而接口对参数的解释是静态的：

- 一个参数被按直接值语义解释时，若它恰巧为一个有效句柄值，接口只会将其作为整数解释。
- 一个参数被按句柄值语义解释时，若它映射了一个整数，且这个整数恰巧为一个有效句柄值，接口不会进一步解释，只为将其作为一个映射整数的句柄处理。
- `object.deref` 同样只解一层：句柄指向的值若是一个整数，即使这个整数恰好是另一个有效句柄值，交出的也只是这个整数本身。

> 句柄值恒非零（02 §3.1），因此整数 0 可以安全充当句柄语义下的哨兵值，参考 reflect 模块返回值设计（04a）。

---

## 4. 一次调用

**取参**：实参按位置取出。值原样使用；句柄值解引用一次（§3）。参数不做类型校验。省略的可选参数没有实参，按 §2.1 的默认值处理。

**执行**：接口只读写对象，不动句柄——不释放、不固定、不回收条目。`object` 除外，它专管句柄的生命周期。

**交回**：与参数一样分两种——标 `Ptr` 的新建条目、交回句柄值；其余交回值本身，非基本类型则抛值类型异常。

**收尾**：本次运行新建的条目在运行结束时回收；跨运行使用需由调用方固定（02 §3.2）。

**失败**：抛空句柄异常或值类型异常，或交回哨兵（`-1`、`False`、指向 `None` 的句柄）。哨兵属正常返回值，是否检查见描述列。

---

## 5. 容器读写

涉及元素读写的接口通常成对提供两种模式，差别在接口层——参数怎么解释、结果怎么交回——底层为相同的 Python 方法：

| 维度 | 直接值模式 | 句柄值模式 |
|---|---|---|
| 输入 | 涉及元素的参数按直接值语义解释 | 涉及元素的参数按句柄值语义解释；其他参数（如索引等）按直接值 |
| 输出 | 交回返回值本身 | 为返回结果新增句柄，交回句柄值 |
| 典型用途 | 基本类型元素 | 非基本类型元素 |

常见配对：`get` / `ptr_get`、`set` / `ptr_set`、`pop` / `ptr_pop`、`append` / `ptr_append`、`insert` / `ptr_insert`、`in` / `ptr_in`。

**语义约定**：

- **引用语义**：句柄与 Python 对象之间是映射关系，而 HPL 变量又指向句柄值——在这个抽象层级上，HPL 变量就是 Python 对象的引用。

```text
句柄值 (Int) → 条目 → 对象引用 (PyObject*) → 对象
```

- **别名语义**：对同一个对象反复创建句柄时，虽然得到不同句柄值，但都映射同一个 Python 对象。由于句柄值不同，`==` 对指向别名的句柄始终判断为假。

- **槽位语义**：HPL 容器底层完全由 Python 对象实现，因此容器每个槽位持有对象引用。槽位只认对象引用，放入句柄值不会影响句柄的生命周期，不保活条目。

- **取值语义**：`get` / `pop` 返回元素本身，非基本值抛异常；`ptr_get` / `ptr_pop` 会先创建指向元素的句柄，然后返回句柄值。

- **存值语义**：`set` 把参数本身放进槽位；`ptr_set` 会先将参数作为句柄解引用，再把解出的对象放进槽位；`append` / `insert` 同理。

- **拷贝语义**：`copy` / `reflect.copy` 会返回指向新对象的句柄，但底层属于浅拷贝；需要深拷贝操作时使用 `reflect.deepcopy`。

- **构造语义**：`new` / `make` 用直接值构造，`cast` 转换类型，`concat` / `sub` 从现有容器生成新容器；结果都是新的 Python 对象，元素与原对象共享，不是视图。

- **索引语义**：不支持负索引；`insert` 只允许 `0..length`；遍历用计数循环。

- **变更语义**：变更类接口（`append`、`set`、`del`、`clear`、`sort`、`reverse` 等）签名写 `-> Bool`，实际恒返回 `True`；失败以抛异常表示，调用方不必检查返回值。

- **比较语义**：`in`、`exist`、`maps.equal`、`reflect.equal` 按对象值比较；`==` 按句柄值比较；HPL 没有 `is`，无法判断是否为同一对象。

---

## 6. 附录：未展开的类型

签名里的容器常只写类型、不写里层。这里按最外层容器分两节展开：元组按参数名登记，映射按结构名登记；未登记的结构，字段以对应接口的描述列为准。

### 6.1 元组

| 参数名 | 结构 |
|---|---|
| `pos` `blockPos` `startPos` `endPos` `footPos` `targetPos` | 坐标：`x` `y` `z`，`Int / Float` |
| `chunkPos` | 区块坐标：`x` `z`，`Int` |
| `rot` | 旋转：`pitch` `yaw`，`Float` |
| `size` | 尺寸：`width` `height`，`Float` |
| `motion` `direction` `area` | 方向向量：`x` `y` `z`，`Float` |
| `aabb` | 包围盒：`minX` `minY` `minZ` `maxX` `maxY` `maxZ`，`Float` |
| `color` | 颜色：`R` `G` `B` `A`，`Float` |

> 坐标通常兼容 `Int` / `Float`。`world.GetTopBlockHeight` 的 `pos` 只取 x, z，是二元组。

---

### 6.2 映射

各结构的来源接口见 04b 对应行的描述列。各节的取值都是示例，只表示键名与类型，不是有效数据。

#### eventData

`general.BroadcastEvent`、`BroadcastToAllClient`、`NotifyToClient`、`NotifyToMultiClients` 的 `eventData`：任意键值对，键名由收发双方约定，随事件原样交给客户端脚本。

#### 物品信息字典 itemDict

```python
itemDict = {
    'newItemName': 'minecraft:apple',
    'newAuxValue': 0,
    'count': 1,
    'showInHand': True,
    'enchantData': [],
    'modEnchantData': [],
    'customTips': '',
    'extraId': '',
    'userData': None,
    'durability': 0,
    'canPlaceOn': [],
    'canDestroy': [],
    # 1.22 及以前的废弃键
    'itemName': 'minecraft:apple',
    'auxValue': 0,
    # 远古版本的信息
    'itemId': 260,
    'modId': '',
    'modItemId': '',
}
```

> `enchantData` 是原版附魔、`modEnchantData` 是模组附魔，元素为（附魔 ID, 等级）；附魔 ID 见 [EnchantType](https://mc.163.com/newdev/docs/api/枚举值/EnchantType.html)。

#### 方块信息字典 blockDict

```python
blockDict = {
    'name': 'minecraft:stone',
    'aux': 0,
}
```

#### 方块状态 blockStates

键为状态名，值为该状态的取值——可能是 `Bool`、`Int` 或 `Str`，视状态而定。

```python
blockStates = {
    'button_pressed_bit': False,
    'facing_direction': 0,
}
```

> 键清单见 [Microsoft Block States List](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blockstateslist)；文档中的连写名称需改为下划线，如 `buttonPressedBit` → `"button_pressed_bit"`。

#### 方块包围盒 aabb

```python
aabb = {
    'min': (0.0, 0.0, 0.0),   # 最小角，值恒为 Float
    'max': (1.0, 1.0, 1.0),   # 最大角
}
```

> 恒返回单盒 `{min, max}`，字段值恒为 `Float`；没有 clip 的方块（如空气）返回 `min`、`max` 均为 `(0, 0, 0)`。自定义方块声明多个盒子时的返回形态见对应接口的描述列。

#### 射线命中信息

按 `type` 分两种形态。

```python
{
    'type': 'Entity',           # 或 'Block'
    'entityId': '-123456789',   # 仅 Entity
    'pos': (0, 64, 0),          # 仅 Block
    'identifier': 'minecraft:cow',
    'hitPos': (0.5, 64.5, 0.5),
}
```

#### 状态效果信息 effectDict

无状态效果时返回指向 `None` 的句柄。

```python
{
    'effectName': 'speed',
    'duration': 30,      # 剩余秒数
    'duration_f': 30.0,  # 剩余秒数，浮点
    'amplifier': 2,      # 额外等级
}
```

#### 玩家能力

```python
{
    'build': True,
    'mine': True,
    'doorsandswitches': True,
    'opencontainers': True,
    'attackplayers': True,
    'attackmobs': True,
    'op': True,
    'teleport': True,
}
```

#### 重生点

```python
{
    'dimensionId': 0,
    'pos': (44, 32767, 4),
}
```

#### 属性修饰符

```python
{
    'modifierId': 'minecraft:generic.max_health',
    'amount': 4.0,
    'operation': 0,   # 取值见 AttributeModifierOperation（04b）
    'operand': 4,     # 取值见 AttributeOperands（04b）
}
```

#### 附魔信息

```python
{
    'identifier': 'minecraft:sharpness',
    'description': '锋利',
    'primary_slots': ['sword', 'axe'],
    'cost': [1, 21],
    'frequency': 'common',
    'is_treasure_only': False,
    'is_discoverable': True,
    'is_lootable': True,
    'is_curse': False,
    'max_level': 5,
    'incompatible': [],
}
```

#### 全局实体信息字典

key：实体id，value：实体信息字典

```python
{
    '-123456789': {
        'dimensionId': 0,
        'identifier': 'minecraft:cow',
    },
}
```

#### 实体信息字典 entityDict

```json
{
    "dimensionId": 0,
    "identifier": "minecraft:cow"
}
```

#### 生物群系信息

```python
{
    'snow_accumulation': (0.0, 0.0),   # 最小值、最大值，各为 Float
    'temperature': 0.5,
    'downfall': 0.4,
    'isRain': False,
}
```

#### 命令方块信息

```python
{
    'cmd': 'say hi',
    'name': '',
    'mode': 0,
    'isConditional': 0,
    'redstoneMode': 0,
}
```

#### 告示牌样式

```python
{
    'color': (0.0, 0.0, 0.0, 1.0),
    'lighting': False,
}
```

#### 生物群系设置结果

```python
{
    'Update': True,
    'BlockList': [(0, 64, 0)],
}
```

#### 内容由调用方决定

键与值由写入方或引擎决定，结构以对应接口的描述列为准。NBT 数据到 Python 的形态见 [NBT 数据格式](https://mc.163.com/newdev/docs/guide/basic-concepts.html#nbt-数据格式)。
