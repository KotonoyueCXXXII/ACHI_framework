# CreateExplosion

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
