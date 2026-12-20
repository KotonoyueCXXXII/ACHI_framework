# 05c — 调度与异步

> 本章讲两种调度方式：全局调度器按固定周期调用函数，`gofn` 让函数按自己的节奏继续运行。规则与语法见 01–04。

---

## 6. 全局调度器

全局调度器是常驻在 `OnSimTickServerEvent` 上的回调函数，每 Tick 都会运行，他会自动发现符合要求的函数，并按照函数所声明的频率调用。

### 6.1 调度规则

周期函数的注册名必须是：

```text
sched/<period>/<phase>/<action>
```

| 字段 | 规则 |
|---|---|
| `sched/` | 保留前缀 |
| `period` | 周期，正整数 |
| `phase` | 相位，且 `0 <= phase < period` |
| `action` | 动作名，非空；`sched` 本身即模块，后面不再带其他模块 |

- 到期条件是 `tick % period == phase`。
- 维护一个每 Tick 累加的拍号作为调度依据
- 不符合规则的函数名直接跳过。
- 同拍多个函数的调用顺序不保证；需要先后依赖的逻辑应写进同一个函数。

---

### 6.2 实现

调度器状态放在虚拟实体 `my_system` 的 ExtraData 键 `global_scheduler/state` 下，以缓存形式读写。

```hpl
'
全局周期函数调度器

事件：OnSimTickServerEvent
函数名规则：sched/<period>/<phase>/<action>（不再带模块前缀）
函数表刷新：每 300 拍（15 秒）
'

'==== 状态容器：[tick, 函数名集合, 调度表] ===='
STATE_ID  = 'my_system'
STATE_KEY = 'global_scheduler/state'
PREFIX    = 'sched/'
SCAN_GAP  = 300

IDX_TICK  = 0
IDX_NAMES = 1
IDX_TASKS = 2

state = {func, entity.GetExtraData(STATE_ID, STATE_KEY)}
if {func, object.is_none(state)}:
    state = {func, slices.new(0, 0, 0)}
    {func, slices.ptr_set(state, IDX_NAMES, {func, set.new()})}
    {func, slices.ptr_set(state, IDX_TASKS, {func, slices.new()})}
    {func, entity.SetExtraData(STATE_ID, STATE_KEY, state, True, False)}
fi

tick = {func, slices.get(state, IDX_TICK)}

'==== 每 15 秒刷新函数表 ===='
if {func, math.mod(tick, SCAN_GAP)} == 0:

    current = {func, function.list()}
    cached  = {func, slices.ptr_get(state, IDX_NAMES)}
    diff    = {func, set.symmetric_difference(current, cached)}
    if {func, set.length(diff)}:
        tasks = {func, slices.new()}
        names = {func, slices.cast(current)}
        for i, {func, slices.length(names)}:
            name = {func, slices.get(names, i)}
            if not {func, strings.startswith(name, PREFIX)}:
                continue
            fi
            parts     = {func, strings.split(name, '/')}
            partCount = {func, slices.length(parts)}
            if partCount != 4:
                continue
            fi
            periodText = {func, slices.get(parts, 1)}
            phaseText  = {func, slices.get(parts, 2)}
            if not {func, strings.isdigit(periodText)} or not {func, strings.isdigit(phaseText)}:
                continue
            fi
            if {func, slices.get(parts, partCount - 1)} == '':
                continue
            fi
            period = int(periodText)
            phase  = int(phaseText)
            if period == 0 or phase >= period:
                continue
            fi
            _ = {func, slices.ptr_append(tasks, {func, tuple.new(name, period, phase)})}
        rof
        {func, slices.ptr_set(state, IDX_NAMES, current)}
        {func, slices.ptr_set(state, IDX_TASKS, tasks)}
    fi
fi

'==== 按拍调度 ===='
tasks = {func, slices.ptr_get(state, IDX_TASKS)}
for i, {func, slices.length(tasks)}:
    task = {func, slices.ptr_get(tasks, i)}
    if {func, math.mod(tick, {func, tuple.get(task, 1)})} == {func, tuple.get(task, 2)}:
        {func, function.try({func, tuple.get(task, 0)})}
    fi
rof

'==== 推进拍号 ===='
_ = {func, slices.set(state, IDX_TICK, tick + 1)}

return True
```

调度器本体作为 `OnSimTickServerEvent` 的事件代码注册：

```text
systemevent listen OnSimTickServerEvent scheduler/tick "<调度器代码>"
```

`<调度器代码>` 是占位符，把上面的代码原样填入引号内即可。

---

### 6.3 示例：全服公告轮播

函数名为 `sched/600/0/rotate`：周期 600 拍（约 30 秒），相位 0。

```hpl
'
sched/600/0/rotate() -> Bool

全服公告轮播：每 600 个调度拍随机发送一条公告，OnSimTickServerEvent 为 20 拍每秒，约 30 秒。
'

'==== 空服不处理 ===='
if {func, slices.length({func, world.GetPlayerList()})} == 0:
    return True
fi
_ = {func, command.fast_set('@p', True)}

'==== 公告列表：公告之间空行分隔 ===='
tpl  = '§e[提示] §f请阅读并遵守服务器规则。
§7违规行为将受到处理。

§e[提示] §f遇到问题请及时向管理员反馈。
§7感谢您的配合。

§e[提示] §f请勿破坏其他玩家的建筑。
§7请共同维护游戏环境。

§e[提示] §f欢迎来到本服。
§7祝您游戏愉快。'
msgs = {func, strings.split(tpl, '\n\n')}

'==== 发送 ===='
msg = {func, object.deref({func, random.choice(msgs)})}
cmd = 'tellraw @a {"rawtext":[{"text":"' + msg + '"}]}'
_   = {command, cmd}

return True
```

公告正文是固定的字面量，不含双引号、反斜杠；若正文来自变量，需要使用一次 `json.fast_dumps(msg)` 转义，避免其内容破坏指令中的 JSON 结构。

---

### 6.4 示例：日志缓冲队列

高频消息不能逐条 `tellraw`：聊天栏每秒超过 5 条会被吞。队列放在虚拟实体 `my_system` 的 `log_queue` 键下。周期 5 拍（约 4 条/秒），相位与其他任务错开，性能更优。

**出队（周期函数）**

`sched/5/2/flush` 无实参；队列不存在、队列为空或没有在线玩家时直接返回，消息留在队列中：

```hpl
'
sched/5/2/flush() -> Bool

日志缓冲队列：每 5 个调度拍从队头取一条消息广播；空服时保留队列。
'

STATE_ID  = 'my_system'
QUEUE_KEY = 'log_queue'

queue = {func, entity.GetExtraData(STATE_ID, QUEUE_KEY)}
if {func, object.is_none(queue)}:
    return True
fi
if {func, slices.length(queue)} == 0:
    return True
fi
if {func, slices.length({func, world.GetPlayerList()})} == 0:
    return True
fi
{func, command.fast_set('@p', True)}

'==== 出队 ===='
msg  = {func, slices.get(queue, 0)}
rest = {func, slices.sub(queue, 1, {func, slices.length(queue)})}
_    = {func, entity.SetExtraData(STATE_ID, QUEUE_KEY, rest, True, False)}

'==== 广播 ===='
cmd = 'tellraw @a {"rawtext":[{"text":' + {func, json.fast_dumps(msg)} + '}]}'
_   = {command, cmd}

return True
```

**入队（普通函数）**

`utils/enqueue` 通过实参接收消息，加 `HH:MM:SS` 时间前缀和换行后追加到队尾；调用方用 `function.call('utils/enqueue', msg)` 调用：

```hpl
'
utils/enqueue(
  msg: Str
) -> Bool

向日志缓冲队列追加一条消息，附 HH:MM:SS 时间前缀。
'

STATE_ID  = 'my_system'
QUEUE_KEY = 'log_queue'

'==== 时间前缀 ===='
msg = {func, tuple.get(args, 0)}
msg = {func, time.strftime('%H:%M:%S', {func, time.localtime()})} + '\n' + msg

'==== 入队 ===='
queue = {func, entity.GetExtraData(STATE_ID, QUEUE_KEY)}
if {func, object.is_none(queue)}:
    queue = {func, slices.new()}
    _     = {func, entity.SetExtraData(STATE_ID, QUEUE_KEY, queue, True, False)}
fi
{func, slices.append(queue, msg)}

return True
```

队列是内存态；空服时不出队，消息继续积压。入队侧只追加，出队侧每次用新 Slice 替换旧队列。

---

## 7. gofn

HPL 自定义函数不存在挂起与恢复的概念，一经调用就只能以阻塞 MC 服务端逻辑线程的方式运行。本章所讨论的异步，不是指编程语言本身所实现的能力，而是一种调度方式。

当函数需要执行一个异步操作时，它不会挂起，而是在未来登记一次对自身的调用（异步调用），然后终止运行。登记到期时，HVM 为该函数新开一次运行（异步运行），而状态以实参形式接收。从函数的视角看，它“调度”了自身的后续执行，而非被动地“挂起”等待。

运行间异步，运行内同步——这是 HPL 语境下“异步”的语义，语感只体现在两次运行之间的继承关系。

### 7.1 异步函数

异步函数的所有逻辑分支中，至少有一处 `gofn(delay > 0, funcName = 'self', ...)` 的调用。第一次调用之后，函数会自行迭代、发起后续调用，就此形成一个任务。

每一次运行是一次**迭代**，两次迭代之间相隔的时长是**节奏**；由异步调用所拉起的运行，称为**异步运行**。

任务由两件事定型：迭代几次，每次隔多久。

- **循环方式**——迭代几次：
  - **条件循环**：次数不固定，每轮迭代自行判断继续还是终止。
  - **计数循环**：次数固定，由一个计数决定，计数走完即终止。
- **轮询方式**——每次隔多久：
  - **定时轮询**：间隔固定。
  - **不定时轮询**：间隔不定，每次迭代各自决定下一次的间隔。

任务与目标的关系有两类：

- **会话**：实现目标的某个状态。状态开始时启动，状态结束时终止。
- **代理**：覆盖目标原本的行为，任务伴随目标的整个生命周期。

**示例——模拟一个地雷，在周围有玩家走动时，发生爆炸：**

```hpl
'
landmine/agent(
  x: Int,
  y: Int,
  z: Int
) -> Task
'

'==== 任务标识：三个整数，整个任务不变 ===='
x = {func, tuple.get(args, 0)}
y = {func, tuple.get(args, 1)}
z = {func, tuple.get(args, 2)}

'==== 取候选：以标识为中心的 ±5 格包围盒 ===='
start  = {func, tuple.new(x - 5, y - 5, z - 5)}
end    = {func, tuple.new(x + 5, y + 5, z + 5)}
nearby = {func, world.GetEntitiesInSquareArea(start, end, 0)}

'
==== GetMotion 数据参考表（水平一栏为 √(x²+z²)） ====
  状态     水平         y
  站立     0            -0.0784
  走路     0.1179       -0.0784
  跑步     0.1532       -0.0784
  潜行     0.0354       -0.0784
  原地跳   0            0 ~ -0.44
  下落     0            -0.0784 → -3.4866
'

'==== 逐个筛：玩家先判潜行，再统一判移动 ===='
hit = ''
for i, {func, slices.length(nearby)}:
    eid  = {func, slices.get(nearby, i)}
    kind = {func, object.deref({func, entity.GetEngineTypeStr(eid)})}
    if kind == 'minecraft:player':
        if {func, object.deref({func, player.isSneaking(eid)})}:
            continue
        fi
    fi
    motion = {func, entity.GetMotion(eid)}
    mx     = {func, tuple.get(motion, 0)}
    mz     = {func, tuple.get(motion, 2)}
    if not mx and not mz:
        continue
    fi
    hit = eid
    break
rof

'==== 命中：原地起爆，任务到此终止 ===='
if hit:
    pos = {func, tuple.new(x, y, z)}
    _   = {func, world.CreateExplosion(pos, 4, False, True, '-1', hit)}
    return True
fi

'==== 未命中：定时迭代，标识原样带过 ===='
{func, gofn(2, 'landmine/agent', x, y, z)}
```

分析：

| 项 | 取值 | 依据 |
|---|---|---|
| 循环方式 | 条件循环 | 命中即 `return`，不登记下一次 |
| 轮询方式 | 定时轮询 | 每次固定隔 2 tick |
| 角色 | 代理 | 在坐标处模拟一个地雷，伴随它的整个生命周期 |

**示例——等待玩家可执行命令，再调用指定的函数：**

```hpl
'
utils/await_player(
  funcName: Str
) -> Task
'

'==== 节奏表：概率上越集中，轮询节奏越密；每轮重建，跨运行的只有下标 ===='
plan = {func, slices.new(20, 10, 10, 15, 20, 20, 25, 25, 30)}

'==== 载荷取自实参，标识取自上下文 ===='
funcName = {func, tuple.get(args, 0)}
pid      = {func, command.get_executor()}

'==== 只有一个实参：本次是直接调用，跳过探测，按首格起跳 ===='
if {func, tuple.length(args)} < 2:
    gap = {func, slices.get(plan, 0)}
    _   = {func, gofn(gap, 'utils/await_player', funcName, 1)}
    return True
fi

'==== 迭代：以该玩家为参考实体解析 @s，解析得出实体即就绪 ===='
i     = {func, tuple.get(args, 1)}
found = {func, entity.GetEntitiesBySelector(pid, '@s')}
if {func, slices.length(found)}:
    {func, function.call(funcName, pid)}
    return True
fi

'==== 表已走完：本轮是最后一次探测 ===='
if i >= {func, slices.length(plan)}:
    {command, 'say 等待玩家就绪超时'}
    return True
fi

'==== 按当前下标取下一次的延迟，下标加一继续迭代 ===='
{func, gofn({func, slices.get(plan, i)}, 'utils/await_player', funcName, i + 1)}
```

分析：

| 项 | 取值 | 依据 |
|---|---|---|
| 循环方式 | 计数循环 | 下标每轮加一，表走完即止 |
| 轮询方式 | 不定时轮询 | 间隔逐次取自 `plan`，两次不必相同 |
| 角色 | 代理 | 持有被调函数的调度权，就绪后交给它 |

---

### 7.2 跨任务协作

状态默认只在实参里往下传，别的运行看不到。想让任务之外的一方也参与，只需把状态放到一个双方都拿得到的地方，比如 ExtraData——双方不必直接调用，靠共享状态就能协作。

**示例——事件与链共用一份手雷状态：**

会话（`grenade/session`）：

```hpl
'
grenade/session(
  ctx: Ptr[Map]
) -> Task
'

'==== 实参是 ctx 句柄，由事件侧建好传入 ===='
playerId = {func, command.get_executor()}
ctx      = {func, tuple.get(args, 0)}

'==== 玩家消失 → 自清理(由于玩家已经消失，此时无法再调用 CleanExtraData) ===='
if not {func, object.deref({func, world.IsEntityAlive(playerId)})}:
    {func, object.finalise(ctx)}
    return True
fi

'==== 读出三项状态 ===='
remain = {func, maps.get(ctx, 'remain')}
thrown = {func, maps.get(ctx, 'thrown')}
click  = {func, maps.get(ctx, 'click')}

'==== 点击：已投出则重新拉环，未投出则投出 ===='
if click:
    click = False
    if thrown:
        thrown = False
        remain = 100
        {func, world.SetCommand('playsound fire.ignite @s ~ ~ ~ 1.0 1.0', playerId)}
    else:
        thrown = True
        _ = {func, function.call('grenade/throw', playerId, remain)}
        {func, world.SetCommand('playsound random.bow @s ~ ~ ~ 1.0 1.0', playerId)}
    fi
fi

'==== 渲染 ===='
label  = {func, slices.get({func, slices.new('§c未投出§r', '§a已投出§r')}, int(thrown))}
filled = int(10 * remain / 100)
bar    = '█' * filled + '§7' + '░' * (10 - filled)
msg    = {func, strings.format('[手雷] {0} {1:.1f}s {2}', label, remain / 20, bar)}
cmd    = {func, strings.format('title @s actionbar "{0}"', msg)}
_      = {func, world.SetCommand(cmd, playerId)}

'==== 倒计时 ===='
remain = remain - 1

if remain <= 0:
    if not thrown:
        '==== 未投出 → 玩家手中自爆 ===='
        pos = {func, entity.GetPos(playerId)}
        _   = {func, world.CreateExplosion(pos, 3, False, False, playerId, playerId)}
    fi
    {func, world.SetCommand('title @s actionbar boom!!', playerId)}
    {func, entity.CleanExtraData(playerId, 'my_grenade_system/ctx')}
    {func, object.finalise(ctx)}
    return True
fi

'==== 回写，继续迭代 ===='
_ = {func, maps.set(ctx, 'remain', remain)}
_ = {func, maps.set(ctx, 'thrown', thrown)}
_ = {func, maps.set(ctx, 'click', click)}
{func, gofn(1, 'grenade/session', ctx)}
```

事件（`grenade/use`，以指令注册）：

```hpl
systemevent listen ServerItemTryUseEvent grenade/use "
playerId = {func, maps.get(args, 'playerId')}
itemPtr  = {func, maps.ptr_get(args, {func, object.ref('itemDict')})}
if {func, maps.get(itemPtr, 'newItemName')} != 'minecraft:fire_charge':
    return True
fi
{func, maps.set(args, 'cancel', True)}

'==== 无登记 = 手上没雷：创建会话 ===='
ctx = {func, entity.GetExtraData(playerId, 'my_grenade_system/ctx')}
if {func, object.is_none(ctx)}:
    ctx = {func, maps.new(False, 'remain', 100, 'thrown', False, 'click', False)}
    _   = {func, entity.SetExtraData(playerId, 'my_grenade_system/ctx', ctx, True, False)}
    _   = {func, object.pin(ctx)}
    {func, world.SetCommand('playsound fire.ignite @s ~ ~ ~ 1.0 1.0', playerId)}
    {func, command.set_executor(playerId)}
    {func, function.call('grenade/session', ctx)}
    return True
fi

'==== 有登记：只记一次点击，含义由会话判定 ===='
{func, maps.set(ctx, 'click', True)}
return True
"
```

- `ctx` 经 `SetExtraData(..., True, False)` 存进实体的 ExtraData，并 `pin` 住。此时该字典对象分别由 ExtraData 与句柄表持有，可经任意一处修改。
- 事件只做两件事：没有登记就建 `ctx` 并启动链；有登记就把 `click` 置真。
- 双方只对 `click` 这一件事达成约定，其余状态都归会话管理。
