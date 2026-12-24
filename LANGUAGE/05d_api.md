# 05d — API 专题

> 本章是常用 API 的专题说明：AOI、抛射物、爆炸与射线。签名与传参见 04。

---

## 8. CreateEntityAOI

AOI（感应区域）用 `world.CreateEntityAOI` 注册一个固定的长方体区域。实体进入或离开区域时，会调用指定的自定义函数。

```hpl
world.CreateEntityAOI(dimension: Int, name: Str, aabb: Ptr[Tuple], funcName: Str) -> Ptr[Bool]
world.DeleteEntityAOI(dimension: Int, name: Str) -> Ptr[Bool]
```

`aabb` 有六个浮点数元素，依次是 `minX、minY、minZ、maxX、maxY、maxZ`。`name` 是区域名，`funcName` 是回调函数名。

### 8.1 回调参数

回调函数直接从注入的 `args`（Map）取参数：

| 字段 | 类型 | 说明 |
|---|---|---|
| `AOIName` | Str | 注册时传入的区域名 |
| `isEnter` | Bool | 进入为 `True`，离开为 `False` |
| `entityId` | Str | 实体 ID |
| `identifier` | Str | 实体类型，例如 `minecraft:player` |
| `entityType` | Int | EntityType 枚举 |
| `dimension` | Int | 所在维度 |
| `pos` | Tuple | 实体位置，**仅进入时有** |

`identifier` 只说明实体类型，不能区分个体；要区分个体用 `entityId`。离开时没有 `pos`，不要读取。

```hpl
'
zone/on_entity() -> Bool
'
if {func, maps.get(args, 'isEnter')}:
    '进入：读取 entityId、pos'
else:
    '离开：不要读取 pos'
fi
return True
```

---

### 8.2 注册示例

```hpl
'
zone/create() -> Bool
'
aabb = {func, tuple.new(0, 0, 0, 10, 10, 10)}
_ = {func, world.CreateEntityAOI(0, 'spawn_zone', aabb, 'zone/on_entity')}
return True
```

---

### 8.3 注意

- 创建 AOI 时，区域内原有实体会各触发一次进入回调。
- 回调中的异常会被接口层静默吞掉，需要自己记录错误。
- 区域长或宽超过 2000 格时不支持，需要自行分割。
- 重启服务器后所有 AOI 都会消失，需要重新注册。
- 删除后不能在同一 tick 重建同名 AOI，要至少隔 1 tick 或换名。
- 区域固定且需要精确触发时用 AOI；区域跟着任务移动时用常驻任务轮询。
- 服务器环境中，玩家在区域内退出世界会触发 `isEnter: False`，重新加入并出现在区域内会触发 `isEnter: True`。

---

## 9. CreateProjectileEntity

`world.CreateProjectileEntity(spawnerId, entityIdentifier, param)` 直接创建并发射抛射物。第三个参数 `param` 是 `Ptr[Map] / Ptr[None]`，用来覆盖抛射物生成时的初始参数；整个参数可以省略，省略时使用引擎默认值。

```text
world.CreateProjectileEntity(spawnerId: Str, entityIdentifier: Str, param: Ptr[Map] / Ptr[None] = None) -> Ptr[Str]
```

`spawnerId` 是创建者的实体 ID；`entityIdentifier` 是抛射物的 identifier，例如 `minecraft:snowball`。返回指向抛射物实体 ID 的句柄；创建失败时是指向 `'-1'` 的句柄。

`param` 可以直接省略；要显式传 None，用 `object.make_none()`（HPL 没有 `None` 字面量）。

### 9.1 字段

| 字段 | 类型 | 含义 | 缺省 |
|---|---|---|---|
| `position` | Tuple | 初始位置 | 创建者的眼高 |
| `direction` | Tuple | 初始朝向 | 创建者的视线方向；根据实体 JSON 配置，可能会带有随机散布 |
| `power` | Float | 投掷的力量值 | 取实体 JSON 配置中的值 |
| `gravity` | Float | 重力因子 | 取实体 JSON 配置中的值 |
| `damage` | Float | 伤害值 | 取实体 JSON 配置中的值 |
| `targetId` | Str | 目标实体 ID；指定后类似潜影贝追踪弹 | 不指定 |
| `isDamageOwner` | Bool | 是否伤害创建者 | `False` |
| `auxValue` | Int | 特殊值；只对原生弓箭、喷溅药水有效 | 0 |

---

### 9.2 角度转向量

`entity.GetRot` 返回 `(pitch, yaw)`，单位是角度。把两个角度转为弧度后，单位方向向量为：

```hpl
rot   = {func, entity.GetRot(spawnerId)}
pitch = {func, math.radians({func, tuple.get(rot, 0)})}
yaw   = {func, math.radians({func, tuple.get(rot, 1)})}
dx    = 0 - {func, math.sin(yaw)} * {func, math.cos(pitch)}
dy    = 0 - {func, math.sin(pitch)}
dz    = {func, math.cos(yaw)} * {func, math.cos(pitch)}
direction = {func, tuple.new(dx, dy, dz)}
```

计算出的 `direction` 可用 `maps.ptr_set` 写进参数映射的 `direction` 字段，以避免随机散布。

---

## 10. CreateExplosion

`world.CreateExplosion` 在指定位置生成一次爆炸。

```text
world.CreateExplosion(
  pos: Ptr[Tuple],
  radius: Int,
  fire: Bool,
  breaks: Bool,
  sourceId: Str,
  playerId: Str
) -> Ptr[Bool]
```

| 参数 | 含义 |
|---|---|
| `pos` | 爆炸位置 |
| `radius` | 爆炸威力，数值越大范围越大；可对照原版 TNT 的爆炸威力 4 |
| `fire` | 是否带火 |
| `breaks` | 是否破坏方块 |
| `sourceId` | 爆炸伤害源的实体 ID；可以传 `'-1'` 表示没有明确的伤害源 |
| `playerId` | 爆炸的创建者/归属实体 ID |

给 `CreateExplosion` 的 `sourceId` 传 `'-1'` 是允许的。但爆炸触发的 `DamageEvent` 里，`args['srcId']` 会变成引擎临时分配的 ID，不是 `'-1'`，也不是有效实体 ID。

---

## 11. getEntitiesOrBlockFromRay

`world.getEntitiesOrBlockFromRay` 从指定位置沿方向向量发出一条射线，返回射线上碰到的实体或方块。

```text
world.getEntitiesOrBlockFromRay(
  dimensionId: Int,
  pos: Ptr[Tuple],
  direction: Ptr[Tuple],
  distance: Int = 16,
  isThrough: Bool = False,
  RayFilterType: Int = 1
) -> Ptr[Slice[Map]]
```

| 参数 | 含义 |
|---|---|
| `dimensionId` | 射线所在维度 |
| `pos` | 射线起点 |
| `direction` | 射线方向的单位向量，不是 `GetRot` 的角度元组 |
| `distance` | 射线长度，单位为格，默认 16 |
| `isThrough` | `False` 只返回第一个碰撞；`True` 返回穿过的全部命中 |
| `RayFilterType` | `1` 只检测实体，`2` 只检测方块，`3` 同时检测；默认 `1` |

`direction` 从 `entity.GetRot` 的 `(pitch, yaw)` 换算成单位向量的方法见 [角度转向量](#92-角度转向量)。

### 11.1 返回

返回 `Ptr[Slice[Map]]`，命中按距离升序排列。没有命中时，HPL 接口返回指向 `None` 的句柄，读取前先用 `object.is_none` 判断。

命中项的公共字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `type` | Str | `'Entity'` 或 `'Block'` |
| `identifier` | Str | 实体的 identifier 或方块的 identifier |
| `hitPos` | Tuple | 精确的碰撞坐标 |

按 `type` 追加的字段：

| `type` | 字段 | 类型 | 说明 |
|---|---|---|---|
| `'Entity'` | `entityId` | Str | 命中实体的 ID |
| `'Block'` | `pos` | Tuple | 命中方块的坐标 |

`hitPos` 是碰撞点的浮点坐标；`'Block'` 的 `pos` 是方块坐标，两者不要混用。
