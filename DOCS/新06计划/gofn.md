# gofn

HPL 自定义函数不存在挂起与恢复的概念，一经调用就只能以阻塞 MC 服务端逻辑线程的方式运行。本章所讨论的异步，不是指编程语言本身所实现的能力，而是一种调度方式。

当函数需要执行一个异步操作时，它不会挂起，而是在未来登记一次对自身的调用（异步调用），然后终止运行。登记到期时，HVM 为该函数新开一次运行（异步运行），而状态以实参形式接收。从函数的视角看，它“调度”了自身的后续执行，而非被动地“挂起”等待。

运行间异步，运行内同步——这是 HPL 语境下“异步”的语义，语感只体现在两次运行之间的继承关系。

---

## 异步函数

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

## 跨任务协作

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
