# CreateProjectileEntity

`world.CreateProjectileEntity(spawnerId, entityIdentifier, param)` 直接创建并发射抛射物。第三个参数 `param` 是 `Ptr[Map] / Ptr[None]`，用来覆盖抛射物生成时的初始参数；整个参数可以省略，省略时使用引擎默认值。

```text
world.CreateProjectileEntity(spawnerId: Str, entityIdentifier: Str, param: Ptr[Map] / Ptr[None] = None) -> Ptr[Str]
```

`spawnerId` 是创建者的实体 ID；`entityIdentifier` 是抛射物的 identifier，例如 `minecraft:snowball`。返回指向抛射物实体 ID 的句柄；创建失败时是指向 `'-1'` 的句柄。

`param` 可以直接省略；要显式传 None，用 `object.make_none()`（HPL 没有 `None` 字面量）。

## 字段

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

## 角度转向量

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
