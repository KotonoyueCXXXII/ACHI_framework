# 04b — ModSDK API

> 需 Minecraft 运行时的引擎 API。Python API 见 04a_python_api.md，内部接口见 04c_internal_api.md。

**阅读约定**

| 标记 | 含义 |
|------|------|
| `Ptr[T]` | 指向 `T` 的句柄，只包最外层 |
| `Slice` / `Map` / `Tuple` / `Set` | HPL 容器类型，不是 Python 内建类型 |
| `Alias` | 结构别名，定义见下节 |
| `= 默认值` | 可省略参数；无默认值必须显式传入 |
| `描述` | 只写用途与关键限制，不展开未暴露的引擎变体。 |

## 结构别名

> 结构别名使用 PascalCase。签名中句柄写 `Ptr[别名]`；别名内部字段保存的是真实对象，不写 `Ptr`。
> 一次性元组直接写 `Tuple[int, int]` 等；反复出现且具有语义的结构才建别名。结构未知时使用裸 `Map` / `Slice` / `Tuple`。

```jsonc
{
  // 统一坐标三元组。实体相关坐标建议 float，方块相关坐标建议 int。
  // 普通查询通常兼容两种；只接受 int 的接口会在函数描述中单独注明。
  "Pos": ["x: int / float", "y: int / float", "z: int / float"],

  // 区块坐标 (x, z)
  "ChunkPos": ["x: int", "z: int"],

  // 实体旋转 (pitch, yaw)
  "Rot": ["pitch: float", "yaw: float"],

  // 实体尺寸 (width, height)
  "Size": ["width: float", "height: float"],

  // 通用三分量向量
  "Vec3": ["x: float", "y: float", "z: float"],

  // 轴对齐包围盒
  "AABB": ["minX: float", "minY: float", "minZ: float", "maxX: float", "maxY: float", "maxZ: float"],

  // RGBA 颜色
  "RGBA": ["R: float", "G: float", "B: float", "A: float"],

  // 物品信息字典；1.22 及以前版本另有废弃键 itemName / auxValue
  "ItemDict": {
    "newItemName": "str",
    "newAuxValue": "int",
    "count": "int",
    "showInHand": "bool",
    "enchantData": "Slice[Tuple[int, int]]",
    "modEnchantData": "Slice[Tuple[str, int]]",
    "customTips": "str",
    "extraId": "str",
    "userData": "Map / None",
    "durability": "int"
  },

  // 方块信息字典
  "BlockDict": {
    "name": "str",
    "aux": "int"
  },

  // 附魔信息字典
  "EnchantInfo": {
    "identifier": "str",
    "description": "str",
    "primary_slots": "Slice[str]",
    "cost": "Slice[int]",
    "frequency": "str",
    "is_treasure_only": "bool",
    "is_discoverable": "bool",
    "is_lootable": "bool",
    "is_curse": "bool",
    "max_level": "int",
    "incompatible": "Slice[str]"
  },

  // 生物群系信息
  "BiomeInfo": {
    "snow_accumulation": "Tuple[float, float]",
    "temperature": "float",
    "downfall": "float",
    "isRain": "bool"
  },

  // world.SetBiomeByPosList 返回值
  "SetBiomeResult": {
    "Update": "bool",
    "BlockList": "Slice[Pos]"
  },

  // world.CreateProjectileEntity 的 param
  "ProjectileParam": {
    "position": "Pos",
    "direction": "Vec3",
    "power": "float",
    "gravity": "float",
    "damage": "float",
    "targetId": "str",
    "isDamageOwner": "bool",
    "auxValue": "int"
  },

  // world.GetEngineActor 的映射值
  "ActorInfo": {
    "dimensionId": "int",
    "identifier": "str"
  },

  // entity.GetAllModifiers 的元素
  "EntityModifier": {
    "modifierId": "str",
    "amount": "float",
    "operation": "int",
    "operand": "int"
  },

  // player.GetPlayerRespawnPos 返回值
  "RespawnInfo": {
    "dimensionId": "int",
    "pos": "Pos"
  },

  // player.GetPlayerAbilities 返回值
  "PlayerAbilities": {
    "build": "bool",
    "mine": "bool",
    "doorsandswitches": "bool",
    "opencontainers": "bool",
    "attackplayers": "bool",
    "attackmobs": "bool",
    "op": "bool",
    "teleport": "bool"
  },

  // block.GetCommandBlock 返回值
  "CommandBlockInfo": {
    "cmd": "str",
    "name": "str",
    "mode": "int",
    "isConditional": "int",
    "redstoneMode": "int"
  },

  // block.GetSignTextStyle 返回值
  "SignTextStyle": {
    "color": "RGBA",
    "lighting": "bool"
  }
}
```

> 未列入本表的返回结构在签名处保持 `Ptr[Map]` / `Ptr[Slice]`，具体字段以描述列为准。

## 模块索引

| 模块 | 说明 |
|------|------|
| `block` | 方块与容器操作 |
| `entity` | 实体操作 |
| `general` | 通用引擎接口 |
| `item` | 物品操作 |
| `player` | 玩家操作 |
| `world` | 世界与实体管理 |

---

<a id="general"></a>

## general

| 函数 | 描述 | 签名 |
|---|---|---|
| `BroadcastEvent` | 在本地服务端广播事件。事件数据必须是句柄。 | `general.BroadcastEvent(eventName: str, eventData: Ptr[Map]) -> bool` |
| `BroadcastToAllClient` | 广播事件到所有客户端。事件数据必须是句柄。 | `general.BroadcastToAllClient(eventName: str, eventData: Ptr[Map]) -> bool` |
| `GetEngineNamespace` | 获取引擎命名空间。 | `general.GetEngineNamespace() -> Ptr[str]` |
| `GetEngineSystemName` | 获取引擎系统名称。 | `general.GetEngineSystemName() -> Ptr[str]` |
| `GetHostPlayerId` | 获取主机玩家ID（房主或服主）。 | `general.GetHostPlayerId() -> Ptr[str]` |
| `GetMinecraftVersion` | 获取游戏版本。 | `general.GetMinecraftVersion() -> Ptr[str]` |
| `GetPlatform` | 获取运行平台。 | `general.GetPlatform() -> Ptr[int]` |
| `GetServerTickTime` | 获取服务端引擎上一帧的帧消耗时间（毫秒）。 | `general.GetServerTickTime() -> Ptr[float]` |
| `NotifyToClient` | 发送事件到指定客户端。事件数据必须是句柄。 | `general.NotifyToClient(playerId: str, eventName: str, eventData: Ptr[Map]) -> bool` |
| `NotifyToMultiClients` | 发送事件到多个客户端。玩家ID列表必须是句柄，事件数据也须是句柄。 | `general.NotifyToMultiClients(playerIdList: Ptr[Slice[str]], eventName: str, eventData: Ptr[Map]) -> bool` |

> 注：本模块内所有事件相关的api均完全不可用。
---

<a id="world"></a>

## world

| 函数 | 描述 | 签名 |
|---|---|---|
| `CanSee` | 检查一个实体是否能看见另一个实体。 | `world.CanSee(fromId: str, targetId: str, viewRange: float = 8.0, onlySolid: bool = True, angleX: float = 180.0, angleY: float = 180.0) -> Ptr[bool]` |
| `CheckBlockToPos` | 检查两点间方块碰撞。返回 -1 获取失败 / 0 无方块 / 1 有方块。 | `world.CheckBlockToPos(fromPos: Ptr[Pos], toPos: Ptr[Pos], dimensionId: int = -1) -> Ptr[int]` |
| `CheckChunkState` | 检查指定区块的加载状态。 | `world.CheckChunkState(dimension: int, pos: Ptr[Pos]) -> Ptr[bool]` |
| `CreateEngineEntityByTypeStr` | 按 identifier 创建实体。成功返回实体 ID 句柄，失败返回 None。 | `world.CreateEngineEntityByTypeStr(engineTypeStr: str, pos: Ptr[Pos], rot: Ptr[Rot], dimensionId: int, isNpc: bool = False, isGlobal: bool = False) -> Ptr[str]` |
| `CreateEntityAOI` | 注册感应区域，实体进入/离开时触发指定 customfunction 回调。 | `world.CreateEntityAOI(dimension: int, name: str, aabb: Ptr[AABB], funcName: str) -> Ptr[bool]` |
| `CreateExperienceOrb` | 创建经验球实体。 | `world.CreateExperienceOrb(entityId: str, exp: int, position: Ptr[Pos], isSpecial: bool) -> Ptr[bool]` |
| `CreateExplosion` | 生成爆炸。 | `world.CreateExplosion(pos: Ptr[Pos], radius: int, fire: bool, breaks: bool, sourceId: str, playerId: str) -> Ptr[bool]` |
| `CreateProjectileEntity` | 创建并发射抛射物；失败返回指向 `'-1'` 的句柄。 | `world.CreateProjectileEntity(spawnerId: str, entityIdentifier: str, param: Ptr[ProjectileParam]) -> Ptr[str]` |
| `DeleteEntityAOI` | 删除通过 CreateEntityAOI 注册的感应区域。 | `world.DeleteEntityAOI(dimension: int, name: str) -> Ptr[bool]` |
| `DestroyEntity` | 销毁指定实体。 | `world.DestroyEntity(entityId: str) -> Ptr[bool]` |
| `GetAllAreaKeys` | 获取所有常加载区域键列表。 | `world.GetAllAreaKeys() -> Ptr[Slice[str]]` |
| `GetBiomeInfo` | 获取生物群系信息，参数为生物群系名称。 | `world.GetBiomeInfo(biomeName: str) -> Ptr[BiomeInfo]` |
| `GetBiomeName` | 获取指定位置的生物群系名称。 | `world.GetBiomeName(pos: Ptr[Pos], dimId: int = -1) -> Ptr[str]` |
| `GetBlockClip` | 获取方块准心/弹射物命中检测用的 clip AABB。返回单盒或多盒结构。 | `world.GetBlockClip(pos: Ptr[Pos], dimensionId: int = -1) -> Ptr[Map]` |
| `GetBlockCollision` | 获取方块碰撞箱的 AABB（调用时快照）。返回 Map，可能为单盒或多盒结构。 | `world.GetBlockCollision(pos: Ptr[Pos], dimensionId: int = -1) -> Ptr[Map]` |
| `GetBlockLightLevel` | 获取指定方块位置的光照等级。 | `world.GetBlockLightLevel(pos: Ptr[Pos], dimensionId: int = -1) -> Ptr[int]` |
| `GetBlockNew` | 获取指定位置的方块对象。 | `world.GetBlockNew(pos: Ptr[Pos], dimensionId: int = -1) -> Ptr[BlockDict]` |
| `GetChunkEntites` | 获取指定区块内的所有实体ID列表。 | `world.GetChunkEntites(dimension: int, pos: Ptr[Pos]) -> Ptr[Slice[str]]` |
| `GetChunkMaxPos` | 获取某区块最大点的坐标。失败返回 None 句柄。 | `world.GetChunkMaxPos(chunkPos: Ptr[ChunkPos]) -> Ptr[Pos]` |
| `GetChunkMinPos` | 获取某区块最小点的坐标。失败返回 None 句柄。 | `world.GetChunkMinPos(chunkPos: Ptr[ChunkPos]) -> Ptr[Pos]` |
| `GetChunkMobNum` | 获取指定区块内的怪物数量。 | `world.GetChunkMobNum(dimension: int, chunkPos: Ptr[ChunkPos]) -> Ptr[int]` |
| `GetDroppedItem` | 获取掉落物实体的物品数据。 | `world.GetDroppedItem(itemEntityId: str, getUserData: bool = False) -> Ptr[ItemDict]` |
| `GetEngineActor` | 获取当前维度已加载的所有实体（不包含玩家）。 | `world.GetEngineActor() -> Ptr[Map[str, ActorInfo]]` |
| `GetEntitiesAround` | 获取指定实体周围的实体列表（可带过滤器）。 | `world.GetEntitiesAround(entityId: str, radius: int, filters: Ptr[Map]) -> Ptr[Slice[str]]` |
| `GetEntitiesAroundByType` | 获取指定实体周围指定类型的实体列表。 | `world.GetEntitiesAroundByType(entityId: str, radius: int, entityType: int) -> Ptr[Slice[str]]` |
| `GetEntitiesInSquareArea` | 获取两点包围盒内的所有实体。HPL 已省略引擎废弃首参 `entityId`。 | `world.GetEntitiesInSquareArea(startPos: Ptr[Pos], endPos: Ptr[Pos], dimensionId: int = -1) -> Ptr[Slice[str]]` |
| `getEntitiesOrBlockFromRay` | 从指定位置发出射线，返回按距离排序的命中信息列表。 | `world.getEntitiesOrBlockFromRay(dimensionId: int, pos: Ptr[Pos], rot: Ptr[Vec3], distance: int = 16, isThrough: bool = False, filterType: int = 1) -> Ptr[Slice[Map[str, Any]]]` |
| `GetEntityLimit` | 获取当前实体数量上限。 | `world.GetEntityLimit() -> Ptr[int]` |
| `GetLevelGravity` | 获取世界重力值。 | `world.GetLevelGravity() -> Ptr[float]` |
| `GetLevelId` | 获取当前世界ID。 | `world.GetLevelId() -> Ptr[str]` |
| `GetLiquidBlock` | 获取液体方块信息（方块信息字典）。 | `world.GetLiquidBlock(pos: Ptr[Pos], dimensionId: int = -1) -> Ptr[BlockDict]` |
| `GetLoadedChunks` | 获取维度内已加载区块的 (x, z) 坐标；维度不存在返回 None。 | `world.GetLoadedChunks(dimension: int) -> Ptr[Slice[ChunkPos]]` |
| `GetPistonMaxInteractionCount` | 获取活塞最大推动方块数量。 | `world.GetPistonMaxInteractionCount() -> Ptr[int]` |
| `GetPlayerList` | 获取当前所有玩家的ID列表。 | `world.GetPlayerList() -> Ptr[Slice[str]]` |
| `GetSpawnPosition` | 获取世界出生点坐标。 | `world.GetSpawnPosition() -> Ptr[Pos]` |
| `GetStructureSize` | 获取指定结构的尺寸。 | `world.GetStructureSize(structureName: str) -> Ptr[Tuple[int, int, int]]` |
| `GetTopBlockHeight` | 获取方块列最高非空气方块的高度；无方块返回 -1，区块未加载返回 None。 | `world.GetTopBlockHeight(pos: Ptr[Tuple[int, int]], dimension: int = 0) -> Ptr[int]` |
| `IsChunkGenerated` | 检查指定区块是否已生成。 | `world.IsChunkGenerated(dimensionId: int, chunkPos: Ptr[ChunkPos]) -> Ptr[bool]` |
| `IsEntityAlive` | 判断实体是否存在或加载。 | `world.IsEntityAlive(entityId: str) -> Ptr[bool]` |
| `IsRaining` | 检查当前是否下雨。 | `world.IsRaining() -> Ptr[bool]` |
| `IsSlimeChunk` | 检查指定区块是否为史莱姆区块。 | `world.IsSlimeChunk(dimensionId: int, chunkPos: Ptr[ChunkPos]) -> Ptr[bool]` |
| `IsThunder` | 检查当前是否打雷。 | `world.IsThunder() -> Ptr[bool]` |
| `KillEntity` | 杀死指定实体。 | `world.KillEntity(entityId: str) -> Ptr[bool]` |
| `LocateNeteaseFeatureRule` | 定位最近的网易自定义特征规则分布坐标。定位失败返回 None 句柄。 | `world.LocateNeteaseFeatureRule(ruleName: str, dimensionId: int, pos: Ptr[Pos], mustBeInNewChunk: bool = False) -> Ptr[Pos]` |
| `LocateStructureFeature` | 定位最近的结构，返回其 (x, z) 浮点坐标；失败返回 None。 | `world.LocateStructureFeature(featureType: int, dimensionId: int, pos: Ptr[Pos], useNewChunksOnly: bool = False) -> Ptr[Tuple[float, float]]` |
| `MayPlace` | 检查是否可以在指定位置放置方块。 | `world.MayPlace(identifier: str, blockPos: Ptr[Pos], facing: int, dimensionId: int = 0) -> Ptr[bool]` |
| `MayPlaceOn` | 检查是否可以在指定方块上放置另一个方块。 | `world.MayPlaceOn(playerId: str, identifier: str, auxValue: int, blockPos: Ptr[Pos], facing: int) -> Ptr[bool]` |
| `MirrorDimension` | 复制原维度地形到目标维度。 | `world.MirrorDimension(fromId: int, toId: int) -> Ptr[bool]` |
| `PlaceFeature` | 在指定位置放置一个地物。 | `world.PlaceFeature(featureName: str, dimensionId: int, pos: Ptr[Pos]) -> Ptr[bool]` |
| `PlaceNeteaseLargeFeature` | 放置网易版大型结构特征。 | `world.PlaceNeteaseLargeFeature(poolName: str, dimensionId: int, pos: Ptr[Pos], rotation: int, maxDepth: int) -> Ptr[bool]` |
| `RegisterBlockPatterns` | 注册特殊方块组合。 | `world.RegisterBlockPatterns(pattern: Ptr[Slice], defines: Ptr[Map], resultActorName: str) -> Ptr[bool]` |
| `SetBiomeByPos` | 设置某一位置所属的生物群系信息。 | `world.SetBiomeByPos(pos: Ptr[Pos], biomeName: str, dimId: int) -> Ptr[bool]` |
| `SetBiomeByPosList` | 批量设置多个位置的生物群系信息。 | `world.SetBiomeByPosList(posList: Ptr[Slice[Pos]], biomeName: str, dimId: int) -> Ptr[SetBiomeResult]` |
| `SetBiomeByVolume` | 设置长方体空间所属的生物群系信息。 | `world.SetBiomeByVolume(minPos: Ptr[Pos], maxPos: Ptr[Pos], biomeName: str, dimId: int) -> Ptr[bool]` |
| `SetBiomeInfo` | 设置群系天气相关参数。 | `world.SetBiomeInfo(biomeName: str, snowAccumulation: Ptr[Tuple], temperature: float, downfall: float, isRain: bool) -> Ptr[bool]` |
| `SetCommand` | 执行一条命令（非设置命令方块）。 | `world.SetCommand(cmdStr: str, entityId: str, showOutput: bool = False) -> Ptr[bool]` |
| `SetEntityLimit` | 设置实体数量上限。 | `world.SetEntityLimit(num: int) -> Ptr[bool]` |
| `SetHurtCD` | 设置实体受伤冷却时间。 | `world.SetHurtCD(cdTime: int) -> Ptr[bool]` |
| `SetLevelGravity` | 设置世界重力值。 | `world.SetLevelGravity(data: float) -> Ptr[bool]` |
| `SetMergeSpawnItemRadius` | 设置掉落物合并半径。 | `world.SetMergeSpawnItemRadius(radius: float) -> Ptr[bool]` |
| `SetPistonMaxInteractionCount` | 设置活塞最大推动方块数量。 | `world.SetPistonMaxInteractionCount(value: int) -> Ptr[bool]` |
| `SpawnResources` | 产生方块随机掉落（不适用于实体方块）。 | `world.SpawnResources(identifier: str, pos: Ptr[Pos], aux: int, probability: float = 1.0, bonusLootLevel: int = 0, dimensionId: int = -1, allowRandomness: bool = True, spawnOrb: bool = False) -> Ptr[bool]` |
| `SpawnResourcesSilkTouched` | 模拟方块精准采集掉落。 | `world.SpawnResourcesSilkTouched(identifier: str, pos: Ptr[Pos], aux: int, dimensionId: int = -1) -> Ptr[bool]` |

---

<a id="entity"></a>

## entity

> `entity.SetMobKnockback` / `SetPersistence` 返回直接 `bool`；其余 `Set*` 返回 `Ptr[bool]`。

| 函数 | 描述 | 签名 |
|---|---|---|
| `AddEffectToEntity` | 为实体添加状态效果；持续时间 ≤ 0 不生效。 | `entity.AddEffectToEntity(entityId: str, effectName: str, duration: int, amplifier: int, showParticles: bool) -> Ptr[bool]` |
| `AddEntityTag` | 为实体添加标签。 | `entity.AddEntityTag(entityId: str, tag: str) -> Ptr[bool]` |
| `AddModifier` | 为实体添加属性修饰符。 | `entity.AddModifier(entityId: str, attrType: int, modifierId: str, amount: float, operation: int, operand: int) -> Ptr[bool]` |
| `ChangeEntityDimension` | 将实体传送到指定维度。 | `entity.ChangeEntityDimension(entityId: str, dimensionId: int, pos: Ptr[Pos]) -> Ptr[bool]` |
| `CleanExtraData` | 清除实体的自定义数据（指定键）。 | `entity.CleanExtraData(entityId: str, key: str) -> Ptr[bool]` |
| `EntityHasTag` | 检查实体是否有指定标签。 | `entity.EntityHasTag(entityId: str, tag: str) -> Ptr[bool]` |
| `GetAllComponentsName` | 获取实体所有组件的名称列表。返回列表（字符串列表）。 | `entity.GetAllComponentsName(entityId: str) -> Ptr[Slice[str]]` |
| `GetAllEffects` | 获取实体所有状态效果（效果信息字典列表）。无状态效果返回 None 句柄。 | `entity.GetAllEffects(entityId: str) -> Ptr[Slice[Map[str, Any]]]` |
| `GetAllModifiers` | 获取实体目前已有的所有属性修饰符。无修饰符返回空切片句柄。 | `entity.GetAllModifiers(entityId: str, attrType: int) -> Ptr[Slice[EntityModifier]]` |
| `GetAttackTarget` | 获取实体的攻击目标ID。 | `entity.GetAttackTarget(entityId: str) -> Ptr[str]` |
| `GetAttrMaxValue` | 获取实体属性的最大值。 | `entity.GetAttrMaxValue(entityId: str, attrType: int) -> Ptr[float]` |
| `GetAttrValue` | 获取实体属性的当前值。 | `entity.GetAttrValue(entityId: str, attrType: int) -> Ptr[float]` |
| `GetAuxValue` | 获取实体的附加值（如羊的颜色）。 | `entity.GetAuxValue(entityId: str) -> Ptr[int]` |
| `GetBlockControlAi` | 获取实体是否被阻挡AI控制。 | `entity.GetBlockControlAi(entityId: str) -> Ptr[bool]` |
| `GetComponents` | 获取指定实体当前生效的组件（映射，键为组件名，具体结构以引擎返回为准）。 | `entity.GetComponents(entityId: str) -> Ptr[Map]` |
| `GetCurrentAirSupply` | 获取实体当前氧气值。 | `entity.GetCurrentAirSupply(entityId: str) -> Ptr[int]` |
| `GetDeathTime` | 获取实体死亡时间（tick）。 | `entity.GetDeathTime(entityId: str) -> Ptr[int]` |
| `GetEngineType` | 获取实体的引擎类型 ID。返回整数（EntityType 枚举）。 | `entity.GetEngineType(entityId: str) -> Ptr[int]` |
| `GetEngineTypeStr` | 获取实体的引擎类型名称。无效实体（如 `'-1'`）返回 None 句柄。 | `entity.GetEngineTypeStr(entityId: str) -> Ptr[str]` |
| `GetEntitiesBySelector` | 按目标选择器获取实体列表；不需要参考实体时 `entityId` 可传 `'-1'`。 | `entity.GetEntitiesBySelector(entityId: str, command: str) -> Ptr[Slice[str]]` |
| `GetEntityDamage` | 获取实体攻击伤害值。 | `entity.GetEntityDamage(entityId: str, targetEntityId: str) -> Ptr[float]` |
| `GetEntityDefinitions` | 获取实体的命名空间ID及其当前和之前的定义组件群。 | `entity.GetEntityDefinitions(entityId: str) -> Ptr[Slice[str]]` |
| `GetEntityDimensionId` | 获取实体所在维度 ID。返回整数（0 主世界/1 下界/2 末地/自定义维度）。 | `entity.GetEntityDimensionId(entityId: str) -> Ptr[int]` |
| `GetEntityFallDistance` | 获取实体当前下落距离。 | `entity.GetEntityFallDistance(entityId: str) -> Ptr[float]` |
| `GetEntityItem` | 获取实体指定槽位的物品；无物品返回 None。槽位：0 背包/1 副手/2 主手/3 盔甲。 | `entity.GetEntityItem(entityId: str, posType: int, slotPos: int, getUserData: bool = False) -> Ptr[ItemDict]` |
| `GetEntityLinksTag` | 获取实体链接标签（相连接实体信息）。 | `entity.GetEntityLinksTag(entityId: str) -> Ptr[Map]` |
| `GetEntityNBTTags` | 获取实体的 NBT 标签数据。返回映射（失败返回 None 句柄）。 | `entity.GetEntityNBTTags(entityId: str) -> Ptr[Map]` |
| `GetEntityOwner` | 获取实体的拥有者ID。 | `entity.GetEntityOwner(entityId: str) -> Ptr[str]` |
| `GetEntityTags` | 获取实体的所有标签列表。 | `entity.GetEntityTags(entityId: str) -> Ptr[Slice[str]]` |
| `GetEquItemEnchant` | 获取装备物品的附魔信息。元素为二元组（附魔类型, 等级）。 | `entity.GetEquItemEnchant(playerId: str, slotPos: int) -> Ptr[Slice[Tuple[int, int]]]` |
| `GetEquItemModEnchant` | 获取装备物品的模组附魔信息。元素为二元组（自定义附魔 id, 等级）。 | `entity.GetEquItemModEnchant(playerId: str, slotPos: int) -> Ptr[Slice[Tuple[str, int]]]` |
| `GetExtraData` | 获取实体的自定义数据（指定键）。返回该键对应的值（类型不定）。 | `entity.GetExtraData(entityId: str, key: str) -> Ptr[Any]` |
| `GetFootPos` | 获取实体脚部位置坐标。 | `entity.GetFootPos(entityId: str) -> Ptr[Pos]` |
| `GetGravity` | 获取实体重力值。 | `entity.GetGravity(entityId: str) -> Ptr[float]` |
| `GetJumpPower` | 获取实体的跳跃力。 | `entity.GetJumpPower(entityId: str) -> Ptr[float]` |
| `GetLeashHolder` | 获取拴绳的主人实体ID。 | `entity.GetLeashHolder(entityId: str) -> Ptr[str]` |
| `GetLoadActors` | 获取已注册的实体标识符列表（原版共124个）。 | `entity.GetLoadActors() -> Ptr[Slice[str]]` |
| `GetMarkVariant` | 获取实体标记变体。 | `entity.GetMarkVariant(entityId: str) -> Ptr[int]` |
| `GetMaxAirSupply` | 获取实体最大氧气值。 | `entity.GetMaxAirSupply(entityId: str) -> Ptr[int]` |
| `GetMobColor` | 获取生物颜色。 | `entity.GetMobColor(entityId: str) -> Ptr[int]` |
| `GetMobStrength` | 获取生物当前力量值。返回整数（1~5）。 | `entity.GetMobStrength(entityId: str) -> Ptr[int]` |
| `GetMobStrengthMax` | 获取生物最大力量值。 | `entity.GetMobStrengthMax(entityId: str) -> Ptr[int]` |
| `GetMotion` | 获取实体的运动向量。 | `entity.GetMotion(entityId: str) -> Ptr[Vec3]` |
| `GetName` | 获取实体自定义名称。 | `entity.GetName(entityId: str) -> Ptr[str]` |
| `GetOrbExperience` | 获取经验球的经验值。 | `entity.GetOrbExperience(entityId: str) -> Ptr[int]` |
| `GetOwnerId` | 获取驯服实体的主人ID。 | `entity.GetOwnerId(entityId: str) -> Ptr[str]` |
| `GetPos` | 获取实体位置坐标（玩家为眼睛高度）。 | `entity.GetPos(entityId: str) -> Ptr[Pos]` |
| `GetRot` | 获取实体旋转角度（俯仰，偏航）。 | `entity.GetRot(entityId: str) -> Ptr[Rot]` |
| `GetSize` | 获取实体尺寸（宽度，高度）。 | `entity.GetSize(entityId: str) -> Ptr[Size]` |
| `GetSourceEntityId` | 获取抛射物的发射者实体ID。 | `entity.GetSourceEntityId(entityId: str) -> Ptr[str]` |
| `GetStepHeight` | 获取实体的步高。 | `entity.GetStepHeight(entityId: str) -> Ptr[float]` |
| `GetTradeLevel` | 获取村民交易等级。返回整数（失败时为 -1）。 | `entity.GetTradeLevel(entityId: str) -> Ptr[int]` |
| `GetTypeFamily` | 获取实体所属家族类型。返回列表（字符串列表，如 ['cow','mob']）。 | `entity.GetTypeFamily(entityId: str) -> Ptr[Slice[str]]` |
| `GetUnitBubbleAirSupply` | 获取单位气泡氧气值。 | `entity.GetUnitBubbleAirSupply() -> Ptr[int]` |
| `GetVariant` | 获取实体变种ID。 | `entity.GetVariant(entityId: str) -> Ptr[int]` |
| `GetWholeExtraData` | 获取实体的全部自定义数据。 | `entity.GetWholeExtraData(entityId: str) -> Ptr[Map]` |
| `HasChest` | 检查实体是否携带箱子。 | `entity.HasChest(entityId: str) -> Ptr[bool]` |
| `HasComponent` | 检查实体是否拥有指定组件。 | `entity.HasComponent(entityId: str, attrType: int) -> Ptr[bool]` |
| `HasEffect` | 检查实体是否有指定效果。 | `entity.HasEffect(entityId: str, effectName: str) -> Ptr[bool]` |
| `HasModifier` | 检查实体目前是否已有某个属性修饰符。 | `entity.HasModifier(entityId: str, attrType: int, modifierId: str) -> Ptr[bool]` |
| `HasSaddle` | 检查实体是否装备鞍。 | `entity.HasSaddle(entityId: str) -> Ptr[bool]` |
| `ImmuneDamage` | 设置实体是否免疫伤害（该属性存档）。 | `entity.ImmuneDamage(entityId: str, immune: bool) -> Ptr[bool]` |
| `IsAngry` | 检查实体是否愤怒。 | `entity.IsAngry(entityId: str) -> Ptr[bool]` |
| `IsBaby` | 检查实体是否为幼年。 | `entity.IsBaby(entityId: str) -> Ptr[bool]` |
| `IsConsumingAirSupply` | 检查实体是否在消耗氧气。 | `entity.IsConsumingAirSupply(entityId: str) -> Ptr[bool]` |
| `IsEating` | 检查实体是否在进食。 | `entity.IsEating(entityId: str) -> Ptr[bool]` |
| `IsEntityOnFire` | 检查实体是否着火。 | `entity.IsEntityOnFire(entityId: str) -> Ptr[bool]` |
| `IsIllagerCaptain` | 检查实体是否为灾厄队长。 | `entity.IsIllagerCaptain(entityId: str) -> Ptr[bool]` |
| `IsLootDropped` | 检查实体死亡是否掉落物品。 | `entity.IsLootDropped(entityId: str) -> Ptr[bool]` |
| `IsNaturallySpawned` | 检查实体是否自然生成。 | `entity.IsNaturallySpawned(entityId: str) -> Ptr[bool]` |
| `IsOutOfControl` | 检查实体是否失控。 | `entity.IsOutOfControl(entityId: str) -> Ptr[bool]` |
| `IsPersistent` | 检查实体是否持久存在。 | `entity.IsPersistent(entityId: str) -> Ptr[bool]` |
| `IsPregnant` | 检查实体是否怀孕。 | `entity.IsPregnant(entityId: str) -> Ptr[bool]` |
| `IsRoaring` | 检查实体是否在咆哮。 | `entity.IsRoaring(entityId: str) -> Ptr[bool]` |
| `IsSheared` | 检查实体是否被剪毛。 | `entity.IsSheared(entityId: str) -> Ptr[bool]` |
| `IsSitting` | 检查实体是否坐下。 | `entity.IsSitting(entityId: str) -> Ptr[bool]` |
| `IsStunned` | 检查实体是否眩晕。 | `entity.IsStunned(entityId: str) -> Ptr[bool]` |
| `IsTamed` | 检查实体是否被驯服。 | `entity.IsTamed(entityId: str) -> Ptr[bool]` |
| `PromoteToIllagerCaptain` | 将实体提升为灾厄队长。 | `entity.PromoteToIllagerCaptain(entityId: str) -> Ptr[bool]` |
| `RemoveEffectFromEntity` | 移除实体的指定状态效果。 | `entity.RemoveEffectFromEntity(entityId: str, effectName: str) -> Ptr[bool]` |
| `RemoveEntityTag` | 移除实体的指定标签。 | `entity.RemoveEntityTag(entityId: str, tag: str) -> Ptr[bool]` |
| `RemoveModifier` | 移除实体的某个属性修饰符。 | `entity.RemoveModifier(entityId: str, attrType: int, modifierId: str) -> Ptr[bool]` |
| `ResetAttackTarget` | 重置攻击目标。 | `entity.ResetAttackTarget(entityId: str) -> Ptr[bool]` |
| `ResetMotion` | 重置运动向量。 | `entity.ResetMotion(entityId: str) -> Ptr[bool]` |
| `ResetStepHeight` | 重置步高为默认值。 | `entity.ResetStepHeight(entityId: str) -> Ptr[bool]` |
| `ResetToDefaultValue` | 将实体属性重置为默认值。 | `entity.ResetToDefaultValue(entityId: str, attrType: int) -> Ptr[bool]` |
| `ResetToMaxValue` | 将实体属性重置为最大值。 | `entity.ResetToMaxValue(entityId: str, attrType: int) -> Ptr[bool]` |
| `SaveExtraData` | 保存实体的自定义数据。 | `entity.SaveExtraData(entityId: str) -> Ptr[bool]` |
| `SetActorCollidable` | 设置实体是否可碰撞。 | `entity.SetActorCollidable(entityId: str, isCollidable: bool) -> Ptr[bool]` |
| `SetActorPushable` | 设置实体是否可被推动。 | `entity.SetActorPushable(entityId: str, isPushable: bool) -> Ptr[bool]` |
| `SetAngry` | 设置实体愤怒状态；`isAngry=True` 时必须提供 `targetId`。 | `entity.SetAngry(entityId: str, isAngry: bool, targetId: str) -> Ptr[bool]` |
| `SetAsAdult` | 将实体设为成年。 | `entity.SetAsAdult(entityId: str) -> Ptr[bool]` |
| `SetAttackTarget` | 设置攻击目标。 | `entity.SetAttackTarget(entityId: str, targetId: str) -> Ptr[bool]` |
| `SetAttrMaxValue` | 设置实体属性最大值。 | `entity.SetAttrMaxValue(entityId: str, attrType: int, value: float) -> Ptr[bool]` |
| `SetAttrValue` | 设置实体属性当前值。 | `entity.SetAttrValue(entityId: str, attrType: int, value: float, setDefault: int = 1) -> Ptr[bool]` |
| `SetBlockControlAi` | 设置是否屏蔽实体 AI；`freezeAnim` 仅在 `isBlock=False` 时生效。 | `entity.SetBlockControlAi(entityId: str, isBlock: bool, freezeAnim: bool = False) -> Ptr[bool]` |
| `SetChest` | 设置实体是否携带箱子。 | `entity.SetChest(entityId: str, hasChest: bool) -> Ptr[bool]` |
| `SetCurrentAirSupply` | 设置实体当前氧气值。 | `entity.SetCurrentAirSupply(entityId: str, data: int) -> Ptr[bool]` |
| `SetEntityLookAtPos` | 设置实体注视某个位置。 | `entity.SetEntityLookAtPos(entityId: str, targetPos: Ptr[Pos], minTime: float, maxTime: float, reject: bool) -> Ptr[bool]` |
| `SetEntityOnFire` | 设置实体着火状态。**秒数 ≤ 0 = 灭火**。 | `entity.SetEntityOnFire(entityId: str, seconds: float, burnDamage: int = 1) -> Ptr[bool]` |
| `SetEntityOwner` | 设置实体的拥有者。 | `entity.SetEntityOwner(entityId: str, targetId: str) -> Ptr[bool]` |
| `SetEntityTamed` | 设置实体驯服状态（需配合 entityEvent 组件使用，该驯服不含骑乘功能）。 | `entity.SetEntityTamed(entityId: str, playerId: str) -> Ptr[bool]` |
| `SetExtraData` | 设置实体的自定义数据。 | `entity.SetExtraData(entityId: str, key: str, value: Raw / Ptr[Any], isPtr: bool = False, autoSave: bool = True) -> Ptr[bool]` |
| `SetFootPos` | 设置实体脚底所在的位置。床上时返回 False。 | `entity.SetFootPos(entityId: str, footPos: Ptr[Pos]) -> Ptr[bool]` |
| `SetGravity` | 设置实体重力；0 或 < -0.00002 会恢复世界重力，且不会清除已有下落速度。 | `entity.SetGravity(entityId: str, gravity: float) -> Ptr[bool]` |
| `SetJumpPower` | 设置跳跃力。 | `entity.SetJumpPower(entityId: str, jumpPower: float) -> Ptr[bool]` |
| `SetLeashHolder` | 设置拴绳主人。 | `entity.SetLeashHolder(entityId: str, holderId: str) -> Ptr[bool]` |
| `SetLootDropped` | 设置死亡是否掉落物品。 | `entity.SetLootDropped(entityId: str, isLootDropped: bool) -> Ptr[bool]` |
| `SetMarkVariant` | 设置实体标记变体。 | `entity.SetMarkVariant(entityId: str, variantType: int) -> Ptr[bool]` |
| `SetMaxAirSupply` | 设置实体最大氧气值。 | `entity.SetMaxAirSupply(entityId: str, data: int) -> Ptr[bool]` |
| `SetMobColor` | 设置生物颜色。 | `entity.SetMobColor(entityId: str, colorType: int) -> Ptr[bool]` |
| `SetMobKnockback` | 设置击退初速度。⚠️ 恒返回 True，失败不可感知。 | `entity.SetMobKnockback(entityId: str, xd: float = 0.1, zd: float = 0.1, power: float = 1.0, height: float = 1.0, heightCap: float = 1.0) -> bool` |
| `SetMobStrength` | 设置生物力量值。 | `entity.SetMobStrength(entityId: str, strength: float) -> Ptr[bool]` |
| `SetMobStrengthMax` | 设置生物最大力量值。 | `entity.SetMobStrengthMax(entityId: str, strength: float) -> Ptr[bool]` |
| `SetMotion` | 设置运动向量。 | `entity.SetMotion(entityId: str, motion: Ptr[Vec3]) -> Ptr[bool]` |
| `SetName` | 设置实体自定义名称。 | `entity.SetName(entityId: str, name: str) -> Ptr[bool]` |
| `SetOrbExperience` | 设置经验球的经验值。 | `entity.SetOrbExperience(entityId: str, exp: int) -> Ptr[bool]` |
| `SetOutOfControl` | 设置实体失控状态。 | `entity.SetOutOfControl(entityId: str, isOutOfControl: bool) -> Ptr[bool]` |
| `SetPersistence` | 设置自然生成实体的持久化。⚠️ 恒返回 True，失败不可感知。 | `entity.SetPersistence(entityId: str, isPersistent: bool) -> bool` |
| `SetPersistent` | 设置实体是否持久存在（不消失）。 | `entity.SetPersistent(entityId: str, persistent: bool) -> Ptr[bool]` |
| `SetPos` | 设置实体位置。副作用：实体的运动向量被重置。 | `entity.SetPos(entityId: str, pos: Ptr[Pos]) -> Ptr[bool]` |
| `SetRecoverTotalAirSupplyTime` | 设置实体恢复全部氧气所需时间。 | `entity.SetRecoverTotalAirSupplyTime(entityId: str, timeSec: float) -> Ptr[bool]` |
| `SetRot` | 设置实体旋转角度。 | `entity.SetRot(entityId: str, rot: Ptr[Rot]) -> Ptr[bool]` |
| `SetSheared` | 设置实体剪毛状态。 | `entity.SetSheared(entityId: str, isSheared: bool) -> Ptr[bool]` |
| `SetSitting` | 设置实体坐下状态。 | `entity.SetSitting(entityId: str, shouldSitDown: bool) -> Ptr[bool]` |
| `SetSize` | 设置实体尺寸。 | `entity.SetSize(entityId: str, size: Ptr[Size]) -> Ptr[bool]` |
| `SetStepHeight` | 设置步高。 | `entity.SetStepHeight(entityId: str, stepHeight: float) -> Ptr[bool]` |
| `SetTradeLevel` | 设置村民交易等级。 | `entity.SetTradeLevel(entityId: str, holderId: int) -> Ptr[bool]` |
| `SetVariant` | 设置实体变种。 | `entity.SetVariant(entityId: str, variantType: int) -> Ptr[bool]` |
| `UpdateModifier` | 更新实体的某个属性修饰符。 | `entity.UpdateModifier(entityId: str, attrType: int, modifierId: str, amount: float, operation: int, operand: int) -> Ptr[bool]` |

---

<a id="player"></a>

## player

| 函数 | 描述 | 签名 |
|---|---|---|
| `AddEnchantToInvItem` | 为背包物品添加附魔。 | `player.AddEnchantToInvItem(playerId: str, slotPos: int, enchantType: int, level: int) -> Ptr[bool]` |
| `AddModEnchantToInvItem` | 为背包物品添加模组附魔。 | `player.AddModEnchantToInvItem(playerId: str, slotPos: int, modEnchantId: str, level: int) -> Ptr[bool]` |
| `ChangePlayerDimension` | 将玩家传送到指定维度。 | `player.ChangePlayerDimension(playerId: str, dimensionId: int, pos: Ptr[Pos]) -> Ptr[bool]` |
| `ChangePlayerFlyState` | 更改玩家飞行状态。 | `player.ChangePlayerFlyState(playerId: str, isFly: bool, enterFly: bool = True) -> Ptr[bool]` |
| `ChangePlayerItemTipsAndExtraId` | 修改玩家物品的提示文本和额外ID。 | `player.ChangePlayerItemTipsAndExtraId(playerId: str, posType: int, slotPos: int, customTips: str = '', extraId: str = '') -> Ptr[bool]` |
| `ChangeSelectSlot` | 改变玩家当前选中的快捷栏槽位。 | `player.ChangeSelectSlot(playerId: str, slot: int) -> Ptr[bool]` |
| `GetInvItemEnchantData` | 获取背包物品的附魔数据。元素为二元组（附魔类型, 等级）。 | `player.GetInvItemEnchantData(playerId: str, slotPos: int) -> Ptr[Slice[Tuple[int, int]]]` |
| `GetInvItemModEnchantData` | 获取背包物品的模组附魔数据。元素为二元组（自定义附魔 id, 等级）。 | `player.GetInvItemModEnchantData(playerId: str, slotPos: int) -> Ptr[Slice[Tuple[str, int]]]` |
| `GetPlayerAbilities` | 获取玩家能力映射。 | `player.GetPlayerAbilities(playerId: str) -> Ptr[PlayerAbilities]` |
| `GetPlayerExp` | 获取玩家当前等级内的经验进度；`isPercent=False` 时返回绝对值。 | `player.GetPlayerExp(playerId: str, isPercent: bool = True) -> Ptr[float]` |
| `GetPlayerFishHookEntity` | 获取玩家当前钓鱼时鱼漂的实体 ID。未钓鱼返回 None 句柄。 | `player.GetPlayerFishHookEntity(playerId: str) -> Ptr[str]` |
| `GetPlayerFishItem` | 获取玩家正在钓鱼时使用的鱼竿物品信息。 | `player.GetPlayerFishItem(playerId: str, getUserData: bool = False) -> Ptr[ItemDict]` |
| `GetPlayerGameType` | 获取玩家的游戏模式。返回 GameType 枚举。 | `player.GetPlayerGameType(playerId: str) -> Ptr[int]` |
| `GetPlayerHunger` | 获取玩家饥饿值。 | `player.GetPlayerHunger(playerId: str) -> Ptr[float]` |
| `GetPlayerIsFishing` | 检查玩家是否正在钓鱼。 | `player.GetPlayerIsFishing(playerId: str) -> Ptr[bool]` |
| `GetPlayerItem` | 获取玩家背包中的物品。 | `player.GetPlayerItem(playerId: str, posType: int, slotPos: int, getUserData: bool = False) -> Ptr[ItemDict]` |
| `GetPlayerOperation` | 获取玩家权限等级。 | `player.GetPlayerOperation(playerId: str) -> Ptr[int]` |
| `GetPlayerRespawnPos` | 获取玩家重生点信息（映射：`dimensionId` 维度 + `pos` 坐标）。 | `player.GetPlayerRespawnPos(playerId: str) -> Ptr[RespawnInfo]` |
| `GetPlayerTotalExp` | 获取玩家总经验值（等级）。 | `player.GetPlayerTotalExp(playerId: str) -> Ptr[int]` |
| `GetSelectSlotId` | 获取玩家当前选中的快捷栏槽位 ID。错误时返回 -1。 | `player.GetSelectSlotId(playerId: str) -> Ptr[int]` |
| `IsPlayerCanFly` | 检查玩家是否允许飞行。 | `player.IsPlayerCanFly(playerId: str) -> Ptr[bool]` |
| `IsPlayerFlying` | 检查玩家是否正在飞行。 | `player.IsPlayerFlying(playerId: str) -> Ptr[bool]` |
| `isSneaking` | 检查玩家是否潜行。 | `player.isSneaking(playerId: str) -> Ptr[bool]` |
| `isSwimming` | 检查玩家是否游泳。 | `player.isSwimming(playerId: str) -> Ptr[bool]` |
| `RemoveEnchantToInvItem` | 移除背包物品的附魔。 | `player.RemoveEnchantToInvItem(playerId: str, slotPos: int, enchantType: int) -> Ptr[bool]` |
| `RemoveModEnchantToInvItem` | 移除背包物品的模组附魔。 | `player.RemoveModEnchantToInvItem(playerId: str, slotPos: int, modEnchantId: str) -> Ptr[bool]` |
| `SetAttackMobsAbility` | 设置玩家攻击生物的权限。 | `player.SetAttackMobsAbility(playerId: str, canAttack: bool) -> Ptr[bool]` |
| `SetAttackPlayersAbility` | 设置玩家攻击玩家的权限。 | `player.SetAttackPlayersAbility(playerId: str, canAttack: bool) -> Ptr[bool]` |
| `SetBanPlayerFishing` | 设置禁止玩家钓鱼。 | `player.SetBanPlayerFishing(playerId: str, isBan: bool) -> Ptr[bool]` |
| `SetBuildAbility` | 设置玩家建筑权限。 | `player.SetBuildAbility(playerId: str, canBuild: bool) -> Ptr[bool]` |
| `SetInvItemExchange` | 交换背包中的两个物品。 | `player.SetInvItemExchange(playerId: str, pos1: int, pos2: int) -> Ptr[bool]` |
| `SetMineAbility` | 设置玩家挖掘权限。 | `player.SetMineAbility(playerId: str, canMine: bool) -> Ptr[bool]` |
| `SetOpenContainersAbility` | 设置玩家打开容器权限。 | `player.SetOpenContainersAbility(playerId: str, canOpen: bool) -> Ptr[bool]` |
| `SetOperateDoorsAndSwitchesAbility` | 设置玩家操作门和开关权限。 | `player.SetOperateDoorsAndSwitchesAbility(playerId: str, canOperate: bool) -> Ptr[bool]` |
| `SetOperatorCommandAbility` | 设置玩家是否具有操作员命令权限。 | `player.SetOperatorCommandAbility(playerId: str, canOperate: bool) -> Ptr[bool]` |
| `SetPermissionLevel` | 设置玩家权限等级。 | `player.SetPermissionLevel(playerId: str, level: int) -> Ptr[bool]` |
| `SetPickUpArea` | 设置玩家物品拾取范围。 | `player.SetPickUpArea(playerId: str, area: Ptr[Vec3]) -> Ptr[bool]` |
| `SetPlayerAttackSpeedAmplifier` | 设置玩家攻击速度倍率。 | `player.SetPlayerAttackSpeedAmplifier(playerId: str, amplifier: float) -> Ptr[bool]` |
| `SetPlayerGameType` | 设置玩家的游戏模式。 | `player.SetPlayerGameType(playerId: str, gameType: int) -> Ptr[bool]` |
| `SetPlayerHunger` | 设置玩家饥饿值。 | `player.SetPlayerHunger(playerId: str, value: float) -> Ptr[bool]` |
| `SetPlayerMotion` | 设置玩家运动向量。 | `player.SetPlayerMotion(playerId: str, motion: Ptr[Vec3]) -> Ptr[bool]` |
| `SetPlayerMute` | 设置玩家禁言状态。 | `player.SetPlayerMute(playerId: str, isMute: bool) -> Ptr[bool]` |
| `SetPlayerPrefixAndSuffixName` | 设置玩家名字的前缀和后缀（带颜色）。 | `player.SetPlayerPrefixAndSuffixName(playerId: str, prefix: str, prefixColor: str, suffix: str, suffixColor: str, nameColor: str = '') -> Ptr[bool]` |
| `SetPlayerRespawnPos` | 设置玩家重生点（固定维度为 0）。 | `player.SetPlayerRespawnPos(playerId: str, pos: Ptr[Pos]) -> Ptr[bool]` |
| `SetPlayerTotalExp` | 设置玩家总经验值（等级）。 | `player.SetPlayerTotalExp(playerId: str, exp: int) -> Ptr[bool]` |
| `SetTeleportAbility` | 设置玩家传送权限。 | `player.SetTeleportAbility(playerId: str, canTeleport: bool) -> Ptr[bool]` |

---

<a id="block"></a>

## block

| 函数 | 描述 | 签名 |
|---|---|---|
| `ExecuteCommandBlock` | 执行命令方块中的命令。 | `block.ExecuteCommandBlock(pos: Ptr[Pos], dimensionId: int) -> Ptr[bool]` |
| `GetBedColor` | 获取床的颜色。 | `block.GetBedColor(playerId: str, pos: Ptr[Pos], dimensionId: int = -1) -> Ptr[int]` |
| `GetBlockEntityData` | 获取方块实体的数据。 | `block.GetBlockEntityData(dimension: int, pos: Ptr[Pos]) -> Ptr[Map]` |
| `GetBlockPoweredState` | 获取方块的充能状态。返回整数（0 未充能/1 弱充能/2 强充能）。 | `block.GetBlockPoweredState(pos: Ptr[Pos], dimensionId: int) -> Ptr[int]` |
| `GetBlockStates` | 获取方块状态映射；无状态返回空 Map。⚠️ `pos` 必须是浮点三元组，整数三元组返回 None。 | `block.GetBlockStates(pos: Ptr[Pos], dimensionId: int = -1) -> Ptr[Map[str, Any]]` |
| `GetBlockTileEntityCustomData` | 获取方块实体指定键的自定义数据；类型不定，不存在返回 None。 | `block.GetBlockTileEntityCustomData(playerId: str, pos: Ptr[Pos], key: str, dimensionId: int = -1) -> Ptr[Any]` |
| `GetBlockTileEntityWholeCustomData` | 获取方块实体的全部自定义数据。 | `block.GetBlockTileEntityWholeCustomData(playerId: str, pos: Ptr[Pos], dimensionId: int = -1) -> Ptr[Map]` |
| `GetBrewingStandSlotItem` | 获取酿造台指定槽位的物品。 | `block.GetBrewingStandSlotItem(playerId: str, slot: int, pos: Ptr[Pos], dimensionId: int) -> Ptr[ItemDict]` |
| `GetChestBoxSize` | 获取箱子的槽位总数（容量）。返回整数（容量大小，失败为 -1）。 | `block.GetChestBoxSize(pos: Ptr[Pos], dimensionId: int = -1) -> Ptr[int]` |
| `GetChestPairedPosition` | 获取双联箱子的配对箱子坐标。无配对返回 None 句柄。 | `block.GetChestPairedPosition(playerId: str, pos: Ptr[Pos], dimensionId: int = -1) -> Ptr[Pos]` |
| `GetCommandBlock` | 获取命令方块的信息。 | `block.GetCommandBlock(pos: Ptr[Pos], dimensionId: int) -> Ptr[CommandBlockInfo]` |
| `GetContainerItem` | 获取容器指定槽位的物品。⚠️ `pos` 必须是整数三元组；传 float 返回 None。 | `block.GetContainerItem(pos: Ptr[Pos], slotPos: int, dimensionId: int = -1, getUserData: bool = False) -> Ptr[ItemDict]` |
| `GetContainerSize` | 获取容器的槽位总数。返回整数（容量大小，失败为 -1）。 | `block.GetContainerSize(pos: Ptr[Pos], dimensionId: int = -1) -> Ptr[int]` |
| `GetEnderChestItem` | 获取末影箱指定槽位的物品（每个玩家独立）。 | `block.GetEnderChestItem(playerId: str, slotPos: int, getUserData: bool = False) -> Ptr[ItemDict]` |
| `GetFrameItem` | 获取物品展示框中的物品。 | `block.GetFrameItem(pos: Ptr[Pos], dimensionId: int) -> Ptr[ItemDict]` |
| `GetFrameRotation` | 获取物品展示框的旋转角度。失败返回 -1。 | `block.GetFrameRotation(pos: Ptr[Pos], dimensionId: int) -> Ptr[float]` |
| `GetInputSlotItem` | 获取工作台、熔炉等容器的输入槽物品。 | `block.GetInputSlotItem(pos: Ptr[Pos], dimensionId: int = -1) -> Ptr[ItemDict]` |
| `GetOutputSlotItem` | 获取熔炉、高炉等容器的输出槽物品。 | `block.GetOutputSlotItem(pos: Ptr[Pos], dimensionId: int = -1) -> Ptr[ItemDict]` |
| `GetSignBlockText` | 获取告示牌上的文字。 | `block.GetSignBlockText(pos: Ptr[Pos], dimensionId: int = -1, side: int = 0) -> Ptr[str]` |
| `GetSignTextStyle` | 获取告示牌文字的样式（颜色、照明）。 | `block.GetSignTextStyle(pos: Ptr[Pos], dimensionId: int, side: int = 0) -> Ptr[SignTextStyle]` |
| `GetStrength` | 获取红石信号的强度。返回整数（0~15）。 | `block.GetStrength(pos: Ptr[Pos], dimensionId: int = -1) -> Ptr[int]` |
| `SetBedColor` | 设置床的颜色。 | `block.SetBedColor(playerId: str, pos: Ptr[Pos], color: int, dimensionId: int = -1) -> Ptr[bool]` |
| `SetChestBoxItemExchange` | 交换箱子中的两个物品。 | `block.SetChestBoxItemExchange(playerId: str, pos: Ptr[Pos], slotPos1: int, slotPos2: int) -> Ptr[bool]` |
| `SetCommandBlock` | 设置命令方块。 | `block.SetCommandBlock(pos: Ptr[Pos], dimensionId: int, cmd: str, name: str, mode: int, isConditional: int, redstoneMode: int) -> Ptr[bool]` |
| `SetFrameRotation` | 设置物品展示框的旋转角度。 | `block.SetFrameRotation(pos: Ptr[Pos], dimensionId: int, rot: float) -> Ptr[bool]` |
| `SetSignBlockText` | 设置告示牌文字。 | `block.SetSignBlockText(playerId: str, pos: Ptr[Pos], text: str, dimensionId: int = -1, side: int = 0) -> Ptr[bool]` |
| `SetSignTextStyle` | 设置告示牌文字样式。⚠️ 当前运行时 color 未 deref：返回 False 且样式不变。 | `block.SetSignTextStyle(pos: Ptr[Pos], dimensionId: int, color: Ptr[RGBA], lighting: bool, side: int = 0) -> Ptr[bool]` |

> 注：block 模块多数接口的 `playerId` 是引擎废弃的组件归属参数，传 `-1` 即可；仅 `GetEnderChestItem` 的 `playerId` 有实际意义。
>
> 容器类接口按引擎签名要求 `Pos` 为整数三元组；`GetContainerItem` 已实测 float 返回 None。
>
> 告示牌接口实测使用 `minecraft:standing_sign`；`minecraft:oak_sign` 未生效。
>
> 方块状态键清单见 [Microsoft Block States List](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blockstateslist)；文档中的连写名称需改为下划线，如 `buttonPressedBit` → `"button_pressed_bit"`。

---

<a id="item"></a>

## item

| 函数 | 描述 | 签名 |
|---|---|---|
| `GetAllEnchantsInfo` | 获取目前已注册的所有附魔信息（附魔信息字典列表）。 | `item.GetAllEnchantsInfo() -> Ptr[Slice[EnchantInfo]]` |
| `GetFishingLineColor` | 获取钓鱼线的颜色。 | `item.GetFishingLineColor(playerId: str, itemName: str) -> Ptr[Tuple[float, float, float]]` |
| `GetFishingLineMax` | 获取钓鱼线的最大长度。 | `item.GetFishingLineMax(playerId: str, itemName: str) -> Ptr[float]` |
| `GetItemDurability` | 获取物品的当前耐久度。 | `item.GetItemDurability(playerId: str, posType: int, slotPos: int) -> Ptr[int]` |
| `GetItemInfoByBlockName` | 通过方块名称获取对应的物品信息（物品信息字典）。 | `item.GetItemInfoByBlockName(blockName: str, auxValue: int = 0, isLegacy: bool = True) -> Ptr[ItemDict]` |
| `GetItemMaxDurability` | 获取物品的最大耐久度。 | `item.GetItemMaxDurability(playerId: str, posType: int, slotPos: int, isUserData: bool) -> Ptr[int]` |
| `SetFishingLineColor` | 设置钓鱼线的颜色。 | `item.SetFishingLineColor(playerId: str, itemName: str, color: Ptr[Tuple[float, float, float]]) -> Ptr[bool]` |
| `SetFishingLineMax` | 设置钓鱼线的最大长度。 | `item.SetFishingLineMax(playerId: str, itemName: str, maxLength: float) -> Ptr[bool]` |
| `SetItemDurability` | 设置物品的耐久度。 | `item.SetItemDurability(playerId: str, posType: int, slotPos: int, durability: int) -> Ptr[bool]` |

---
