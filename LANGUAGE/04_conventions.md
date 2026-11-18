# 04 — API 公共约定

> 04a / 04b / 04c 共用的阅读约定：参数形式、值与解释方式、容器结构、结构说明、失败返回与枚举。三篇签名表只登记接口本身，不再重复这些约定。

## 1. 参数形式

| 形式 | 含义 |
|------|------|
| `参数: 类型` | 必选参数 |
| `参数: 类型 = 默认值` | 可选参数，省略时使用该默认值 |
| `参数: 类型 = ...` | 可选参数，默认值由实现决定 |
| `*参数: 类型` | 可变参数，可传入 0 个或多个 |

- 所有调用写作 `{func, module.func(...)}`；签名表省略 `{func, ...}` 外壳。
- 类型联合用 `/` 分隔，如 `Int / Float`。
- 描述只写行为、用途与关键限制，不展开未暴露的引擎变体、历史沿革或可由签名推知的信息。

## 2. 值与解释方式

| 标注 | 含义 |
|------|------|
| `Int` `Bool` `Float` `Str` | 指定类型的直接值形式 |
| `Raw` | 任意 HPL 直接值形式；按值使用，不查表、不解引用 |
| `Ptr` | HPL 侧句柄；`Ptr[T]` 中的 `T` 是解引用后得到的 Python 对象结构 |
| `Any` | 任意 Python 对象。在 HPL 边界写 `Ptr[Any]`，在容器内部写 `Any` |

- **解释方式**：`Raw` / `Ptr` 描述接口如何解释值，不是运行时类型。
- **分派**：当前调用以何种形式解释参数只由签名或显式模式决定，接口不会自动分派。
- **输入**：`Ptr` 参数按句柄形式使用；`Raw` 参数按直接值形式使用。
- **输出**：`Ptr[T]` 以句柄形式输出；基本类型标注以直接值形式输出。底层返回非基本类型值但接口要求直接值形式时，触发值类型异常（02 §3.3）。
- **注册**：HPL 注册只检查语法，不检查这些标注。
- **特殊写法**：指向 Python `None` 的句柄写 `Ptr[None]`，`Ptr[None]` 不是空句柄的定义；同一参数可在 `Raw` 与 `Ptr` 之间切换时写 `Raw / Ptr`。
- **对象类型名**：`Ptr[T]` 的 `T` 照搬 Python 类名，不另行改写大小写——`datetime`、`date`、`time`（`datetime.time`）、`timedelta`、`struct_time`（`time.struct_time`）、`UUID`（`uuid.UUID`）。
- **运行时**：三篇按 **Python 2** 运行时描述；依赖解释器版本的接口在描述列单独标注（如 `strings.chr` 的取值域），Py3 迁移后须复核这些标注。

## 3. 容器结构

| 标注 | 结构含义 | 底层实现 |
|------|---------|---------|
| `Slice[T]` | 底层 Python `list` 的结构描述，元素为对象 `T` | Python `list` |
| `Map[K, V]` | 底层 Python `dict` / `OrderedDict` 的结构描述，键 `K`、值 `V` | Python `dict` / `OrderedDict` |
| `Tuple[...]` | 底层 Python `tuple` 的结构描述，字段按序 | Python `tuple` |
| `Set[T]` | 底层 Python `set` 的结构描述，元素为 `T` | Python `set` |

容器结构描述解引用后得到的 Python 对象结构。`Ptr` 只标注最外层，容器元素按真实 Python 类型书写：

- `Ptr[Slice[Int]]`：句柄指向 Python `list[int]`。
- `Ptr[Slice[Slice[Int]]]`：句柄指向 Python `list[list[int]]`；内层列表是 Python 对象，不是句柄。
- 若容器中保存的是句柄值，元素仍按普通 `Int` 值描述，写作 `Ptr[Slice[Int]]`；之后是否按句柄解释由调用协议决定。
- 因此不写 `Ptr[Slice[Ptr[Any]]]`：容器元素是 Python 对象或普通 `Int` 值。

## 4. 结构说明

签名只写容器：`Ptr[Tuple]` 是元组句柄，`Ptr[Map]` 是映射句柄，`Ptr[Slice]` 是切片句柄。

- 参数名是主要线索：`pos` / `blockPos` / `startPos` / `endPos` / `footPos` / `targetPos` 为坐标，`chunkPos` 为区块坐标，`rot` 为旋转，`size` 为尺寸，`motion` / `direction` 为向量。
- 返回值看接口名：`GetPos` 返回坐标，`GetEntityItem` 返回物品信息，依次类推。
- `Ptr[Slice]` 的元素若为结构（如 `GetLoadedChunks` 的区块坐标、`GetAllModifiers` 的属性修饰符），按下面元组形态 / 映射结构中该接口的登记处理；`Ptr[Slice[Str]]` 这类元素为基本类型的写法不受影响。
- 未登记的结构，字段以对应接口的描述列为准。

### 元组形态

| 形态 | 典型参数 | 字段 |
|---|---|---|
| 坐标 | `pos` `blockPos` `startPos` `endPos` `footPos` `targetPos` | `x` `y` `z`：`Int / Float` |
| 区块坐标 | `chunkPos` | `x` `z`：`Int` |
| 旋转 | `rot` | `pitch` `yaw`：`Float` |
| 尺寸 | `size` | `width` `height`：`Float` |
| 结构尺寸 | —（仅 `world.GetStructureSize`） | 长、宽、高：`Int` |
| 向量 | `motion` `direction` `area` | `x` `y` `z`：`Float` |
| 包围盒 | `aabb` | `minX` `minY` `minZ` `maxX` `maxY` `maxZ`：`Float` |
| 颜色 | `color` | `R` `G` `B` `A`：`Float` |

> 坐标通常兼容 `Int` / `Float`；方块类接口的坐标取整差异见 04b 的 block 模块总注。

### 映射结构

#### 物品信息

使用接口：`world.GetDroppedItem`、`entity.GetEntityItem`、`player.GetPlayerItem`、`player.GetPlayerFishItem`、`block.GetContainerItem` / `GetInputSlotItem` / `GetOutputSlotItem` / `GetEnderChestItem` / `GetBrewingStandSlotItem` / `GetFrameItem`、`item.GetItemInfoByBlockName`。

1.22 及以前版本另有废弃键 `itemName` / `auxValue`。

| 字段 | 类型 |
|---|---|
| `newItemName` | `Str` |
| `newAuxValue` | `Int` |
| `count` | `Int` |
| `showInHand` | `Bool` |
| `enchantData` | `Slice[Tuple]` |
| `modEnchantData` | `Slice[Tuple]` |
| `customTips` | `Str` |
| `extraId` | `Str` |
| `userData` | `Map / None` |
| `durability` | `Int` |

#### 方块包围盒

使用接口：`world.GetBlockClip`、`world.GetBlockCollision`（返回值）。

| 字段 | 类型 |
|---|---|
| `min` | `坐标`，包围盒最小角 |
| `max` | `坐标`，包围盒最大角 |

> 实测（3.10、Python 2.7）恒返回单盒 `{min, max}`，字段值恒为 `Float`；没有 clip 的方块（如空气）返回 `min`、`max` 均为 `(0, 0, 0)`。自定义方块声明多个盒子时的返回形态未实测。

#### 方块信息

使用接口：`world.GetBlockNew`、`world.GetLiquidBlock`。

| 字段 | 类型 |
|---|---|
| `name` | `Str` |
| `aux` | `Int` |

#### 附魔信息

使用接口：`item.GetAllEnchantsInfo`（元素）。

| 字段 | 类型 |
|---|---|
| `identifier` | `Str` |
| `description` | `Str` |
| `primary_slots` | `Slice[Str]` |
| `cost` | `Slice[Int]` |
| `frequency` | `Str` |
| `is_treasure_only` | `Bool` |
| `is_discoverable` | `Bool` |
| `is_lootable` | `Bool` |
| `is_curse` | `Bool` |
| `max_level` | `Int` |
| `incompatible` | `Slice[Str]` |

#### 生物群系信息

使用接口：`world.GetBiomeInfo`。

| 字段 | 类型 |
|---|---|
| `snow_accumulation` | `Tuple`，`(最小值, 最大值)`，各为 `Float` |
| `temperature` | `Float` |
| `downfall` | `Float` |
| `isRain` | `Bool` |

#### 生物群系设置结果

使用接口：`world.SetBiomeByPosList`（返回值）。

| 字段 | 类型 |
|---|---|
| `Update` | `Bool` |
| `BlockList` | `Slice（元素为坐标）` |

#### 抛射物参数

使用接口：`world.CreateProjectileEntity` 的 `param` 参数。

| 字段 | 类型 |
|---|---|
| `position` | `坐标` |
| `direction` | `向量` |
| `power` | `Float` |
| `gravity` | `Float` |
| `damage` | `Float` |
| `targetId` | `Str` |
| `isDamageOwner` | `Bool` |
| `auxValue` | `Int` |

#### 射线命中信息

使用接口：`world.getEntitiesOrBlockFromRay`（元素）。按 `type` 分为两种形态：

| 字段 | 类型 |
|---|---|
| `type` | `Str`：`Entity` 或 `Block` |
| `entityId` | `Str`（仅 `Entity`），命中的实体 ID |
| `pos` | `坐标`（仅 `Block`），命中的方块坐标 |
| `identifier` | `Str`，实体标识符或方块名 |
| `hitPos` | `坐标`，射线与碰撞盒的精确交点 |

#### 实体映射值

使用接口：`world.GetEngineActor`（返回值）。键为实体 ID（`Str`），值结构如下：

| 字段 | 类型 |
|---|---|
| `dimensionId` | `Int` |
| `identifier` | `Str` |

#### 附魔条目

使用接口：`enchantData`、`modEnchantData`（物品信息的字段，元素为二元组）。

| 字段 | 类型 |
|---|---|
| 附魔 ID | `Int` |
| 等级 | `Int` |

> `enchantData` 是原版附魔，`modEnchantData` 是模组附魔；实测 `[(9, 3)]` 表示附魔 ID 9、等级 3。

#### 状态效果信息

使用接口：`entity.GetAllEffects`（元素）。无状态效果时返回指向 `None` 的句柄。

| 字段 | 类型 |
|---|---|
| `effectName` | `Str`，状态效果名称 |
| `duration` | `Int`，剩余秒数 |
| `duration_f` | `Float`，剩余秒数（浮点） |
| `amplifier` | `Int`，额外等级 |

#### 属性修饰符

使用接口：`entity.GetAllModifiers`（元素）。

| 字段 | 类型 |
|---|---|
| `modifierId` | `Str` |
| `amount` | `Float` |
| `operation` | `Int` |
| `operand` | `Int` |

#### 重生点

使用接口：`player.GetPlayerRespawnPos`（返回值）。

| 字段 | 类型 |
|---|---|
| `dimensionId` | `Int` |
| `pos` | `坐标` |

#### 玩家能力

使用接口：`player.GetPlayerAbilities`（返回值）。

| 字段 | 类型 |
|---|---|
| `build` | `Bool` |
| `mine` | `Bool` |
| `doorsandswitches` | `Bool` |
| `opencontainers` | `Bool` |
| `attackplayers` | `Bool` |
| `attackmobs` | `Bool` |
| `op` | `Bool` |
| `teleport` | `Bool` |

#### 命令方块信息

使用接口：`block.GetCommandBlock`（返回值）。

| 字段 | 类型 |
|---|---|
| `cmd` | `Str` |
| `name` | `Str` |
| `mode` | `Int` |
| `isConditional` | `Int` |
| `redstoneMode` | `Int` |

#### 告示牌样式

使用接口：`block.GetSignTextStyle`（返回值）。

| 字段 | 类型 |
|---|---|
| `color` | `颜色` |
| `lighting` | `Bool` |


## 5. 失败返回

> 签名只标注正常路径的返回类型。失败时的返回值（指向 `None` 的句柄、`-1`、`False` 等）与触发条件写在描述列，不为了形式统一虚构联合类型。描述列未写失败情形的 `Ptr[Bool]` 接口，失败时返回的是值为 `False` 的句柄——调用方仍需 `object.deref` 后判断。

## 6. 枚举

> 枚举不是结构：签名仍写 `Int`，描述列不写枚举名。枚举的官方定义与使用位置集中在 04b 的枚举索引；取值以官方定义为准，本文件不另立枚举表，未记载的取值不臆造。
