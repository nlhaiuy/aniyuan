"""镜像站识别：指纹、换号域名、自有源合并、和官方源按内容去重。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aniyuan import official
from aniyuan.build import merge
from aniyuan.check import health, mirrors

KW = "葬送的芙莉莲"


def fp(host, tpl, items=(("7817", "葬送的芙莉莲"), ("9001", "葬送的芙莉莲 第二季"))):
    return mirrors.fingerprint(KW, [(n, "https://%s%s" % (host, tpl % i)) for i, n in items])


def source(sid, url):
    return {"id": sid, "factoryId": "web-selector", "arguments": {"name": sid, "tier": 1, "searchConfig": {"searchUrl": url}}}


def cand(origin, key, host, print_=None, date=1):
    c = {"origin": origin, "key": key, "date": date, "notes": [],
         "source": source("%s-%s" % (origin, key), "https://%s/s?wd={keyword}" % host),
         "smoke": {"status": "ok", "play": "ok"}}
    if print_:
        c["smoke"]["fp"] = print_
    return c


def main():
    a = fp("m.lm6.net", "/detail/%s.html")
    b = fp("www.lmm21.com", "/index.php/vod/detail/id/%s.html")
    assert mirrors.same(a, b)
    assert not mirrors.same(a, fp("x.com", "/d/%s", (("1", "葬送的芙莉莲"), ("2", "葬送的芙莉莲 第二季"))))   # 同名不同 id
    assert not mirrors.same(a, dict(b, kw="海贼王"))
    assert mirrors.fingerprint(KW, [("葬送的芙莉莲", "https://x.com/d/1")]) is None   # 只有一条不下结论
    assert mirrors.rotation_key("lmm21") == mirrors.rotation_key("lmm22") == "lmm##"
    assert mirrors.rotation_key("anime1") is None and mirrors.rotation_key("dm84") is None

    # 自有两份镜像合并成一个，id 沿用 AniBaka 的
    chosen, _ = merge([cand("kazumi", "LMM", "www.lmm21.com", b, 2), cand("anibaka", "lm6", "m.lm6.net", a)], {})
    assert len(chosen) == 1 and len(chosen[0]["group"]) == 2 and "lm6" in chosen[0]["source"]["id"], chosen
    # 关掉开关就不合并
    two = [cand("kazumi", "LMM", "www.lmm21.com", b), cand("anibaka", "lm6", "m.lm6.net", a)]
    assert len(merge(two, {"mirror_detect": False})[0]) == 2

    # 这次打不开时沿用历史指纹
    old = cand("anibaka", "lm6", "m.lm6.net")
    old["smoke"] = {"status": "unreachable"}
    old["health"] = {"fp": a}
    assert len(merge([cand("kazumi", "LMM", "www.lmm21.com", b), old], {})[0]) == 1
    c = cand("anibaka", "lm6", "m.lm6.net", a)
    hist = health.update_health([c], {}, 1000)
    assert hist["anibaka:lm6"]["fp"] == a

    # 官方按内容认出：域名对不上也降档，并记下认出的是哪个
    site = {"name": "路漫漫", "tier": 2, "names": {"manman"}, "path": "subs/web/t2/x.json",
            "source": source("o", "https://manman.example/s?wd={keyword}")}
    c = cand("anibaka", "lm6", "m.lm6.net", a)
    rows = official.reconcile([c], [site], {}, lambda s: {"status": "ok", "fp": b})
    assert rows and rows[0]["action"] == "demote" and c["source"]["arguments"]["tier"] == 4
    assert c["mirror_of"] == [site["path"]]
    # 官方这次打不开：靠记忆仍认得；只降档
    c = cand("anibaka", "lm6", "m.lm6.net", a)
    c["health"] = {"mirror_of": [site["path"]]}
    rows = official.reconcile([c], [site], {"official_dedupe": "exclude"}, lambda s: {"status": "unreachable"})
    assert rows[0]["action"] == "demote" and not c.get("dropped")
    # 官方实测指纹对不上了：记忆作废
    c = cand("anibaka", "lm6", "m.lm6.net", a)
    c["health"] = {"mirror_of": [site["path"]]}
    assert official.reconcile([c], [site], {}, lambda s: {"status": "ok", "fp": dict(b, items=[["1", "x"], ["2", "y"]])}) == []
    assert "mirror_of" not in c
    # 不相干的站不受影响
    c = cand("anibaka", "other", "other.example", fp("other.example", "/d/%s", (("5", "A"), ("6", "B"))))
    assert official.reconcile([c], [site], {}, lambda s: {"status": "ok", "fp": b}) == []

    # 换号域名：不联网也认得
    site = dict(site, names={"lmm22"})
    assert official.find_matches(source("m", "https://www.lmm21.com/s?wd={keyword}"), [site])
    print("OK")


def pruned_never_wins():
    """长期失效的来源这次变成打不开、且更新时间较新，也不能胜出（否则整个站被移出订阅）。"""
    dead = cand("anibaka", "2kdm", "2kdm.com", date=9)
    dead["smoke"], dead["health"] = {"status": "unreachable"}, {"fails": 48}
    alive = cand("kazumi", "mutefun", "2kdm.com", date=1)
    alive["smoke"], alive["health"] = {"status": "blocked"}, {}
    chosen, _ = merge([dead, alive], {"prune_failed_after": 7})
    assert [c["key"] for c in chosen] == ["mutefun"], chosen


if __name__ == "__main__":
    main()
    pruned_never_wins()
