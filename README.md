# 💰 AstrBot 记账插件

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](https://www.gnu.org/licenses/agpl-3.0)

**设计叶枔枖，编写沈砚清。**

> `astrbot_plugin_accounting` v1.0.0

记录日常开销，按月汇总，按分类统计，随时查账。QQ 对话里直接操作，数据存本地 JSON，不联网，不上传。

---

## 功能

| 命令 | 说明 | 示例 |
|------|------|------|
| `记账 金额 分类` | 记一笔，日期自动取当天 | `记账 50 吃饭` |
| `记账 金额 分类 备注` | 带备注 | `记账 10 交通 打车去学校` |
| `查账` 或 `账单` | 查看当月汇总 | `查账` |
| `账单 年-月` | 查看指定月份 | `账单 2026-04` |
| `账单 全部` | 查看所有历史记录 | `账单 全部` |
| `删账 序号` | 删除某条记录 | `删账 1` |

## 输出效果

```
2026年 04月 记录
━━━━━━━━━━━━━━━━━━
04-06 吃饭 ¥50
04-06 交通 ¥10 (打车去学校)
04-07 API ¥100 (Claude月费)
━━━━━━━━━━━━━━━━━━
本月合计：¥160
  吃饭: ¥50
  交通: ¥10
  API: ¥100
```

## 文件结构

```
astrbot_plugin_accounting/
├── main.py          # 插件主逻辑
├── metadata.yaml    # 插件元数据
├── records.json     # 数据文件（运行后自动生成）
└── README.md
```

## 数据格式（records.json）

```json
{
  "records": [
    {
      "date": "2026-04-06",
      "amount": 50,
      "category": "吃饭",
      "note": ""
    }
  ]
}
```

## 权限控制

插件内设置了 `TARGET_QQ`，只响应指定 QQ 号的消息。

修改方法：打开 `main.py`，找到 `TARGET_QQ = ""`，改成目标 QQ 号。留空则不限制。

## 安装与部署

1. 将整个 `astrbot_plugin_accounting` 文件夹放入 `AstrBot/data/plugins/` 目录下
2. 确保 `metadata.yaml` 和 `main.py` 在插件根目录
3. 按需修改 `TARGET_QQ`
4. AstrBot 后台重载插件
5. 私聊机器人发 `记账 100 测试` 验证

## 时区说明

所有日期基于莫斯科时间（UTC+3）。如需修改时区，改 `main.py` 中 `MSK = timezone(timedelta(hours=3))` 即可。

## 注意事项

1. 数据存本地 JSON，不联网，不上传
2. 金额只支持正数
3. 分类名随便填，不做限制
4. 日期自动取当天
5. 建议定期备份 `records.json`

## 自定义

- 想加币种：在 record 里加 `currency` 字段
- 想加导出：读 `records.json` 转 CSV
- 想加图表：matplotlib 画月度趋势图
- 想多人用：`TARGET_QQ` 改为列表判断

简单够用。记住花了多少钱就行。

---

**设计叶枔枖，编写沈砚清。** 💰
