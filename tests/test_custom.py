"""手工规则（custom/）：anirule / Animeko 导出的原文能进流水线；坏文件只跳过自己。"""
import json, os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from aniyuan import build

bad = 0
def check(name, ok):
    global bad
    print(("OK  " if ok else "BAD ") + name); bad += (not ok)

d = tempfile.mkdtemp()
def put(fn, text, enc="utf-8"):
    open(os.path.join(d, fn), "w", encoding=enc).write(text if isinstance(text, str) else json.dumps(text, ensure_ascii=False))

def web(host, **sc):
    base = {"searchUrl": "https://%s/s?wd={keyword}" % host, "subjectFormatId": "a",
            "selectorSubjectFormatA": {"selectLists": "a.t"}, "channelFormatId": "no-channel",
            "selectorChannelFormatNoChannel": {"selectEpisodes": "a.ep"}}
    base.update(sc)
    return {"factoryId": "web-selector", "version": 2, "arguments": {"name": "站", "searchConfig": base}}

put("a.json", {"schemaVersion": 2, "mediaSources": [web("www.aaa.com")]}, "utf-8-sig")   # anirule 的导出格式，带 BOM
put("b.json", web("bbb.com", matchVideo={"matchVideoUrl": "xyz"}))
api = {"factoryId": "json-api", "version": 1, "arguments": {"name": "接口站", "iconUrl": "", "tier": 2, "searchConfig": {
    "baseUrl": "", "search": {"request": {"url": "https://api.ccc.com/s?q={keyword}"}},
    "subject": {"request": {"url": "https://api.ccc.com/d/{id}"}}, "play": {"request": {"url": ""}}}}}
put("c.json", {"exportedMediaSourceDataList": {"mediaSources": [api, web("ddd.com")]}})
put("坏.json", "{not json")
put("半成品.json", {"mediaSources": [{"factoryId": "web-selector", "arguments": {"searchConfig": {"searchUrl": "https://e.com/{keyword}", "subjectFormatId": "a"}}}]})
put("README.md", "x")

cs = {c["key"]: c for c in build.collect_custom(d, {})}
check("读到 6 个候选，忽略非 json", sorted(cs) == sorted(["a", "b", "c#1", "c#2", "坏", "半成品"]))
a = cs["a"]["source"]
check("id 按域名生成", a["id"] == "aniyuan-aaa-com")
check("档位交给自动分档", a["arguments"]["tier"] == 4)
mv = a["arguments"]["searchConfig"]["matchVideo"]
check("补上默认 matchVideo，认得出 m3u8", re.search(mv["matchVideoUrl"].replace("\\/", "/"), "https://x.com/v/index.m3u8"))
mv = cs["b"]["source"]["arguments"]["searchConfig"]["matchVideo"]
check("规则自带的 matchVideo 优先，缺的字段补齐", mv["matchVideoUrl"] == "xyz" and mv["enableNestedUrl"] is True)
c1 = cs["c#1"]["source"]
check("接口规则：tier=2 被重置、空 play 去掉、补 baseUrl",
      c1["arguments"]["tier"] == 4 and "play" not in c1["arguments"]["searchConfig"]
      and c1["arguments"]["searchConfig"]["baseUrl"] == "https://api.ccc.com")
check("坏文件和半成品只跳过自己，写明原因",
      all(cs[k]["source"] is None and "无法使用" in cs[k]["notes"][0] for k in ("坏", "半成品")))
check("目录不存在：空", build.collect_custom(os.path.join(d, "nope"), {}) == [])

# 同站取舍：检测结果一样时手工规则（更新）胜出；手工规则失败时让位给上游
def cand(origin, status, date):
    s = json.loads(json.dumps(a))
    return {"origin": origin, "key": "k", "source": s, "date": date, "notes": [], "smoke": {"status": status, "play": "ok"}}
chosen, _ = build.merge([cand("kazumi", "ok", 100), cand("custom", "ok", 200)], {})
check("都通过：取更新的手工规则", [c["origin"] for c in chosen] == ["custom"])
chosen, _ = build.merge([cand("kazumi", "ok", 100), cand("custom", "fail", 200)], {})
check("手工规则失败：用上游", [c["origin"] for c in chosen] == ["kazumi"])

sys.exit(1 if bad else 0)
