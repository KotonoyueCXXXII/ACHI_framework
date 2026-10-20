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
> 一次性元组直接写 `Tuple[Int, Int]` 等；反复出现且具有语义的结构才建别名。结构未知时使用裸 `Map` / `Slice` / `Tuple`。

```jsonc
{
  // 统一坐标三元组。实体相关坐标建议 Float，方块相关坐标建议 Int。
  // 普通查询通常兼容两种；只接受 Int 的接口会在函数描述中单独注明。
  "Pos": ["x: Int / Float", "y: Int / Float", "z: Int / Float"],

  // 区块坐标 (x, z)
  "ChunkPos": ["x: Int", "z: Int"],

  // 实体旋转 (pitch, yaw)
  "Rot": ["pitch: Float", "yaw: Float"],

  // 实体尺寸 (width, height)
  "Size": ["width: Float", "height: Float"],

  // 通用三分量向量
  "Vec3": ["x: Float", "y: Float", "z: Float"],

  // 轴对齐包围盒
  "AABB": ["minX: Float", "minY: Float", "minZ: Float", "maxX: Float", "maxY: Float", "maxZ: Float"],

  // RGBA 颜色
  "RGBA": ["R: Float", "G: Float", "B: Float", "A: Float"],

  // 物品信息字典；1.22 及以前版本另有废弃键 itemName / auxValue
  "ItemDict": {
    "newItemName": "Str",
    "newAuxValue": "Int",
    "count": "Int",
    "showInHand": "Bool",
    "enchantData": "Slice[Tuple[Int, Int]]",
    "modEnchantData": "Slice[Tuple[Str, Int]]",
    "customTips": "Str",
    "extraId": "Str",
    "userData": "Map / None",
    "durability": "Int"
  },

  // 方块信息字典
  "BlockDict": {
    "name": "Str",
    "aux": "Int"
  },

  // 附魔信息字典
  "EnchantInfo": {
    "identifier": "Str",
    "description": "Str",
    "primary_slots": "Slice[Str]",
    "cost": "Slice[Int]",
    "frequency": "Str",
    "is_treasure_only": "Bool",
    "is_discoverable": "Bool",
    "is_lootable": "Bool",
    "is_curse": "Bool",
    "max_level": "Int",
    "incompatible": "Slice[Str]"
  },

  // 生物群系信息
  "BiomeInfo": {
    "snow_accumulation": "Tuple[Float, Float]",
    "temperature": "Float",
    "downfall": "Float",
    "isRain": "Bool"
  },

  // world.SetBiomeByPosList 返回值
  "SetBiomeResult": {
    "Update": "Bool",
    "BlockList": "Slice[Pos]"
  },

  // world.CreateProjectileEntity 的 param
  "ProjectileParam": {
    "position": "Pos",
    "direction": "Vec3",
    "power": "Float",
    "gravity": "Float",
    "damage": "Float",
    "targetId": "Str",
    "isDamageOwner": "Bool",
    "auxValue": "Int"
  },

  // world.GetEngineActor 的映射值
  "ActorInfo": {
    "dimensionId": "Int",
    "identifier": "Str"
  },

  // entity.GetAllModifiers 的元素
  "EntityModifier": {
    "modifierId": "Str",
    "amount": "Float",
    "operation": "Int",
    "operand": "Int"
  },

  // player.GetPlayerRespawnPos 返回值
  "RespawnInfo": {
    "dimensionId": "Int",
    "pos": "Pos"
  },

  // player.GetPlayerAbilities 返回值
  "PlayerAbilities": {
    "build": "Bool",
    "mine": "Bool",
    "doorsandswitches": "Bool",
    "opencontainers": "Bool",
    "attackplayers": "Bool",
    "attackmobs": "Bool",
    "op": "Bool",
    "teleport": "Bool"
  },

  // block.GetCommandBlock 返回值
  "CommandBlockInfo": {
    "cmd": "Str",
    "name": "Str",
    "mode": "Int",
    "isConditional": "Int",
    "redstoneMode": "Int"
  },

  // block.GetSignTextStyle 返回值
  "SignTextStyle": {
    "color": "RGBA",
    "lighting": "Bool"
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
| `BroadcastEvent` | 在本地服务端广播事件。事件数据必须是句柄。 | `general.BroadcastEvent(eventName: Str, eventData: Ptr[Map]) -> Bool` |
| `BroadcastToAllClient` | 广播事件到所有客户端。事件数据必须是句柄。 | `general.BroadcastToAllClient(eventName: Str, eventData: Ptr[Map]) -> Bool` |
| `GetEngineNamespace` | 获取引擎命名空间。 | `general.GetEngineNamespace() -> Ptr[Str]` |
| `GetEngineSystemName` | 获取引擎系统名称。 | `general.GetEngineSystemName() -> Ptr[Str]` |
| `GetHostPlayerId` | 获取主机玩家ID（房主或服主）。 | `general.GetHostPlayerId() -> Ptr[Str]` |
| `GetMinecraftVersion` | 获取游戏版本。 | `general.GetMinecraftVersion() -> Ptr[Str]` |
| `GetPlatform` | 获取运行平台。 | `general.GetPlatform() -> Ptr[Int]` |
| `GetServerTickTime` | 获取服务端引擎上一帧的帧消耗时间（毫秒）。 | `general.GetServerTickTime() -> Ptr[Float]` |
| `NotifyToClient` | 发送事件到指定客户端。事件数据必须是句柄。 | `general.NotifyToClient(playerId: Str, eventName: Str, eventData: Ptr[Map]) -> Bool` |
| `NotifyToMultiClients` | 发送事件到多个客户端。玩家ID列表必须是句柄，事件数据也须是句柄。 | `general.NotifyToMultiClients(playerIdList: Ptr[Slice[Str]], eventName: Str, eventData: Ptr[Map]) -> Bool` |

> 注：本模块内所有事件相关的api均完全不可用。
---

<a id="world"></a>

## world

| 函数 | 描述 | 签名 |
|---|---|---|
| `CanSee` | 检查一个实体是否能看见另一个实体。 | `world.CanSee(fromId: Str, targetId: Str, viewRange: Float = 8.0, onlySolid: Bool = True, angleX: Float = 180.0, angleY: Float = 180.0) -> Ptr[Bool]` |
| `CheckBlockToPos` | 检查两点间方块碰撞。返回 -1 获取失败 / 0 无方块 / 1 有方块。 | `world.CheckBlockToPos(fromPos: Ptr[Pos], toPos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[Int]` |
| `CheckChunkState` | 检查指定区块的加载状态。 | `world.CheckChunkState(dimension: Int, pos: Ptr[Pos]) -> Ptr[Bool]` |
| `CreateEngineEntityByTypeStr` | 按 identifier 创建实体。成功返回实体 ID 句柄，失败返回 None。 | `world.CreateEngineEntityByTypeStr(engineTypeStr: Str, pos: Ptr[Pos], rot: Ptr[Rot], dimensionId: Int, isNpc: Bool = False, isGlobal: Bool = False) -> Ptr[Str]` |
| `CreateEntityAOI` | 注册感应区域，实体进入/离开时触发指定 customfunction 回调。 | `world.CreateEntityAOI(dimension: Int, name: Str, aabb: Ptr[AABB], funcName: Str) -> Ptr[Bool]` |
| `CreateExperienceOrb` | 创建经验球实体。 | `world.CreateExperienceOrb(entityId: Str, exp: Int, position: Ptr[Pos], isSpecial: Bool) -> Ptr[Bool]` |
| `CreateExplosion` | 生成爆炸。 | `world.CreateExplosion(pos: Ptr[Pos], radius: Int, fire: Bool, breaks: Bool, sourceId: Str, playerId: Str) -> Ptr[Bool]` |
| `CreateProjectileEntity` | 创建并发射抛射物；失败返回指向 `'-1'` 的句柄。 | `world.CreateProjectileEntity(spawnerId: Str, entityIdentifier: Str, param: Ptr[ProjectileParam]) -> Ptr[Str]` |
| `DeleteEntityAOI` | 删除通过 CreateEntityAOI 注册的感应区域。 | `world.DeleteEntityAOI(dimension: Int, name: Str) -> Ptr[Bool]` |
| `DestroyEntity` | 销毁指定实体。 | `world.DestroyEntity(entityId: Str) -> Ptr[Bool]` |
| `GetAllAreaKeys` | 获取所有常加载区域键列表。 | `world.GetAllAreaKeys() -> Ptr[Slice[Str]]` |
| `GetBiomeInfo` | 获取生物群系信息，参数为生物群系名称。 | `world.GetBiomeInfo(biomeName: Str) -> Ptr[BiomeInfo]` |
| `GetBiomeName` | 获取指定位置的生物群系名称。 | `world.GetBiomeName(pos: Ptr[Pos], dimId: Int = -1) -> Ptr[Str]` |
| `GetBlockClip` | 获取方块准心/弹射物命中检测用的 clip AABB。返回单盒或多盒结构。 | `world.GetBlockClip(pos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[Map]` |
| `GetBlockCollision` | 获取方块碰撞箱的 AABB（调用时快照）。返回 Map，可能为单盒或多盒结构。 | `world.GetBlockCollision(pos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[Map]` |
| `GetBlockLightLevel` | 获取指定方块位置的光照等级。 | `world.GetBlockLightLevel(pos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[Int]` |
| `GetBlockNew` | 获取指定位置的方块对象。 | `world.GetBlockNew(pos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[BlockDict]` |
| `GetChunkEntites` | 获取指定区块内的所有实体ID列表。 | `world.GetChunkEntites(dimension: Int, pos: Ptr[Pos]) -> Ptr[Slice[Str]]` |
| `GetChunkMaxPos` | 获取某区块最大点的坐标。失败返回 None 句柄。 | `world.GetChunkMaxPos(chunkPos: Ptr[ChunkPos]) -> Ptr[Pos]` |
| `GetChunkMinPos` | 获取某区块最小点的坐标。失败返回 None 句柄。 | `world.GetChunkMinPos(chunkPos: Ptr[ChunkPos]) -> Ptr[Pos]` |
| `GetChunkMobNum` | 获取指定区块内的怪物数量。 | `world.GetChunkMobNum(dimension: Int, chunkPos: Ptr[ChunkPos]) -> Ptr[Int]` |
| `GetDroppedItem` | 获取掉落物实体的物品数据。 | `world.GetDroppedItem(itemEntityId: Str, getUserData: Bool = False) -> Ptr[ItemDict]` |
| `GetEngineActor` | 获取当前维度已加载的所有实体（不包含玩家）。 | `world.GetEngineActor() -> Ptr[Map[Str, ActorInfo]]` |
| `GetEntitiesAround` | 获取指定实体周围的实体列表（可带过滤器）。 | `world.GetEntitiesAround(entityId: Str, radius: Int, filters: Ptr[Map]) -> Ptr[Slice[Str]]` |
| `GetEntitiesAroundByType` | 获取指定实体周围指定类型的实体列表。 | `world.GetEntitiesAroundByType(entityId: Str, radius: Int, entityType: Int) -> Ptr[Slice[Str]]` |
| `GetEntitiesInSquareArea` | 获取两点包围盒内的所有实体。HPL 已省略引擎废弃首参 `entityId`。 | `world.GetEntitiesInSquareArea(startPos: Ptr[Pos], endPos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[Slice[Str]]` |
| `getEntitiesOrBlockFromRay` | 从指定位置发出射线，返回按距离排序的命中信息列表。 | `world.getEntitiesOrBlockFromRay(dimensionId: Int, pos: Ptr[Pos], rot: Ptr[Vec3], distance: Int = 16, isThrough: Bool = False, filterType: Int = 1) -> Ptr[Slice[Map[Str, Any]]]` |
| `GetEntityLimit` | 获取当前实体数量上限。 | `world.GetEntityLimit() -> Ptr[Int]` |
| `GetLevelGravity` | 获取世界重力值。 | `world.GetLevelGravity() -> Ptr[Float]` |
| `GetLevelId` | 获取当前世界ID。 | `world.GetLevelId() -> Ptr[Str]` |
| `GetLiquidBlock` | 获取液体方块信息（方块信息字典）。 | `world.GetLiquidBlock(pos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[BlockDict]` |
| `GetLoadedChunks` | 获取维度内已加载区块的 (x, z) 坐标；维度不存在返回 None。 | `world.GetLoadedChunks(dimension: Int) -> Ptr[Slice[ChunkPos]]` |
| `GetPistonMaxInteractionCount` | 获取活塞最大推动方块数量。 | `world.GetPistonMaxInteractionCount() -> Ptr[Int]` |
| `GetPlayerList` | 获取当前所有玩家的ID列表。 | `world.GetPlayerList() -> Ptr[Slice[Str]]` |
| `GetSpawnPosition` | 获取世界出生点坐标。 | `world.GetSpawnPosition() -> Ptr[Pos]` |
| `GetStructureSize` | 获取指定结构的尺寸。 | `world.GetStructureSize(structureName: Str) -> Ptr[Tuple[Int, Int, Int]]` |
| `GetTopBlockHeight` | 获取方块列最高非空气方块的高度；无方块返回 -1，区块未加载返回 None。 | `world.GetTopBlockHeight(pos: Ptr[Tuple[Int, Int]], dimension: Int = 0) -> Ptr[Int]` |
| `IsChunkGenerated` | 检查指定区块是否已生成。 | `world.IsChunkGenerated(dimensionId: Int, chunkPos: Ptr[ChunkPos]) -> Ptr[Bool]` |
| `IsEntityAlive` | 判断实体是否存在或加载。 | `world.IsEntityAlive(entityId: Str) -> Ptr[Bool]` |
| `IsRaining` | 检查当前是否下雨。 | `world.IsRaining() -> Ptr[Bool]` |
| `IsSlimeChunk` | 检查指定区块是否为史莱姆区块。 | `world.IsSlimeChunk(dimensionId: Int, chunkPos: Ptr[ChunkPos]) -> Ptr[Bool]` |
| `IsThunder` | 检查当前是否打雷。 | `world.IsThunder() -> Ptr[Bool]` |
| `KillEntity` | 杀死指定实体。 | `world.KillEntity(entityId: Str) -> Ptr[Bool]` |
| `LocateNeteaseFeatureRule` | 定位最近的网易自定义特征规则分布坐标。定位失败返回 None 句柄。 | `world.LocateNeteaseFeatureRule(ruleName: Str, dimensionId: Int, pos: Ptr[Pos], mustBeInNewChunk: Bool = False) -> Ptr[Pos]` |
| `LocateStructureFeature` | 定位最近的结构，返回其 (x, z) 浮点坐标；失败返回 None。 | `world.LocateStructureFeature(featureType: Int, dimensionId: Int, pos: Ptr[Pos], useNewChunksOnly: Bool = False) -> Ptr[Tuple[Float, Float]]` |
| `MayPlace` | 检查是否可以在指定位置放置方块。 | `world.MayPlace(identifier: Str, blockPos: Ptr[Pos], facing: Int, dimensionId: Int = 0) -> Ptr[Bool]` |
| `MayPlaceOn` | 检查是否可以在指定方块上放置另一个方块。 | `world.MayPlaceOn(playerId: Str, identifier: Str, auxValue: Int, blockPos: Ptr[Pos], facing: Int) -> Ptr[Bool]` |
| `MirrorDimension` | 复制原维度地形到目标维度。 | `world.MirrorDimension(fromId: Int, toId: Int) -> Ptr[Bool]` |
| `PlaceFeature` | 在指定位置放置一个地物。 | `world.PlaceFeature(featureName: Str, dimensionId: Int, pos: Ptr[Pos]) -> Ptr[Bool]` |
| `PlaceNeteaseLargeFeature` | 放置网易版大型结构特征。 | `world.PlaceNeteaseLargeFeature(poolName: Str, dimensionId: Int, pos: Ptr[Pos], rotation: Int, maxDepth: Int) -> Ptr[Bool]` |
| `RegisterBlockPatterns` | 注册特殊方块组合。 | `world.RegisterBlockPatterns(pattern: Ptr[Slice], defines: Ptr[Map], resultActorName: Str) -> Ptr[Bool]` |
| `SetBiomeByPos` | 设置某一位置所属的生物群系信息。 | `world.SetBiomeByPos(pos: Ptr[Pos], biomeName: Str, dimId: Int) -> Ptr[Bool]` |
| `SetBiomeByPosList` | 批量设置多个位置的生物群系信息。 | `world.SetBiomeByPosList(posList: Ptr[Slice[Pos]], biomeName: Str, dimId: Int) -> Ptr[SetBiomeResult]` |
| `SetBiomeByVolume` | 设置长方体空间所属的生物群系信息。 | `world.SetBiomeByVolume(minPos: Ptr[Pos], maxPos: Ptr[Pos], biomeName: Str, dimId: Int) -> Ptr[Bool]` |
| `SetBiomeInfo` | 设置群系天气相关参数。 | `world.SetBiomeInfo(biomeName: Str, snowAccumulation: Ptr[Tuple], temperature: Float, downfall: Float, isRain: Bool) -> Ptr[Bool]` |
| `SetCommand` | 执行一条命令（非设置命令方块）。 | `world.SetCommand(cmdStr: Str, entityId: Str, showOutput: Bool = False) -> Ptr[Bool]` |
| `SetEntityLimit` | 设置实体数量上限。 | `world.SetEntityLimit(num: Int) -> Ptr[Bool]` |
| `SetHurtCD` | 设置实体受伤冷却时间。 | `world.SetHurtCD(cdTime: Int) -> Ptr[Bool]` |
| `SetLevelGravity` | 设置世界重力值。 | `world.SetLevelGravity(data: Float) -> Ptr[Bool]` |
| `SetMergeSpawnItemRadius` | 设置掉落物合并半径。 | `world.SetMergeSpawnItemRadius(radius: Float) -> Ptr[Bool]` |
| `SetPistonMaxInteractionCount` | 设置活塞最大推动方块数量。 | `world.SetPistonMaxInteractionCount(value: Int) -> Ptr[Bool]` |
| `SpawnResources` | 产生方块随机掉落（不适用于实体方块）。 | `world.SpawnResources(identifier: Str, pos: Ptr[Pos], aux: Int, probability: Float = 1.0, bonusLootLevel: Int = 0, dimensionId: Int = -1, allowRandomness: Bool = True, spawnOrb: Bool = False) -> Ptr[Bool]` |
| `SpawnResourcesSilkTouched` | 模拟方块精准采集掉落。 | `world.SpawnResourcesSilkTouched(identifier: Str, pos: Ptr[Pos], aux: Int, dimensionId: Int = -1) -> Ptr[Bool]` |

---

<a id="entity"></a>

## entity

> `entity.SetMobKnockback` / `SetPersistence` 返回直接 `Bool`；其余 `Set*` 返回 `Ptr[Bool]`。

| 函数 | 描述 | 签名 |
|---|---|---|
| `AddEffectToEntity` | 为实体添加状态效果；持续时间 ≤ 0 不生效。 | `entity.AddEffectToEntity(entityId: Str, effectName: Str, duration: Int, amplifier: Int, showParticles: Bool) -> Ptr[Bool]` |
| `AddEntityTag` | 为实体添加标签。 | `entity.AddEntityTag(entityId: Str, tag: Str) -> Ptr[Bool]` |
| `AddModifier` | 为实体添加属性修饰符。 | `entity.AddModifier(entityId: Str, attrType: Int, modifierId: Str, amount: Float, operation: Int, operand: Int) -> Ptr[Bool]` |
| `ChangeEntityDimension` | 将实体传送到指定维度。 | `entity.ChangeEntityDimension(entityId: Str, dimensionId: Int, pos: Ptr[Pos]) -> Ptr[Bool]` |
| `CleanExtraData` | 清除实体的自定义数据（指定键）。 | `entity.CleanExtraData(entityId: Str, key: Str) -> Ptr[Bool]` |
| `EntityHasTag` | 检查实体是否有指定标签。 | `entity.EntityHasTag(entityId: Str, tag: Str) -> Ptr[Bool]` |
| `GetAllComponentsName` | 获取实体所有组件的名称列表。返回列表（字符串列表）。 | `entity.GetAllComponentsName(entityId: Str) -> Ptr[Slice[Str]]` |
| `GetAllEffects` | 获取实体所有状态效果（效果信息字典列表）。无状态效果返回 None 句柄。 | `entity.GetAllEffects(entityId: Str) -> Ptr[Slice[Map[Str, Any]]]` |
| `GetAllModifiers` | 获取实体目前已有的所有属性修饰符。无修饰符返回空切片句柄。 | `entity.GetAllModifiers(entityId: Str, attrType: Int) -> Ptr[Slice[EntityModifier]]` |
| `GetAttackTarget` | 获取实体的攻击目标ID。 | `entity.GetAttackTarget(entityId: Str) -> Ptr[Str]` |
| `GetAttrMaxValue` | 获取实体属性的最大值。 | `entity.GetAttrMaxValue(entityId: Str, attrType: Int) -> Ptr[Float]` |
| `GetAttrValue` | 获取实体属性的当前值。 | `entity.GetAttrValue(entityId: Str, attrType: Int) -> Ptr[Float]` |
| `GetAuxValue` | 获取实体的附加值（如羊的颜色）。 | `entity.GetAuxValue(entityId: Str) -> Ptr[Int]` |
| `GetBlockControlAi` | 获取实体是否被阻挡AI控制。 | `entity.GetBlockControlAi(entityId: Str) -> Ptr[Bool]` |
| `GetComponents` | 获取指定实体当前生效的组件（映射，键为组件名，具体结构以引擎返回为准）。 | `entity.GetComponents(entityId: Str) -> Ptr[Map]` |
| `GetCurrentAirSupply` | 获取实体当前氧气值。 | `entity.GetCurrentAirSupply(entityId: Str) -> Ptr[Int]` |
| `GetDeathTime` | 获取实体死亡时间（tick）。 | `entity.GetDeathTime(entityId: Str) -> Ptr[Int]` |
| `GetEngineType` | 获取实体的引擎类型 ID。返回整数（EntityType 枚举）。 | `entity.GetEngineType(entityId: Str) -> Ptr[Int]` |
| `GetEngineTypeStr` | 获取实体的引擎类型名称。无效实体（如 `'-1'`）返回 None 句柄。 | `entity.GetEngineTypeStr(entityId: Str) -> Ptr[Str]` |
| `GetEntitiesBySelector` | 按目标选择器获取实体列表；不需要参考实体时 `entityId` 可传 `'-1'`。 | `entity.GetEntitiesBySelector(entityId: Str, command: Str) -> Ptr[Slice[Str]]` |
| `GetEntityDamage` | 获取实体攻击伤害值。 | `entity.GetEntityDamage(entityId: Str, targetEntityId: Str) -> Ptr[Float]` |
| `GetEntityDefinitions` | 获取实体的命名空间ID及其当前和之前的定义组件群。 | `entity.GetEntityDefinitions(entityId: Str) -> Ptr[Slice[Str]]` |
| `GetEntityDimensionId` | 获取实体所在维度 ID。返回整数（0 主世界/1 下界/2 末地/自定义维度）。 | `entity.GetEntityDimensionId(entityId: Str) -> Ptr[Int]` |
| `GetEntityFallDistance` | 获取实体当前下落距离。 | `entity.GetEntityFallDistance(entityId: Str) -> Ptr[Float]` |
| `GetEntityItem` | 获取实体指定槽位的物品；无物品返回 None。槽位：0 背包/1 副手/2 主手/3 盔甲。 | `entity.GetEntityItem(entityId: Str, posType: Int, slotPos: Int, getUserData: Bool = False) -> Ptr[ItemDict]` |
| `GetEntityLinksTag` | 获取实体链接标签（相连接实体信息）。 | `entity.GetEntityLinksTag(entityId: Str) -> Ptr[Map]` |
| `GetEntityNBTTags` | 获取实体的 NBT 标签数据。返回映射（失败返回 None 句柄）。 | `entity.GetEntityNBTTags(entityId: Str) -> Ptr[Map]` |
| `GetEntityOwner` | 获取实体的拥有者ID。 | `entity.GetEntityOwner(entityId: Str) -> Ptr[Str]` |
| `GetEntityTags` | 获取实体的所有标签列表。 | `entity.GetEntityTags(entityId: Str) -> Ptr[Slice[Str]]` |
| `GetEquItemEnchant` | 获取装备物品的附魔信息。元素为二元组（附魔类型, 等级）。 | `entity.GetEquItemEnchant(playerId: Str, slotPos: Int) -> Ptr[Slice[Tuple[Int, Int]]]` |
| `GetEquItemModEnchant` | 获取装备物品的模组附魔信息。元素为二元组（自定义附魔 id, 等级）。 | `entity.GetEquItemModEnchant(playerId: Str, slotPos: Int) -> Ptr[Slice[Tuple[Str, Int]]]` |
| `GetExtraData` | 获取实体的自定义数据（指定键）。返回该键对应的值（类型不定）。 | `entity.GetExtraData(entityId: Str, key: Str) -> Ptr` |
| `GetFootPos` | 获取实体脚部位置坐标。 | `entity.GetFootPos(entityId: Str) -> Ptr[Pos]` |
| `GetGravity` | 获取实体重力值。 | `entity.GetGravity(entityId: Str) -> Ptr[Float]` |
| `GetJumpPower` | 获取实体的跳跃力。 | `entity.GetJumpPower(entityId: Str) -> Ptr[Float]` |
| `GetLeashHolder` | 获取拴绳的主人实体ID。 | `entity.GetLeashHolder(entityId: Str) -> Ptr[Str]` |
| `GetLoadActors` | 获取已注册的实体标识符列表（原版共124个）。 | `entity.GetLoadActors() -> Ptr[Slice[Str]]` |
| `GetMarkVariant` | 获取实体标记变体。 | `entity.GetMarkVariant(entityId: Str) -> Ptr[Int]` |
| `GetMaxAirSupply` | 获取实体最大氧气值。 | `entity.GetMaxAirSupply(entityId: Str) -> Ptr[Int]` |
| `GetMobColor` | 获取生物颜色。 | `entity.GetMobColor(entityId: Str) -> Ptr[Int]` |
| `GetMobStrength` | 获取生物当前力量值。返回整数（1~5）。 | `entity.GetMobStrength(entityId: Str) -> Ptr[Int]` |
| `GetMobStrengthMax` | 获取生物最大力量值。 | `entity.GetMobStrengthMax(entityId: Str) -> Ptr[Int]` |
| `GetMotion` | 获取实体的运动向量。 | `entity.GetMotion(entityId: Str) -> Ptr[Vec3]` |
| `GetName` | 获取实体自定义名称。 | `entity.GetName(entityId: Str) -> Ptr[Str]` |
| `GetOrbExperience` | 获取经验球的经验值。 | `entity.GetOrbExperience(entityId: Str) -> Ptr[Int]` |
| `GetOwnerId` | 获取驯服实体的主人ID。 | `entity.GetOwnerId(entityId: Str) -> Ptr[Str]` |
| `GetPos` | 获取实体位置坐标（玩家为眼睛高度）。 | `entity.GetPos(entityId: Str) -> Ptr[Pos]` |
| `GetRot` | 获取实体旋转角度（俯仰，偏航）。 | `entity.GetRot(entityId: Str) -> Ptr[Rot]` |
| `GetSize` | 获取实体尺寸（宽度，高度）。 | `entity.GetSize(entityId: Str) -> Ptr[Size]` |
| `GetSourceEntityId` | 获取抛射物的发射者实体ID。 | `entity.GetSourceEntityId(entityId: Str) -> Ptr[Str]` |
| `GetStepHeight` | 获取实体的步高。 | `entity.GetStepHeight(entityId: Str) -> Ptr[Float]` |
| `GetTradeLevel` | 获取村民交易等级。返回整数（失败时为 -1）。 | `entity.GetTradeLevel(entityId: Str) -> Ptr[Int]` |
| `GetTypeFamily` | 获取实体所属家族类型。返回列表（字符串列表，如 ['cow','mob']）。 | `entity.GetTypeFamily(entityId: Str) -> Ptr[Slice[Str]]` |
| `GetUnitBubbleAirSupply` | 获取单位气泡氧气值。 | `entity.GetUnitBubbleAirSupply() -> Ptr[Int]` |
| `GetVariant` | 获取实体变种ID。 | `entity.GetVariant(entityId: Str) -> Ptr[Int]` |
| `GetWholeExtraData` | 获取实体的全部自定义数据。 | `entity.GetWholeExtraData(entityId: Str) -> Ptr[Map]` |
| `HasChest` | 检查实体是否携带箱子。 | `entity.HasChest(entityId: Str) -> Ptr[Bool]` |
| `HasComponent` | 检查实体是否拥有指定组件。 | `entity.HasComponent(entityId: Str, attrType: Int) -> Ptr[Bool]` |
| `HasEffect` | 检查实体是否有指定效果。 | `entity.HasEffect(entityId: Str, effectName: Str) -> Ptr[Bool]` |
| `HasModifier` | 检查实体目前是否已有某个属性修饰符。 | `entity.HasModifier(entityId: Str, attrType: Int, modifierId: Str) -> Ptr[Bool]` |
| `HasSaddle` | 检查实体是否装备鞍。 | `entity.HasSaddle(entityId: Str) -> Ptr[Bool]` |
| `ImmuneDamage` | 设置实体是否免疫伤害（该属性存档）。 | `entity.ImmuneDamage(entityId: Str, immune: Bool) -> Ptr[Bool]` |
| `IsAngry` | 检查实体是否愤怒。 | `entity.IsAngry(entityId: Str) -> Ptr[Bool]` |
| `IsBaby` | 检查实体是否为幼年。 | `entity.IsBaby(entityId: Str) -> Ptr[Bool]` |
| `IsConsumingAirSupply` | 检查实体是否在消耗氧气。 | `entity.IsConsumingAirSupply(entityId: Str) -> Ptr[Bool]` |
| `IsEating` | 检查实体是否在进食。 | `entity.IsEating(entityId: Str) -> Ptr[Bool]` |
| `IsEntityOnFire` | 检查实体是否着火。 | `entity.IsEntityOnFire(entityId: Str) -> Ptr[Bool]` |
| `IsIllagerCaptain` | 检查实体是否为灾厄队长。 | `entity.IsIllagerCaptain(entityId: Str) -> Ptr[Bool]` |
| `IsLootDropped` | 检查实体死亡是否掉落物品。 | `entity.IsLootDropped(entityId: Str) -> Ptr[Bool]` |
| `IsNaturallySpawned` | 检查实体是否自然生成。 | `entity.IsNaturallySpawned(entityId: Str) -> Ptr[Bool]` |
| `IsOutOfControl` | 检查实体是否失控。 | `entity.IsOutOfControl(entityId: Str) -> Ptr[Bool]` |
| `IsPersistent` | 检查实体是否持久存在。 | `entity.IsPersistent(entityId: Str) -> Ptr[Bool]` |
| `IsPregnant` | 检查实体是否怀孕。 | `entity.IsPregnant(entityId: Str) -> Ptr[Bool]` |
| `IsRoaring` | 检查实体是否在咆哮。 | `entity.IsRoaring(entityId: Str) -> Ptr[Bool]` |
| `IsSheared` | 检查实体是否被剪毛。 | `entity.IsSheared(entityId: Str) -> Ptr[Bool]` |
| `IsSitting` | 检查实体是否坐下。 | `entity.IsSitting(entityId: Str) -> Ptr[Bool]` |
| `IsStunned` | 检查实体是否眩晕。 | `entity.IsStunned(entityId: Str) -> Ptr[Bool]` |
| `IsTamed` | 检查实体是否被驯服。 | `entity.IsTamed(entityId: Str) -> Ptr[Bool]` |
| `PromoteToIllagerCaptain` | 将实体提升为灾厄队长。 | `entity.PromoteToIllagerCaptain(entityId: Str) -> Ptr[Bool]` |
| `RemoveEffectFromEntity` | 移除实体的指定状态效果。 | `entity.RemoveEffectFromEntity(entityId: Str, effectName: Str) -> Ptr[Bool]` |
| `RemoveEntityTag` | 移除实体的指定标签。 | `entity.RemoveEntityTag(entityId: Str, tag: Str) -> Ptr[Bool]` |
| `RemoveModifier` | 移除实体的某个属性修饰符。 | `entity.RemoveModifier(entityId: Str, attrType: Int, modifierId: Str) -> Ptr[Bool]` |
| `ResetAttackTarget` | 重置攻击目标。 | `entity.ResetAttackTarget(entityId: Str) -> Ptr[Bool]` |
| `ResetMotion` | 重置运动向量。 | `entity.ResetMotion(entityId: Str) -> Ptr[Bool]` |
| `ResetStepHeight` | 重置步高为默认值。 | `entity.ResetStepHeight(entityId: Str) -> Ptr[Bool]` |
| `ResetToDefaultValue` | 将实体属性重置为默认值。 | `entity.ResetToDefaultValue(entityId: Str, attrType: Int) -> Ptr[Bool]` |
| `ResetToMaxValue` | 将实体属性重置为最大值。 | `entity.ResetToMaxValue(entityId: Str, attrType: Int) -> Ptr[Bool]` |
| `SaveExtraData` | 保存实体的自定义数据。 | `entity.SaveExtraData(entityId: Str) -> Ptr[Bool]` |
| `SetActorCollidable` | 设置实体是否可碰撞。 | `entity.SetActorCollidable(entityId: Str, isCollidable: Bool) -> Ptr[Bool]` |
| `SetActorPushable` | 设置实体是否可被推动。 | `entity.SetActorPushable(entityId: Str, isPushable: Bool) -> Ptr[Bool]` |
| `SetAngry` | 设置实体愤怒状态；`isAngry=True` 时必须提供 `targetId`。 | `entity.SetAngry(entityId: Str, isAngry: Bool, targetId: Str) -> Ptr[Bool]` |
| `SetAsAdult` | 将实体设为成年。 | `entity.SetAsAdult(entityId: Str) -> Ptr[Bool]` |
| `SetAttackTarget` | 设置攻击目标。 | `entity.SetAttackTarget(entityId: Str, targetId: Str) -> Ptr[Bool]` |
| `SetAttrMaxValue` | 设置实体属性最大值。 | `entity.SetAttrMaxValue(entityId: Str, attrType: Int, value: Float) -> Ptr[Bool]` |
| `SetAttrValue` | 设置实体属性当前值。 | `entity.SetAttrValue(entityId: Str, attrType: Int, value: Float, setDefault: Int = 1) -> Ptr[Bool]` |
| `SetBlockControlAi` | 设置是否屏蔽实体 AI；`freezeAnim` 仅在 `isBlock=False` 时生效。 | `entity.SetBlockControlAi(entityId: Str, isBlock: Bool, freezeAnim: Bool = False) -> Ptr[Bool]` |
| `SetChest` | 设置实体是否携带箱子。 | `entity.SetChest(entityId: Str, hasChest: Bool) -> Ptr[Bool]` |
| `SetCurrentAirSupply` | 设置实体当前氧气值。 | `entity.SetCurrentAirSupply(entityId: Str, data: Int) -> Ptr[Bool]` |
| `SetEntityLookAtPos` | 设置实体注视某个位置。 | `entity.SetEntityLookAtPos(entityId: Str, targetPos: Ptr[Pos], minTime: Float, maxTime: Float, reject: Bool) -> Ptr[Bool]` |
| `SetEntityOnFire` | 设置实体着火状态。**秒数 ≤ 0 = 灭火**。 | `entity.SetEntityOnFire(entityId: Str, seconds: Float, burnDamage: Int = 1) -> Ptr[Bool]` |
| `SetEntityOwner` | 设置实体的拥有者。 | `entity.SetEntityOwner(entityId: Str, targetId: Str) -> Ptr[Bool]` |
| `SetEntityTamed` | 设置实体驯服状态（需配合 entityEvent 组件使用，该驯服不含骑乘功能）。 | `entity.SetEntityTamed(entityId: Str, playerId: Str) -> Ptr[Bool]` |
| `SetExtraData` | 设置实体的自定义数据。`isPtr=False` 原样存储（标量或句柄整数）；`isPtr=True` 时 `value` 必须是句柄，解引用后存储对象本体。 | `entity.SetExtraData(entityId: Str, key: Str, value: DirtyRaw, isPtr: Bool = False, autoSave: Bool = True) -> Ptr[Bool]` |
| `SetFootPos` | 设置实体脚底所在的位置。床上时返回 False。 | `entity.SetFootPos(entityId: Str, footPos: Ptr[Pos]) -> Ptr[Bool]` |
| `SetGravity` | 设置实体重力；0 或 < -0.00002 会恢复世界重力，且不会清除已有下落速度。 | `entity.SetGravity(entityId: Str, gravity: Float) -> Ptr[Bool]` |
| `SetJumpPower` | 设置跳跃力。 | `entity.SetJumpPower(entityId: Str, jumpPower: Float) -> Ptr[Bool]` |
| `SetLeashHolder` | 设置拴绳主人。 | `entity.SetLeashHolder(entityId: Str, holderId: Str) -> Ptr[Bool]` |
| `SetLootDropped` | 设置死亡是否掉落物品。 | `entity.SetLootDropped(entityId: Str, isLootDropped: Bool) -> Ptr[Bool]` |
| `SetMarkVariant` | 设置实体标记变体。 | `entity.SetMarkVariant(entityId: Str, variantType: Int) -> Ptr[Bool]` |
| `SetMaxAirSupply` | 设置实体最大氧气值。 | `entity.SetMaxAirSupply(entityId: Str, data: Int) -> Ptr[Bool]` |
| `SetMobColor` | 设置生物颜色。 | `entity.SetMobColor(entityId: Str, colorType: Int) -> Ptr[Bool]` |
| `SetMobKnockback` | 设置击退初速度。⚠️ 恒返回 True，失败不可感知。 | `entity.SetMobKnockback(entityId: Str, xd: Float = 0.1, zd: Float = 0.1, power: Float = 1.0, height: Float = 1.0, heightCap: Float = 1.0) -> Bool` |
| `SetMobStrength` | 设置生物力量值。 | `entity.SetMobStrength(entityId: Str, strength: Float) -> Ptr[Bool]` |
| `SetMobStrengthMax` | 设置生物最大力量值。 | `entity.SetMobStrengthMax(entityId: Str, strength: Float) -> Ptr[Bool]` |
| `SetMotion` | 设置运动向量。 | `entity.SetMotion(entityId: Str, motion: Ptr[Vec3]) -> Ptr[Bool]` |
| `SetName` | 设置实体自定义名称。 | `entity.SetName(entityId: Str, name: Str) -> Ptr[Bool]` |
| `SetOrbExperience` | 设置经验球的经验值。 | `entity.SetOrbExperience(entityId: Str, exp: Int) -> Ptr[Bool]` |
| `SetOutOfControl` | 设置实体失控状态。 | `entity.SetOutOfControl(entityId: Str, isOutOfControl: Bool) -> Ptr[Bool]` |
| `SetPersistence` | 设置自然生成实体的持久化。⚠️ 恒返回 True，失败不可感知。 | `entity.SetPersistence(entityId: Str, isPersistent: Bool) -> Bool` |
| `SetPersistent` | 设置实体是否持久存在（不消失）。 | `entity.SetPersistent(entityId: Str, persistent: Bool) -> Ptr[Bool]` |
| `SetPos` | 设置实体位置。副作用：实体的运动向量被重置。 | `entity.SetPos(entityId: Str, pos: Ptr[Pos]) -> Ptr[Bool]` |
| `SetRecoverTotalAirSupplyTime` | 设置实体恢复全部氧气所需时间。 | `entity.SetRecoverTotalAirSupplyTime(entityId: Str, timeSec: Float) -> Ptr[Bool]` |
| `SetRot` | 设置实体旋转角度。 | `entity.SetRot(entityId: Str, rot: Ptr[Rot]) -> Ptr[Bool]` |
| `SetSheared` | 设置实体剪毛状态。 | `entity.SetSheared(entityId: Str, isSheared: Bool) -> Ptr[Bool]` |
| `SetSitting` | 设置实体坐下状态。 | `entity.SetSitting(entityId: Str, shouldSitDown: Bool) -> Ptr[Bool]` |
| `SetSize` | 设置实体尺寸。 | `entity.SetSize(entityId: Str, size: Ptr[Size]) -> Ptr[Bool]` |
| `SetStepHeight` | 设置步高。 | `entity.SetStepHeight(entityId: Str, stepHeight: Float) -> Ptr[Bool]` |
| `SetTradeLevel` | 设置村民交易等级。 | `entity.SetTradeLevel(entityId: Str, holderId: Int) -> Ptr[Bool]` |
| `SetVariant` | 设置实体变种。 | `entity.SetVariant(entityId: Str, variantType: Int) -> Ptr[Bool]` |
| `UpdateModifier` | 更新实体的某个属性修饰符。 | `entity.UpdateModifier(entityId: Str, attrType: Int, modifierId: Str, amount: Float, operation: Int, operand: Int) -> Ptr[Bool]` |

---

<a id="player"></a>

## player

| 函数 | 描述 | 签名 |
|---|---|---|
| `AddEnchantToInvItem` | 为背包物品添加附魔。 | `player.AddEnchantToInvItem(playerId: Str, slotPos: Int, enchantType: Int, level: Int) -> Ptr[Bool]` |
| `AddModEnchantToInvItem` | 为背包物品添加模组附魔。 | `player.AddModEnchantToInvItem(playerId: Str, slotPos: Int, modEnchantId: Str, level: Int) -> Ptr[Bool]` |
| `ChangePlayerDimension` | 将玩家传送到指定维度。 | `player.ChangePlayerDimension(playerId: Str, dimensionId: Int, pos: Ptr[Pos]) -> Ptr[Bool]` |
| `ChangePlayerFlyState` | 更改玩家飞行状态。 | `player.ChangePlayerFlyState(playerId: Str, isFly: Bool, enterFly: Bool = True) -> Ptr[Bool]` |
| `ChangePlayerItemTipsAndExtraId` | 修改玩家物品的提示文本和额外ID。 | `player.ChangePlayerItemTipsAndExtraId(playerId: Str, posType: Int, slotPos: Int, customTips: Str = '', extraId: Str = '') -> Ptr[Bool]` |
| `ChangeSelectSlot` | 改变玩家当前选中的快捷栏槽位。 | `player.ChangeSelectSlot(playerId: Str, slot: Int) -> Ptr[Bool]` |
| `GetInvItemEnchantData` | 获取背包物品的附魔数据。元素为二元组（附魔类型, 等级）。 | `player.GetInvItemEnchantData(playerId: Str, slotPos: Int) -> Ptr[Slice[Tuple[Int, Int]]]` |
| `GetInvItemModEnchantData` | 获取背包物品的模组附魔数据。元素为二元组（自定义附魔 id, 等级）。 | `player.GetInvItemModEnchantData(playerId: Str, slotPos: Int) -> Ptr[Slice[Tuple[Str, Int]]]` |
| `GetPlayerAbilities` | 获取玩家能力映射。 | `player.GetPlayerAbilities(playerId: Str) -> Ptr[PlayerAbilities]` |
| `GetPlayerExp` | 获取玩家当前等级内的经验进度；`isPercent=False` 时返回绝对值。 | `player.GetPlayerExp(playerId: Str, isPercent: Bool = True) -> Ptr[Float]` |
| `GetPlayerFishHookEntity` | 获取玩家当前钓鱼时鱼漂的实体 ID。未钓鱼返回 None 句柄。 | `player.GetPlayerFishHookEntity(playerId: Str) -> Ptr[Str]` |
| `GetPlayerFishItem` | 获取玩家正在钓鱼时使用的鱼竿物品信息。 | `player.GetPlayerFishItem(playerId: Str, getUserData: Bool = False) -> Ptr[ItemDict]` |
| `GetPlayerGameType` | 获取玩家的游戏模式。返回 GameType 枚举。 | `player.GetPlayerGameType(playerId: Str) -> Ptr[Int]` |
| `GetPlayerHunger` | 获取玩家饥饿值。 | `player.GetPlayerHunger(playerId: Str) -> Ptr[Float]` |
| `GetPlayerIsFishing` | 检查玩家是否正在钓鱼。 | `player.GetPlayerIsFishing(playerId: Str) -> Ptr[Bool]` |
| `GetPlayerItem` | 获取玩家背包中的物品。 | `player.GetPlayerItem(playerId: Str, posType: Int, slotPos: Int, getUserData: Bool = False) -> Ptr[ItemDict]` |
| `GetPlayerOperation` | 获取玩家权限等级。 | `player.GetPlayerOperation(playerId: Str) -> Ptr[Int]` |
| `GetPlayerRespawnPos` | 获取玩家重生点信息（映射：`dimensionId` 维度 + `pos` 坐标）。 | `player.GetPlayerRespawnPos(playerId: Str) -> Ptr[RespawnInfo]` |
| `GetPlayerTotalExp` | 获取玩家总经验值（等级）。 | `player.GetPlayerTotalExp(playerId: Str) -> Ptr[Int]` |
| `GetSelectSlotId` | 获取玩家当前选中的快捷栏槽位 ID。错误时返回 -1。 | `player.GetSelectSlotId(playerId: Str) -> Ptr[Int]` |
| `IsPlayerCanFly` | 检查玩家是否允许飞行。 | `player.IsPlayerCanFly(playerId: Str) -> Ptr[Bool]` |
| `IsPlayerFlying` | 检查玩家是否正在飞行。 | `player.IsPlayerFlying(playerId: Str) -> Ptr[Bool]` |
| `isSneaking` | 检查玩家是否潜行。 | `player.isSneaking(playerId: Str) -> Ptr[Bool]` |
| `isSwimming` | 检查玩家是否游泳。 | `player.isSwimming(playerId: Str) -> Ptr[Bool]` |
| `RemoveEnchantToInvItem` | 移除背包物品的附魔。 | `player.RemoveEnchantToInvItem(playerId: Str, slotPos: Int, enchantType: Int) -> Ptr[Bool]` |
| `RemoveModEnchantToInvItem` | 移除背包物品的模组附魔。 | `player.RemoveModEnchantToInvItem(playerId: Str, slotPos: Int, modEnchantId: Str) -> Ptr[Bool]` |
| `SetAttackMobsAbility` | 设置玩家攻击生物的权限。 | `player.SetAttackMobsAbility(playerId: Str, canAttack: Bool) -> Ptr[Bool]` |
| `SetAttackPlayersAbility` | 设置玩家攻击玩家的权限。 | `player.SetAttackPlayersAbility(playerId: Str, canAttack: Bool) -> Ptr[Bool]` |
| `SetBanPlayerFishing` | 设置禁止玩家钓鱼。 | `player.SetBanPlayerFishing(playerId: Str, isBan: Bool) -> Ptr[Bool]` |
| `SetBuildAbility` | 设置玩家建筑权限。 | `player.SetBuildAbility(playerId: Str, canBuild: Bool) -> Ptr[Bool]` |
| `SetInvItemExchange` | 交换背包中的两个物品。 | `player.SetInvItemExchange(playerId: Str, pos1: Int, pos2: Int) -> Ptr[Bool]` |
| `SetMineAbility` | 设置玩家挖掘权限。 | `player.SetMineAbility(playerId: Str, canMine: Bool) -> Ptr[Bool]` |
| `SetOpenContainersAbility` | 设置玩家打开容器权限。 | `player.SetOpenContainersAbility(playerId: Str, canOpen: Bool) -> Ptr[Bool]` |
| `SetOperateDoorsAndSwitchesAbility` | 设置玩家操作门和开关权限。 | `player.SetOperateDoorsAndSwitchesAbility(playerId: Str, canOperate: Bool) -> Ptr[Bool]` |
| `SetOperatorCommandAbility` | 设置玩家是否具有操作员命令权限。 | `player.SetOperatorCommandAbility(playerId: Str, canOperate: Bool) -> Ptr[Bool]` |
| `SetPermissionLevel` | 设置玩家权限等级。 | `player.SetPermissionLevel(playerId: Str, level: Int) -> Ptr[Bool]` |
| `SetPickUpArea` | 设置玩家物品拾取范围。 | `player.SetPickUpArea(playerId: Str, area: Ptr[Vec3]) -> Ptr[Bool]` |
| `SetPlayerAttackSpeedAmplifier` | 设置玩家攻击速度倍率。 | `player.SetPlayerAttackSpeedAmplifier(playerId: Str, amplifier: Float) -> Ptr[Bool]` |
| `SetPlayerGameType` | 设置玩家的游戏模式。 | `player.SetPlayerGameType(playerId: Str, gameType: Int) -> Ptr[Bool]` |
| `SetPlayerHunger` | 设置玩家饥饿值。 | `player.SetPlayerHunger(playerId: Str, value: Float) -> Ptr[Bool]` |
| `SetPlayerMotion` | 设置玩家运动向量。 | `player.SetPlayerMotion(playerId: Str, motion: Ptr[Vec3]) -> Ptr[Bool]` |
| `SetPlayerMute` | 设置玩家禁言状态。 | `player.SetPlayerMute(playerId: Str, isMute: Bool) -> Ptr[Bool]` |
| `SetPlayerPrefixAndSuffixName` | 设置玩家名字的前缀和后缀（带颜色）。 | `player.SetPlayerPrefixAndSuffixName(playerId: Str, prefix: Str, prefixColor: Str, suffix: Str, suffixColor: Str, nameColor: Str = '') -> Ptr[Bool]` |
| `SetPlayerRespawnPos` | 设置玩家重生点（固定维度为 0）。 | `player.SetPlayerRespawnPos(playerId: Str, pos: Ptr[Pos]) -> Ptr[Bool]` |
| `SetPlayerTotalExp` | 设置玩家总经验值（等级）。 | `player.SetPlayerTotalExp(playerId: Str, exp: Int) -> Ptr[Bool]` |
| `SetTeleportAbility` | 设置玩家传送权限。 | `player.SetTeleportAbility(playerId: Str, canTeleport: Bool) -> Ptr[Bool]` |

---

<a id="block"></a>

## block

| 函数 | 描述 | 签名 |
|---|---|---|
| `ExecuteCommandBlock` | 执行命令方块中的命令。 | `block.ExecuteCommandBlock(pos: Ptr[Pos], dimensionId: Int) -> Ptr[Bool]` |
| `GetBedColor` | 获取床的颜色。 | `block.GetBedColor(playerId: Str, pos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[Int]` |
| `GetBlockEntityData` | 获取方块实体的数据。 | `block.GetBlockEntityData(dimension: Int, pos: Ptr[Pos]) -> Ptr[Map]` |
| `GetBlockPoweredState` | 获取方块的充能状态。返回整数（0 未充能/1 弱充能/2 强充能）。 | `block.GetBlockPoweredState(pos: Ptr[Pos], dimensionId: Int) -> Ptr[Int]` |
| `GetBlockStates` | 获取方块状态映射；无状态返回空 Map。⚠️ `pos` 必须是浮点三元组，整数三元组返回 None。 | `block.GetBlockStates(pos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[Map[Str, Any]]` |
| `GetBlockTileEntityCustomData` | 获取方块实体指定键的自定义数据；类型不定，不存在返回 None。 | `block.GetBlockTileEntityCustomData(playerId: Str, pos: Ptr[Pos], key: Str, dimensionId: Int = -1) -> Ptr` |
| `GetBlockTileEntityWholeCustomData` | 获取方块实体的全部自定义数据。 | `block.GetBlockTileEntityWholeCustomData(playerId: Str, pos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[Map]` |
| `GetBrewingStandSlotItem` | 获取酿造台指定槽位的物品。 | `block.GetBrewingStandSlotItem(playerId: Str, slot: Int, pos: Ptr[Pos], dimensionId: Int) -> Ptr[ItemDict]` |
| `GetChestBoxSize` | 获取箱子的槽位总数（容量）。返回整数（容量大小，失败为 -1）。 | `block.GetChestBoxSize(pos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[Int]` |
| `GetChestPairedPosition` | 获取双联箱子的配对箱子坐标。无配对返回 None 句柄。 | `block.GetChestPairedPosition(playerId: Str, pos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[Pos]` |
| `GetCommandBlock` | 获取命令方块的信息。 | `block.GetCommandBlock(pos: Ptr[Pos], dimensionId: Int) -> Ptr[CommandBlockInfo]` |
| `GetContainerItem` | 获取容器指定槽位的物品。⚠️ `pos` 必须是整数三元组；传 Float 返回 None。 | `block.GetContainerItem(pos: Ptr[Pos], slotPos: Int, dimensionId: Int = -1, getUserData: Bool = False) -> Ptr[ItemDict]` |
| `GetContainerSize` | 获取容器的槽位总数。返回整数（容量大小，失败为 -1）。 | `block.GetContainerSize(pos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[Int]` |
| `GetEnderChestItem` | 获取末影箱指定槽位的物品（每个玩家独立）。 | `block.GetEnderChestItem(playerId: Str, slotPos: Int, getUserData: Bool = False) -> Ptr[ItemDict]` |
| `GetFrameItem` | 获取物品展示框中的物品。 | `block.GetFrameItem(pos: Ptr[Pos], dimensionId: Int) -> Ptr[ItemDict]` |
| `GetFrameRotation` | 获取物品展示框的旋转角度。失败返回 -1。 | `block.GetFrameRotation(pos: Ptr[Pos], dimensionId: Int) -> Ptr[Float]` |
| `GetInputSlotItem` | 获取工作台、熔炉等容器的输入槽物品。 | `block.GetInputSlotItem(pos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[ItemDict]` |
| `GetOutputSlotItem` | 获取熔炉、高炉等容器的输出槽物品。 | `block.GetOutputSlotItem(pos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[ItemDict]` |
| `GetSignBlockText` | 获取告示牌上的文字。 | `block.GetSignBlockText(pos: Ptr[Pos], dimensionId: Int = -1, side: Int = 0) -> Ptr[Str]` |
| `GetSignTextStyle` | 获取告示牌文字的样式（颜色、照明）。 | `block.GetSignTextStyle(pos: Ptr[Pos], dimensionId: Int, side: Int = 0) -> Ptr[SignTextStyle]` |
| `GetStrength` | 获取红石信号的强度。返回整数（0~15）。 | `block.GetStrength(pos: Ptr[Pos], dimensionId: Int = -1) -> Ptr[Int]` |
| `SetBedColor` | 设置床的颜色。 | `block.SetBedColor(playerId: Str, pos: Ptr[Pos], color: Int, dimensionId: Int = -1) -> Ptr[Bool]` |
| `SetChestBoxItemExchange` | 交换箱子中的两个物品。 | `block.SetChestBoxItemExchange(playerId: Str, pos: Ptr[Pos], slotPos1: Int, slotPos2: Int) -> Ptr[Bool]` |
| `SetCommandBlock` | 设置命令方块。 | `block.SetCommandBlock(pos: Ptr[Pos], dimensionId: Int, cmd: Str, name: Str, mode: Int, isConditional: Int, redstoneMode: Int) -> Ptr[Bool]` |
| `SetFrameRotation` | 设置物品展示框的旋转角度。 | `block.SetFrameRotation(pos: Ptr[Pos], dimensionId: Int, rot: Float) -> Ptr[Bool]` |
| `SetSignBlockText` | 设置告示牌文字。 | `block.SetSignBlockText(playerId: Str, pos: Ptr[Pos], text: Str, dimensionId: Int = -1, side: Int = 0) -> Ptr[Bool]` |
| `SetSignTextStyle` | 设置告示牌文字样式。⚠️ 当前运行时 color 未 deref：返回 False 且样式不变。 | `block.SetSignTextStyle(pos: Ptr[Pos], dimensionId: Int, color: Ptr[RGBA], lighting: Bool, side: Int = 0) -> Ptr[Bool]` |

> 注：block 模块多数接口的 `playerId` 是引擎废弃的组件归属参数，传 `-1` 即可；仅 `GetEnderChestItem` 的 `playerId` 有实际意义。
>
> 容器类接口按引擎签名要求 `Pos` 为整数三元组；`GetContainerItem` 已实测 Float 返回 None。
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
| `GetFishingLineColor` | 获取钓鱼线的颜色。 | `item.GetFishingLineColor(playerId: Str, itemName: Str) -> Ptr[Tuple[Float, Float, Float]]` |
| `GetFishingLineMax` | 获取钓鱼线的最大长度。 | `item.GetFishingLineMax(playerId: Str, itemName: Str) -> Ptr[Float]` |
| `GetItemDurability` | 获取物品的当前耐久度。 | `item.GetItemDurability(playerId: Str, posType: Int, slotPos: Int) -> Ptr[Int]` |
| `GetItemInfoByBlockName` | 通过方块名称获取对应的物品信息（物品信息字典）。 | `item.GetItemInfoByBlockName(blockName: Str, auxValue: Int = 0, isLegacy: Bool = True) -> Ptr[ItemDict]` |
| `GetItemMaxDurability` | 获取物品的最大耐久度。 | `item.GetItemMaxDurability(playerId: Str, posType: Int, slotPos: Int, isUserData: Bool) -> Ptr[Int]` |
| `SetFishingLineColor` | 设置钓鱼线的颜色。 | `item.SetFishingLineColor(playerId: Str, itemName: Str, color: Ptr[Tuple[Float, Float, Float]]) -> Ptr[Bool]` |
| `SetFishingLineMax` | 设置钓鱼线的最大长度。 | `item.SetFishingLineMax(playerId: Str, itemName: Str, maxLength: Float) -> Ptr[Bool]` |
| `SetItemDurability` | 设置物品的耐久度。 | `item.SetItemDurability(playerId: Str, posType: Int, slotPos: Int, durability: Int) -> Ptr[Bool]` |

---
