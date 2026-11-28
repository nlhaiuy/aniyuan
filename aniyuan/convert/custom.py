"""手工规则：custom/*.json（anirule 或 Animeko 导出的原文，整段粘贴即可）-> 候选。

和上游规则走同一条流水线：联网检测、自动修复、分线路、播放检测、自动分档、同站取舍、与官方订阅去重。
接受三种写法：单个数据源；{"mediaSources": [...]}；{"exportedMediaSourceDataList": {"mediaSources": [...]}}。
档位一律交给自动分档（anirule 的接口规则固定写 tier=2，保留的话自动分档会跳过它）。
"""
import json
import re
from urllib.parse import urlparse

from .anibaka import site_host

# Animeko 对没写 matchVideo 的网页规则使用的默认值（anirule 在默认值够用时就不写）。
# 不补上的话，播放检测会把这类规则一律判成“认不出视频地址”。
DEFAULT_MATCH_VIDEO = {
    "enableNestedUrl": True,
    "matchNestedUrl": r"^.+(m3u8|vip|xigua\.php).+\?",
    "matchVideoUrl": r"(^http(s)?:\/\/(?!.*http(s)?:\/\/).+((\.mp4)|(\.mkv)|(m3u8)).*(\?.+)?)|(akamaized)|(bilivideo.com)",
}


def extract_sources(data):
    if isinstance(data, dict):
        for box in (data, data.get("exportedMediaSourceDataList")):
            if isinstance(box, dict) and isinstance(box.get("mediaSources"), list):
                return box["mediaSources"]
        if "factoryId" in data:
            return [data]
    return []


def convert_source(raw, config=None):
    """返回 (source, 问题)。source 为 None 时问题说明为什么用不了。"""
    config = config or {}
    if not isinstance(raw, dict) or not isinstance(raw.get("arguments"), dict):
        return None, "不是数据源（缺 arguments）"
    kind = raw.get("factoryId")
    s = json.loads(json.dumps(raw))
    a = s["arguments"]
    sc = a.get("searchConfig")
    if not isinstance(sc, dict):
        return None, "缺 searchConfig"
    if kind == "web-selector":
        if "{keyword}" not in str(sc.get("searchUrl") or ""):
            return None, "searchUrl 里没有 {keyword}"
        if not sc.get("subjectFormatId") or not sc.get("channelFormatId"):
            return None, "规则没生成完整（缺搜索结果或剧集的写法）"
        sc["matchVideo"] = dict(DEFAULT_MATCH_VIDEO, **(sc.get("matchVideo") or {}))
    elif kind == "json-api":
        url = str((((sc.get("search") or {}).get("request")) or {}).get("url") or "")
        if not url or not isinstance(sc.get("subject"), dict) or not (sc["subject"].get("request") or {}).get("url"):
            return None, "规则没生成完整（缺搜索请求或章节请求）"
        if not a.get("iconUrl") and not sc.get("baseUrl"):   # 认站要靠其中一个
            u = urlparse(url)
            if u.netloc:
                sc["baseUrl"] = "%s://%s" % (u.scheme, u.netloc)
        play = sc.get("play")
        if play and not (play.get("request") or {}).get("url"):   # anirule 没抓到播放接口时留的空模板
            del sc["play"]
    else:
        return None, "不支持的类型 %r" % kind
    try:
        host = site_host(s)
    except (KeyError, TypeError, AttributeError, ValueError):
        host = ""
    slug = re.sub(r"[^a-z0-9]+", "-", host.lower()).strip("-")
    if not slug:
        return None, "认不出站点域名"
    s["id"] = "aniyuan-" + slug
    s["version"] = s.get("version") or (2 if kind == "web-selector" else 1)
    a["name"] = a.get("name") or host
    a.setdefault("description", "")
    a.setdefault("iconUrl", "")
    a["tier"] = config.get("default_tier", 4)
    return s, ""
