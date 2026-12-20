# ExtraData

ExtraData（自定义数据）是服务端以实体 id 或 levelId 为宿主、以键值对形式持久化保存自定义数据的存储机制

## 存储模型

| 层 | 位置 | 说明 |
|---|---|---|
| 缓存 | 进程内存，`{id: {key: value}}` | API 只读写这一层 |
| 磁盘 | 世界存档 LevelDB |  NBT 内的 `scriptData` 键 |

`scriptData` = `{__type__: 8, __value__: MessagePack 二进制串}`。ExtraData 一经设定，即便删除所有键，也不会彻底消失，会以空字典形式存在。

加载规则如下：
  - 世界被打开时，载入世界级 ExtraData 至缓存（若有）。
  - 实体被加载（玩家加入游戏）时，载入该实体（玩家）的 ExtraData 至缓存（若有）。
  - 实体被卸载（玩家退出游戏）后，缓存中的 ExtraData 不会被删除，此时不应修改，因为实体重新被加载（玩家重新加入游戏）会导致缓存被整份覆盖。
  - 缓存中的 ExtraData 由 MessagePack 反序列化而来，会有类型损失，比如 OrderedDict → Dict。
  - 玩家退出后，它的 ExtraData 缓存会自动落盘，与普通实体或者世界的 ExtraData 不同。
  - 世界被关闭后，缓存会被全部丢弃，重启后以上述规则重载。

---

## 数据写入

| ID | 形如 |
|---|---|
| 实体（玩家/生物/盔甲架） | `'-8589934591'` |
| 虚拟实体（不存在的 id） | `'custom_name'` |
| 世界（`GetLevelId()`） | `'vxlsI5N6k2s='` |

使用虚拟实体 ID 读写 ExtraData 时，与落盘搭边的接口都会返回 False——SetExtraData(..., autoSave=True)、CleanExtraData(...)、SaveExtraData(...)——效果上，只更改缓存内容。

| API | 行为 |
|---|---|
| `SetExtraData` | 以键值形式写入数据；若指定 `autoSave=True`（默认），视为对该实体调用一次 `SaveExtraData` |
| `CleanExtraData` | 删除指定键，并对该实体调用一次 `SaveExtraData` |
| `SaveExtraData` | 落盘被 `SetExtraData` 写入或更新过的键，以及被 `CleanExtraData` 删除的键 |

---

## 读取

| API | 行为 |
|---|---|
| `GetExtraData` | 获取 ExtraData，返回指定键所对应的值 |
| `GetWholeExtraData` | 获取 ExtraData，返回全部数据 |

在缓存中 ExtraData 本质就是一个 Map[Str, Map]，`GetWholeExtraData` 返回 ID 所对应的整个字典；`GetExtraData` 只返回字典的其中一个键的值。这两个接口均直接返回缓存中对象的引用——可以直接通过别名修改缓存——再次获取数据时，能够看到更改。

值得注意的是虽然通过引用可以直接修改缓存，但是这些改动无法通过 `SaveExtraData` 保存。这是因为 ExtraData 存在**脏键机制**，只有通过 `SetExtraData` 或者 `CleanExtraData` 改动过的键才会被 `SaveExtraData` 保存。

---

## 性能

64MB 数据量下：

| 操作 | 耗时 |
|---|---:|
| `SetExtraData(autoSave=False)` | ≈0 ms |
| `GetExtraData` / `GetWholeExtraData` | ≈0 ms |
| `SaveExtraData` | 32 ms |
| `SetExtraData(autoSave=True)` | 29 ms |
| `CleanExtraData`（缓存另有 64MB） | 29 ms |
| `CleanExtraData`（删掉 64MB 键后） | 3 ms |

> 测试环境：AMD Ryzen 9 9955HX 16-Core Processor (2.50 GHz)
