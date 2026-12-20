# HPL 注解处置记录

> 2026-10-30 从 `LANGUAGE/EVENTS/` 抽出 11 条 `**HPL 注解**` 集中审核。
> 审核结果：多数已改写并入事件条目（描述 / 参数 / 备注），少数按“不修改”处置；原注解块不再保留。
> 本文件仅作留档，可随时删除。

## 处置一览

| # | 分类 | 事件 | 处置 | 落点 |
|---|---|---|---|---|
| 1 | 世界 | AddServerPlayerEvent | 并入 | 备注：`GetPlayerList` 延迟 1 刻；实体未加载、不可被选择器选中、约 20 刻后恢复 |
| 2 | 世界 | ExplosionServerEvent | 不修改 | — |
| 3 | 世界 | GlobalCommandServerEvent | 并入 | 备注：此事件下用 `SetCommand` 会递归 |
| 4 | 世界 | OnSimTickServerEvent | 并入 | 补全为完整条目：服务端 / 描述（20 tick）/ 参数 / 返回值 |
| 5 | 世界 | PlayerIntendLeaveServerEvent | 不修改 | — |
| 6 | 实体 | MobDieEvent | 并入 | 参数表 `attacker` 说明（无击杀者时为 `'-1'`） |
| 7 | 实体 | ProjectileDoHitEffectEvent | 并入 | 备注：取消后携带原动量穿过 |
| 8 | 方块 | EntityPlaceBlockAfterServerEvent | 不修改 | — |
| 9 | 物品 | ServerItemTryUseEvent | 改写 | 并入 `ServerItemUseOnEvent` 备注，改为“一般会同步抛出”，保留不确定性 |
| 10 | 物品 | ServerItemUseOnEvent | 部分并入 | 原生方块清单扩充；限频提示未并入 |
| 11 | 玩家 | PlayerPermissionChangeServerEvent | 不修改 | — |

## 附：未并入的原文

```text
# 世界 / ExplosionServerEvent
- 事件触发时原版爆炸伤害已经发生；`blocks.cancel` 只控制方块是否被破坏。
- 在此事件中再用命令造成伤害属于附加伤害，会与原版伤害叠加。

# 世界 / PlayerIntendLeaveServerEvent
- 此事件中玩家可执行指令、可被选择器选中，不受进出限制。

# 方块 / EntityPlaceBlockAfterServerEvent
- 此事件不可取消（无 `cancel` / `ret`）；需要拦截请用 `ServerItemUseOnEvent`。

# 玩家 / PlayerPermissionChangeServerEvent
- `permissionLevel`：0=访客，1=成员，2=管理员，3=服主。
- `changeCause`：1=接口，2=命令，3=UI，4=Cocos。

# 物品 / ServerItemUseOnEvent（未并入的那一条）
- 手持非可放置物品长按方块时，每秒数百次触发，远超 20/s；回调必须轻量或限频。
```
