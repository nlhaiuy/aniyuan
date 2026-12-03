"""镜像站识别：域名不同、内容是同一个库的站（lm6.net 和 lmm21.com 都是路漫漫）。

苹果 CMS 一类的站，条目 id 是数据库自增号，镜像站之间原样一致。所以拿同一个关键词的搜索结果比
「条目 id + 名称」：两个互不相干的站不可能同时撞上两对以上。指纹记在 state/health.json 里，
某次打不开时沿用，订阅不会来回合并 / 拆开。

另外认“换号域名”：lmm21 / lmm22 这种两位编号。只认两位，且两边都带编号（anime1.me 和 anime7.top 不是一个站）。
"""
import re
import unicodedata
from urllib.parse import urlparse

MIN_COMMON = 2      # 至少几对「id + 名称」一致
MIN_RATIO = 0.6     # 一致的对数占较少那一方的比例
MAX_ITEMS = 30
NUMBERED = re.compile(r"([a-z]{3,})\d{2}")


def rotation_key(name):
    """lmm22 -> "lmm##"；不是换号域名的返回 None。"""
    m = NUMBERED.fullmatch(name or "")
    return m.group(1) + "##" if m else None


def fingerprint(keyword, subjects):
    """subjects：[(名称, 详情页链接)] -> {"kw", "items": [[id, 名称]]}；没有数字 id 的条目不算，不够 MIN_COMMON 个返回 None。"""
    items = []
    for name, url in subjects:
        ids = re.findall(r"\d+", urlparse(url).path)
        text = re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(name)))
        if ids and text:
            pair = [ids[-1], text]
            if pair not in items:
                items.append(pair)
    if len(items) < MIN_COMMON:
        return None
    return {"kw": keyword, "items": sorted(items)[:MAX_ITEMS]}


def same(a, b):
    if not a or not b or a.get("kw") != b.get("kw"):
        return False
    x, y = {tuple(i) for i in a.get("items") or []}, {tuple(i) for i in b.get("items") or []}
    common = len(x & y)
    return common >= MIN_COMMON and common >= MIN_RATIO * min(len(x), len(y))


def of(c):
    """候选的指纹：这次国内出口 > 这次海外直连 > 历史记录。"""
    return ((c.get("smoke") or {}).get("fp") or (c.get("smoke_direct") or {}).get("fp")
            or (c.get("health") or {}).get("fp"))
