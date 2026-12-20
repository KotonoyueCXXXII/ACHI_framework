# 05b — 表单

> 本章讲用自定义函数构建动态表单：预构建模板、数据驱动构建和辅助工具。语法与运行时规则见 01–04。

---

## 5. customfunction

### 5.1 预构建动态表单

在常规的表单构建流水线中，我们必须在构建期预先设置元素，之后再展示。这种构建方式有其局限性——比如需要在特定情况下只显示表单中的特定元素，而屏蔽其他的元素的情况——这就做不到了，你可以让一个元素的 text 属性显示为空文本，但却隐藏不了这个元素本身。对此，可以使用预构建动态表单来解决。

对以上问题，可以使用预构建动态表单来解决，它由静态模板与入口函数组成，二者靠表单名绑定。

- 静态模板：`customform add` 的表单定义和固定回调，初始化时构建一次。
- 入口函数：每次展示时第一步删除模板里上一批动态条目，再按参数加本次条目，最后展示。

`show` 会创建菜单快照，当一个菜单已经被展示时，对其进行内容更改甚至删除表单本身都不会影响它的渲染和提交。入口函数里的命令写成字符串模板，槽位用 `strings.format` 填，可以避免字符串的拼接降低可读性。

**示例——在线玩家列表菜单：**

静态模板（`PLAYER_LIST_MENU`，以指令构建）：

```mcfunction
customform add "PLAYER_LIST_MENU" long
editlongform "PLAYER_LIST_MENU" title "return '在线玩家列表'"
customform onsubmit "PLAYER_LIST_MENU" "
idx    = {ref, int, -1}
me     = {func, command.get_executor()}
idsPtr = {func, entity.GetExtraData(me, 'menu_ids')}
if {func, object.is_none(idsPtr)}:
    _ = {func, function.panic('缓存读取失败')}
fi
pid = {func, slices.get(idsPtr, idx)}
if not {func, object.deref({func, world.IsEntityAlive(pid)})}:
    _ = {func, function.panic('目标玩家已下线')}
fi
pos = {func, entity.GetFootPos(pid)}
dim = {func, object.deref({func, entity.GetEntityDimensionId(pid)})}
_   = {func, player.ChangePlayerDimension(me, dim, pos)}
return True
" "
return {func, function.call('utils/showError', error)}
"
customform save "PLAYER_LIST_MENU"
```

这里只包含非动态的部分，每次展示时这些元素都是不变量。

入口函数（`menu/showPlayerList`）：

```hpl
'
menu/showPlayerList(
  playerId: Str
) -> Bool
'

FORM   = 'PLAYER_LIST_MENU'
CLEAR  = 'editlongform "{0}" sub discard 0 {1}'
APPEND = 'editlongform "{0}" append button'
BUTTON = 'editbutton "{0}" {1} text "return \'{2}\'"'
SHOW   = 'customform show @s ~ ~ ~ @s "{0}"'

playerId = {func, tuple.get(args, 0)}

'==== 第一步：删除静态模板里上一次的条目 ===='
n = {func, form.long_form_length(FORM)}
if n:
    cmd = {func, strings.format(CLEAR, FORM, n)}
    _   = {func, world.SetCommand(cmd, playerId)}
fi

players = {func, world.GetPlayerList()}

'==== 快照 ===='
_ = {func, entity.SetExtraData(playerId, 'menu_ids', players, True, False)}

'==== 添加按钮 ===='
for i, {func, slices.length(players)}:
    cmd  = {func, strings.format(APPEND, FORM)}
    _    = {func, world.SetCommand(cmd, playerId)}
    name = {func, object.deref({func, entity.GetName({func, slices.get(players, i)})})}
    cmd  = {func, strings.format(BUTTON, FORM, i, name)}
    _    = {func, world.SetCommand(cmd, playerId)}
rof

'==== 展示 ===='
cmd = {func, strings.format(SHOW, FORM)}
_   = {func, world.SetCommand(cmd, playerId)}

return True
```

入口第一步清空上一批条目，再加新元素；展示后不删，下一次入口第一步再删。因此对于这类表单来说，展示必须走入口函数。

---

### 5.2 数据驱动构建

**示例——按世界 ExtraData 的地点表生成地点列表菜单：**

世界 ExtraData 的 `'places'` 键下存一张地点表：键是地点名，值是 `(x, y, z)` 坐标。入口函数取出这张表，读取地点名和坐标，每个地点一个按钮，两行分别是地点名和坐标。

静态模板（`PLACE_LIST_MENU`，以指令构建）：

```mcfunction
customform add "PLACE_LIST_MENU" long
editlongform "PLACE_LIST_MENU" title "return '地点列表'"
customform onsubmit "PLACE_LIST_MENU" "
idx       = {ref, int, -1}
me        = {func, command.get_executor()}
coordsPtr = {func, entity.GetExtraData(me, 'place_coords')}
if {func, object.is_none(coordsPtr)}:
    _ = {func, function.panic('缓存读取失败')}
fi
pos = {func, slices.ptr_get(coordsPtr, idx)}
_   = {func, player.ChangePlayerDimension(me, 0, pos)}
return True
" "
return {func, function.call('utils/showError', error)}
"
customform save "PLACE_LIST_MENU"
```

入口函数（`menu/showPlaceList`）：

```hpl
'
menu/showPlaceList(
  playerId: Str
) -> Bool
'

FORM   = 'PLACE_LIST_MENU'
CLEAR  = 'editlongform "{0}" sub discard 0 {1}'
APPEND = 'editlongform "{0}" append button'
BUTTON = 'editbutton "{0}" {1} text "return \'{2}\'"'
SHOW   = 'customform show @s ~ ~ ~ @s "{0}"'

playerId = {func, tuple.get(args, 0)}

'==== 第一步：删除静态模板里上一次的条目 ===='
n = {func, form.long_form_length(FORM)}
if n:
    cmd = {func, strings.format(CLEAR, FORM, n)}
    _   = {func, world.SetCommand(cmd, playerId)}
fi

worldId = {func, object.deref({func, world.GetLevelId()})}
places  = {func, entity.GetExtraData(worldId, 'places')}
names   = {func, maps.keys(places)}
coords  = {func, maps.values(places)}

'==== 快照：只保存坐标值，按按钮索引回查 ===='
_ = {func, entity.SetExtraData(playerId, 'place_coords', coords, True, False)}

'==== 每个地点一个按钮 ===='
for i, {func, slices.length(names)}:
    name      = {func, slices.get(names, i)}
    coord     = {func, slices.ptr_get(coords, i)}
    x         = {func, tuple.get(coord, 0)}
    y         = {func, tuple.get(coord, 1)}
    z         = {func, tuple.get(coord, 2)}
    coordText = {func, strings.format('{0}, {1}, {2}', x, y, z)}
    text      = name + '\n' + coordText
    cmd       = {func, strings.format(APPEND, FORM)}
    _         = {func, world.SetCommand(cmd, playerId)}
    cmd       = {func, strings.format(BUTTON, FORM, i, text)}
    _         = {func, world.SetCommand(cmd, playerId)}
rof

'==== 展示 ===='
cmd = {func, strings.format(SHOW, FORM)}
_   = {func, world.SetCommand(cmd, playerId)}

return True
```

---

### 5.3 辅助工具

#### 错误报告

错误文本是全局瞬时缓存，写虚拟实体 `'my_system'` 的 `'menu_error_text'` 键；静态正文属性读同一键。`utils/showError` 由 `onerror` 调用，命令上下文就是出错玩家，所以 `show` 直接用 `{command, ...}`。

```mcfunction
customform add "ERROR_REPORT" long
editlongform "ERROR_REPORT" title "return '错误报告'"
editlongform "ERROR_REPORT" content "
return {func, object.deref({func, entity.GetExtraData('my_system', 'menu_error_text')})}
"
```

```hpl
'
utils/showError(
  msg: Str
) -> Bool
'

msg = {func, tuple.get(args, 0)}
_   = {func, entity.SetExtraData('my_system', 'menu_error_text', '§c' + msg, False, False)}
_   = {command, 'customform show @s ~ ~ ~ @s "ERROR_REPORT"'}
return True
```

#### utils/onCancel

函数形式（`gofn`）：

```hpl
'
utils/onCancel(
  reason: Int,
  funcName: Str
) -> Bool
'

reason   = {func, tuple.get(args, 0)}
funcName = {func, tuple.get(args, 1)}
if reason == 1:
    me = {func, command.get_executor()}
    if not {func, object.deref({func, world.IsEntityAlive(me)})}:
        return True
    fi
    _ = {func, gofn(20, funcName, me)}
fi
return True
```

指令形式（`gocmd`）：

```hpl
'
utils/onCancelCmd(
  reason: Int,
  formName: Str
) -> Bool
'

SHOW = 'customform show @s ~ ~ ~ @s "{0}"'

reason   = {func, tuple.get(args, 0)}
formName = {func, tuple.get(args, 1)}
if reason == 1:
    me = {func, command.get_executor()}
    if not {func, object.deref({func, world.IsEntityAlive(me)})}:
        return True
    fi
    cmd = {func, strings.format(SHOW, formName)}
    _   = {func, gocmd(20, cmd)}
fi
return True
```

`utils/onCancel`、`utils/onCancelCmd` 供 `customform oncancel` 使用，能够让表单在展示失败时自动重试。
