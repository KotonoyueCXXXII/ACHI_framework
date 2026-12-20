# CreateEntityAOI

AOI（感应区域）用 `world.CreateEntityAOI` 注册一个固定的长方体区域。实体进入或离开区域时，会调用指定的自定义函数。

```hpl
world.CreateEntityAOI(dimension: Int, name: Str, aabb: Ptr[Tuple], funcName: Str) -> Ptr[Bool]
world.DeleteEntityAOI(dimension: Int, name: Str) -> Ptr[Bool]
```

`aabb` 有六个浮点数元素，依次是 `minX、minY、minZ、maxX、maxY、maxZ`。`name` 是区域名，`funcName` 是回调函数名。

## 回调参数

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

## 注册示例

```hpl
'
zone/create() -> Bool
'
aabb = {func, tuple.new(0, 0, 0, 10, 10, 10)}
_ = {func, world.CreateEntityAOI(0, 'spawn_zone', aabb, 'zone/on_entity')}
return True
```

## 注意

- 创建 AOI 时，区域内原有实体会各触发一次进入回调。
- 回调中的异常会被接口层静默吞掉，需要自己记录错误。
- 区域长或宽超过 2000 格时不支持，需要自行分割。
- 重启服务器后所有 AOI 都会消失，需要重新注册。
- 删除后不能在同一 tick 重建同名 AOI，要至少隔 1 tick 或换名。
- 区域固定且需要精确触发时用 AOI；区域跟着任务移动时用常驻任务轮询。
