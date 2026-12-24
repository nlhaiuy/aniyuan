"""AnimeFlow 规则（animeFlow-assets/plugins/*.json）-> Animeko 数据源。

AnimeFlow 的规则是 Kazumi 规则的变体：搜索 / 接口字段同名，线路和剧集换了名字——
lineList = Kazumi 的 chapterRoads，episode = chapterResult，lineNames 是线路名的 XPath。
先适配成 Kazumi 规则，再走一样的转换；转不了的（POST 搜索等）返回 unsupported 并写明原因。
"""
from .kazumi import convert_rule

DIRECT = ("name", "version", "searchMode", "chapterMode", "searchApiConfig", "chapterApiConfig", "antiCrawlerConfig")


def to_kazumi(plugin):
    rule = {k: plugin[k] for k in DIRECT if plugin.get(k) not in (None, "")}
    rule.update(
        baseURL=plugin.get("baseUrl", ""), searchURL=plugin.get("searchUrl", ""),
        searchList=plugin.get("searchList", ""), searchName=plugin.get("searchName", ""),
        searchResult=plugin.get("searchLink", ""),
        chapterRoads=plugin.get("lineList", ""), chapterResult=plugin.get("episode", ""),
    )
    for ours, theirs in (("userAgent", "userAgent"), ("referer", "referer")):
        if plugin.get(theirs):
            rule[ours] = plugin[theirs]
    return rule


def convert_plugin(plugin, config=None, key=None):
    res = convert_rule(to_kazumi(plugin), config)
    if res.source:
        a = res.source["arguments"]
        a["description"] = ""   # “来源”说明由 build.py 统一生成
        if str(plugin.get("iconUrl", "")).startswith("http"):
            a["iconUrl"] = plugin["iconUrl"]
        if key:   # 中文名转不出可读 id（会变成 rule），用文件名
            res.source["id"] = "animeflow-" + key
    return res
