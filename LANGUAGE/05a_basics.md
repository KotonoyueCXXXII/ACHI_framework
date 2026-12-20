# 05a — 目标、数据、事件与文本

> 本章把前面几篇的规则用于具体功能：目标管理、ExtraData、常用事件与文本展示。语法、运行时与接口签名仍见 01–04。

---

## 1. 目标管理

> 目标管理讨论脚本怎样指代目标，并在之后继续作用于同一个实体。

### 1.1 了解目标

#### 实体

实体是引擎在世界中维护的、有位置和行为的动态对象；玩家、生物、掉落物、抛射物、经验球等都是实体。脚本不直接持有实体对象，只能通过实体 ID（形态为有符号数字字符串）调用相关接口来读写实体状态。

实体的加载情况会随区块加载情况变化，这种变化不是同步的——区块在卸载后，实体通常要晚 1~5 tick 才会彻底卸载或销毁；区块重载后，实体通常要晚 1~5 tick 才会彻底加载。

一般来说，以玩家为中心——一个区块是否加载取决于渲染距离；一个区块是否模拟取决于模拟距离。

| 模拟 | 加载 | 特性 |
|---|---|---|
| ✅ | ✅ | **正在运行区块刻的区块**：重力与物理、生物 AI、方块与流体更新和生物生成等全部实时运行。 |
| ❌ | ✅ | **停止运行区块刻的区块**：游戏刻冻结，但可以通过接口读写实体或方块的状态。在这里命令只可读写实体状态，无法读写方块状态。 |
| ❌ | ❌ | **区块已被卸载**：无法获取与更改方块与实体的任何状态，在引擎视角下区块内实体已经被销毁。 |

玩家重新加入游戏或实体恢复加载时，它们的 ID 与卸载前保持一致。一个实体是否能够恢复加载取决于它的持久性：

- **模拟持久性**：实体是否会因为与玩家距离过远而销毁（`entity.IsPersistent` / `entity.SetPersistent`）。为假时，在模拟区块内并且与玩家的距离超过一定阈值时有概率会被销毁。大多数实体默认没有模拟持久性。
- **重载持久性**：实体所在区块卸载后，是否能够在区块重载或世界重启时恢复加载（`entity.SetPersistence`）。为真时实体只是随区块卸载，重载后恢复；为假时随区块卸载永久销毁。大多数实体默认具备重载持久性。

还有一层特例：以 `CreateEngineEntityByTypeStr` 创建实体时：

- 若指定 `isNpc=True`，产生的实体直接具备两层持久性，但是关闭游戏却会导致它们被永久销毁。
- 若指定 `isGlobal=True`，产生的实体在已加载区块停止模拟时，维持游戏刻更新，但仍然会随区块卸载。

#### 玩家

玩家是实体，`playerId` 就是玩家的 `entityId`。玩家的 `identifier` 为 `minecraft:player`，在 `EntityType` 中属于 `Mob`。多数通用 `entity.*` 接口也接受玩家 ID，但玩家额外有 `player.*` 接口和状态（游戏模式、权限、背包、经验、饥饿、重生、飞行等）。

---

### 1.2 获取目标

#### 获取实体 ID

大多数接口要求传入实体 ID 作为参数，所以在调用之前，必须先拿到目标的 ID。大部分情况下，实体 ID 可以通过入口提供的参数、命令上下文得到。无法直接得到 ID 时，也可以使用 API 进行获取：

- `world.GetPlayerList()`：所有玩家的 ID。
- `world.GetEngineActor()`：已加载的非玩家实体，返回以实体 ID 为键的映射。
- `world.GetEntitiesInSquareArea(start, end, dimensionId)`：指定维度的包围盒；`end` 必须大于 `start`，否则为空。
- `world.GetEntitiesAround(entityId, radius, filters)`：以实体为中心的立方范围；`filters` 必填，不过滤传 `object.make_none()`；候选实体 `other`，中心实体 `self`。
- `entity.GetEntitiesBySelector(entityId, selector)`：按原生选择器查 ID；`entityId` 是参考实体，不需要时传 `'-1'`；最多覆盖已加载实体。

**GetEntitiesAround 过滤器示例：**

```hpl
FILTERS_JSON = '
{
    "any_of": [
        {
            "subject": "other",
            "test": "is_family",
            "value": "player"
        },
        {
            "test": "has_equipment",
            "domain": "head",
            "subject": "other",
            "operator": "not",
            "value": "carved_pumpkin"
        }
    ]
}
'
filters      = {func, json.loads(FILTERS_JSON)}
targets      = {func, world.GetEntitiesAround(entityId, 100, filters)}
```

> 过滤器的字段和逻辑分组说明见 Minecraft 基岩版官方文档：[Entity Documentation - Filters](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/entityreference/examples/cliententitydocumentation/cliententityfilters?view=minecraft-bedrock-stable)。

#### 命令上下文

命令执行有两种方式，一种是直接使用 `{command, ...}` 表达式，另一种是调用 `world.SetCommand` 接口——前者需要命令上下文，后者只需要实体 ID。

所执行的命令不需要明确的执行者和位置时，直接 `{func, command.fast_set('@p', True)}` 然后 `{command, cmd}` 即可。不依赖位置的命令要么用绝对坐标，要么写成 `execute as @a[...] at @s run ...`，把定位交给命令系统逐玩家重新锚定。

需要明确执行者或者一次性执行多条指令时，建议直接使用 `world.SetCommand` 接口，通常性能更好。

---

### 1.3 管理目标

#### 标记目标

标记目标有多种方式，tag 或者计分板是最直观的方式，并且直接与游戏原生的指令系统互通。但它们都有一个缺点，那就是玩家下线时，没有办法再读写它们了。

实体的 ExtraData 同样不支持离线玩家，但它支持 Python 容器，能够存储更加复杂的数据。真正不受玩家是否上线或实体是否加载所影响的是世界级 ExtraData，它适合存储全局的、需要在玩家下线后调取的数据。

#### 校验目标

大部分 HPL 调用在实体活动时产生，所以一般不需要校验玩家是否在线或实体是否加载。真正需要警惕的是以下几个方面：

- **表单从弹出到提交之间存在时差**：如果表单在渲染时所呈现的内容存在时效性，而提交时又要通过该内容完成响应，就有可能导致所见非所得的情况发生，建议在渲染时同步保存内容快照。
- **将实体作为任务目标的情况下，目标状态可能突然变化**：以异步函数追踪实体目标时，目标可能突然下线或卸载，需要在函数中加入校验逻辑。

HPL 是解释型语言，且由另一种解释型语言实现，本身极慢；并且作为嵌入式语言在调用引擎接口时还会有通讯延迟。写码时不要盲目防御，多分析一下入口的特性，仅在关键节点校验目标活性，尽量少调用引擎接口，以提升性能。

---

## 2. ExtraData

ExtraData（自定义数据）是服务端以实体 id 或 levelId 为宿主、以键值对形式持久化保存自定义数据的存储机制

### 2.1 存储模型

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

### 2.2 数据写入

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

### 2.3 读取

| API | 行为 |
|---|---|
| `GetExtraData` | 获取 ExtraData，返回指定键所对应的值 |
| `GetWholeExtraData` | 获取 ExtraData，返回全部数据 |

在缓存中 ExtraData 本质就是一个 Map[Str, Map]，`GetWholeExtraData` 返回 ID 所对应的整个字典；`GetExtraData` 只返回字典的其中一个键的值。这两个接口均直接返回缓存中对象的引用——可以直接通过别名修改缓存——再次获取数据时，能够看到更改。

值得注意的是虽然通过引用可以直接修改缓存，但是这些改动无法通过 `SaveExtraData` 保存。这是因为 ExtraData 存在**脏键机制**，只有通过 `SetExtraData` 或者 `CleanExtraData` 改动过的键才会被 `SaveExtraData` 保存。

---

### 2.4 性能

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

---

## 3. 事件

只列常用服务端事件和最容易踩的点。完整字段、备注和全部事件见 [事件索引](EVENTS/目录.md)。

事件名里的 Before/After 只是线索，以各条目的“触发时机”和备注为准。

### 3.1 常用事件

| 事件 | 对应操作 | 要点 |
|---|---|---|
| `AddServerPlayerEvent` | 玩家加入 | 此时玩家已经 `IsEntityAlive`，但还没进入 PlayerList；`GetPlayerList` 需要延迟 1 tick 才能查到，而且要至少 20 tick 后命令选择器才能选中该玩家。 |
| `PlayerIntendLeaveServerEvent` | 玩家即将被删除 | 此时仍能读取玩家状态，也能执行命令。 |
| `ServerPlayerTryDestroyBlockEvent` | 玩家左键破坏方块 | 即将破坏时触发；`cancel=True` 取消破坏，`spawnResources=False` 取消掉落物。 |
| `ServerItemUseOnEvent` | 玩家右击方块使用物品，包括放置等行为 | 取消使用用 `ret=True`；在某些情况下会按客户端帧率触发，回调要轻量、避免重复生效。 |
| `ServerItemTryUseEvent` | 玩家右击尝试使用物品，无论是否对着方块 | 设置 `cancel=True` 取消物品使用；不能取消对方块的使用行为，这类行为要用 `ServerItemUseOnEvent` 的 `ret`。 |

---

### 3.2 其他常用事件

| 事件 | 对应操作 |
|---|---|
| `ServerBlockUseEvent` | 玩家右击自定义方块，或通过 `AddBlockItemListenForUseEvent` 监听了使用行为的原版方块；该事件按 tick 执行。 |
| `PlayerAttackEntityEvent` | 玩家攻击实体；服务端可以 `cancel`，也可以改 `damage` 并设置 `isValid=1`。 |
| `ServerChatEvent` | 玩家发送聊天消息；可以 `cancel`。 |
| `DamageEvent` | 实体受伤前触发；可改 `damage`、`knock`、`ignite`。爆炸伤害的 `srcId` 不是有效实体 ID，见 [CreateExplosion](05d_api.md#10-createexplosion)。 |
| `MobDieEvent` | 实体死亡时触发。 |
| `ProjectileDoHitEffectEvent` | 抛射物碰撞时触发；取消的只是碰撞效果。 |
| `PlayerRespawnFinishServerEvent` | 玩家复活完毕；需要切维度或改属性时优先用这个。 |

---

## 4. 文本展示

文本展示把文字送到玩家可见的界面。渠道决定谁能看到、显示在哪里、持续多久以及有哪些限制；命令可以用 `{command, ...}` 或 `world.SetCommand` 执行，构造与执行见 [目标管理](#1-目标管理)。

| 渠道 | 入口 | 位置 | 特征 |
|---|---|---|---|
| 聊天框 | `say`、`tell`、`tellraw` | 默认屏幕左上角折叠，可全屏查看详情 | 可查看历史消息，高频发送会被吞 |
| 标题 | `title`、`titleraw` | 屏幕中央、物品栏上方 | 可以是一次性提示后淡出，也可以通过循环执行长久显示 |
| 计分板侧栏 | `scoreboard objectives setdisplay sidebar` | 玩家屏幕侧边 | 全局，根据分数以升序或降序显示指定计分项下的目标以及分数，仅前十五项 |
| 名牌 | `entity.SetName`、`player.SetPlayerPrefixAndSuffixName` | 实体头顶 | 有空间位置，靠近才能查看 |
| 表单 | `customform show` | 覆盖玩家屏幕中心的界面 | 可展示，可交互，展示期间玩家无法移动和转动视角 |

### 4.1 文本格式

- 颜色和样式用 `§` 码，例如 `§6`、`§l`、`§r`；普通文本与 `rawtext` 的 `text` 都可以包含它。
- 需要多行、颜色组合或 JSON 时，聊天使用 `tellraw`，标题使用 `titleraw`。
- 动态内容拼入 JSON 前必须转义，可用 `json.fast_dumps(str)` 返回带引号的 JSON 字符串：

```hpl
cmd = 'tellraw @a {"rawtext":[{"text":' + {func, json.fast_dumps(msg)} + '}]}'
```

#### 字符宽度

字符宽度由字体决定，适用于任意文本。以下按 MC 字体测量：

| 格/字 | 1 格约合 | 字符 |
| --- | --- | --- |
| 0.054 | 18.5 | `! , . : ; i` |
| 0.080 | 12.5 | `'`、反引号、空格、`l` |
| 0.107 | 9.3 | 空格、`I [ ] t` |
| 0.134 | 7.5 | `" ( ) * < > f k { }` |
| 0.161 | 6.2 | 数字、`A`–`Z`（`I` 除外）、多数小写、`# $ % & + - / \ ^ _ = ?` |
| 0.188 | 5.3 | `@ ~` |
| 0.22 | 4.5 | 汉字、全角字符 |
| 0.05–0.08 | 13–20 | CJK 标点 `。 ， 、 ； ：` |

> 格：若有与摄像机距离相等的方块和名牌各一个，格为名牌相对于该方块的大小。该表反映 MC 字体不同字符的相对宽度差异，适用于任意文本。

#### 字符图样

文本可使用制表线框、几何图形、箭头、勾选、星标、花饰、带圈数字、数学符号、全角标点；例如 `─`、`■`、`→`、`★`。彩色 Emoji 和 ZWJ 组合会显示为方框；未知的 `:名称:` 会原样显示文本。

常用短代码图标：

| 代码 | 含义 | 代码 | 含义 |
|---|---|---|---|
| `:heart:` | 心 | `:shank:` | 鸡腿 |
| `:armor:` | 胸甲 | `:minecoin:` | 币 |
| `:wood_pickaxe:` | 木镐 | `:wood_sword:` | 木剑 |
| `:crafting_table:` | 工作台 | `:furnace:` | 熔炉 |
| `:camera:` | 相机 | `:code_builder_button:` | 机器人 |
| `:solid_star:` | 实心星 | `:hollow_star:` | 空心星 |
| `:craftable_toggle_on:` | 开关开启 | `:craftable_toggle_off:` | 开关关闭 |

> 图标短代码参考：[Bedrock Wiki: Intro to Emojis](https://wiki.bedrock.dev/text/emojis)。

键位图标：`:_input_key.jump:`、`:_input_key.sneak:`、`:_input_key.sprint:`、`:_input_key.forward:`，按当前绑定渲染。

---

### 4.2 聊天框

`say` 会直接将参数作为一个整体——引号不会保护参数，而会原样显示。以 `[` 开头的消息、以及 `*` 后紧跟内容的消息会被解析器拆坏并静默失败。建议在使用 `say` 指令时，仅发送纯文本无符号消息。输出多行的复杂内容，用 `tellraw` 更稳定。

```text
say <message>
tell <player: target> <message: string>
tellraw <player: target> <rawMessage: string>
```

> 网易特性：聊天栏发送频率超过约每秒 5 条会被吞，发送多条消息时，可以合并为跨行的一条消息。

---

### 4.3 标题

`title`（主标题）与 `subtitle`（副标题）显示在屏幕中央，每行居中；`actionbar` 显示在物品栏上方，每行左对齐。`title` 字体最大，`subtitle` 次之，`actionbar` 最小。

```text
title <player: target> <titleLocation: title|subtitle|actionbar> <titleText: string>
title <player: target> times <fadeIn: int> <stay: int> <fadeOut: int>
titleraw <player: target> <titleLocation: title|subtitle|actionbar> <rawTitle: string>
```

`title` 和 `subtitle` 存在淡入淡出效果，在循环执行时，容易发生闪烁问题。使用 `times` 子命令调整后可获大幅改善：

```hpl
_ = {command, 'title @s times 0 60 0'}
_ = {command, 'titleraw @s title {"rawtext":[{"text":"' + text + '"}]}'}

```

`actionbar` 没有淡入淡出规则，循环执行时无闪烁问题，天然适合循环执行：

```hpl
'
snowball_menu_home/session(
  prev: Int,
  sel: Int
) -> Task
'

'==== 标识取自上下文，状态取自实参 ===='
pid  = {func, command.get_executor()}
prev = {func, tuple.get(args, 0)}
sel  = {func, tuple.get(args, 1)}

'==== 选项枚举 ===='
TP   = 0
SHOP = 1
SET  = 2

'==== 玩家离线即终止 ===='
if not {func, object.deref({func, world.IsEntityAlive(pid)})}:
    return True
fi

'==== 抬头 87° 即确认当前选项 ===='
rot = {func, entity.GetRot(pid)}
if {func, tuple.get(rot, 0)} <= -87.0:
    if sel == TP:
        {func, function.call('snowball_menu_tp/session', -1, 0)}
    elif sel == SHOP:
        '...'
    elif sel == SET:
        '...'
    fi
    return True
fi

'==== 读计数：键尚未建立时按 0 计 ===='
cntPtr = {func, entity.GetExtraData(pid, 'my_menu_system/snowball_throw_count')}
cnt    = 0
if not {func, object.is_none(cntPtr)}:
    cnt = {func, object.deref(cntPtr)}
fi

'==== 选项标记：先备三个空位，长度即选项数 ===='
marks = {func, slices.new('§8  ', '§8  ', '§8  ')}

'==== 首轮（prev = -1）只对齐计数，其后增加即前进一步 ===='
if prev >= 0 and cnt > prev:
    sel = {func, math.mod(sel + 1, {func, slices.length(marks)})}
fi
prev = cnt
_  = {func, slices.set(marks, sel, '§e▶ ')}
m0 = {func, slices.get(marks, 0)}
m1 = {func, slices.get(marks, 1)}
m2 = {func, slices.get(marks, 2)}

'==== 整屏：多行模板，{0} {1} {2} 依次取 m0 m1 m2 ===='
tpl   = '§6§l雪球菜单
§8────────────
{0}传送
{1}商店
{2}设置
§8────────────
§7扔雪球切换
'
panel = {func, strings.format(tpl, m0, m1, m2)}
cmd   = 'titleraw @s actionbar {"rawtext":[{"text":"' + panel + '"}]}'

'==== 显示、迭代 ===='
{func, world.SetCommand(cmd, pid)}
{func, gofn(3, 'snowball_menu_home/session', prev, sel)}
```

---

### 4.4 计分板侧栏

计分板可以把一个 objective 显示到 `sidebar`（屏幕右侧）、`list` 或 `belowname`；这里只讨论侧栏显示。

计分板侧栏会在顶部显示 objective 的 `displayName`，并列出持有者（玩家或虚拟名字）和各自的分数。适合常驻信息。

```text
scoreboard objectives add <objective: string> dummy [displayName: string]
scoreboard players set <player: target> <objective: string> <count: int>
scoreboard objectives setdisplay sidebar <objective: string> [sort: ascending|descending]
```

---

### 4.5 名牌

CustomName（自定义名称）是原版游戏机制，当生物拥有名称时，就会持有 Nameplate（名牌）。名牌是悬浮在生物头顶的文字面板，按 billboard 渲染，始终正对相机，遵循透视规则，近大远小。

| 对象 | 设置方式 | 名牌显示条件 |
|---|---|---|
| 普通生物 | `entity.SetName` | 准星指向该实体时 |
| 玩家 | `player.SetPlayerPrefixAndSuffixName` | 视野中存在该实体时，隔墙可见 |
| NPC | `entity.SetName` | 视野中存在该实体时，隔墙可见 |

#### 样式

名牌支持换行与颜色码，不限制单行字数与总行数，不会自动换行，每行居中，忽略空行。名牌带半透明黑色矩形背景板，文本颜色默认为白色；背景板宽度由最长的一行决定，覆盖每一行。

名牌的文本按摄像机距离缩放，一行文本高度约占 0.24 格。

名牌的常见用法之一是当展示板（一般使用 NPC），除了基本的静态内容，还能展示动态内容：通过 `entity.SetName` 反复改写文本，就能实时刷新内容。

示例——副本内的信息栏：

```hpl
'
sched/20/0/board() -> Bool

由全局调度器每 20 tick 调用，只读 board 数据并刷新 NPC 副本信息栏。
'

'==== 读取副本数据 ===='
worldId = {func, object.deref({func, world.GetLevelId()})}
board   = {func, entity.GetExtraData(worldId, 'dungeon/board')}
if {func, object.is_none(board)}:
    return True
fi
eid = {func, maps.get(board, 'eid')}

'==== 实体不在：生命周期的处理由 ensure_board 负责 ===='
if not {func, object.deref({func, world.IsEntityAlive(eid)})}:
    return True
fi

dungeonName = {func, maps.get(board, 'name')}
difficulty  = {func, maps.get(board, 'difficulty')}
teamCount   = {func, maps.get(board, 'teamCount')}
capacity    = {func, maps.get(board, 'capacity')}
minPlayers  = {func, maps.get(board, 'minPlayers')}
reward      = {func, maps.get(board, 'reward')}
revives     = {func, maps.get(board, 'revives')}

'==== 排行与状态 ===='
status = '§e:craftable_toggle_off: 等待中'
if {func, maps.get(board, 'isPlaying')}:
    status = '§a:craftable_toggle_on: 游戏中'
fi

stars = '§e' + ':solid_star:' * difficulty + '§7' + ':hollow_star:' * (5 - difficulty)

'==== 排版 ===='
rule = '§8' + '─' * 16
text = '§6§l:wood_sword: ' + dungeonName + '\n'
text = text + rule + '\n'
text = text + '§7难度  ' + stars + '\n'
text = text + '§7状态  ' + status + '\n'
text = text + {func, strings.format('§7人数  §f{0}/{1} 人  §8│ §7最低 §f{2} 人可开局\n', teamCount, capacity, minPlayers)}
text = text + {func, strings.format('§7奖励  §e:minecoin: {0}   §7复活 §f:heart: ×{1}\n', reward, revives)}
text = text + rule + '\n'
text = text + '§e§l排行榜\n'

'==== 排行榜 ===='
ranking = {func, maps.ptr_get(board, {func, object.ref('leaderboard')})}
for i, 5:
    entry      = {func, slices.ptr_get(ranking, i)}
    playerName = {func, maps.get(entry, 'name')}
    score      = {func, maps.get(entry, 'score')}
    text = text + {func, strings.format('§e{0}. §f{1} §e{2} 分\n', i + 1, playerName, score)}
rof

'==== 更新 ===='
{func, entity.SetName(eid, text)}
return True
```

```hpl
'
sched/20/10/ensure_board() -> Bool

维护副本信息栏的 NPC：区块加载后检查实体，必要时重建并更新 board 数据的 eid。
'
MAX_MISSES = 3

'==== 区块尚未加载：下个周期再查 ===='
pos    = {func, tuple.new(0, 64, 0)}
rot    = {func, tuple.new(0, 0)}
loaded = {func, object.deref({func, world.CheckChunkState(0, pos)})}
if not loaded:
    return True
fi

'==== 读取副本数据 ===='
worldId = {func, object.deref({func, world.GetLevelId()})}
board   = {func, entity.GetExtraData(worldId, 'dungeon/board')}
if {func, object.is_none(board)}:
    return True
fi
eid = {func, maps.get(board, 'eid')}

'==== 实体正常：清零连续缺失计数 ===='
if {func, object.deref({func, world.IsEntityAlive(eid)})}:
    _ = {func, maps.set(board, 'missCount', 0)}
    return True
fi

'==== 实体不在：连续缺失达到上限就重建 ===='
missing = 0
if {func, maps.exist(board, 'missCount')}:
    missing = {func, maps.get(board, 'missCount')}
fi
missing = missing + 1
if missing < MAX_MISSES:
    _ = {func, maps.set(board, 'missCount', missing)}
    return True
fi

_ = {func, maps.set(board, 'missCount', 0)}

'==== 宽限耗尽：创建新的 NPC 并更新 eid ===='
eid = {func, object.deref({func, world.CreateEngineEntityByTypeStr('minecraft:npc', pos, rot, 0, False)})}
_ = {func, maps.set(board, 'eid', eid)}
_ = {func, entity.SetExtraData(worldId, 'dungeon/board', board, True, False)}
return True
```

- 两个周期函数：`sched/20/0/board` 负责刷新名牌；`sched/20/10/ensure_board` 负责维持 NPC 的存活。`board` 数据的 `eid`、`missCount` 只由维护函数写入。

- 重建分支里的 `entity.SetExtraData(worldId, 'dungeon/board', board, True, False)` 会把新 `eid` 标脏，但不会立即落盘。由单独的定时任务调用 `entity.SaveExtraData(worldId)` 落盘即可。
