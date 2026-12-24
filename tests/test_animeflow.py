"""AnimeFlow 规则库：字段适配、转换、收集（坏文件 / 缺文件只跳过自己）、来源说明。"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aniyuan.build import collect_animeflow
from aniyuan.convert.animeflow import convert_plugin, to_kazumi
from aniyuan.normalize import source_note

XPATH = {"api": "1", "version": "1.0.1", "name": "路慢慢动漫", "iconUrl": "https://x.com/i.png", "baseUrl": "https://x.com/",
         "searchUrl": "https://x.com/s?wd={keyword}", "searchList": "//ul/li", "searchName": "//h6/a", "searchLink": "//h6/a",
         "lineNames": "//div/span", "lineList": "//div[contains(@class,'list')]", "episode": "//a"}
POST = {"api": "2", "version": "1", "name": "次元城", "baseUrl": "https://y.com/", "searchMode": "api", "chapterMode": "api",
        "searchApiConfig": {"request": {"method": "POST", "url": "https://y.com/s", "query": {}}, "listPath": "$.data[*]",
                            "namePath": "$.name", "sourcePath": "$.id"},
        "chapterApiConfig": {"request": {"method": "GET", "url": "https://y.com/e"}}}


def main():
    k = to_kazumi(XPATH)
    assert k["chapterRoads"] == XPATH["lineList"] and k["chapterResult"] == "//a" and k["searchResult"] == "//h6/a"
    assert k["searchURL"] == XPATH["searchUrl"] and k["baseURL"] == "https://x.com/"

    res = convert_plugin(XPATH, {}, "lmm")
    assert res.source and res.status in ("ok", "partial"), res.notes
    a = res.source["arguments"]
    assert res.source["id"] == "animeflow-lmm" and a["iconUrl"] == "https://x.com/i.png" and a["description"] == ""
    assert "{keyword}" in a["searchConfig"]["searchUrl"]
    assert convert_plugin(POST, {}, "cyc").source is None   # 转不了的写明原因，不报错

    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.join(tmp, "plugins")
        os.makedirs(d)
        for fn, body in (("lmm.json", json.dumps(XPATH)), ("cyc.json", json.dumps(POST)), ("bad.json", "{坏的")):
            open(os.path.join(d, fn), "w", encoding="utf-8").write(body)
        index = [{"name": "路慢慢动漫", "version": "1.0.1", "path": "lmm.json", "updateTime": "1797623631383"},
                 {"name": "次元城", "version": "1", "path": "cyc.json", "updateTime": "1797621221685"},
                 {"name": "坏", "version": "1", "path": "bad.json", "updateTime": "1"},
                 {"name": "没有文件", "version": "1", "path": "gone.json", "updateTime": "1"}]
        json.dump(index, open(os.path.join(d, "index.json"), "w"))
        cs = {c["key"]: c for c in collect_animeflow(tmp, {})}
    assert set(cs) == {"lmm", "cyc", "bad", "gone"}
    assert cs["lmm"]["source"] and cs["lmm"]["date"] == 1797623631 and cs["lmm"]["live_hosts"] == ["x.com"]
    assert cs["cyc"]["source"] is None and any("无法转换" in n for n in cs["cyc"]["notes"])
    assert cs["bad"]["source"] is None and cs["gone"]["source"] is None

    note = source_note({"origin": "animeflow", "key": "lmm", "version": "1.0.1", "source": res.source})
    assert note == "AnimeFlow 规则 lmm v1.0.1，自动转换", note
    print("OK")


if __name__ == "__main__":
    main()
