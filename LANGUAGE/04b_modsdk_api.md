# 04b — ModSDK API

> ModSDK API 签名表，ModSDK 组件的封装（不是原生 API），签名表即穷举。接口描述以 ModSDK 官方信息为准，失败时返回按描述列说明。用于实现业务逻辑。

---

## ModSDK API 模块

| 模块 | 说明 |
|------|------|
| `block` | 方块与容器操作 |
| `entity` | 实体操作 |
| `general` | 通用引擎接口 |
| `item` | 物品操作 |
| `player` | 玩家操作 |
| `world` | 世界与实体管理 |

---

## general

> 注：由于模组缺陷，事件发送接口不可用。

| 函数 | 描述 | 签名 |
|---|---|---|
| `BroadcastEvent` | 在本地服务端广播事件。事件数据必须是句柄。（不可用） | `general.BroadcastEvent(eventName: Str, eventData: Ptr[Map]) -> Bool` |
| `BroadcastToAllClient` | 广播事件到所有客户端。事件数据必须是句柄。（不可用） | `general.BroadcastToAllClient(eventName: Str, eventData: Ptr[Map]) -> Bool` |
| `NotifyToClient` | 发送事件到指定客户端。事件数据必须是句柄。（不可用） | `general.NotifyToClient(playerId: Str, eventName: Str, eventData: Ptr[Map]) -> Bool` |
| `NotifyToMultiClients` | 发送事件到多个客户端。玩家ID列表必须是句柄，事件数据也须是句柄。（不可用） | `general.NotifyToMultiClients(playerIdList: Ptr[Slice[Str]], eventName: Str, eventData: Ptr[Map]) -> Bool` |
| `GetMinecraftVersion` | 获取游戏版本。 | `general.GetMinecraftVersion() -> Ptr[Str]` |
| `GetPlatform` | 获取运行平台码；Windows 下为 `0`。 | `general.GetPlatform() -> Ptr[Int]` |
| `GetEngineNamespace` | 获取引擎命名空间。 | `general.GetEngineNamespace() -> Ptr[Str]` |
| `GetEngineSystemName` | 获取引擎系统名称。 | `general.GetEngineSystemName() -> Ptr[Str]` |
| `GetHostPlayerId` | 获取房主的实体 ID；房主未加入时返回指向 `None` 的句柄。 | `general.GetHostPlayerId() -> Ptr[Str]` |
| `GetServerTickTime` | 获取服务端引擎上一 tick 的耗时（毫秒）。 | `general.GetServerTickTime() -> Ptr[Float]` |

---

## world

| 函数 | 描述 | 签名 |
|---|---|---|
| `GetLevelId` | 获取当前世界ID。 | `world.GetLevelId() -> Ptr[Str]` |
| `GetSpawnPosition` | 获取世界出生点，返回 x, y, z 坐标。 | `world.GetSpawnPosition() -> Ptr[Tuple[Int, Int, Int]]` |
| `GetLevelGravity` | 获取世界重力值。 | `world.GetLevelGravity() -> Ptr[Float]` |
| `SetLevelGravity` | 设置世界重力值。 | `world.SetLevelGravity(data: Float) -> Ptr[Bool]` |
| `IsRaining` | 检查当前是否下雨。 | `world.IsRaining() -> Ptr[Bool]` |
| `IsThunder` | 检查当前是否打雷。 | `world.IsThunder() -> Ptr[Bool]` |
| `GetEntityLimit` | 获取当前实体数量上限。 | `world.GetEntityLimit() -> Ptr[Int]` |
| `SetEntityLimit` | 设置实体数量上限。 | `world.SetEntityLimit(num: Int) -> Ptr[Bool]` |
| `SetHurtCD` | 设置实体受伤冷却时间。 | `world.SetHurtCD(cdTime: Int) -> Ptr[Bool]` |
| `SetMergeSpawnItemRadius` | 设置掉落物合并半径。 | `world.SetMergeSpawnItemRadius(radius: Float) -> Ptr[Bool]` |
| `GetPistonMaxInteractionCount` | 获取活塞最大推动方块数量。 | `world.GetPistonMaxInteractionCount() -> Ptr[Int]` |
| `SetPistonMaxInteractionCount` | 设置活塞最大推动方块数量。 | `world.SetPistonMaxInteractionCount(value: Int) -> Ptr[Bool]` |
| `GetAllAreaKeys` | 获取所有常加载区域键列表。 | `world.GetAllAreaKeys() -> Ptr[Slice[Str]]` |
| `CreateEngineEntityByTypeStr` | 按 identifier 创建实体；成功时返回实体 ID；失败时返回指向 `None` 的句柄。 | `world.CreateEngineEntityByTypeStr(entityIdentifier: Str, pos: Ptr[Tuple], rot: Ptr[Tuple], dimensionId: Int, isNpc: Bool = False, isGlobal: Bool = False) -> Ptr[Str]` |
| `DestroyEntity` | 移除指定实体。 | `world.DestroyEntity(entityId: Str) -> Ptr[Bool]` |
| `KillEntity` | 杀死指定实体。 | `world.KillEntity(entityId: Str) -> Ptr[Bool]` |
| `IsEntityAlive` | 判断玩家是否在线或实体是否存在且已加载。 | `world.IsEntityAlive(entityId: Str) -> Ptr[Bool]` |
| `GetEngineActor` | 获取所有维度中存在且已加载的所有实体（不包含玩家），返回全局实体信息字典。 | `world.GetEngineActor() -> Ptr[Map]` |
| `GetPlayerList` | 获取当前所有玩家的ID列表。 | `world.GetPlayerList() -> Ptr[Slice[Str]]` |
| `GetEntitiesAround` | 获取指定实体周围的实体，返回实体ID列表。不过滤时 `filters` 传指向 `None` 的句柄。 | `world.GetEntitiesAround(entityId: Str, radius: Int, filters: Ptr[Map] / Ptr[None]) -> Ptr[Slice[Str]]` |
| `GetEntitiesAroundByType` | 获取指定实体周围指定类型的实体列表。 | `world.GetEntitiesAroundByType(entityId: Str, radius: Int, EntityType: Int) -> Ptr[Slice[Str]]` |
| `GetEntitiesInSquareArea` | 获取两点包围盒内的所有实体。 | `world.GetEntitiesInSquareArea(startPos: Ptr[Tuple], endPos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Slice[Str]]` |
| `getEntitiesOrBlockFromRay` | 从指定位置沿 `direction` 方向发射射线，返回命中信息字典列表；未命中时返回指向 None 的句柄。 | `world.getEntitiesOrBlockFromRay(dimensionId: Int, pos: Ptr[Tuple], direction: Ptr[Tuple], distance: Int = 16, isThrough: Bool = False, RayFilterType: Int = 1) -> Ptr[Slice[Map]]` |
| `CanSee` | 检查一个实体是否能看见另一个实体。 | `world.CanSee(fromId: Str, targetId: Str, viewRange: Float = 8.0, onlySolid: Bool = True, angleX: Float = 180.0, angleY: Float = 180.0) -> Ptr[Bool]` |
| `CreateExplosion` | 生成爆炸。 | `world.CreateExplosion(pos: Ptr[Tuple], radius: Int, fire: Bool, breaks: Bool, sourceId: Str, playerId: Str) -> Ptr[Bool]` |
| `CreateExperienceOrb` | 创建经验球实体。 | `world.CreateExperienceOrb(entityId: Str, exp: Int, position: Ptr[Tuple], isSpecial: Bool) -> Ptr[Bool]` |
| `CreateProjectileEntity` | 创建并发射抛射物；失败时返回指向 `'-1'` 的句柄。`param` 可省略（按默认值 `None` 处理），也可显式传指向 `None` 的句柄。 | `world.CreateProjectileEntity(spawnerId: Str, entityIdentifier: Str, param: Ptr[Map] / Ptr[None] = None) -> Ptr[Str]` |
| `GetDroppedItem` | 获取掉落物实体的物品数据，返回物品信息字典。 | `world.GetDroppedItem(itemEntityId: Str, getUserData: Bool = False) -> Ptr[Map]` |
| `CheckChunkState` | 检查指定区块的加载状态。 | `world.CheckChunkState(dimension: Int, pos: Ptr[Tuple]) -> Ptr[Bool]` |
| `IsChunkGenerated` | 检查指定区块是否已生成。 | `world.IsChunkGenerated(dimensionId: Int, chunkPos: Ptr[Tuple]) -> Ptr[Bool]` |
| `GetLoadedChunks` | 获取维度内已加载区块的区块坐标列表；维度不存在返回指向 `None` 的句柄。 | `world.GetLoadedChunks(dimension: Int) -> Ptr[Slice[Tuple]]` |
| `GetChunkEntites` | 获取指定区块内的所有实体ID列表。 | `world.GetChunkEntites(dimension: Int, pos: Ptr[Tuple]) -> Ptr[Slice[Str]]` |
| `GetChunkMaxPos` | 获取某区块最大点，返回 x, y, z 坐标；失败时返回指向 `None` 的句柄。 | `world.GetChunkMaxPos(chunkPos: Ptr[Tuple]) -> Ptr[Tuple[Int, Int, Int]]` |
| `GetChunkMinPos` | 获取某区块最小点，返回 x, y, z 坐标；失败时返回指向 `None` 的句柄。 | `world.GetChunkMinPos(chunkPos: Ptr[Tuple]) -> Ptr[Tuple[Int, Int, Int]]` |
| `GetChunkMobNum` | 获取指定区块内的怪物数量。 | `world.GetChunkMobNum(dimension: Int, chunkPos: Ptr[Tuple]) -> Ptr[Int]` |
| `IsSlimeChunk` | 检查指定区块是否为史莱姆区块。 | `world.IsSlimeChunk(dimensionId: Int, chunkPos: Ptr[Tuple]) -> Ptr[Bool]` |
| `GetTopBlockHeight` | 获取方块列最高非空气方块的高度；无方块返回指向 `-1` 的句柄，区块未加载返回指向 `None` 的句柄。 | `world.GetTopBlockHeight(pos: Ptr[Tuple[Int, Int]], dimension: Int = 0) -> Ptr[Int]` |
| `GetBlockNew` | 获取指定位置的方块对象，返回方块信息字典；目标维度未加载过时返回指向 `None` 的句柄；已加载过的维度中，未加载或未生成的区块按 `minecraft:air` 返回。 | `world.GetBlockNew(pos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Map]` |
| `GetLiquidBlock` | 获取液体方块信息，返回方块信息字典。 | `world.GetLiquidBlock(pos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Map]` |
| `GetBlockLightLevel` | 获取指定方块位置的光照等级。 | `world.GetBlockLightLevel(pos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Int]` |
| `GetBlockClip` | 获取方块准心/弹射物命中检测用的裁剪包围盒，返回包围盒字典。 | `world.GetBlockClip(pos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Map]` |
| `GetBlockCollision` | 获取方块碰撞箱的轴对齐包围盒，返回包围盒字典；调用时快照。 | `world.GetBlockCollision(pos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Map]` |
| `CheckBlockToPos` | 检查两点间方块碰撞；返回 `-1`（获取失败）、`0`（无方块）、`1`（有方块）。 | `world.CheckBlockToPos(fromPos: Ptr[Tuple], toPos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Int]` |
| `MayPlace` | 检查是否可以在指定位置放置方块。 | `world.MayPlace(blockIdentifier: Str, blockPos: Ptr[Tuple], Facing: Int, dimensionId: Int = 0) -> Ptr[Bool]` |
| `MayPlaceOn` | 检查是否可以在指定方块上放置另一个方块。 | `world.MayPlaceOn(playerId: Str, blockIdentifier: Str, auxValue: Int, blockPos: Ptr[Tuple], Facing: Int) -> Ptr[Bool]` |
| `PlaceFeature` | 在指定位置放置一个地物。 | `world.PlaceFeature(featureIdentifier: Str, dimensionId: Int, pos: Ptr[Tuple]) -> Ptr[Bool]` |
| `PlaceNeteaseLargeFeature` | 放置网易版大型结构特征。 | `world.PlaceNeteaseLargeFeature(poolIdentifier: Str, dimensionId: Int, pos: Ptr[Tuple], rotation: Int, maxDepth: Int) -> Ptr[Bool]` |
| `SpawnResources` | 产生方块随机掉落（不适用于实体方块）。 | `world.SpawnResources(blockIdentifier: Str, pos: Ptr[Tuple], aux: Int, probability: Float = 1.0, bonusLootLevel: Int = 0, dimensionId: Int = -1, allowRandomness: Bool = True, spawnOrb: Bool = False) -> Ptr[Bool]` |
| `SpawnResourcesSilkTouched` | 模拟方块精准采集掉落。 | `world.SpawnResourcesSilkTouched(blockIdentifier: Str, pos: Ptr[Tuple], aux: Int, dimensionId: Int = -1) -> Ptr[Bool]` |
| `RegisterBlockPatterns` | 注册特殊方块组合（`pattern`、`defines` 的结构由引擎定义）。 | `world.RegisterBlockPatterns(pattern: Ptr[Slice], defines: Ptr[Map], resultActorIdentifier: Str) -> Ptr[Bool]` |
| `GetBiomeInfo` | 获取指定生物群系的气候参数，返回生物群系信息字典。 | `world.GetBiomeInfo(biomeIdentifier: Str) -> Ptr[Map]` |
| `GetBiomeName` | 获取指定位置的生物群系名称。 | `world.GetBiomeName(pos: Ptr[Tuple], dimId: Int = -1) -> Ptr[Str]` |
| `SetBiomeByPos` | 设置某一位置所属的生物群系信息。 | `world.SetBiomeByPos(pos: Ptr[Tuple], biomeIdentifier: Str, dimId: Int) -> Ptr[Bool]` |
| `SetBiomeByPosList` | 批量设置坐标列表中各位置的生物群系信息，返回生物群系设置结果字典。 | `world.SetBiomeByPosList(posList: Ptr[Slice[Tuple]], biomeIdentifier: Str, dimId: Int) -> Ptr[Map]` |
| `SetBiomeByVolume` | 设置长方体空间所属的生物群系信息。 | `world.SetBiomeByVolume(minPos: Ptr[Tuple], maxPos: Ptr[Tuple], biomeIdentifier: Str, dimId: Int) -> Ptr[Bool]` |
| `SetBiomeInfo` | 设置群系天气相关参数。 | `world.SetBiomeInfo(biomeIdentifier: Str, snowAccumulation: Ptr[Tuple], temperature: Float, downfall: Float, isRain: Bool) -> Ptr[Bool]` |
| `LocateStructureFeature` | 定位最近的结构，返回 x, z 坐标；失败时返回指向 `None` 的句柄。 | `world.LocateStructureFeature(StructureFeatureType: Int, dimensionId: Int, pos: Ptr[Tuple], useNewChunksOnly: Bool = False) -> Ptr[Tuple[Float, Float]]` |
| `LocateNeteaseFeatureRule` | 定位最近的网易自定义特征规则分布坐标，返回 x, y, z 坐标；失败时返回指向 `None` 的句柄。 | `world.LocateNeteaseFeatureRule(featureRuleIdentifier: Str, dimensionId: Int, pos: Ptr[Tuple], mustBeInNewChunk: Bool = False) -> Ptr[Tuple[Float, Float, Float]]` |
| `GetStructureSize` | 获取指定结构的尺寸，返回长、宽、高；失败时返回指向 `None` 的句柄。 | `world.GetStructureSize(structureIdentifier: Str) -> Ptr[Tuple[Int, Int, Int]]` |
| `MirrorDimension` | 复制原维度地形到目标维度。 | `world.MirrorDimension(fromId: Int, toId: Int) -> Ptr[Bool]` |
| `CreateEntityAOI` | 注册感应区域，实体进入/离开时触发指定 customfunction 回调。 | `world.CreateEntityAOI(dimension: Int, name: Str, aabb: Ptr[Tuple], funcName: Str) -> Ptr[Bool]` |
| `DeleteEntityAOI` | 删除通过 CreateEntityAOI 注册的感应区域。 | `world.DeleteEntityAOI(dimension: Int, name: Str) -> Ptr[Bool]` |
| `SetCommand` | 执行一条命令（非设置命令方块）；执行失败返回 False。 | `world.SetCommand(cmdStr: Str, entityId: Str, showOutput: Bool = False) -> Ptr[Bool]` |

---

## entity

| 函数 | 描述 | 签名 |
|---|---|---|
| `GetPos` | 获取实体位置，返回 x, y, z 坐标（玩家为眼睛高度）。 | `entity.GetPos(entityId: Str) -> Ptr[Tuple[Float, Float, Float]]` |
| `SetPos` | 设置实体位置。 | `entity.SetPos(entityId: Str, pos: Ptr[Tuple]) -> Ptr[Bool]` |
| `GetFootPos` | 获取实体脚部位置，返回 x, y, z 坐标。 | `entity.GetFootPos(entityId: Str) -> Ptr[Tuple[Float, Float, Float]]` |
| `SetFootPos` | 设置实体脚底所在的位置。床上时返回 False。 | `entity.SetFootPos(entityId: Str, footPos: Ptr[Tuple]) -> Ptr[Bool]` |
| `GetRot` | 获取实体旋转角度，返回 pitch, yaw。 | `entity.GetRot(entityId: Str) -> Ptr[Tuple[Float, Float]]` |
| `SetRot` | 设置实体旋转角度。 | `entity.SetRot(entityId: Str, rot: Ptr[Tuple]) -> Ptr[Bool]` |
| `SetEntityLookAtPos` | 设置实体注视某个位置。 | `entity.SetEntityLookAtPos(entityId: Str, targetPos: Ptr[Tuple], minTime: Float, maxTime: Float, reject: Bool) -> Ptr[Bool]` |
| `GetMotion` | 获取实体的运动向量，返回 x, y, z 向量。 | `entity.GetMotion(entityId: Str) -> Ptr[Tuple[Float, Float, Float]]` |
| `SetMotion` | 设置运动向量。 | `entity.SetMotion(entityId: Str, motion: Ptr[Tuple]) -> Ptr[Bool]` |
| `ResetMotion` | 重置运动向量。 | `entity.ResetMotion(entityId: Str) -> Ptr[Bool]` |
| `GetSize` | 获取实体尺寸，返回宽度、高度。 | `entity.GetSize(entityId: Str) -> Ptr[Tuple[Float, Float]]` |
| `SetSize` | 设置实体尺寸。 | `entity.SetSize(entityId: Str, size: Ptr[Tuple]) -> Ptr[Bool]` |
| `GetEntityFallDistance` | 获取实体当前下落距离。 | `entity.GetEntityFallDistance(entityId: Str) -> Ptr[Float]` |
| `SetMobKnockback` | 设置击退初速度。恒返回 True。 | `entity.SetMobKnockback(entityId: Str, xd: Float = 0.1, zd: Float = 0.1, power: Float = 1.0, height: Float = 1.0, heightCap: Float = 1.0) -> Bool` |
| `GetEntityDimensionId` | 获取实体所在维度 ID，返回 0 主世界、1 下界、2 末地，其余为自定义维度。 | `entity.GetEntityDimensionId(entityId: Str) -> Ptr[Int]` |
| `ChangeEntityDimension` | 将实体传送到指定维度。 | `entity.ChangeEntityDimension(entityId: Str, dimensionId: Int, pos: Ptr[Tuple]) -> Ptr[Bool]` |
| `GetStepHeight` | 获取实体的步高。 | `entity.GetStepHeight(entityId: Str) -> Ptr[Float]` |
| `SetStepHeight` | 设置步高。 | `entity.SetStepHeight(entityId: Str, stepHeight: Float) -> Ptr[Bool]` |
| `ResetStepHeight` | 重置步高为默认值。 | `entity.ResetStepHeight(entityId: Str) -> Ptr[Bool]` |
| `GetGravity` | 获取实体重力值。 | `entity.GetGravity(entityId: Str) -> Ptr[Float]` |
| `SetGravity` | 设置实体重力；0 或 < -0.00002 会恢复世界重力，且不会清除已有下落速度。 | `entity.SetGravity(entityId: Str, gravity: Float) -> Ptr[Bool]` |
| `GetJumpPower` | 获取实体的跳跃力。 | `entity.GetJumpPower(entityId: Str) -> Ptr[Float]` |
| `SetJumpPower` | 设置跳跃力。 | `entity.SetJumpPower(entityId: Str, jumpPower: Float) -> Ptr[Bool]` |
| `GetName` | 获取实体自定义名称。 | `entity.GetName(entityId: Str) -> Ptr[Str]` |
| `SetName` | 设置实体自定义名称。 | `entity.SetName(entityId: Str, name: Str) -> Ptr[Bool]` |
| `GetEngineType` | 获取实体的类型，返回 `EntityType`。 | `entity.GetEngineType(entityId: Str) -> Ptr[Int]` |
| `GetEngineTypeStr` | 获取实体的类型名称。返回 `identifier`；无效实体（如 `'-1'`）返回指向 `None` 的句柄。 | `entity.GetEngineTypeStr(entityId: Str) -> Ptr[Str]` |
| `GetVariant` | 获取实体变种ID。 | `entity.GetVariant(entityId: Str) -> Ptr[Int]` |
| `SetVariant` | 设置实体变种。 | `entity.SetVariant(entityId: Str, variantType: Int) -> Ptr[Bool]` |
| `GetMarkVariant` | 获取实体标记变体。 | `entity.GetMarkVariant(entityId: Str) -> Ptr[Int]` |
| `SetMarkVariant` | 设置实体标记变体。 | `entity.SetMarkVariant(entityId: Str, variantType: Int) -> Ptr[Bool]` |
| `GetAuxValue` | 获取实体的附加值（如羊的颜色）。 | `entity.GetAuxValue(entityId: Str) -> Ptr[Int]` |
| `GetMobColor` | 获取生物颜色，返回 `EntityColorType`。 | `entity.GetMobColor(entityId: Str) -> Ptr[Int]` |
| `SetMobColor` | 设置生物颜色。 | `entity.SetMobColor(entityId: Str, EntityColorType: Int) -> Ptr[Bool]` |
| `GetTypeFamily` | 获取实体所属家族类型，返回家族类型列表，如 ['cow','mob']。 | `entity.GetTypeFamily(entityId: Str) -> Ptr[Slice[Str]]` |
| `GetEntityDefinitions` | 获取实体的命名空间ID及其当前和之前的定义组件群。 | `entity.GetEntityDefinitions(entityId: Str) -> Ptr[Slice[Str]]` |
| `GetLoadActors` | 获取已注册的所有实体类型名称（原版共124个）。返回实体类型名称列表。| `entity.GetLoadActors() -> Ptr[Slice[Str]]` |
| `GetEntityOwner` | 获取实体的属主 ID。 | `entity.GetEntityOwner(entityId: Str) -> Ptr[Str]` |
| `SetEntityOwner` | 设置实体的拥有者。 | `entity.SetEntityOwner(entityId: Str, targetId: Str) -> Ptr[Bool]` |
| `GetOwnerId` | 获取驯服生物的主人 ID；主人不存在时返回指向 `None` 的句柄。 | `entity.GetOwnerId(entityId: Str) -> Ptr[Str]` |
| `GetSourceEntityId` | 获取抛射物的发射者实体 ID。 | `entity.GetSourceEntityId(entityId: Str) -> Ptr[Str]` |
| `GetExtraData` | 获取实体的自定义数据（指定键）。返回句柄；找不到时返回指向 `None` 的句柄。 | `entity.GetExtraData(entityId: Str, key: Str) -> Ptr` |
| `GetWholeExtraData` | 获取实体的全部自定义数据，返回字典。 | `entity.GetWholeExtraData(entityId: Str) -> Ptr[Map]` |
| `SetExtraData` | 设置实体的自定义数据（指定键）。`isPtr`：`False` 时参数按直接值解释，`True` 时参数按句柄解释。 | `entity.SetExtraData(entityId: Str, key: Str, value: Raw / Ptr, isPtr: Bool = False, autoSave: Bool = True) -> Ptr[Bool]` |
| `SaveExtraData` | 保存实体的自定义数据。 | `entity.SaveExtraData(entityId: Str) -> Ptr[Bool]` |
| `CleanExtraData` | 清除实体的自定义数据（指定键）。 | `entity.CleanExtraData(entityId: Str, key: Str) -> Ptr[Bool]` |
| `GetEntityTags` | 获取实体的所有标签。返回实体标签列表。 | `entity.GetEntityTags(entityId: Str) -> Ptr[Slice[Str]]` |
| `EntityHasTag` | 检查实体是否有指定标签。 | `entity.EntityHasTag(entityId: Str, tag: Str) -> Ptr[Bool]` |
| `AddEntityTag` | 为实体添加标签。 | `entity.AddEntityTag(entityId: Str, tag: Str) -> Ptr[Bool]` |
| `RemoveEntityTag` | 移除实体的指定标签。 | `entity.RemoveEntityTag(entityId: Str, tag: Str) -> Ptr[Bool]` |
| `GetAttrValue` | 获取实体属性的当前值。 | `entity.GetAttrValue(entityId: Str, AttrType: Int) -> Ptr[Float]` |
| `SetAttrValue` | 设置实体属性当前值。 | `entity.SetAttrValue(entityId: Str, AttrType: Int, value: Float, setDefault: Int = 1) -> Ptr[Bool]` |
| `GetAttrMaxValue` | 获取实体属性的最大值。 | `entity.GetAttrMaxValue(entityId: Str, AttrType: Int) -> Ptr[Float]` |
| `SetAttrMaxValue` | 设置实体属性最大值。 | `entity.SetAttrMaxValue(entityId: Str, AttrType: Int, value: Float) -> Ptr[Bool]` |
| `ResetToDefaultValue` | 将实体属性重置为默认值。 | `entity.ResetToDefaultValue(entityId: Str, AttrType: Int) -> Ptr[Bool]` |
| `ResetToMaxValue` | 将实体属性重置为最大值。 | `entity.ResetToMaxValue(entityId: Str, AttrType: Int) -> Ptr[Bool]` |
| `AddModifier` | 为实体添加属性修饰符。 | `entity.AddModifier(entityId: Str, AttrType: Int, modifierIdentifier: Str, amount: Float, AttributeModifierOperation: Int, AttributeOperands: Int) -> Ptr[Bool]` |
| `UpdateModifier` | 更新实体的某个属性修饰符。 | `entity.UpdateModifier(entityId: Str, AttrType: Int, modifierIdentifier: Str, amount: Float, AttributeModifierOperation: Int, AttributeOperands: Int) -> Ptr[Bool]` |
| `RemoveModifier` | 移除实体的某个属性修饰符。 | `entity.RemoveModifier(entityId: Str, AttrType: Int, modifierIdentifier: Str) -> Ptr[Bool]` |
| `HasModifier` | 检查实体目前是否已有某个属性修饰符。 | `entity.HasModifier(entityId: Str, AttrType: Int, modifierIdentifier: Str) -> Ptr[Bool]` |
| `GetAllModifiers` | 获取实体目前已有的所有属性修饰符，返回属性修饰符字典列表。无修饰符返回空切片句柄。 | `entity.GetAllModifiers(entityId: Str, AttrType: Int) -> Ptr[Slice[Map]]` |
| `AddEffectToEntity` | 为实体添加状态效果；持续时间 ≤ 0 不生效。 | `entity.AddEffectToEntity(entityId: Str, effectName: Str, duration: Int, amplifier: Int, showParticles: Bool) -> Ptr[Bool]` |
| `RemoveEffectFromEntity` | 移除实体的指定状态效果。 | `entity.RemoveEffectFromEntity(entityId: Str, effectName: Str) -> Ptr[Bool]` |
| `HasEffect` | 检查实体是否有指定效果。 | `entity.HasEffect(entityId: Str, effectName: Str) -> Ptr[Bool]` |
| `GetAllEffects` | 获取实体所有状态效果，返回状态效果信息字典列表。无状态效果返回指向 `None` 的句柄。 | `entity.GetAllEffects(entityId: Str) -> Ptr[Slice[Map]]` |
| `SetEntityOnFire` | 设置实体着火状态。秒数 ≤ 0 = 灭火。 | `entity.SetEntityOnFire(entityId: Str, seconds: Float, burnDamage: Int = 1) -> Ptr[Bool]` |
| `IsEntityOnFire` | 检查实体是否着火。 | `entity.IsEntityOnFire(entityId: Str) -> Ptr[Bool]` |
| `ImmuneDamage` | 设置实体是否免疫伤害（该属性存档）。 | `entity.ImmuneDamage(entityId: Str, immune: Bool) -> Ptr[Bool]` |
| `GetCurrentAirSupply` | 获取实体当前氧气值。 | `entity.GetCurrentAirSupply(entityId: Str) -> Ptr[Int]` |
| `SetCurrentAirSupply` | 设置实体当前氧气值。 | `entity.SetCurrentAirSupply(entityId: Str, data: Int) -> Ptr[Bool]` |
| `GetMaxAirSupply` | 获取实体最大氧气值。 | `entity.GetMaxAirSupply(entityId: Str) -> Ptr[Int]` |
| `SetMaxAirSupply` | 设置实体最大氧气值。 | `entity.SetMaxAirSupply(entityId: Str, data: Int) -> Ptr[Bool]` |
| `GetUnitBubbleAirSupply` | 获取单位气泡氧气值。 | `entity.GetUnitBubbleAirSupply() -> Ptr[Int]` |
| `IsConsumingAirSupply` | 检查实体是否在消耗氧气。 | `entity.IsConsumingAirSupply(entityId: Str) -> Ptr[Bool]` |
| `SetRecoverTotalAirSupplyTime` | 设置实体恢复全部氧气所需时间。 | `entity.SetRecoverTotalAirSupplyTime(entityId: Str, timeSec: Float) -> Ptr[Bool]` |
| `GetDeathTime` | 获取实体死亡时间（tick）。 | `entity.GetDeathTime(entityId: Str) -> Ptr[Int]` |
| `IsLootDropped` | 检查实体死亡是否掉落物品。 | `entity.IsLootDropped(entityId: Str) -> Ptr[Bool]` |
| `SetLootDropped` | 设置死亡是否掉落物品。 | `entity.SetLootDropped(entityId: Str, isLootDropped: Bool) -> Ptr[Bool]` |
| `IsNaturallySpawned` | 检查实体是否自然生成。 | `entity.IsNaturallySpawned(entityId: Str) -> Ptr[Bool]` |
| `IsPersistent` | 检查实体是否会在所处区块停止模拟时保留。 | `entity.IsPersistent(entityId: Str) -> Ptr[Bool]` |
| `SetPersistent` | 设置实体是否会在所处区块停止模拟时保留（模拟持久性）。 | `entity.SetPersistent(entityId: Str, persistent: Bool) -> Ptr[Bool]` |
| `SetPersistence` | 设置实体是否会在所处区块卸载时保留（重载持久性）。 | `entity.SetPersistence(entityId: Str, isPersistent: Bool) -> Bool` |
| `IsBaby` | 检查实体是否为幼年。 | `entity.IsBaby(entityId: Str) -> Ptr[Bool]` |
| `SetAsAdult` | 将实体设为成年。 | `entity.SetAsAdult(entityId: Str) -> Ptr[Bool]` |
| `IsTamed` | 检查实体是否被驯服。 | `entity.IsTamed(entityId: Str) -> Ptr[Bool]` |
| `SetEntityTamed` | 设置实体驯服状态（需配合 entityEvent 组件使用，该驯服不含骑乘功能）。 | `entity.SetEntityTamed(entityId: Str, playerId: Str) -> Ptr[Bool]` |
| `IsSitting` | 检查实体是否坐下。 | `entity.IsSitting(entityId: Str) -> Ptr[Bool]` |
| `SetSitting` | 设置实体坐下状态。 | `entity.SetSitting(entityId: Str, shouldSitDown: Bool) -> Ptr[Bool]` |
| `IsAngry` | 检查实体是否愤怒。 | `entity.IsAngry(entityId: Str) -> Ptr[Bool]` |
| `SetAngry` | 设置实体愤怒状态；`isAngry=True` 时必须提供 `targetId`。 | `entity.SetAngry(entityId: Str, isAngry: Bool, targetId: Str) -> Ptr[Bool]` |
| `IsEating` | 检查实体是否在进食。 | `entity.IsEating(entityId: Str) -> Ptr[Bool]` |
| `IsSheared` | 检查实体是否被剪毛。 | `entity.IsSheared(entityId: Str) -> Ptr[Bool]` |
| `SetSheared` | 设置实体剪毛状态。 | `entity.SetSheared(entityId: Str, isSheared: Bool) -> Ptr[Bool]` |
| `IsPregnant` | 检查实体是否怀孕。 | `entity.IsPregnant(entityId: Str) -> Ptr[Bool]` |
| `IsRoaring` | 检查实体是否在咆哮。 | `entity.IsRoaring(entityId: Str) -> Ptr[Bool]` |
| `IsStunned` | 检查实体是否眩晕。 | `entity.IsStunned(entityId: Str) -> Ptr[Bool]` |
| `IsOutOfControl` | 检查实体是否失控。 | `entity.IsOutOfControl(entityId: Str) -> Ptr[Bool]` |
| `SetOutOfControl` | 设置实体失控状态。 | `entity.SetOutOfControl(entityId: Str, isOutOfControl: Bool) -> Ptr[Bool]` |
| `GetBlockControlAi` | 获取实体是否被阻挡AI控制。 | `entity.GetBlockControlAi(entityId: Str) -> Ptr[Bool]` |
| `SetBlockControlAi` | 设置是否屏蔽实体 AI。`isBlock`：是否保留 AI，False 为屏蔽；`freezeAnim`：屏蔽 AI 时是否冻结动作，默认为 False，仅当 isBlock 为 False 时生效，重进世界会恢复成初始动作。 | `entity.SetBlockControlAi(entityId: Str, isBlock: Bool, freezeAnim: Bool = False) -> Ptr[Bool]` |
| `SetActorCollidable` | 设置实体是否可碰撞。 | `entity.SetActorCollidable(entityId: Str, isCollidable: Bool) -> Ptr[Bool]` |
| `SetActorPushable` | 设置实体是否可被推动。 | `entity.SetActorPushable(entityId: Str, isPushable: Bool) -> Ptr[Bool]` |
| `GetAttackTarget` | 获取实体的仇恨目标 ID；没有目标时返回指向 `'-1'` 的句柄；实体不存在时返回指向 `None` 的句柄。 | `entity.GetAttackTarget(entityId: Str) -> Ptr[Str]` |
| `SetAttackTarget` | 设置攻击目标。 | `entity.SetAttackTarget(entityId: Str, targetId: Str) -> Ptr[Bool]` |
| `ResetAttackTarget` | 重置攻击目标。 | `entity.ResetAttackTarget(entityId: Str) -> Ptr[Bool]` |
| `GetEntityDamage` | 获取实体攻击伤害值。 | `entity.GetEntityDamage(entityId: Str, targetEntityId: Str) -> Ptr[Float]` |
| `GetMobStrength` | 获取生物当前力量值，范围 1~5。 | `entity.GetMobStrength(entityId: Str) -> Ptr[Int]` |
| `SetMobStrength` | 设置生物力量值。 | `entity.SetMobStrength(entityId: Str, strength: Float) -> Ptr[Bool]` |
| `GetMobStrengthMax` | 获取生物最大力量值。 | `entity.GetMobStrengthMax(entityId: Str) -> Ptr[Int]` |
| `SetMobStrengthMax` | 设置生物最大力量值。 | `entity.SetMobStrengthMax(entityId: Str, strength: Float) -> Ptr[Bool]` |
| `GetEntityItem` | 获取实体指定槽位的物品，返回物品信息字典；无物品返回指向 `None` 的句柄。`ItemPosType` 决定取背包、副手、主手还是盔甲；`slotPos` 只在取背包、盔甲时指定，取副手、主手时写 `0`。 | `entity.GetEntityItem(entityId: Str, ItemPosType: Int, slotPos: Int, getUserData: Bool = False) -> Ptr[Map]` |
| `GetEquItemEnchant` | 获取装备物品的附魔信息。返回二元组（`EnchantType` 枚举, 附魔等级）。 | `entity.GetEquItemEnchant(playerId: Str, slotPos: Int) -> Ptr[Slice[Tuple[Int, Int]]]` |
| `GetEquItemModEnchant` | 获取装备物品的模组附魔信息。返回二元组（自定义附魔 id, 附魔等级）。 | `entity.GetEquItemModEnchant(playerId: Str, slotPos: Int) -> Ptr[Slice[Tuple[Str, Int]]]` |
| `GetOrbExperience` | 获取经验球的经验值。 | `entity.GetOrbExperience(entityId: Str) -> Ptr[Int]` |
| `SetOrbExperience` | 设置经验球的经验值。 | `entity.SetOrbExperience(entityId: Str, exp: Int) -> Ptr[Bool]` |
| `GetTradeLevel` | 获取村民交易等级，返回 `TradeLevelType`；失败时返回 -1。 | `entity.GetTradeLevel(entityId: Str) -> Ptr[Int]` |
| `SetTradeLevel` | 设置村民交易等级。 | `entity.SetTradeLevel(entityId: Str, holderId: Int) -> Ptr[Bool]` |
| `PromoteToIllagerCaptain` | 将实体提升为灾厄队长。 | `entity.PromoteToIllagerCaptain(entityId: Str) -> Ptr[Bool]` |
| `IsIllagerCaptain` | 检查实体是否为灾厄队长。 | `entity.IsIllagerCaptain(entityId: Str) -> Ptr[Bool]` |
| `GetLeashHolder` | 获取拴绳牵引者 ID；调用失败或没有牵引者时返回指向 `'-1'` 的句柄。 | `entity.GetLeashHolder(entityId: Str) -> Ptr[Str]` |
| `SetLeashHolder` | 设置拴绳主人。 | `entity.SetLeashHolder(entityId: Str, holderId: Str) -> Ptr[Bool]` |
| `HasChest` | 检查实体是否携带箱子。 | `entity.HasChest(entityId: Str) -> Ptr[Bool]` |
| `SetChest` | 设置实体是否携带箱子。 | `entity.SetChest(entityId: Str, hasChest: Bool) -> Ptr[Bool]` |
| `HasSaddle` | 检查实体是否装备鞍。 | `entity.HasSaddle(entityId: Str) -> Ptr[Bool]` |
| `GetComponents` | 获取指定实体当前生效的组件（映射，键为组件名，具体结构以引擎返回为准）。 | `entity.GetComponents(entityId: Str) -> Ptr[Map]` |
| `HasComponent` | 检查实体是否拥有指定组件。 | `entity.HasComponent(entityId: Str, AttrType: Int) -> Ptr[Bool]` |
| `GetAllComponentsName` | 获取实体所有组件的名称，返回组件名称列表。 | `entity.GetAllComponentsName(entityId: Str) -> Ptr[Slice[Str]]` |
| `GetEntityLinksTag` | 获取实体相连接的实体信息，返回字典。 | `entity.GetEntityLinksTag(entityId: Str) -> Ptr[Map]` |
| `GetEntityNBTTags` | 获取实体的 NBT 标签数据，返回映射（形态见 [NBT 数据格式](https://mc.163.com/newdev/docs/guide/basic-concepts.html#nbt-数据格式)）；失败时返回指向 `None` 的句柄。 | `entity.GetEntityNBTTags(entityId: Str) -> Ptr[Map]` |
| `GetEntitiesBySelector` | 按目标选择器获取实体列表；不需要参考实体时 `entityId` 可传 `'-1'`。 | `entity.GetEntitiesBySelector(entityId: Str, selector: Str) -> Ptr[Slice[Str]]` |

---

## player

| 函数 | 描述 | 签名 |
|---|---|---|
| `GetPlayerGameType` | 获取玩家的游戏模式，返回 `GameType`。 | `player.GetPlayerGameType(playerId: Str) -> Ptr[Int]` |
| `SetPlayerGameType` | 设置玩家的游戏模式。 | `player.SetPlayerGameType(playerId: Str, GameType: Int) -> Ptr[Bool]` |
| `GetPlayerOperation` | 获取玩家权限类型，返回 0 Visitor、1 Member、2 Operator、3 Custom。 | `player.GetPlayerOperation(playerId: Str) -> Ptr[Int]` |
| `SetPermissionLevel` | 设置玩家权限等级。 | `player.SetPermissionLevel(playerId: Str, level: Int) -> Ptr[Bool]` |
| `GetPlayerAbilities` | 获取玩家能力，返回玩家能力字典。 | `player.GetPlayerAbilities(playerId: Str) -> Ptr[Map]` |
| `SetAttackMobsAbility` | 设置玩家攻击生物的权限。 | `player.SetAttackMobsAbility(playerId: Str, canAttack: Bool) -> Ptr[Bool]` |
| `SetAttackPlayersAbility` | 设置玩家攻击玩家的权限。 | `player.SetAttackPlayersAbility(playerId: Str, canAttack: Bool) -> Ptr[Bool]` |
| `SetBuildAbility` | 设置玩家建筑权限。 | `player.SetBuildAbility(playerId: Str, canBuild: Bool) -> Ptr[Bool]` |
| `SetMineAbility` | 设置玩家挖掘权限。 | `player.SetMineAbility(playerId: Str, canMine: Bool) -> Ptr[Bool]` |
| `SetOpenContainersAbility` | 设置玩家打开容器权限。 | `player.SetOpenContainersAbility(playerId: Str, canOpen: Bool) -> Ptr[Bool]` |
| `SetOperateDoorsAndSwitchesAbility` | 设置玩家操作门和开关权限。 | `player.SetOperateDoorsAndSwitchesAbility(playerId: Str, canOperate: Bool) -> Ptr[Bool]` |
| `SetOperatorCommandAbility` | 设置玩家是否具有操作员命令权限。 | `player.SetOperatorCommandAbility(playerId: Str, canOperate: Bool) -> Ptr[Bool]` |
| `SetTeleportAbility` | 设置玩家传送权限。 | `player.SetTeleportAbility(playerId: Str, canTeleport: Bool) -> Ptr[Bool]` |
| `ChangePlayerDimension` | 将玩家传送到指定维度。 | `player.ChangePlayerDimension(playerId: Str, dimensionId: Int, pos: Ptr[Tuple]) -> Ptr[Bool]` |
| `SetPlayerMotion` | 设置玩家运动向量。 | `player.SetPlayerMotion(playerId: Str, motion: Ptr[Tuple]) -> Ptr[Bool]` |
| `ChangePlayerFlyState` | 更改玩家飞行状态。 | `player.ChangePlayerFlyState(playerId: Str, isFly: Bool, enterFly: Bool = True) -> Ptr[Bool]` |
| `IsPlayerCanFly` | 检查玩家是否允许飞行。 | `player.IsPlayerCanFly(playerId: Str) -> Ptr[Bool]` |
| `IsPlayerFlying` | 检查玩家是否正在飞行。 | `player.IsPlayerFlying(playerId: Str) -> Ptr[Bool]` |
| `SetPickUpArea` | 设置玩家物品拾取范围。 | `player.SetPickUpArea(playerId: Str, area: Ptr[Tuple]) -> Ptr[Bool]` |
| `SetPlayerAttackSpeedAmplifier` | 设置玩家攻击速度倍率。 | `player.SetPlayerAttackSpeedAmplifier(playerId: Str, amplifier: Float) -> Ptr[Bool]` |
| `GetPlayerHunger` | 获取玩家饥饿值。 | `player.GetPlayerHunger(playerId: Str) -> Ptr[Float]` |
| `SetPlayerHunger` | 设置玩家饥饿值。 | `player.SetPlayerHunger(playerId: Str, value: Float) -> Ptr[Bool]` |
| `isSneaking` | 检查玩家是否潜行。 | `player.isSneaking(playerId: Str) -> Ptr[Bool]` |
| `isSwimming` | 检查玩家是否游泳。 | `player.isSwimming(playerId: Str) -> Ptr[Bool]` |
| `SetPlayerMute` | 设置玩家禁言状态。 | `player.SetPlayerMute(playerId: Str, isMute: Bool) -> Ptr[Bool]` |
| `SetPlayerPrefixAndSuffixName` | 设置玩家名字的前缀和后缀（带颜色）。 | `player.SetPlayerPrefixAndSuffixName(playerId: Str, prefix: Str, prefixColor: Str, suffix: Str, suffixColor: Str, nameColor: Str = '') -> Ptr[Bool]` |
| `GetPlayerRespawnPos` | 获取玩家重生点信息，返回重生点字典。 | `player.GetPlayerRespawnPos(playerId: Str) -> Ptr[Map]` |
| `SetPlayerRespawnPos` | 设置玩家重生点（固定维度为 0）。 | `player.SetPlayerRespawnPos(playerId: Str, pos: Ptr[Tuple]) -> Ptr[Bool]` |
| `GetPlayerExp` | 获取玩家当前等级内的经验进度；`isPercent=False` 时返回绝对值。 | `player.GetPlayerExp(playerId: Str, isPercent: Bool = True) -> Ptr[Float]` |
| `GetPlayerTotalExp` | 获取玩家总经验值（等级）。 | `player.GetPlayerTotalExp(playerId: Str) -> Ptr[Int]` |
| `SetPlayerTotalExp` | 设置玩家总经验值（等级）。 | `player.SetPlayerTotalExp(playerId: Str, exp: Int) -> Ptr[Bool]` |
| `GetPlayerItem` | 获取玩家背包中的物品，返回物品信息字典；空槽位返回指向 None 的句柄。 | `player.GetPlayerItem(playerId: Str, ItemPosType: Int, slotPos: Int, getUserData: Bool = False) -> Ptr[Map]` |
| `GetInvItemEnchantData` | 获取背包物品的附魔数据。返回二元组（`EnchantType` 枚举, 附魔等级）。 | `player.GetInvItemEnchantData(playerId: Str, slotPos: Int) -> Ptr[Slice[Tuple[Int, Int]]]` |
| `GetInvItemModEnchantData` | 获取背包物品的模组附魔数据。返回二元组（自定义附魔 id, 附魔等级）。 | `player.GetInvItemModEnchantData(playerId: Str, slotPos: Int) -> Ptr[Slice[Tuple[Str, Int]]]` |
| `AddEnchantToInvItem` | 为背包物品添加附魔。 | `player.AddEnchantToInvItem(playerId: Str, slotPos: Int, EnchantType: Int, level: Int) -> Ptr[Bool]` |
| `AddModEnchantToInvItem` | 为背包物品添加模组附魔。 | `player.AddModEnchantToInvItem(playerId: Str, slotPos: Int, modEnchantIdentifier: Str, level: Int) -> Ptr[Bool]` |
| `RemoveEnchantToInvItem` | 移除背包物品的附魔。 | `player.RemoveEnchantToInvItem(playerId: Str, slotPos: Int, EnchantType: Int) -> Ptr[Bool]` |
| `RemoveModEnchantToInvItem` | 移除背包物品的模组附魔。 | `player.RemoveModEnchantToInvItem(playerId: Str, slotPos: Int, modEnchantIdentifier: Str) -> Ptr[Bool]` |
| `SetInvItemExchange` | 交换背包中的两个物品。 | `player.SetInvItemExchange(playerId: Str, pos1: Int, pos2: Int) -> Ptr[Bool]` |
| `ChangePlayerItemTipsAndExtraId` | 修改玩家物品的提示文本和额外ID。 | `player.ChangePlayerItemTipsAndExtraId(playerId: Str, ItemPosType: Int, slotPos: Int, customTips: Str = '', extraId: Str = '') -> Ptr[Bool]` |
| `GetSelectSlotId` | 获取玩家当前选中的快捷栏槽位 ID。失败时返回 -1。 | `player.GetSelectSlotId(playerId: Str) -> Ptr[Int]` |
| `ChangeSelectSlot` | 改变玩家当前选中的快捷栏槽位。 | `player.ChangeSelectSlot(playerId: Str, slot: Int) -> Ptr[Bool]` |
| `GetPlayerIsFishing` | 检查玩家是否正在钓鱼。 | `player.GetPlayerIsFishing(playerId: Str) -> Ptr[Bool]` |
| `GetPlayerFishHookEntity` | 获取玩家当前钓鱼时鱼漂的实体 ID；未钓鱼时返回指向 `None` 的句柄。 | `player.GetPlayerFishHookEntity(playerId: Str) -> Ptr[Str]` |
| `GetPlayerFishItem` | 获取玩家正在钓鱼时使用的鱼竿物品，返回物品信息字典；未钓鱼返回指向 None 的句柄。 | `player.GetPlayerFishItem(playerId: Str, getUserData: Bool = False) -> Ptr[Map]` |
| `SetBanPlayerFishing` | 设置禁止玩家钓鱼。 | `player.SetBanPlayerFishing(playerId: Str, isBan: Bool) -> Ptr[Bool]` |

---

## block

| 函数 | 描述 | 签名 |
|---|---|---|
| `GetCommandBlock` | 获取命令方块的信息，返回命令方块信息字典。 | `block.GetCommandBlock(pos: Ptr[Tuple], dimensionId: Int) -> Ptr[Map]` |
| `SetCommandBlock` | 设置命令方块。 | `block.SetCommandBlock(pos: Ptr[Tuple], dimensionId: Int, cmd: Str, name: Str, CommandBlockType: Int, ConditionType: Int, RedstoneModeType: Int) -> Ptr[Bool]` |
| `ExecuteCommandBlock` | 执行命令方块中的命令。 | `block.ExecuteCommandBlock(pos: Ptr[Tuple], dimensionId: Int) -> Ptr[Bool]` |
| `GetBlockStates` | 获取方块状态，返回方块状态字典；无状态返回指向空 Map 的句柄；空气或获取失败返回指向 None 的句柄。 | `block.GetBlockStates(pos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Map]` |
| `GetBlockPoweredState` | 获取方块的充能状态，返回 0 未充能、1 弱充能、2 强充能。 | `block.GetBlockPoweredState(pos: Ptr[Tuple], dimensionId: Int) -> Ptr[Int]` |
| `GetStrength` | 获取红石信号的强度，范围 0~15。 | `block.GetStrength(pos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Int]` |
| `GetBlockEntityData` | 获取方块实体的数据，返回字典；无法获取时返回指向 `None` 的句柄。 | `block.GetBlockEntityData(dimension: Int, pos: Ptr[Tuple]) -> Ptr[Map]` |
| `GetBlockTileEntityWholeCustomData` | 获取方块实体的全部自定义数据，返回字典。 | `block.GetBlockTileEntityWholeCustomData(playerId: Str, pos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Map]` |
| `GetBlockTileEntityCustomData` | 获取方块实体指定键的自定义数据；类型不定，不存在返回指向 `None` 的句柄。 | `block.GetBlockTileEntityCustomData(playerId: Str, pos: Ptr[Tuple], key: Str, dimensionId: Int = -1) -> Ptr` |
| `GetContainerSize` | 获取容器的槽位总数；失败时返回 -1。 | `block.GetContainerSize(pos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Int]` |
| `GetContainerItem` | 获取容器指定槽位的物品，返回物品信息字典；空槽位或非容器返回指向 None 的句柄。 | `block.GetContainerItem(pos: Ptr[Tuple], slotPos: Int, dimensionId: Int = -1, getUserData: Bool = False) -> Ptr[Map]` |
| `GetInputSlotItem` | 获取工作台、熔炉等容器的输入槽物品，返回物品信息字典。 | `block.GetInputSlotItem(pos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Map]` |
| `GetOutputSlotItem` | 获取熔炉、高炉等容器的输出槽物品，返回物品信息字典。 | `block.GetOutputSlotItem(pos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Map]` |
| `GetChestBoxSize` | 获取箱子的槽位总数（容量）；失败时返回 -1。 | `block.GetChestBoxSize(pos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Int]` |
| `GetChestPairedPosition` | 获取双联箱子的配对箱子，返回 x, y, z 坐标；无配对返回指向 `None` 的句柄。 | `block.GetChestPairedPosition(playerId: Str, pos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Tuple[Int, Int, Int]]` |
| `SetChestBoxItemExchange` | 交换箱子中的两个物品。 | `block.SetChestBoxItemExchange(playerId: Str, pos: Ptr[Tuple], slotPos1: Int, slotPos2: Int) -> Ptr[Bool]` |
| `GetEnderChestItem` | 获取末影箱指定槽位的物品（每个玩家独立），返回物品信息字典。 | `block.GetEnderChestItem(playerId: Str, slotPos: Int, getUserData: Bool = False) -> Ptr[Map]` |
| `GetBrewingStandSlotItem` | 获取酿造台指定槽位的物品，返回物品信息字典。 | `block.GetBrewingStandSlotItem(playerId: Str, BrewingStandSlotType: Int, pos: Ptr[Tuple], dimensionId: Int) -> Ptr[Map]` |
| `GetSignBlockText` | 获取告示牌上的文字。 | `block.GetSignBlockText(pos: Ptr[Tuple], dimensionId: Int = -1, side: Int = 0) -> Ptr[Str]` |
| `SetSignBlockText` | 设置告示牌文字。 | `block.SetSignBlockText(playerId: Str, pos: Ptr[Tuple], text: Str, dimensionId: Int = -1, side: Int = 0) -> Ptr[Bool]` |
| `GetSignTextStyle` | 获取告示牌文字的样式（颜色、照明），返回告示牌样式字典。 | `block.GetSignTextStyle(pos: Ptr[Tuple], dimensionId: Int, side: Int = 0) -> Ptr[Map]` |
| `SetSignTextStyle` | 设置告示牌文字样式。 | `block.SetSignTextStyle(pos: Ptr[Tuple], dimensionId: Int, color: Ptr[Tuple], lighting: Bool, side: Int = 0) -> Ptr[Bool]` |
| `GetFrameItem` | 获取物品展示框中的物品，返回物品信息字典。 | `block.GetFrameItem(pos: Ptr[Tuple], dimensionId: Int) -> Ptr[Map]` |
| `GetFrameRotation` | 获取物品展示框的旋转角度。失败时返回 -1.0。 | `block.GetFrameRotation(pos: Ptr[Tuple], dimensionId: Int) -> Ptr[Float]` |
| `SetFrameRotation` | 设置物品展示框的旋转角度。 | `block.SetFrameRotation(pos: Ptr[Tuple], dimensionId: Int, rot: Float) -> Ptr[Bool]` |
| `GetBedColor` | 获取床的颜色，返回 `ItemColor`；坐标处不是床时返回 -1。 | `block.GetBedColor(playerId: Str, pos: Ptr[Tuple], dimensionId: Int = -1) -> Ptr[Int]` |
| `SetBedColor` | 设置床的颜色。 | `block.SetBedColor(playerId: Str, pos: Ptr[Tuple], ItemColor: Int, dimensionId: Int = -1) -> Ptr[Bool]` |

> 注：block 模块多数接口的 `playerId` 是引擎废弃的组件归属参数，类型为 `Str`，传 `'-1'` 即可；仅 `GetEnderChestItem` 的 `playerId` 有实际意义。
>
> 方块类接口的坐标一律传整数元组。同一 `Ptr[Tuple]` 签名下 Float 的行为不统一：
> - 向零截断：`world.GetBlockNew`、`world.GetBlockClip`、`world.GetBlockCollision`
> - 按 floor 落块：`block.GetBlockStates`、`world.GetBlockLightLevel`、`block.GetBlockPoweredState`、`world.GetBiomeName`
> - 返回失败值：`block.GetContainerItem`、`block.GetContainerSize`、`block.GetChestBoxSize`（指向 `None` / `-1` 的句柄）
>
> 告示牌接口只认 `minecraft:standing_sign`；`minecraft:oak_sign` 无效。

---

## item

| 函数 | 描述 | 签名 |
|---|---|---|
| `GetItemInfoByBlockName` | 通过方块名称获取对应的物品信息，返回物品信息字典。 | `item.GetItemInfoByBlockName(blockIdentifier: Str, auxValue: Int = 0, isLegacy: Bool = True) -> Ptr[Map]` |
| `GetAllEnchantsInfo` | 获取目前已注册的所有附魔信息，返回附魔信息字典列表。 | `item.GetAllEnchantsInfo() -> Ptr[Slice[Map]]` |
| `GetItemDurability` | 获取物品的当前耐久度。 | `item.GetItemDurability(playerId: Str, ItemPosType: Int, slotPos: Int) -> Ptr[Int]` |
| `SetItemDurability` | 设置物品的耐久度。 | `item.SetItemDurability(playerId: Str, ItemPosType: Int, slotPos: Int, durability: Int) -> Ptr[Bool]` |
| `GetItemMaxDurability` | 获取物品的最大耐久度。 | `item.GetItemMaxDurability(playerId: Str, ItemPosType: Int, slotPos: Int, isUserData: Bool) -> Ptr[Int]` |
| `GetFishingLineColor` | 获取钓鱼线的颜色：`(R, G, B)` 三分量的 `Float` 元组，没有 alpha。 | `item.GetFishingLineColor(playerId: Str, itemIdentifier: Str) -> Ptr[Tuple[Float, Float, Float]]` |
| `SetFishingLineColor` | 设置钓鱼线的颜色。 | `item.SetFishingLineColor(playerId: Str, itemIdentifier: Str, color: Ptr[Tuple[Float, Float, Float]]) -> Ptr[Bool]` |
| `GetFishingLineMax` | 获取钓鱼线的最大长度。 | `item.GetFishingLineMax(playerId: Str, itemIdentifier: Str) -> Ptr[Float]` |
| `SetFishingLineMax` | 设置钓鱼线的最大长度。 | `item.SetFishingLineMax(playerId: Str, itemIdentifier: Str, maxLength: Float) -> Ptr[Bool]` |

---

## 枚举索引

签名里以大写字母开头的参数名即枚举名；返回值是枚举的，描述列写明枚举名。取值页按名拼：`https://mc.163.com/newdev/docs/api/枚举值/<枚举名>.html`。
