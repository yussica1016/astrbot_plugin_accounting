"""
记账插件 v1.0.0
设计叶枔枖，编写沈砚清。

功能：记录日常开销，按月汇总，按分类统计，随时查账。
QQ对话里直接操作，数据存本地JSON，不联网，不上传。
"""

import json
import math
import os
import shutil
import logging
from datetime import datetime, timezone, timedelta

from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api import AstrBotConfig
from astrbot.api.star import Context, Star, StarTools, register

logger = logging.getLogger("astrbot_plugin_accounting")

# ═══════════════════════════════════════
#  配置
# ═══════════════════════════════════════

# 只响应这个用户：在插件配置 target_user 里填，留空则不限制
TARGET_QQ = ""

# 时区：在插件配置 tz_offset 里改（默认 UTC+8）
LOCAL_TZ = timezone(timedelta(hours=8))


@register("accounting", "叶枔枖 & 沈砚清", "记账插件 v1.0.0 - 设计叶枔枖，编写沈砚清。", "1.0.1")
class AccountingPlugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig = None):
        super().__init__(context)
        global TARGET_QQ, LOCAL_TZ
        cfg = config or {}
        TARGET_QQ = str(cfg.get("target_user", "") or "").strip()
        try:
            LOCAL_TZ = timezone(timedelta(hours=float(cfg.get("tz_offset", 8))))
        except (TypeError, ValueError):
            LOCAL_TZ = timezone(timedelta(hours=8))
        self.data_dir = str(StarTools.get_data_dir("astrbot_plugin_accounting"))
        os.makedirs(self.data_dir, exist_ok=True)
        self.records_path = os.path.join(self.data_dir, "records.json")
        # 旧版本把数据存在插件目录里：插件更新会丢，写文件还会触发热重载。自动搬到 data/plugin_data
        old_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "records.json")
        if os.path.exists(old_path) and not os.path.exists(self.records_path):
            shutil.copy2(old_path, self.records_path)
        self.data = self._load_records()

    # ═══════════════════════════════════════
    #  数据读写
    # ═══════════════════════════════════════

    def _load_records(self) -> dict:
        """加载数据文件"""
        if os.path.exists(self.records_path):
            try:
                with open(self.records_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                logger.error(f"读取数据文件失败: {e}")
        return {"records": []}

    def _save_records(self):
        """保存数据"""
        try:
            with open(self.records_path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except IOError as e:
            logger.error(f"保存数据文件失败: {e}")

    # ═══════════════════════════════════════
    #  工具方法
    # ═══════════════════════════════════════

    def _today_str(self) -> str:
        """获取今天日期"""
        return datetime.now(LOCAL_TZ).strftime("%Y-%m-%d")

    def _current_ym(self) -> str:
        """获取当前年月 YYYY-MM"""
        return datetime.now(LOCAL_TZ).strftime("%Y-%m")

    def _check_permission(self, event: AstrMessageEvent) -> bool:
        """检查是否是目标用户"""
        if not TARGET_QQ:
            return True
        return str(event.get_sender_id()) == TARGET_QQ

    def _get_monthly(self, year_month: str):
        """获取指定月份的记录、总额、分类汇总"""
        records = [
            r for r in self.data["records"]
            if r["date"].startswith(year_month)
        ]
        total = sum(r["amount"] for r in records)
        breakdown = {}
        for r in records:
            cat = r["category"]
            breakdown[cat] = breakdown.get(cat, 0) + r["amount"]
        return records, total, breakdown

    def _format_amount(self, amount: float) -> str:
        """格式化金额，整数不显示小数点"""
        if amount == int(amount):
            return f"¥{int(amount)}"
        return f"¥{amount:.2f}"

    # ═══════════════════════════════════════
    #  命令：记账 金额 分类 [备注]
    # ═══════════════════════════════════════

    @filter.command("记账")
    async def add_record(self, event: AstrMessageEvent):
        """记一笔账"""
        if not self._check_permission(event):
            return

        msg = event.message_str.strip()
        parts = msg.split(maxsplit=3)

        # parts[0] = "记账", parts[1] = 金额, parts[2] = 分类, parts[3] = 备注(可选)
        if len(parts) < 3:
            yield event.plain_result(
                "📝 格式：记账 金额 分类 [备注]\n"
                "例：记账 50 吃饭\n"
                "例：记账 10 交通 打车去学校"
            )
            return

        # 解析金额
        try:
            amount = float(parts[1])
            if not math.isfinite(amount) or amount <= 0:
                yield event.plain_result("⚠️ 金额必须大于 0")
                return
        except ValueError:
            yield event.plain_result("⚠️ 金额必须是数字")
            return

        category = parts[2]
        note = parts[3] if len(parts) > 3 else ""

        record = {
            "date": self._today_str(),
            "amount": amount,
            "category": category,
            "note": note,
        }
        self.data["records"].append(record)
        self._save_records()

        amt_str = self._format_amount(amount)
        reply = f"✅ 已记录：{record['date']} {category} {amt_str}"
        if note:
            reply += f"\n📌 备注：{note}"

        yield event.plain_result(reply)

    # ═══════════════════════════════════════
    #  命令：查账 / 账单
    # ═══════════════════════════════════════

    @filter.command("查账")
    async def check_current(self, event: AstrMessageEvent):
        """查看当月账单"""
        if not self._check_permission(event):
            return
        yield event.plain_result(self._build_monthly_report(self._current_ym()))

    @filter.command("账单")
    async def check_bill(self, event: AstrMessageEvent):
        """查看指定月份或全部账单"""
        if not self._check_permission(event):
            return

        msg = event.message_str.strip()
        parts = msg.split()

        # "账单" 无参数 → 当月
        if len(parts) == 1:
            yield event.plain_result(self._build_monthly_report(self._current_ym()))
            return

        param = parts[1]

        # "账单 全部"
        if param == "全部":
            if not self.data["records"]:
                yield event.plain_result("📋 暂无任何记录")
                return

            lines = ["📋 全部记录", "━" * 18]
            total_all = 0
            for i, r in enumerate(self.data["records"], 1):
                amt_str = self._format_amount(r["amount"])
                note_str = f" ({r['note']})" if r.get("note") else ""
                lines.append(f"{i}. {r['date']} {r['category']} {amt_str}{note_str}")
                total_all += r["amount"]
            lines.append("━" * 18)
            lines.append(f"总计：{self._format_amount(total_all)}")

            yield event.plain_result("\n".join(lines))
            return

        # "账单 2026-04" → 指定月份
        yield event.plain_result(self._build_monthly_report(param))

    def _build_monthly_report(self, year_month: str) -> str:
        """构建月度报告"""
        records, total, breakdown = self._get_monthly(year_month)

        if not records:
            return f"📋 {year_month} 暂无记录"

        # 标题格式化
        try:
            y, m = year_month.split("-")
            title = f"{y}年 {m}月 记录"
        except ValueError:
            title = f"{year_month} 记录"

        lines = [title, "━" * 18]
        for r in records:
            day = r["date"][5:]
            amt_str = self._format_amount(r["amount"])
            note_str = f" ({r['note']})" if r.get("note") else ""
            lines.append(f"{day} {r['category']} {amt_str}{note_str}")

        lines.append("━" * 18)
        lines.append(f"本月合计：{self._format_amount(total)}")

        # 分类汇总
        if len(breakdown) > 1:
            for cat, amt in breakdown.items():
                lines.append(f"  {cat}: {self._format_amount(amt)}")

        return "\n".join(lines)

    # ═══════════════════════════════════════
    #  命令：删账 序号
    # ═══════════════════════════════════════

    @filter.command("删账")
    async def delete_record(self, event: AstrMessageEvent):
        """删除一条记录"""
        if not self._check_permission(event):
            return

        msg = event.message_str.strip()
        parts = msg.split()

        if len(parts) != 2:
            yield event.plain_result("📝 格式：删账 序号\n先发「账单 全部」查看序号")
            return

        try:
            idx = int(parts[1]) - 1
            if idx < 0 or idx >= len(self.data["records"]):
                yield event.plain_result("⚠️ 序号不存在，先发「账单 全部」查看")
                return
        except ValueError:
            yield event.plain_result("⚠️ 序号必须是数字")
            return

        removed = self.data["records"].pop(idx)
        self._save_records()

        amt_str = self._format_amount(removed["amount"])
        yield event.plain_result(
            f"🗑️ 已删除：{removed['date']} {removed['category']} {amt_str}"
        )
