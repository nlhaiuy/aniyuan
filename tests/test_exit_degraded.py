"""国内出口抖动：异常判定、短期沿用旧档位、播放宽限冻结、整轮后补测。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from aniyuan.build import retry_unreachable
from aniyuan.check.health import DAY, auto_tier, exit_degraded, smoke_tier, update_health
from aniyuan.report import attention, play_state

NOW = 1_800_000_000


def cand(key, st, direct=None, play=None):
    c = {"origin": "kazumi", "key": key, "source": {}, "notes": [], "smoke": {"status": st}}
    if play:
        c["smoke"]["play"] = play
    if direct:
        c["smoke_direct"] = {"status": direct}
    return c


def mix(both, abroad):
    return [cand("b%d" % i, "ok", "ok") for i in range(both)] + [cand("a%d" % i, "unreachable", "ok") for i in range(abroad)]


# 异常判定：用真实构建的数字（坏的那次 9 / 15，正常里最差的一次 16+ / 8）
assert exit_degraded(mix(9, 15)) == (True, 15, 24)
assert not exit_degraded(mix(20, 8))[0]
assert not exit_degraded(mix(1, 5))[0], "个数太少不下结论"
assert not exit_degraded(mix(9, 15), minimum=0)[0], "0 = 关闭"


def run(age_days, degraded=False, play="ok", st="unreachable"):
    c = cand("x", st, "ok")
    update_health([c], {"kazumi:x": {"last_ok": NOW - int(age_days * DAY), "play": play}}, NOW,
                  hold_days=2, degraded=degraded)
    return c


c = run(0.3)
assert auto_tier(c)[0] == 1 and smoke_tier(c) == 3, auto_tier(c)
assert "实测能播" in play_state(c)[1]
c = run(5)
assert auto_tier(c)[0] == 2 and smoke_tier(c) == 2.2, "超过沿用天数：按只有海外通过降一级"
assert auto_tier(run(5, degraded=True))[0] == 1, "出口异常：沿用期限内都保持"
assert auto_tier(run(20, degraded=True))[0] == 2, "超过 blind_carry_days 不再沿用"
assert smoke_tier(run(0.3, play="mismatch")) == 2.2, "旧成绩比海外通过差时不沿用"
assert auto_tier(run(0.3, st="fail"))[0] == 2, "选择器失败不算打不开，不沿用"

# 出口异常时“没抓到视频”不计数（整源和单条线路）
hist = {"kazumi:x": {"last_ok": NOW - DAY, "play": "ok", "play_none": 2, "lines": {"A": 2}}}
for degraded, expect in ((True, "ok"), (False, "none")):
    c = cand("x", "ok", "ok", play="none")
    c["line_play"] = {"A": "none"}
    new = update_health([c], hist, NOW, play_grace=3, degraded=degraded)
    assert c["smoke"]["play"] == expect and c["line_play"]["A"] == expect, (degraded, c)
    if degraded:
        assert new["kazumi:x"]["play_none"] == 2 and new["kazumi:x"]["lines"]["A"] == 2

# 补测：只测近期通过过、这次打不开的
cs = [cand("recent", "unreachable"), cand("stale", "unreachable"), cand("never", "unreachable"),
      cand("blocked", "blocked"), cand("boom", "unreachable")]
hist = {"kazumi:%s" % k: {"last_ok": NOW - d * DAY} for k, d in (("recent", 1), ("stale", 30), ("blocked", 1), ("boom", 1))}
seen = []


def again(c):
    seen.append(c["key"])
    if c["key"] == "boom":
        raise RuntimeError("x")
    c["smoke"] = {"status": "ok"}


assert retry_unreachable(cs, hist, {"retry_unreachable_wait": 0}, again, now=NOW) == (2, 1)
assert seen == ["recent", "boom"] and cs[4]["smoke"]["status"] == "unreachable"
assert retry_unreachable(cs, hist, {"retry_unreachable": False}, again, now=NOW) == (0, 0)

assert any("节点这次异常" in l for l in attention([], True, (15, 24)))
assert not any("节点这次异常" in l for l in attention([], True))
print("ok")
