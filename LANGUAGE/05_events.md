# 05 — 事件参考

> 服务端事件签名速查。HPL 仅可用服务端事件（`*ServerEvent` / `AddServerPlayerEvent` 等）。
> 每个事件一行**函数签名**（`事件名(参数: 类型, ...)`）；通用字段（类型/释义见「通用字段池」）在签名中无注释，事件特有字段在签名下给出说明。
> 类型标注用 **Python 类型**（与官方事件文档一致）。事件参数是 `args` 映射里的真实对象，因此这里不使用 `Ptr[...]`，也不使用 04 的 HPL 容器构造器 `Slice` / `Map` / `Tuple` / `Set`。

> **本文件是「关键事件层」，不是全量。** 只收录常用事件、有陷阱的事件，以及官方未收录的隐藏接口（`OnSimTickServerEvent`）。
> 未收录的事件与参数以官方 ModSDK 文档为准。

## 通用字段池

> 仅收录需特殊说明的字段（陷阱/别名/结构）；其余字段类型见事件签名。

| 字段 | 说明 |
|------|------|
| `playerId` / `entityId` / `id` / `actor` | 玩家/实体 ID，**键名因事件而异**（`entityId`/`id`/`actor` 均非 `playerId`，见 §陷阱速查） |
| `cancel` / `ret` | 取消参数；`ret` 仅 `ServerItemUseOnEvent`（非 `cancel`） |
| `itemDict` | 物品信息字典 `dict`（字段定义见 04b_modsdk_api.md「结构别名」） |
| `x` `y` `z` / `dimensionId` | 位置坐标 / 维度 ID |
| `fullName` / `blockName` / `auxData` / `aux` / `blockAuxValue` | 方块 identifier 与附加值，键名因事件而异 |

> 注意**物品与相应实体状态的标识符可能不同**——如火焰弹：物品 `newItemName` = `minecraft:fire_charge`，抛射物实体 = `minecraft:fireball`。**物品 ID 与实体 ID 是分开的命名空间**：物品 ID 不能当实体 ID 用（如 `summon minecraft:fire_charge` 无此实体）。

---

## 核心事件

### 玩家进出

#### AddServerPlayerEvent — 玩家加入服务器

`(id: str, isTransfer: bool, isReconnect: bool, uid: int)`

- `isTransfer`: 是否切服进入（Apollo）
- `isReconnect`: 是否断线重连（Apollo）
- `uid`: 网易 UID（Apollo）

> ⚠️ **进出限制**：进服事件中，服务端玩家实体未加载完成——该玩家**无法执行任何指令**（`command.set_executor`、`{command}`、`world.SetCommand` 均无效），也**无法被任何选择器选中**（`@a`/`@p` 不含该玩家）。指令可执行与选择器可选是同一实体可用状态的两面——其一成立即另一成立。规避：
> - **延迟执行**：`gofn`/`gocmd` `延迟刻 > 20` 推迟到限制结束后执行（06 §3.1）
> - **自动等待（推荐）**：whenExecutable（06 §3.5.3）轮询到可选中再逐条执行命令列表
>
> 实测恢复可选中 ≈ 20 tick（进出限制实际时长）；`GetPlayerList` 1 tick 即含该玩家——**不代表可执行**，可被选择器选中才是引擎指令解析器的基准。

#### PlayerIntendLeaveServerEvent — 玩家即将离开

`(playerId: str)`

> 此事件中玩家可执行指令、可被选择器选中——不受进出限制（实测）。

---

### 方块交互

#### ServerPlayerTryDestroyBlockEvent — 玩家尝试破坏方块

`(playerId: str, x: int, y: int, z: int, face: int, fullName: str, auxData: int, dimensionId: int, cancel: bool, spawnResources: bool)`

- `spawnResources`: False 取消掉落物

#### EntityPlaceBlockAfterServerEvent — 实体放置方块后

`(entityId: str, x: int, y: int, z: int, fullName: str, auxData: int, dimensionId: int, face: int)`

> 此事件**不可取消**（无 `cancel`/`ret` 参数），仅用于监听已完成的放置。需要拦截请用 `ServerItemUseOnEvent`。

---

### 物品交互

#### ServerItemUseOnEvent — 玩家对方块使用物品（对准方块时的右键行为，与物品是否可放置，是否可使用无关）

`(entityId: str, itemDict: dict, x: int, y: int, z: int, blockName: str, blockAuxValue: int, face: int, dimensionId: int, clickX: float, clickY: float, clickZ: float, ret: bool)`

>  触发频率异常：手持非可放置物品长按方块时，事件每秒数百次触发（远超 20/s tick 基准）——回调必须保持轻量或加时间窗口限频；`ServerPlayerTryDestroyBlockEvent` 对照正常（每挖一次触发一次）。

#### ServerItemTryUseEvent — 玩家尝试使用物品（右键行为，与物品本身是否可使用无关）

`(playerId: str, itemDict: dict, cancel: bool)`

> **注意**：一般情况下 `UseOn` 被广播后，`TryUse` 必然同时被广播（即拿着物品，对准方块右键时，两个事件都触发）；而单独广播`TryUse`时，`UseOn`不会被广播（没有对准方块时右键）。例外：**极少部分物品在玩家生存模式下仅触发 UseOn**（如火焰弹——其右键方块后只会触发UseOn事件）。双分支语义见官方备注：TryUse 不能取消"对方块使用"行为（生怪蛋/桶/打火石），取消须用 UseOn。
---

### 通信与命令

#### ServerChatEvent — 玩家发送聊天消息

`(username: str, playerId: str, message: str, cancel: bool, bChatById: bool, bForbid: bool, toPlayerIds: list[str], gameChatPrefix: str)`

- `username`: 玩家名称
- `message`: 聊天消息内容
- `bChatById`: True 则仅发送给 `toPlayerIds`
- `bForbid`: 仅 Apollo 环境提供/有效；普通服务器可能没有该键
- `toPlayerIds`: 接收者 ID 列表（需 `bChatById=True`）
- `gameChatPrefix`: 网易聊天前缀（限 4 字符）

#### GlobalCommandServerEvent — 全局命令执行

`(entityId: str, command: str, blockPos: tuple, dimension: int, cancel: bool)`

- `entityId`: 执行者实体 ID（无此键则表示命令方块执行）
- `command`: 将要执行的命令
- `blockPos`: 执行者方块坐标
- `dimension`: 所在维度 ID

> 注意:在GlobalCommandServerEvent中谨慎执行命令，否则容易出现递归问题。

---

### 系统 Tick

#### OnSimTickServerEvent — 服务端实体 Tick（20 tick/秒）

> 隐藏接口，官方未收录。回调携带 `args`（空字典，无字段）；触发频率实测每秒 20±1 次（每 tick 1 次，偶发浮动）（见 06 §3.1/§3.3）。

#### OnScriptTickServer — 服务端脚本 Tick（30 tick/秒）

> 比 `OnSimTickServerEvent` 更频繁，适合需要高刷新率的逻辑。

---

### 权限变更

#### PlayerPermissionChangeServerEvent — 玩家权限变更

`(causePlayerId: str, playerId: str, oldPermission: dict, newPermission: dict, changeCause: int, cancel: bool)`

- `causePlayerId`: 发起者实体 ID
- `oldPermission` / `newPermission`: 权限字典。`permissionLevel` 为权限等级（0=访客, 1=成员, 2=管理员, 3=服主）；`abilities` 的键名官方为全小写——是 `opencontainers` 而非 `openContainer`
- `changeCause`: 变更原因（1=接口, 2=命令, 3=UI, 4=Cocos）

---

## 扩展事件

### 实体伤害与死亡

#### DamageEvent — 实体受到伤害（护甲计算前）

`(srcId: str, entityId: str, projectileId: str, damage: float, absorption: int, cause: str, knock: bool, ignite: bool)`

- `absorption`: 伤害吸收值
- `knock`: 是否有击退
- `ignite`: 是否点燃

#### ActorHurtServerEvent — 实体受伤（简化版）

`(entityId: str, cause: str, damage: float, absorbedDamage: int)`

- `absorbedDamage`: 吸收的伤害

#### ActuallyHurtServerEvent — 实体实际受伤（护甲/buff 计算后）

`(srcId: str, entityId: str, projectileId: str, damage: float, cause: str, invulnerableTime: int, lastHurt: float)`

- `invulnerableTime`: 无敌时间（tick）
- `lastHurt`: 上次受伤时间

#### MobDieEvent — 实体死亡

`(id: str, attacker: str, cause: str, customTag: str)`

- `attacker`: 伤害来源实体 ID——**无击杀者（摔死/烧死/溺水等）时为 `'-1'`**（实测）

#### PlayerDieEvent — 玩家死亡

`(id: str, attacker: str, cause: str, customTag: str)`

---

### 玩家攻击

#### PlayerAttackEntityEvent — 玩家攻击实体

`(playerId: str, victimId: str, damage: float, isValid: int, cancel: bool, isKnockBack: bool, isCrit: bool)`

- `victimId`: 被攻击实体 ID
- `isValid`: 是否有效攻击
- `isKnockBack`: 是否击退
- `isCrit`: 是否暴击

---

### 物品获得与丢弃

#### ActorAcquiredItemServerEvent — 玩家获得物品

`(actor: str, secondaryActor: str, itemDict: dict, acquireMethod: int)`

- `secondaryActor`: 给予者实体 ID（无则空字符串）
- `acquireMethod`: 获取方式（见 ItemAcquisitionMethod 枚举）

#### PlayerDropItemServerEvent — 玩家丢弃物品

`(playerId: str, itemEntityId: str)`

- `itemEntityId`: 掉落物实体 ID

---

### 钓鱼

#### PlayerStartFishingServerEvent — 玩家开始钓鱼（生成鱼钩）

`(playerId: str, hookEntity: str, itemDict: dict, cancel: bool)`

#### PlayerFishingServerEvent — 钓鱼收杆（掉落物生成前）

`(playerId: str, hookEntity: str, itemDict: dict, itemList: list[dict], itemChange: bool, cancel: bool)`

- `itemList`: 钓鱼掉落物品列表（可修改）
- `itemChange`: 修改了 `itemList` 时需设为 True

#### PlayerFishingAfterServerEvent — 钓鱼收杆后（掉落物已生成）

`(playerId: str, hookEntity: str, itemDict: dict, itemList: list[dict], itemEntityIdList: list[str])`

- `itemList`: 实际掉落的物品列表
- `itemEntityIdList`: 掉落物实体 ID 列表

---

### 爆炸

#### ExplosionServerEvent — 发生爆炸

`(blocks: list[[x,y,z,cancel],...], victims: list/None, sourceId: str/None, explodePos: list, dimensionId: int)`

- `blocks`: 被破坏方块坐标列表，每项 `[x, y, z, cancel]`——`cancel` 只控制该方块是否被破坏
- `victims`: 受伤实体 ID 列表（爆炸创建者为 None 时此项也为 None）
- `sourceId`: 爆炸创建者实体 ID
- `explodePos`: 爆炸中心位置 `[x, y, z]`

> **触发时序**：事件触发时 `victims`（受伤实体列表）**已确定**——原版爆炸伤害已经发生。`blocks` 的 `cancel` 只控制方块破坏，不影响已产生的伤害；在此事件中用 `damage` 等命令造成伤害是**附加伤害**（与原版伤害叠加）。

---

### 传送与维度切换

#### WillTeleportToServerEvent — 实体即将传送/切换维度

`(entityId: str, cancel: bool, fromDimensionId: int, toDimensionId: int, fromX: int, fromY: int, fromZ: int, toX: int, toY: int, toZ: int, cause: str)`

- `from*`: 传送前位置/维度；`to*`: 目标位置/维度
- `cause`: 传送原因（EntityTeleportCause）

#### PlayerTeleportEvent — 玩家传送

`(id: str)`

---

### 玩家重生

#### PlayerRespawnEvent — 玩家复活

`(id: str)`

#### PlayerRespawnFinishServerEvent — 玩家复活完毕

`(playerId: str)`

> `PlayerRespawnEvent` 在复活开始时触发；`PlayerRespawnFinishServerEvent` 在复活完成后触发，此时可安全操作玩家状态。

---

### 抛射物

#### SpawnProjectileServerEvent — 抛射物生成

`(projectileId: str, projectileIdentifier: str, spawnerId: str)`

- `projectileIdentifier`: 抛射物 identifier
- `spawnerId`: 发射者实体 ID（无则为 `-1`）

#### ProjectileDoHitEffectEvent — 抛射物碰撞

`(id: str, hitTargetType: str, targetId: str, hitFace: int, x: float, y: float, z: float, blockPosX: int, blockPosY: int, blockPosZ: int, srcId: str, cancel: bool)`

- `id`: 抛射物 ID；`targetId`: 碰撞目标实体 ID
- `hitTargetType`: `'ENTITY'` 或 `'BLOCK'`
- `hitFace`: 撞击方块的面（Facing 枚举，撞实体时无意义）
- `x`/`y`/`z`: 碰撞坐标；`blockPosX/Y/Z`: 撞方块时的方块坐标
- `srcId`: 发射者实体 ID
- `cancel`: **可取消**——`maps.set(args, 'cancel', True)` 取消本次碰撞；取消后实体将按照原来的运动向量穿过障碍（实测）

---

### 生命值变化

#### HealthChangeBeforeServerEvent — 生命值/最大生命值变化前

`(entityId: str, from: float, to: float, byScript: bool, cancel: bool)`

- `from`: 变化前的值
- `to`: 变化后的值（cancel 时不生效但参数不变）
- `byScript`: 是否由 `SetAttrValue`/`SetAttrMaxValue` 触发

---

### 自定义方块交互

#### ServerBlockUseEvent — 玩家右键新版自定义方块（tick 执行）

`(playerId: str, blockName: str, aux: int, cancel: bool, x: int, y: int, z: int, clickX: float, clickY: float, clickZ: float, face: int, itemDict: dict, dimensionId: int)`

> **性能注意**：此事件 tick 执行，效率敏感。

---

## ⚠️ 参数名陷阱速查

不同事件的玩家 ID 和取消参数名**不一致**，写代码时必须注意：`AddServerPlayerEvent`/`MobDieEvent`/`PlayerDieEvent`/`PlayerTeleportEvent`/`PlayerRespawnEvent` 用 `id` ⚠️；`ServerItemUseOnEvent`/`EntityPlaceBlockAfterServerEvent`/`WillTeleportToServerEvent`/`DamageEvent` 用 `entityId` ⚠️（`ServerItemUseOnEvent` 取消参数是 `ret` ⚠️ 而非 `cancel`）；`ActorAcquiredItemServerEvent` 用 `actor` ⚠️。
