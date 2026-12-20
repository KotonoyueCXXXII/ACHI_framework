# getEntitiesOrBlockFromRay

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

`direction` 从 `entity.GetRot` 的 `(pitch, yaw)` 换算成单位向量的方法见 [CreateProjectileEntity.md](CreateProjectileEntity.md#角度转向量)。

## 返回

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
