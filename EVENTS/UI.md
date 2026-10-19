---
source_url: "https://mc.163.com/dev/mcmanual/mc-dev/mcdocs/1-ModAPI/%E4%BA%8B%E4%BB%B6/UI.html"
last_modified: "Mon, 03 Aug 2026 03:57:12 GMT"
synced_from: "NetEase developer official website"
---
# UI

> 仅收录服务端事件；客户端与无服务端版本的事件已剔除。

# 索引

| 事件 | 描述 |
| --- | --- |
| [PlayerInventoryOpenScriptServerEvent](#playerinventoryopenscriptserverevent) | 某个客户端打开物品背包界面时触发 |
| [UrgeShipEvent](#urgeshipevent) | 玩家点击商城催促发货按钮时触发该事件 |

## PlayerInventoryOpenScriptServerEvent
服务端

-

描述

某个客户端打开物品背包界面时触发

-

参数

  | 参数名 | 数据类型 | 说明 |
| --- | --- | --- |
   | playerId | str | 客户端对应的玩家entity的唯一ID |
   | isCreative | bool | 是否是创造模式背包界面 |

-

返回值

无

-

备注

- 可以监听此事件判定客户端是否打开了创造背包

在零件中直接声明一个同名函数，即可完成监听，详情参考零件事件

## UrgeShipEvent
服务端

-

描述

玩家点击商城催促发货按钮时触发该事件

-

参数

  | 参数名 | 数据类型 | 说明 |
| --- | --- | --- |
   | playerId | str | 玩家id |

-

返回值

无

在零件中直接声明一个同名函数，即可完成监听，详情参考零件事件
