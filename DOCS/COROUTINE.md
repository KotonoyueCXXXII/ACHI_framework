# HPL 协程设计提案

> 状态：**设计提案，未实现**。本文只约定语言表面和运行时需要遵守的语义，不规定状态机、存储、代码生成的具体实现。标「待定」的条目需要开发者确认。
>
> 目标：先落地“原地等待”，再推进到“`for` 循环中的 `await`”，最后用一个最小游戏验证。

---

## 0. 一句话模型

**含 `await` 的函数是协程；每次调用是一个独立任务；`await` 注册一组事件分支，事件来了跑对应分支；分支返回 `True` 或任务出错时结束当前等待；任务之间互不影响。**

---

## 1. 基本原地等待

### 1.1 语法

```hpl
await <事件>:
  <分支块>
tiawa
```

- `tiawa` 是 `await` 的镜像关键字（`await` 倒过来），和 `if/fi`、`for/rof` 同源。
- 分支块是**回调作用域**：`return` 返回的是块自己，不是外层函数。
- 分支返回 `True`：结束等待，外层从 `tiawa` 之后继续。
- 分支返回 `False`：继续等下一次事件。

### 1.2 例子

```hpl
// 等玩家输入 go
await ServerChatEvent:
  msg = {func, maps.get(args, 'message')}
  if msg == 'go':
    return True
  fi
  return False
tiawa
```

`args` 里同时有：

- 进入 `await` 时捕获的变量；
- `ServerChatEvent` 的事件参数（`username`、`playerId`、`message`、`cancel` 等）。

事件参数与捕获变量同名时，**事件参数覆盖捕获变量**。

---

## 2. Tick 伪事件：`BuiltinTickEvent`

`BuiltinTickEvent` 是内置伪事件，用来“等拍”：

- 映射 `OnSimTickServerEvent`，约 20 次/秒；
- 每次触发注入 `args['tick']`，从 `0` 开始，每拍 `+1`；
- `tick` 是**本次 `await` 的计数器**，不是全局 `tick_count`；
- 它是语言内置的伪事件，不在 `LANGUAGE/EVENTS/` 里；检查器直接认；
- 在 `await` 里它就是一个普通事件分支，不是特殊语法。

### 2.1 基本用法

```hpl
await BuiltinTickEvent:
  tick = {func, maps.get(args, 'tick')}
  return tick >= 20
tiawa
```

- `tick` 从 0 开始，`return tick >= 20` 在第 20 拍返回 `True`。
- `tick` 必须从 `args` 取；块内不能直接引用外层变量。
- `tick` 允许写，但下一拍会被运行时覆盖；跨拍不可依赖。

### 2.2 语义

- 每个 `await` 实例独立，0 起，每执行一次 +1。
- 它是执行序号，不是世界 tick。
- 单独用就是“原地等 N Tick”；和其他事件组合见第 3 章。

---

## 3. 多路等待：`or`

```hpl
await ServerChatEvent:
  ...
or AddServerPlayerEvent:
  ...
tiawa
```

- 所有分支**同时注册**，不是“前面的不成立才走后面”。
- 任一分支援回 `True`：注销该任务的所有分支，外层继续。
- 任一分支援回 `False`：该分支继续等，其他分支不受影响。
- 同一拍多个事件同时到达时，按**分支书写顺序**处理；先返回 `True` 的赢。
- 同一事件不能在一个 `await` 里出现两次。

`or` 读作“或”，和并发语义一致；不要用 `else`，它在 `if/elif/else` 里是互斥的意思，容易误解。

### 3.1 用 tick 做超时

```hpl
await ServerChatEvent:
  // 聊天来了就处理
  return True
or BuiltinTickEvent:
  tick = {func, maps.get(args, 'tick')}
  return tick >= 100
tiawa
```

- 聊天先到：聊天分支返回 `True`，注销 tick 分支。
- 100 拍没聊天：tick 分支返回 `True`，退出。
- 把 `BuiltinTickEvent` 放最后，同一拍里事件优先于超时。

---

## 4. 错误：`BuiltinErrorEvent`

`BuiltinErrorEvent` 是内置伪事件，不注册到引擎；由运行时在分支抛错时投递。

```hpl
await ServerChatEvent:
  ...
or BuiltinErrorEvent:
  error = {func, maps.get(args, 'error')}
  _ = {func, function.call('util/logEnqueue', error)}
or BuiltinTickEvent:
  ...
tiawa
```

规则：

1. 任一分支持抛错：立刻注销**该任务**的所有分支（含 `BuiltinTickEvent`）。
2. 投递 `BuiltinErrorEvent`；同一拍最多一个错误事件——第一个错误就注销全部，后面的分支不会再跑。
3. 有错误分支：用出错时的 `args` 快照执行；执行成功 → 等待结束，协程继续到 `tiawa` 之后。
4. 没有错误分支，或错误分支自己再抛 → **任务直接终止**，运行时记日志；不递归、不向调用方抛。
5. 错误只影响当前任务，其他任务继续。
6. 错误分支的返回值暂定**忽略**：分支已全部注销，没有“继续等”这个选项。要终止整个游戏，就在错误分支里置状态，`tiawa` 之后检查并 `break`。

错误分支的 `args` 至少包含 `error`（`Str`）；建议再加 `source`（哪个事件/分支抛的），方便排查。

---

## 5. `args` 与状态

### 5.1 构造顺序

进入 `await` 时：

1. 把**运行时实际执行过赋值语句**的变量快照进 `args`（`Map[Str, DirtyRaw]`）；
2. 排除 `args` 本身和 `_`；
3. 每来一个事件，先清掉上一个事件留下的参数键，再覆盖当前事件参数。

所以：

- 捕获变量跨事件保留；
- 事件参数只在本次事件有效；
- 同名时事件参数赢。

```text
args = 快照(已执行赋值的变量)
args = 当前事件参数覆盖 args
```

### 5.2 读写方式（显式字典）

```hpl
tick = {func, maps.get(args, 'tick')}
_ = {func, maps.set(args, 'x', 1)}
if {func, maps.exist(args, 'y')}:
  y = {func, maps.get(args, 'y')}
fi
```

- `maps.get` 在键不存在时**抛异常**；条件分支里可能未赋值的变量，读前先 `maps.exist`。
- `maps.set` 返回 `Bool`；裸调用作为块的最后一条语句时，会把块的返回值设成 `True`，直接结束等待。必须写 `_ =`。
- 值统一是 `DirtyRaw`，块内静态类型基本失效；键名拼错只能运行时发现。
- 块内不能直接引用外层变量；所有捕获变量都从 `args` 取。`state = {func, maps.get(args, 'state')}` 只是把句柄取出来做本地别名，不是访问外层 `state`。

### 5.3 不写回

`tiawa` 之后，外层变量仍是进入 `await` 时的值；`args` 里的修改不会自动写回。

- 标量结果带不出去；要带结果，捕获一个 `Map` 句柄，在块里改这个 Map。
- 句柄按引用捕获；跨拍期间如果原句柄被 finalise，块里可能拿到失效值，跨拍用到的句柄要提前 pin。

---

## 6. `for` 循环中的 `await`（重点）

### 6.1 行为

```hpl
for i, 3:
  await ServerChatEvent:
    ...
  tiawa
rof
```

- 每次迭代执行到 `await`，重新快照当前变量、重新注册分支；**任务不重建**。
- `tick` 每次 `await` 都从 `0` 开始。
- 循环变量、当前迭代的局部变量都会在当次 `await` 被捕获。
- `await` 结束后，`continue` / `break` 仍然作用于外层 `for`。

### 6.2 陷阱：标量不会跨 `await` 保留

```hpl
count = 0
for i, 3:
  await BuiltinTickEvent:
    count = {func, maps.get(args, 'count')}
    _ = {func, maps.set(args, 'count', count + 1)}
    return True
  tiawa
rof
// 外层 count 仍是 0
```

原因：每次 `await` 都从外层 `count = 0` 重新快照；块里改的是 `args['count']`，`tiawa` 后不写回，下一轮又捕获到 `0`。

### 6.3 正确做法：捕获 `Map` 句柄

```hpl
state = {func, maps.new(False)}
_ = {func, maps.set(state, 'count', 0)}

for i, 3:
  await BuiltinTickEvent:
    state = {func, maps.get(args, 'state')}
    count = {func, maps.get(state, 'count')}
    _ = {func, maps.set(state, 'count', count + 1)}
    return True
  tiawa
rof

// state 里的 count 是 3
```

`state` 是句柄，按引用捕获；每轮改的是同一个 Map，所以能跨 `await` 累积。

### 6.4 多实例

同一个协程函数可以被多个玩家同时调用：

- 每次调用 = 一个独立任务，有自己的 `args`、`tick`、分支集合；
- 一个任务的聊天分支会收到**所有玩家**的聊天，需要自己过滤；
- 任务之间互不覆盖，也互不推进。

如果任务自己的玩家 ID 叫 `playerId`，而 `ServerChatEvent` 的参数也叫 `playerId`，事件参数会覆盖捕获值。正确做法是进入 `await` 前改名：

```hpl
owner = {func, tuple.get(args, 0)}   ' 外层函数参数
```

块里 `args['owner']` 是任务自己的玩家，`args['playerId']` 是发消息的玩家。

---

## 7. 实战例子：打地鼠与区块加载

### 7.1 打地鼠：规则

- 5 回合，每回合 40 tick；
- 每回合提示玩家聊天输入 `hit`；
- 命中 +1 分，超时算错过；
- 出错则中断整局；
- 结束后显示得分。

入口参数：`args[0] = playerId`。

### 7.2 打地鼠：代码

```hpl
/*
打地鼠（协程示例）
5 回合，每回合 40 tick 内聊天输入 hit。
入口参数：args[0] = playerId
*/

owner = {func, tuple.get(args, 0)}

state = {func, maps.new(False)}
_ = {func, maps.set(state, 'score', 0)}
_ = {func, maps.set(state, 'dead', False)}

for round, 5:
  _ = {func, world.SetCommand('tellraw @s {"rawtext":[{"text":"§e第 ' + str(round + 1) + ' 回合：40 tick 内输入 hit"}]}', owner)}

  await ServerChatEvent:
    state = {func, maps.get(args, 'state')}
    owner = {func, maps.get(args, 'owner')}
    who = {func, maps.get(args, 'playerId')}
    msg = {func, maps.get(args, 'message')}

    if who != owner:
      return False
    fi
    if msg != 'hit':
      return False
    fi

    score = {func, maps.get(state, 'score')}
    _ = {func, maps.set(state, 'score', score + 1)}
    _ = {func, world.SetCommand('tellraw @s {"rawtext":[{"text":"§a命中！"}]}', owner)}
    return True

  or BuiltinErrorEvent:
    state = {func, maps.get(args, 'state')}
    owner = {func, maps.get(args, 'owner')}
    _ = {func, maps.set(state, 'dead', True)}
    _ = {func, world.SetCommand('tellraw @s {"rawtext":[{"text":"§c出错了，游戏中断"}]}', owner)}

  or BuiltinTickEvent:
    state = {func, maps.get(args, 'state')}
    owner = {func, maps.get(args, 'owner')}
    tick = {func, maps.get(args, 'tick')}

    if tick < 40:
      return False
    fi

    _ = {func, world.SetCommand('tellraw @s {"rawtext":[{"text":"§7错过"}]}', owner)}
    return True

  tiawa

  if {func, maps.get(state, 'dead')}:
    break
  fi
rof

finalScore = {func, maps.get(state, 'score')}
if {func, maps.get(state, 'dead')}:
  _ = {func, world.SetCommand('tellraw @s {"rawtext":[{"text":"§c游戏中断"}]}', owner)}
else:
  _ = {func, world.SetCommand('tellraw @s {"rawtext":[{"text":"§6游戏结束，得分：' + str(finalScore) + ' / 5"}]}', owner)}
fi
```

### 7.3 打地鼠：讲解

- `state` 是跨回合状态：分数和中断标记。它是句柄，`await` 只捕获引用，所以循环外的修改能看到。
- `owner` 是任务自己的玩家；聊天分支用 `who != owner` 过滤别人的聊天。如果直接叫 `playerId`，会被 `ServerChatEvent` 的参数覆盖。
- 每回合的 `await` 重新注册聊天 + 错误 + tick 三个分支；上一回合的分支在 `True` 时已经注销。
- 聊天分支在 tick 分支前面：同一拍的第 40 tick，玩家输入 `hit` 仍然算命中。
- 错误分支把 `dead` 置真；`tiawa` 之后检查并 `break`，整局中断。
- 这个函数被调用时立即返回 `True`，游戏在后台按事件推进；调用方不需要等，也拿不到结果。

### 7.4 等区块加载后设置方块

`setblock` / `clone` 在目标区块未加载时会失败或无效。正确顺序是：**建常加载区 → 每 tick 轮询 `CheckChunkState` → 加载后设置方块 → 清理常加载区**。

现有的 `processBackup.hpl` 用 `state 0/1` + `retry` 计数器 + 队列实现这套流程；协程版可以把状态机摊平成顺序代码：

```hpl
/*
等目标区块加载后再设置方块。
入口参数：args[0] = hostId，args[1..3] = x, y, z，args[4] = blockId
*/
hostId = {func, tuple.get(args, 0)}
x = {func, tuple.get(args, 1)}
y = {func, tuple.get(args, 2)}
z = {func, tuple.get(args, 3)}
blockId = {func, tuple.get(args, 4)}
dimId = {func, command.get_dimension()}

// 目标方块所在区块的原点
cx = {func, math.floordiv(x, 16)} * 16
cz = {func, math.floordiv(z, 16)} * 16

// 1. 先建常加载区（同名先删，避免重复注册）
_ = {func, world.SetCommand('tickingarea remove setblock_area', hostId)}
cmd = 'tickingarea add ' + str(cx) + ' 0 ' + str(cz) + ' ' + str(cx + 15) + ' 0 ' + str(cz + 15) + ' setblock_area'
ok = {func, object.deref({func, world.SetCommand(cmd, hostId)})}

if ok:
  // 2. 每 tick 轮询目标区块；加载好或等满 100 拍就结束
  await BuiltinTickEvent:
    tick = {func, maps.get(args, 'tick')}
    cx = {func, maps.get(args, 'cx')}
    cz = {func, maps.get(args, 'cz')}
    dimId = {func, maps.get(args, 'dimId')}

    pos = {func, tuple.new(cx, 0, cz)}
    loaded = {func, object.deref({func, world.CheckChunkState(dimId, pos)})}
    if loaded:
      return True
    fi
    return tick >= 100
  tiawa

  // 3. 再查一次：加载成功就设方块，否则报超时
  pos = {func, tuple.new(cx, 0, cz)}
  loaded = {func, object.deref({func, world.CheckChunkState(dimId, pos)})}
  if loaded:
    cmd = 'setblock ' + str(x) + ' ' + str(y) + ' ' + str(z) + ' ' + blockId
    _ = {func, world.SetCommand(cmd, hostId)}
  else:
    _ = {func, world.SetCommand('tellraw @s {"rawtext":[{"text":"§c区块加载超时，未设置方块"}]}', hostId)}
  fi
else:
  _ = {func, world.SetCommand('tellraw @s {"rawtext":[{"text":"§c常加载区创建失败"}]}', hostId)}
fi

// 4. 清理常加载区
_ = {func, world.SetCommand('tickingarea remove setblock_area', hostId)}
```

要点：

- `tickingarea add` 用区块原点 `cx/cz` 和 `+15` 覆盖整个区块；只给单个坐标可能漏掉区块边缘。
- 轮询用 `world.CheckChunkState(dimId, pos)`，返回 `Ptr[Bool]`，要 `object.deref`。
- 矩形区域可以直接复用 `entry/checkChunks`；它内部就是循环 `CheckChunkState`。
- 超时 100 拍；`await` 结束后再查一次，区分“加载成功”和“超时”，因为 `tick` 和 `loaded` 不会写回。
- 常加载区名是固定的 `setblock_area`；并发任务要用唯一名字（例如带 task id），否则会互相删除。
- 示例假设目标方块和调用者在同一维度；跨维度时把 `dimId` 作为参数传进来。
- `tickingarea remove` 无论成功、超时都要执行，否则常加载区会一直留着。
- `setblock` 本身也可能因高度/保护失败；需要时检查 `world.SetCommand` 的返回值。
- 这就是现有 `state 0/1 + retry` 状态机的协程版：不用存 `state`、不用每 tick 重新进函数，`await` 自己就是“等加载”的那一拍。

---

## 8. 语义规则汇总

| 项目 | 约定 |
|---|---|
| 关键字 | `await` / `or` / `tiawa` |
| 分支 | 同时注册；`True` 结束等待，`False` 继续 |
| 内置事件 | `BuiltinTickEvent`（约 20/s，`tick` 0 起）、`BuiltinErrorEvent` |
| `args` | 捕获已执行赋值的变量 + 事件参数；事件参数覆盖同名变量 |
| 读取 | `maps.get` / `maps.set` / `maps.exist`；缺键会抛 |
| 变量访问 | 块内只通过 `args` 取捕获变量；不直接引用外层变量 |
| 作用域 | 分支块是回调；`return` 只属于块 |
| 协程返回值 | 永远 `True`；调用方不等待完成（挂起时立即返回），没有业务返回值 |
| 多实例 | 每次调用一个任务；`args`、`tick`、分支集合各自独立 |
| 顺序 | 任务内按分支书写顺序；任务间建议 FIFO（待定） |
| 错误 | 注销本任务全部分支；跑 `BuiltinErrorEvent`；无分支/再错则终止 |
| 取消 | 暂不支持；`await` 分支不能取消原事件 |
| 写回 | 无；标量结果靠 `Map` 句柄或外部存储 |
| 类型 | `args` 值统一 `DirtyRaw` |

---

## 9. 实现要点（给开发者）

1. **任务表**：每次调用分配 task id，记录 `args`、当前分支集合、`tick` 计数、续点/pc、状态（等待/结束）。
2. **事件分发**：每个事件一个 dispatcher，维护 `event → [task ids]`；事件来了把 `(task, 事件, 参数快照)` 入队，按分支书写顺序处理。分发过程中新建的任务不参与当前事件，从下一拍开始。
3. **同拍顺序**：任务内按 `await` / `or` 的书写顺序；`BuiltinTickEvent` 放在最后就自然让事件优先。任务之间建议按 task id FIFO。
4. **快照**：事件入队时复制事件参数；错误入队时复制出错时的 `args`。覆盖前先移除上一个事件的参数键，否则多分支会串味。
5. **`BuiltinTickEvent`**：全局一个 tick dispatcher，遍历所有带 tick 分支的任务，各自 `tick++`；不要每个任务注册一个 tick 监听器。
6. **构建期注册**：收集所有 `await` 用到的事件，构建期每个事件注册一个 dispatcher；运行时不动态 `systemevent listen`，避免监听器名冲突和转义。
7. **错误隔离**：捕获分支异常 → 注销该任务的所有分支 → 跑该任务的错误分支；绝不波及其他任务。
8. **清理**：任务正常结束或错误终止时从订阅表和任务表移除；无取消时至少要有活动任务数日志，防止永久泄漏。
9. **续点**：编译器把函数在 `await` 处切成前后两段，任务表存续点；恢复时从 `tiawa` 之后继续。
10. **返回值**：协程函数固定返回 `True`；事件监听包装层返回 `False`，不要把 `True` 透传给可能取消事件的接口。
11. **存储**：任务表可放世界级 ExtraData；脚本重载时清空并重建，不能沿用旧任务。

---

## 10. 待定项

| 项 | 建议 | 状态 |
|---|---|---|
| 跨任务处理顺序 | task id FIFO | 待确认 |
| 错误分支执行时机 | 立即执行，不排到队尾 | 待确认 |
| `BuiltinTickEvent` 频率 | `OnSimTickServerEvent` 20/s | 待确认 |
| `BuiltinErrorEvent` 额外字段 | 增加 `source` | 待确认 |
| 协程主体里的 `return` | 禁止或忽略，统一返回 `True` | 待确认 |
| 嵌套 `await` | 先禁止，避免重入与任务爆炸 | 待确认 |
| 永不结束的任务 | 暂不取消；先记日志/活动任务数 | 暂缓 |
| 取消事件 | 暂不支持；以后要做需同步旁路 | 暂缓 |

---

## 11. 渐进落地路线

1. **单事件原地等待**：`await E: ... tiawa`，只支持一个分支，验证协程拆分、任务表、返回 `True`。
2. **`BuiltinTickEvent`**：加 tick 分支和计数器，验证“原地等 N 拍”和同拍顺序。
3. **`or` 多路等待**：多个事件同时注册，先 `True` 的赢，验证注销逻辑；顺便接入 tick 超时。
4. **`BuiltinErrorEvent`**：加错误分支，验证任务级错误隔离和终止。
5. **多实例**：同一函数并发调用，验证任务表隔离。
6. **`for` 中的 `await`**：验证每次迭代重新快照、`tick` 重置、`Map` 句柄跨迭代。
7. **实战 demo**：打地鼠验证 `for` + 多分支；区块加载验证 tick 轮询 + 外部 API。

前 4 步是语言表面，第 5 步是运行时难点，第 6–7 步验证写法是否真的顺手。
