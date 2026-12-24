#!/usr/bin/env python3
"""KazumiRules + AniBakaRule + 纯纯看番社区 JS 源 -> 一个 Animeko 订阅。

用法:
  python -m aniyuan --kazumi ./KazumiRules --anibaka ./AniBakaRule --out dist
  python -m aniyuan --kazumi ./KazumiRules --anibaka ./AniBakaRule --out dist --smoke

  --kazumi / --anibaka 都可以省略其中一个（只转换另一个）。
  两个仓库最好是完整克隆（fetch-depth: 0），才能取到每个规则文件的最后修改时间。

合并规则：
  1. 按“站点主机名”（去掉 www./m.，可在 config.json 的 site_aliases 里手动并站）分组；
  2. 同一站点在多个来源里都有，取最后修改时间更新的那个（并列时 Kazumi > 纯纯看番 > AniBaka）；
  3. 站点在 AniBaka 里有时，订阅里的 id 取自 AniBaka 的 key，否则取 Kazumi 规则名，输出时统一成 aniyuan-<站点名>；
     id 不随“谁赢了”变化，Animeko 里用户的启用状态才不会丢。
"""
import argparse
import copy
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

from .convert.anibaka import convert_anx, site_host, source_id
from .convert.kazumi import convert_rule
from .convert.animeflow import convert_plugin
from .convert.easybangumi import convert_extension
from .check.domains import host_of, sld
from .check import mirrors, network, ua as ua_mod
from .check.health import (DEFAULT_CARRY_DAYS, DEFAULT_PLAY_GRACE, abroad_ok, cand_key, DEFAULT_THRESHOLD, auto_tier, blind_spots, confirmed_fail, prunable,
                           smoke_tier, update_health, DEFAULT_HOLD_DAYS, DEFAULT_DEGRADED_MIN, DEFAULT_DEGRADED_RATIO,
                           exit_degraded, recently_ok)
from . import report as reporting
from .normalize import normalize_source
from .check.repair import (brittle, find_search_selector, mine_presets, repair_match_video, repair_source,
                           search_stats)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 仓库根目录（config.json、state/ 等所在）
DEFAULT_FALLBACK_KEYWORDS = ["海贼王", "鬼灭之刃"]   # 主关键词搜不到时依次换用（config.smoke_fallback_keywords 可改，[] 关闭）


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_state(path, data):
    """写 state 文件：先写临时文件再改名，中途被打断或别人同时在读，都不会看到半截 / 空文件。"""
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def strip_private(source):
    s = json.loads(json.dumps(source))
    for k in [k for k in s if k.startswith("_")]:
        del s[k]
    return s


def git_date(repo, relpath):
    """文件最后一次提交的时间（epoch 秒）；取不到返回 None。"""
    try:
        out = subprocess.run(["git", "-C", repo, "log", "-1", "--format=%ct", "--", relpath],
                             capture_output=True, text=True, timeout=30).stdout.strip()
        return int(out) if out else None
    except Exception:
        return None


def file_hash(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


def apply_state(cands, state, now):
    """用“内容哈希”判断规则什么时候真的改过，代替 git 提交日期（发布/整理提交也会动日期）。

    第一次见到（没有记录）：用 git 日期。之后哈希不变：沿用记录的日期，不管 git 日期怎么变；
    哈希变了：说明内容真的改了，取 git 日期（若它比记录新）否则取本次同步时间。
    返回新的 state（只保留这次出现的候选）。
    """
    new = {}
    for c in cands:
        key = "%s:%s" % (c["origin"], c["key"])
        h, git = c.get("raw_hash"), c.get("date")
        old = state.get(key)
        if not h:
            c["date_basis"] = "git"
            new[key] = old or {}
            continue
        if old and old.get("hash") == h and old.get("date"):
            c["date"], c["date_basis"] = old["date"], "内容未变"
        elif old and old.get("date"):
            c["date"] = git if git and git > old["date"] else now
            c["date_basis"] = "内容已变"
        else:
            c["date_basis"] = "首次记录"
        new[key] = {"hash": h, "date": c["date"]}
    return new


def fmt_date(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d") if ts else "未知"


def parse_iso(s):
    try:
        return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())
    except Exception:
        return None


# ---------------------------------------------------------------- 收集候选
def rewrite_origin(source, old_origin, new_origin):
    """搜索被跳转到新域名、且之后一切正常时，把源里的旧域名整体换成新域名。"""
    from urllib.parse import urlparse
    old, new = urlparse(old_origin).netloc, urlparse(new_origin).netloc
    text = json.dumps(source, ensure_ascii=False).replace("://" + old, "://" + new)
    return json.loads(text)


def line_fingerprint(source):
    """分线路缓存的适用条件：合并写法的剧集选择器和站点都没变。"""
    sc = source["arguments"]["searchConfig"]
    return "v2|%s|%s" % (site_host(source), (sc.get("selectorChannelFormatNoChannel") or {}).get("selectEpisodes", ""))


def config_digest(source):
    """规则转换出来的原始配置的指纹（在自动修复 / 换域名之前算）。上游规则一改，指纹就变。"""
    sc = source["arguments"].get("searchConfig") or {}
    return hashlib.sha1(json.dumps(sc, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def keep_lines(cands, line_cache, config):
    """这次没拿到页面（两个出口都打不开 / 被拦）的源沿用缓存的分线路写法，订阅不随站点能不能访问来回变。"""
    from .check import channels
    if not config.get("auto_channels", True):
        return
    for c in cands:
        src = c.get("source")
        if not src or src.get("factoryId") != "web-selector" or (c.get("smoke") or {}).get("status") not in ("blocked", "unreachable") \
                or abroad_ok(c) or src["arguments"]["searchConfig"].get("channelFormatId") != "no-channel":
            continue
        rec = (line_cache or {}).get(cand_key(c))
        if rec and rec.get("search_config") and rec.get("origin") == config_digest(src):
            # 上游规则没变：整套沿用上次验证过的配置（当时可能自动修过选择器 / 换过域名，这次没页面修不了）
            src = copy.deepcopy(src)
            src["arguments"]["searchConfig"] = copy.deepcopy(rec["search_config"])
            c["source"] = src
            c["notes"].append("这次没拿到页面，沿用上次验证过的分线路配置")
        elif rec and rec.get("for") == line_fingerprint(src):
            c["source"] = channels.with_channels(src, rec["config"])
            c["notes"].append("这次没拿到页面，沿用上次验证过的分线路写法")


def keep_origins(cands, history, config):
    """这次打不开 / 被拦的源，沿用上次检测通过时确认过的新域名；否则订阅会在新旧域名之间来回换。
    只在源里仍是当时的旧域名时替换（上游规则自己换了域名就以上游为准）。检测明确失败的不沿用。"""
    if not config.get("follow_redirects", True):
        return
    from urllib.parse import urlparse
    for c in cands:
        src = c.get("source")
        moved = (history.get(cand_key(c)) or {}).get("moved")
        if not src or not moved or (c.get("smoke") or {}).get("status") not in ("blocked", "unreachable"):
            continue
        old, new = moved
        url = urlparse(src["arguments"]["searchConfig"].get("searchUrl", ""))
        if "%s://%s" % (url.scheme, url.netloc) == old:
            c["source"] = rewrite_origin(src, old, new)
            c["notes"].append("这次没拿到页面，沿用上次确认过的新域名 %s" % new)


def regroup(c, ctx, line_cache, line_presets, config):
    """检测通过的源：能分线路就升级成 index-grouped（见 check/channels.py），并记下每条线路的第一集供播放检测。"""
    from .check import channels
    html = ctx.get("detail_html")
    base = ctx.get("detail_final_url") or ctx.get("detail_url") or ""
    if not config.get("auto_channels", True) or not html or c["source"].get("factoryId") != "web-selector":
        return
    key = cand_key(c)
    rec = (line_cache or {}).get(key) or {}
    try:
        fingerprint = line_fingerprint(c["source"])
        cached = rec.get("config") if rec.get("for") == fingerprint else None
        new, fl = channels.upgrade(c["source"], html, base, cached, line_presets)
        if new:
            c["source"] = new
            if line_cache is not None:
                line_cache[key] = {"for": fingerprint, "config": fl, "origin": c.get("origin_digest"),
                                   "search_config": copy.deepcopy(new["arguments"]["searchConfig"])}
        lines = channels.lines_of(c["source"]["arguments"]["searchConfig"], html, base)
    except Exception as e:   # 分线路只是增强，出任何问题都保持原样
        print("分线路出错，%s 保持原样：%s" % (key, e), file=sys.stderr)
        return
    c["lines"] = lines
    if new:
        c["notes"].append("自动分线路（%d 条：%s）" % (len(lines), "、".join(n for n, _ in lines)))


def probe(c, keyword, session, presets, config, line_cache=None, line_presets=((), ())):
    """联网检测一个候选：必要时换备用关键词、自动修复选择器、跟随域名跳转。结果写进 c["smoke"]。"""
    c["origin_digest"] = config_digest(c["source"])   # 要在任何修复 / 改写之前
    import time
    from .check.smoke import _blocked, check_source, fix_encoding
    c.setdefault("orig_site", site_host(c["source"]))   # 域名跳转 / 跟随上游之前的站点，merge 分组时也要认它
    ctx = {}
    r = check_source(c["source"], keyword, session=session, ctx=ctx)
    # 搜索页能打开、但这个关键词没搜出结果：可能只是站里没这部番（或限制了搜索频率），先换备用关键词再下结论
    for alt in config.get("smoke_fallback_keywords", DEFAULT_FALLBACK_KEYWORDS):
        if not (r["status"] == "fail" and r.get("stage") == "search"):
            break
        if alt == keyword:
            continue
        time.sleep(config.get("smoke_fallback_wait", 1))
        ctx2 = {}
        r2 = check_source(c["source"], alt, session=session, ctx=ctx2)
        if r2["status"] == "ok":
            ctx.clear()
            ctx.update(ctx2)
            r = dict(r2, keyword=alt)
            keyword = alt   # 后面的修复 / 复检都用这个关键词
            c["notes"].append("搜索「%s」没有结果，换成「%s」检测通过" % (config.get("smoke_keyword", "葬送的芙莉莲"), alt))
            break

    def fetch(url):
        try:
            resp = session.get(url, headers=ua_mod.request_headers(c["source"]["arguments"]["searchConfig"].get("userAgent")),
                               timeout=15)
            fix_encoding(resp)
            return resp.text if resp.status_code == 200 and not _blocked(resp.text) else None
        except Exception:
            return None

    def try_repair(which, require_not_fewer=None):
        new, why = repair_source(c["source"], ctx, keyword, presets, fetch, which, c.get("search_hints") or ())
        if not new:
            return False, why
        if ctx.get("detail_url_repaired"):
            new["_probe_detail_url"] = ctx["detail_url_repaired"]
        ctx2 = {}
        r2 = check_source(new, keyword, session=session, ctx=ctx2)
        if r2["status"] != "ok":
            return False, "修复后的选择器仍未通过：" + r2["reason"]
        if require_not_fewer is not None and r2.get("episode_count", 0) < require_not_fewer:
            return False, "替换后剧集数更少，保留原配置"
        new.pop("_probe_detail_url", None)
        new["arguments"]["description"] = "[选择器已自动修复] " + new["arguments"].get("description", "")
        c["source"] = new
        c["notes"].append("已自动修复选择器：" + why)
        ctx.clear()
        ctx.update(ctx2)
        r2["repaired"] = why
        return True, r2

    if c["source"].get("factoryId") == "web-selector" and config.get("repair", True):
        if r["status"] == "fail" and r.get("stage") in ("search", "episodes"):
            ok, res = try_repair("both" if r["stage"] == "search" else "episodes")
            if ok:
                r = res
            else:
                r["reason"] += "（自动修复也失败：%s）" % res
        elif r["status"] == "ok" and config.get("replace_brittle", True) and brittle(c["source"]):
            ok, res = try_repair("both", require_not_fewer=r.get("episode_count", 0))
            if ok:
                r = res
        elif r["status"] == "ok" and c.get("loose_search") and config.get("calibrate_loose", True) \
                and ctx.get("search_html"):
            # AniBaka 规则没写 detailPattern：结果选择器是“猜的”，检测通过也可能混进了非结果链接。
            # 在真实搜索页上和（同站其它来源提供的）候选比命中率，明显更准才替换，且剧集数不能变少
            sel = (c["source"]["arguments"]["searchConfig"].get("selectorSubjectFormatA") or {}).get("selectLists", "")
            h0, t0 = search_stats(ctx["search_html"], sel, keyword) if sel else (0, 0)
            best = find_search_selector(ctx["search_html"], keyword, presets, c.get("search_hints") or ())
            if best and best[2] and best[1] / best[2] > (h0 / t0 if t0 else 0):
                ok, res = try_repair("both", require_not_fewer=r.get("episode_count", 0))
                if ok:
                    r = res
    c.pop("moved", None)
    fo = r.get("final_origin")
    if fo and r["status"] == "ok" and config.get("follow_redirects", True):
        from urllib.parse import urlparse
        sc = c["source"]["arguments"]["searchConfig"]
        old = "%s://%s" % (urlparse(sc["searchUrl"]).scheme, urlparse(sc["searchUrl"]).netloc)
        c["source"] = rewrite_origin(c["source"], old, fo)
        c["notes"].append("域名已跳转，改用新域名 %s（原 %s）" % (fo, old))
        if old != fo:
            c["moved"] = [old, fo]
    c["smoke"] = r
    if r["status"] == "ok":
        regroup(c, ctx, line_cache, line_presets, config)


def apply_probe(c):
    """把检测时发现的、必须写回订阅配置的修正（链接模板 / 请求体）应用到源上。"""
    r = c["smoke"]
    if r.get("template"):
        c["source"]["arguments"]["searchConfig"]["selectorSubjectFormatJsonPathIndexed"]["linkTemplate"] = r["template"]
    if r.get("subject_body"):   # json-api：章节请求体里的 id 不带引号才通过
        c["source"]["arguments"]["searchConfig"]["subject"]["request"]["body"] = r["subject_body"]
        c["notes"].append("章节接口的 id 参数改成不带引号的写法（带引号被接口拒绝）")


def retry_unreachable(cands, history, config, run, now=None):
    """近期通过过、这次却打不开的候选，等整轮测完后再补测一次：代理节点 / 站点的抖动往往持续几分钟，
    当场重试躲不过去。只补测 unreachable（没拿到页面，源配置没被改过，可以安全重测）。
    run(c)：重新检测并写入 c["smoke"]。返回 (补测个数, 恢复个数)。config.retry_unreachable=false 关闭。"""
    if not config.get("retry_unreachable", True):
        return 0, 0
    now = time.time() if now is None else now
    days = config.get("blind_carry_days", DEFAULT_CARRY_DAYS)
    todo = [c for c in cands if c.get("source") is not None and (c.get("smoke") or {}).get("status") == "unreachable"
            and recently_ok(history, cand_key(c), now, days)]
    if not todo:
        return 0, 0
    time.sleep(config.get("retry_unreachable_wait", 60))
    back = 0
    for c in todo:
        first = c["smoke"]
        try:
            run(c)
        except Exception as e:   # 补测只是多给一次机会，出错就保留第一次的结果
            print("补测出错，%s 保留原结果：%s" % (cand_key(c), e), file=sys.stderr)
            c["smoke"] = first
            continue
        if c["smoke"]["status"] == "ok":
            back += 1
            c["notes"].append("第一次打不开，整轮测完后补测通过")
        time.sleep(1)
    return len(todo), back


def direct_pass(cands, config, session=None, line_cache=None, line_presets=((), ())):
    """海外直连：用不经代理的 GitHub 海外出口，把每个候选再测一遍，结果写进 c["smoke_direct"]。
    只做搜索 + 详情这两步（不修复、不改源）。结果既用来在报告里对比两个出口，也真正参与排名：国内没通过、海外通过的照样采用（health.abroad_ok）。
    浏览器 403 回退走的是代理，必须关掉，否则会把国内视角混进“海外直连”的结果里。"""
    from .check import smoke as smoke_mod
    from .check.smoke import check_source
    session = session or network.new_session(None)
    keyword = config.get("smoke_keyword", "葬送的芙莉莲")
    prev = smoke_mod.FETCHER
    smoke_mod.set_browser_fetcher(None)
    try:
        for c in cands:
            if c.get("source") is None:
                continue
            try:
                ctx = {}
                r = check_source(c["source"], keyword, session=session, ctx=ctx)
                for alt in config.get("smoke_fallback_keywords", DEFAULT_FALLBACK_KEYWORDS):   # 和主检测同样的备用关键词规则
                    if not (r["status"] == "fail" and r.get("stage") == "search"):
                        break
                    if alt != keyword:
                        ctx2 = {}
                        r2 = check_source(c["source"], alt, session=session, ctx=ctx2)
                        if r2["status"] == "ok":
                            r, ctx = r2, ctx2
                            break
            except Exception as e:   # 对照检测出任何问题都不能拖垮主流程
                r = {"status": "skipped", "reason": "对照检测出错：%s" % type(e).__name__}
            c["smoke_direct"] = {k: r[k] for k in ("status", "reason", "episode_count", "fp") if k in r}
            if c.get("needs_play") and r.get("sample"):   # 等着学 play 的 json-api 源：主出口没检测到条目时，学习要用这份样本
                c["smoke_direct"]["sample"] = r["sample"]
            if abroad_ok(c):
                c["notes"].append("国内出口检测%s，但 GitHub 海外直连通过，照样采用（排名低一级）" % c["smoke"]["status"])
            if abroad_ok(c):   # 主出口没拿到页面时，用海外拿到的页面分线路
                regroup(c, ctx, line_cache, line_presets, config)
            time.sleep(config.get("smoke_direct_wait", 0.5))
    finally:
        smoke_mod.set_browser_fetcher(prev)


# 两个出口的结果怎么归类：只看“有没有通过”，没通过的再看是被拦 / 打不开 / 选择器不对
EXIT_NOTE = {
    ("ok", "ok"): "两边都通过",
    ("ok", "blocked"): "国内通过、海外被拦（海外服务器常被站点拦，符合预期）",
    ("ok", "unreachable"): "国内通过、海外打不开",
    ("ok", "fail"): "国内通过、海外选择器没选中（站点对海外返回了不同页面）",
}


def exit_compare(cands):
    """两个出口的对比：返回 (分类计数, 差异清单)。只统计两边都有结果的候选。
    清单行：(候选, 国内状态, 海外状态, 说明, 是否入选)。"""
    cats = {"both_ok": 0, "cn_only": 0, "abroad_only": 0, "neither": 0}
    rows = []
    for c in cands:
        a, b = (c.get("smoke") or {}).get("status"), (c.get("smoke_direct") or {}).get("status")
        if not a or not b or c.get("source") is None:
            continue
        key = "%s:%s" % (c["origin"], c["key"])
        if a == "ok" and b == "ok":
            cats["both_ok"] += 1
        elif a == "ok":
            cats["cn_only"] += 1
            rows.append((key, a, b, EXIT_NOTE.get((a, b), "国内通过、海外没通过"), bool(c.get("chosen"))))
        elif b == "ok":
            cats["abroad_only"] += 1
            rows.append((key, a, b, "海外通过、国内出口没通过：已按海外直连的结果采用（排名低一级）；可能是代理线路问题，也可能站点限制国内访问，值得留意", bool(c.get("chosen"))))
        else:
            cats["neither"] += 1
            if a != b:
                rows.append((key, a, b, "两边都没通过，但原因不同", bool(c.get("chosen"))))
    rows.sort(key=lambda r: (not r[4], r[1] == "ok", r[0]))   # 入选的排前面，“海外通过、国内没通过”的排在“国内通过”前面
    return cats, rows


def _check(source, config, session):
    from .check.smoke import check_source
    return check_source(source, config.get("smoke_keyword", "葬送的芙莉莲"), session=session)


def run_browser_compare(cands, config, proxy, session, state_path):
    """每周（或环境变量 ANIYUAN_BROWSER_COMPARE=1 手动触发）：拿联网检测没通过的候选，每个浏览器各重测一遍，
    成绩交给 browser_pick 更新 state/browser.json。任何出错都只打印，不影响订阅。"""
    import datetime
    if not config.get("browser_compare", True):
        return
    day = config.get("browser_compare_weekday", 6)   # 0=周一 … 6=周日；None = 每次都比
    forced = os.environ.get("ANIYUAN_BROWSER_COMPARE") == "1"
    if not forced and day is not None and datetime.datetime.utcnow().weekday() != day:
        return
    try:
        from .check import browser_compare, browser_pick
        res = browser_compare.compare(cands, config, proxy, session)
        for line in browser_compare.summary_lines(res):
            print(line)
        sc = browser_compare.to_scores(res)
        if sc:
            choice, reason, _, wrote = browser_pick.pick_scores(sc, state_path)
            print("浏览器对比结论：%s（%s）%s" % (choice, reason, "已更新 %s" % state_path if wrote else "；没有变化"))
    except Exception as e:
        print("浏览器对比出错，已跳过：%s" % e, file=sys.stderr)


def run_playchecks(cands, config, pc):
    """对检测通过的候选逐个做无头浏览器播放检测（耗时，约 20~30 秒一个）。
    页面里出现了视频地址但 matchVideoUrl 认不出（mismatch）时，试着修 matchVideoUrl 并重新检测。"""
    from .convert.kazumi import MATCH_VIDEO_URL
    wait = config.get("play_wait_ms", 20000)
    extra = config.get("play_extra_wait_ms", 0)   # 等满还没抓到、但页面上有播放器时再多等的毫秒数
    todo = [c for c in cands if (c.get("smoke") or {}).get("status") == "ok" and c["smoke"].get("episode_url")]
    for c in todo[: config.get("play_check_max", 80)]:
        try:
            res = pc.check(c["source"], c["smoke"]["episode_url"], wait, extra)
            if res.get("play") == "mismatch" and config.get("repair", True) and config.get("repair_match_video", True):
                new, why = repair_match_video(c["source"], res.get("media_urls") or [], MATCH_VIDEO_URL)
                if new:
                    res2 = pc.check(new, c["smoke"]["episode_url"], wait, extra)   # 改完必须重新检测通过才采用
                    if res2.get("play") == "ok":
                        c["source"] = new
                        c["notes"].append("已自动修复 matchVideoUrl：" + why)
                        res2["repaired_match"] = why
                        res = res2
                    else:
                        res["play_reason"] += "（自动修复 matchVideoUrl 后重新检测仍是 %s，保持原样）" % res2.get("play")
                else:
                    res["play_reason"] += "（自动修复 matchVideoUrl 也失败：%s）" % why
            res.pop("media_urls", None)
            c["smoke"].update(res)
        except Exception as e:
            c["smoke"].update({"play": "error", "play_reason": "检测出错：%s" % type(e).__name__})
    check_lines(todo[: config.get("play_check_max", 80)], config, pc)


def check_lines(todo, config, pc):
    """分线路的源：逐条线路试播第一集。结果进 c["line_play"]（之后生成 channelTiers）。
    默认那一集播不了、别的线路能播时，整个源按能播算。config：line_check（开关）、
    line_check_per_source（每个源最多几条线路，默认 4）、line_check_max（一次构建最多试播几次，默认 30）、
    line_check_budget_seconds（逐线路试播总时长上限，默认 900 秒，用完就跳过剩下的线路）。"""
    if not config.get("line_check", True):
        return
    per, left = config.get("line_check_per_source", 4), config.get("line_check_max", 30)
    wait, extra = config.get("play_wait_ms", 20000), config.get("play_extra_wait_ms", 0)
    budget = config.get("line_check_budget_seconds", 900)
    started, tried, skipped = time.monotonic(), 0, 0
    for c in todo:
        lines = c.get("lines") or []
        if len(lines) < 2:
            continue
        result = {}
        for name, url in lines[:per]:
            if url == c["smoke"].get("episode_url"):   # 这一集刚测过
                result[name] = c["smoke"].get("play", "error")
                continue
            if left <= 0 or (budget and time.monotonic() - started >= budget):
                skipped += 1
                continue
            left -= 1
            tried += 1
            try:
                result[name] = pc.check(c["source"], url, wait, extra).get("play", "error")
            except Exception:
                result[name] = "error"
        if not result:
            continue
        c["line_play"] = result
        good = [n for n, st in result.items() if st == "ok"]
        c["notes"].append("逐线路播放检测：" + "、".join("%s=%s" % kv for kv in result.items()))
        if good and c["smoke"].get("play") != "ok":
            c["smoke"].update({"play": "ok", "play_reason": "线路「%s」能播" % good[0]})
    print("逐线路试播：%d 次，用时 %.1f 分钟，超出次数 / 时间上限跳过 %d 条" % (
        tried, (time.monotonic() - started) / 60, skipped), flush=True)


def collect_kazumi(repo, config):
    out = []
    index = load_json(os.path.join(repo, "index.json"))
    for item in index:
        name = item["name"]
        rel = name + ".json"
        path = os.path.join(repo, rel)
        c = dict(origin="kazumi", key=name, version=str(item.get("version", "")), source=None,
                 status="missing", notes=[], info=[], guess=False)
        date = git_date(repo, rel)
        if not date and item.get("lastUpdate"):
            date = int(item["lastUpdate"]) // 1000
        c["date"] = date
        if not os.path.exists(path):
            c["notes"] = ["index.json 里有，但仓库里没有这个规则文件"]
            out.append(c)
            continue
        rule = load_json(path)
        c["live_hosts"] = [h for h in (host_of(rule.get("baseURL", "")), host_of(rule.get("searchURL", ""))) if h]
        c["version"] = str(rule.get("version", c["version"]))
        c["raw_hash"] = file_hash(path)
        res = convert_rule(rule, config)
        if res.source is not None and getattr(res, "_template_guess", False):
            res.source["_template_guess"] = True
        c.update(source=res.source, status=res.status, notes=res.notes, info=res.info)
        out.append(c)
    return out


def collect_anibaka(repo, config):
    out = []
    index = load_json(os.path.join(repo, "index.json"))
    synced = parse_iso(index.get("synced", ""))
    for e in index.get("entries", []):
        key = e["key"]
        sid = source_id(key)
        c = dict(origin="anibaka", key=key, version="rev %s" % e.get("rev", "?"), source=None,
                 status="unsupported", notes=[], info=[], guess=False)
        c["date"] = git_date(repo, e["ref"]) or synced
        path = os.path.join(repo, e["ref"])
        c["raw_hash"] = file_hash(path)
        res = None
        if os.path.exists(path):
            full = load_json(path)
            c["live_hosts"] = [h for h in (host_of(full.get("baseUrl", "")), host_of(full.get("iconUrl", ""))) if h]
        if os.path.exists(path):
            res = convert_anx(load_json(path), e, config)
            c.update(source=res.source, status=res.status, notes=list(res.notes), guess=res.guess)
            c["loose_search"] = any("searchList 没有 detailPattern" in n for n in c["notes"])
        else:
            c["notes"] = ["规则文件 %s 不存在" % e["ref"]]
        if c["source"] is None:
            c["notes"].append("无法转换，已跳过")
        out.append(c)
    return out


def collect_easybangumi(repo, config):
    """纯纯看番社区 JS 源：release 里是真机验证过的，dev 是未验证的（默认不收）。"""
    out, seen = [], set()
    for channel, sub in (("release", "extensions"), ("dev", "dev-extensions")):
        if channel not in config.get("easybangumi_channels", ["release"]):
            continue
        d = os.path.join(repo, sub)
        for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if not fn.endswith(".js") or fn in seen:
                continue
            seen.add(fn)
            key = fn[:-3]
            res, meta = convert_extension(os.path.join(d, fn), config)
            c = dict(raw_hash=file_hash(os.path.join(d, fn)), origin="easybangumi", key=key, version=meta.get("versionName", ""), source=res.source,
                     status=res.status, notes=list(res.notes), info=res.info, guess=False,
                     date=git_date(repo, "%s/%s" % (sub, fn)))
            c["info"] = ["纯纯看番 %s 通道" % channel] + list(c["info"])
            from .convert.easybangumi import parse_extension
            c["live_hosts"] = [h for h in [host_of(parse_extension(os.path.join(d, fn))[1].get("DEFAULT_BASE_URL", ""))] if h]
            out.append(c)
    return out


def collect_animeflow(repo, config):
    """AnimeFlow 的在线规则库（animeFlow-assets/plugins）：index.json 列出规则，updateTime（毫秒）是更新时间。"""
    out = []
    d = os.path.join(repo, "plugins")
    index = load_json(os.path.join(d, "index.json"))
    for item in index:
        rel = item.get("path") or ""
        key = os.path.splitext(os.path.basename(rel))[0]
        path = os.path.join(d, rel)
        c = dict(origin="animeflow", key=key, version=str(item.get("version", "")), source=None,
                 status="missing", notes=[], info=[], guess=False,
                 date=int(item["updateTime"]) // 1000 if str(item.get("updateTime", "")).isdigit() else None)
        if not rel or not os.path.exists(path):
            c["notes"] = ["index.json 里有，但仓库里没有这个规则文件"]
            out.append(c)
            continue
        try:
            rule = load_json(path)
            res = convert_plugin(rule, config, key)
        except (ValueError, AttributeError) as e:   # 一个文件写坏了只跳过它
            c["notes"] = ["规则文件读不了：%s" % e]
            out.append(c)
            continue
        c["raw_hash"] = file_hash(path)
        c["version"] = str(rule.get("version", c["version"]))
        c["live_hosts"] = list(dict.fromkeys(h for h in (host_of(rule.get("baseUrl", "")), host_of(rule.get("searchUrl", ""))) if h))
        c.update(source=res.source, status=res.status, notes=list(res.notes), info=list(res.info))
        if res.source is None:
            c["notes"].append("无法转换，已跳过")
        out.append(c)
    return out


def collect_custom(directory, config):
    """custom/ 里的手工规则。某个文件写坏了只跳过它（报告里写原因），不影响构建。"""
    from .convert.custom import convert_source, extract_sources
    out = []
    for fn in sorted(os.listdir(directory)) if os.path.isdir(directory) else []:
        if not fn.lower().endswith(".json"):
            continue
        path = os.path.join(directory, fn)
        try:
            with open(path, encoding="utf-8-sig") as f:
                items = extract_sources(json.load(f))
            problem = "" if items else "文件里没有数据源"
        except (OSError, ValueError) as e:
            items, problem = [], "不是合法的 JSON：%s" % e
        for i, raw in enumerate(items or [None]):
            key = fn[:-5] if len(items) <= 1 else "%s#%d" % (fn[:-5], i + 1)
            source, why = convert_source(raw, config) if raw is not None else (None, problem)
            c = dict(origin="custom", key=key, version="", source=source, status="partial" if source else "unsupported",
                     notes=[] if source else ["手工规则无法使用：" + why], info=[], guess=False,
                     date=git_date(directory, fn) or int(os.path.getmtime(path)),
                     raw_hash=hashlib.sha256(json.dumps(raw, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest())
            if source:
                c["live_hosts"] = [h for h in [site_host(source)] if h]
            else:
                print("手工规则 %s 无法使用：%s" % (fn, why), file=sys.stderr)
            out.append(c)
    return out


# ---------------------------------------------------------------- 合并
def attach_search_hints(cands, config):
    """给“搜索选择器是猜的”（loose_search）的候选配上同站其它来源的结果选择器，作为修复/校准的候选。

    同站 = 站点主机名相同（认 site_aliases）。别的来源只提供候选，用不用由真实搜索页上的命中率决定。"""
    aliases = config.get("site_aliases", {})

    def host(c):
        h = site_host(c["source"])
        return aliases.get(h, h)

    by_host = {}
    for c in cands:
        if c["source"] is None or c["source"].get("factoryId") != "web-selector":
            continue
        sc = c["source"]["arguments"].get("searchConfig", {})
        sel = (sc.get("selectorSubjectFormatA") or {}).get("selectLists") if sc.get("subjectFormatId") == "a" else None
        if sel and not c.get("loose_search"):
            by_host.setdefault(host(c), []).append((c, sel))
    for c in cands:
        if not c.get("loose_search") or c["source"] is None:
            continue
        hints = []
        for other, sel in by_host.get(host(c), []):
            if other is not c and other["origin"] != c["origin"] and sel not in hints:
                hints.append(sel)
        if hints:
            c["search_hints"] = hints
            c["notes"].append("同站其它来源提供了 %d 个结果选择器，检测时一并比较" % len(hints))


def merge(cands, config):
    from .normalize import normalize_id
    aliases = config.get("site_aliases", {})
    by_smoke = config.get("select_by_smoke", True)
    # 分组：同主机名，或同一条 AniBaka 规则（key 相同）算同一个站；用并查集合并，
    # 这样同一条规则被检测改写到新域名时也不会被拆成两个站（否则会出现重复 id）
    live = [c for c in cands if c["source"] is not None]
    parent = {id(c): id(c) for c in live}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    seen_key = {}
    for c in cands:
        if c["source"] is None:
            c["site"] = None
            continue
        host = site_host(c["source"])
        c["site"] = aliases.get(host, host)
        orig = c.get("orig_site")
        # 检测时被改写了域名（跳转 / 跟随上游）的候选，原来的域名也算它的站点：
        # 否则同一个站里只有一部分候选换了新域名，就会被拆成两组，各自产出同一个 id
        keys = ["h:" + c["site"]] + (["h:" + aliases.get(orig, orig)] if orig and orig != host else []) \
            + (["a:" + c["key"]] if c["origin"] == "anibaka" else [])
        for k in keys:
            if k in seen_key:
                parent[find(id(c))] = find(seen_key[k])
            else:
                seen_key[k] = id(c)
        rk = mirrors.rotation_key(sld(host))   # 换号域名（lmm21 / lmm22）
        if rk:
            if rk in seen_key:
                parent[find(id(c))] = find(seen_key[rk])
            else:
                seen_key[rk] = id(c)
    if config.get("mirror_detect", True):   # 域名完全不同的镜像站：搜索结果的条目 id + 名称一致
        for i, c in enumerate(live):
            for other in live[:i]:
                if find(id(c)) != find(id(other)) and mirrors.same(mirrors.of(c), mirrors.of(other)):
                    parent[find(id(c))] = find(id(other))
                    c["notes"].append("和 %s:%s 是镜像站（搜索结果的条目 id 和名称一致），合并为一个" % (other["origin"], other["key"]))
    comp = {}
    for c in live:
        comp.setdefault(find(id(c)), []).append(c)
    groups = {}
    for members in comp.values():
        label = members[0]["site"]
        groups[label] = members

    chosen, decisions, scores = [], [], {}
    for host, members in sorted(groups.items()):
        rank = {"custom": 5, "kazumi": 4, "animeflow": 3, "easybangumi": 2, "anibaka": 1}   # 时间相同：手工 > Kazumi > AnimeFlow > 纯纯看番 > AniBaka
        smoke_of = lambda c: (c.get("smoke") or {}).get("status")  # noqa: E731
        # 实测优先：检测通过 > 没测出结论（无法访问/验证码/跳过） > 明确失败；同档内再比修改时间
        def tier(c):
            if prunable(c, config.get("prune_failed_after", 0)):   # 长期失效的不能代表整个站：选了它，同站其它来源会跟着一起被移出
                return -1
            if not by_smoke:
                return 0.5 if c.get("guess") else 1
            t = smoke_tier(c)   # 通过 / 明确失败 / 宽限期内按上次成绩；其余没有结论
            if t is not None:
                return t
            return 0.5 if c.get("guess") else 1   # 搜索地址是推测的：没验证过就排在后面
        members.sort(key=lambda c: (tier(c), c["date"] or 0, rank.get(c["origin"], 0)), reverse=True)
        by_date = sorted(members, key=lambda c: (c["date"] or 0, rank.get(c["origin"], 0)), reverse=True)[0]
        winner, reason = members[0], "更新（%s）" % fmt_date(members[0]["date"])
        if len(members) == 1:
            reason = "只有这一个来源"
        elif winner is not by_date:
            if smoke_of(by_date) is None and by_date.get("guess"):
                reason = "%s:%s 的搜索地址是推测的、没联网验证过，改用 %s:%s" % (by_date["origin"], by_date["key"], winner["origin"], winner["key"])
            else:
                reason = "最新的 %s:%s 自动检测%s，改用检测结果更好的（%s）" % (
                    by_date["origin"], by_date["key"], {"fail": "未通过"}.get(smoke_of(by_date), "没有结论"), smoke_of(winner) or "-")
        if winner is by_date and (winner.get("health") or {}).get("grace"):
            reason += "；自动检测本次未通过，但以前通过过，暂不降级"
        ab = [c for c in members if c["origin"] == "anibaka"]
        kz = [c for c in members if c["origin"] == "kazumi"]
        stable_id = source_id(ab[0]["key"]) if ab else (kz[0]["source"]["id"] if kz else winner["source"]["id"])
        winner["source"]["id"] = stable_id
        winner["chosen"] = True
        winner["group"] = members
        scores[id(winner)] = (tier(winner), winner["date"] or 0, rank.get(winner["origin"], 0))
        chosen.append(winner)
        decisions.append(dict(site=host, winner="%s:%s" % (winner["origin"], winner["key"]), id=normalize_id(stable_id), reason=reason,
                              members=["%s:%s(%s)" % (c["origin"], c["key"], fmt_date(c["date"])) for c in members]))
    return dedupe_ids(chosen, decisions, scores)


def dedupe_ids(chosen, decisions, scores):
    """兜底：不同站点组最终输出的 id 相同（同名站点因为域名不一致没被分到一组）时，保留检测结果更好的那个，
    其余的并进它的“同站点取舍”记录。宁可合并，也不能让重复 id 把整个构建弄失败、订阅停在旧版本上。"""
    from .normalize import normalize_id
    by_id = {}
    for c, d in zip(chosen, decisions):
        by_id.setdefault(normalize_id(c["source"]["id"]), []).append((c, d))
    for items in by_id.values():
        if len(items) < 2:
            continue
        items.sort(key=lambda cd: scores.get(id(cd[0]), (0, 0, 0)), reverse=True)
        keep_c, keep_d = items[0]
        for c, d in items[1:]:
            chosen.remove(c)
            decisions.remove(d)
            c["chosen"] = False
            keep_d["members"] += d["members"]
            keep_d["reason"] += "；同名站点 %s 因域名不一致被分成了两组，已合并为一个（保留检测结果更好的 %s）" % (d["site"], keep_d["winner"])
    return chosen, decisions


def apply_auto_tier(chosen, config):
    """给最终入选的源按联网检测结果自动分档。tier 已经不是默认值的不动。config.auto_tier 设为 false 关闭。没有联网检测结果的源保持原样。"""
    if not config.get("auto_tier", True):
        return
    default = config.get("default_tier", 4)
    for c in chosen:
        a = c["source"]["arguments"]
        if a.get("tier", default) != default:
            continue
        tier, why = auto_tier(c)
        if tier is None or tier == a.get("tier"):
            continue
        a["tier"] = tier
        c["notes"].append("优先级自动设为 %d（%s）" % (tier, why))


def icon_enhancer(config):
    """低清图标的 AI 放大器；config.icon_ai 为 false 时返回 None。"""
    if not config.get("icon_ai", True):
        return None
    from . import upscale
    return upscale.Upscaler(upscale.default_cache_dir())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kazumi", help="KazumiRules 仓库目录")
    ap.add_argument("--anibaka", help="AniBakaRule 仓库目录")
    ap.add_argument("--easybangumi", help="CommunityJsExtensionEasyBangumi 仓库目录")
    ap.add_argument("--animeflow", help="animeFlow-assets 仓库目录（只需要 plugins/）")
    ap.add_argument("--custom", help="手工规则目录（anirule / Animeko 导出的 JSON）")
    ap.add_argument("--official", help="官方订阅 animeko-subs 仓库目录（json-api 源缺 play 时借鉴它的写法；"
                                       "并和你的源去重互补，见 config.official_dedupe）")
    ap.add_argument("--learned-cache", default=os.path.join(ROOT, "state", "learned.json"),
                    help="自动学习出来的规则缓存（7 天内沿用；学不出来的站点 3 天内不重试）")
    ap.add_argument("--channel-cache", default=os.path.join(ROOT, "state", "channels.json"),
                    help="自动分线路用过的写法（页面上仍然对得上就沿用）")
    ap.add_argument("--play-cache", default=os.path.join(ROOT, "state", "play.json"),
                    help="从播放页学到的 play 的缓存（接口指纹没变就直接沿用）")
    ap.add_argument("--out", default="dist")
    ap.add_argument("--prev", default=os.path.join(ROOT, "dist", "all.json"),
                    help="上一次发布的订阅（用来写报告里的「本次变化」）")
    ap.add_argument("--config", default=os.path.join(ROOT, "config.json"))
    ap.add_argument("--state", default=os.path.join(ROOT, "state", "seen.json"),
                    help="记录各规则内容哈希和“最后真正改动时间”的文件")
    ap.add_argument("--health", default=os.path.join(ROOT, "state", "health.json"),
                    help="记录各候选历次联网检测结果的文件（连续失败才降级）")
    ap.add_argument("--icons-dir", default=None,
                    help="站点图标存放目录（和 --smoke 一起用才会联网取图标；不给就不处理图标）")
    ap.add_argument("--browser-state", default=os.path.join(ROOT, "state", "browser.json"),
                    help="浏览器选择（browser=auto 时读它；每周对比失败候选后更新）")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--playcheck", action="store_true", help="在 --smoke 之后再用无头浏览器检测能否播放（需要 playwright）")
    args = ap.parse_args()
    if not (args.kazumi or args.anibaka or args.easybangumi or args.animeflow):
        ap.error("至少给一个 --kazumi / --anibaka / --easybangumi / --animeflow")

    config = load_json(args.config) if os.path.exists(args.config) else {}
    ua_mod.reset()
    ua_mod.configure(config)
    proxy = network.proxy_url()
    ua_audit = []

    cands = []
    if args.kazumi:
        cands += collect_kazumi(args.kazumi, config)
    if args.anibaka:
        cands += collect_anibaka(args.anibaka, config)
    if args.easybangumi:
        cands += collect_easybangumi(args.easybangumi, config)
    if args.animeflow:
        cands += collect_animeflow(args.animeflow, config)
    if args.custom:
        cands += collect_custom(args.custom, config)

    from . import official as official_mod
    # json-api 必须有 play：先借官方的；借不到的留着，联网检测后从播放页学；都不行才不输出
    official_mod.apply(cands, official_mod.load(args.official) if args.official else [], final=False)
    official_sites = official_mod.load_sites(args.official) if args.official else []

    state = load_json(args.state) if os.path.exists(args.state) else {}
    new_state = apply_state(cands, state, int(time.time()))
    os.makedirs(os.path.dirname(os.path.abspath(args.state)), exist_ok=True)
    save_state(args.state, new_state)

    pc = None
    exit_alert = None   # 国内出口这次整体异常：(只有海外通过的个数, 海外通过的总数)
    learned_made, learned_cache = [], {}
    from .check import channels as channels_mod
    line_presets = channels_mod.official_presets(official_sites)
    line_cache = load_json(args.channel_cache) if os.path.exists(args.channel_cache) else {}

    def cleanup():   # 浏览器要一直开到图标步骤结束（图标下载也会用它回退），所以不在这个块里关
        pass

    if args.smoke:
        from .check import smoke as smoke_mod
        session = network.new_session(proxy)
        if proxy:
            print("检测走出口代理：%s" % network.describe(proxy))
            from .check import health as health_mod
            health_mod.EXIT = "国内出口"
        presets = mine_presets(args.anibaka)
        if args.playcheck:   # 浏览器启动一次：既用于 403 回退，也用于播放检测
            try:
                from .check.playcheck import PlayChecker
                from .check import browser_pick
                bname = browser_pick.resolve(config)   # 具体名字 = 固定用它；auto = 读 state/browser.json（每周对比抓取自动更新）；空 = 环境变量 / chromium
                try:
                    pc = PlayChecker(proxy, bname)
                except Exception as e:
                    if bname and bname != browser_pick.DEFAULT:   # 选定的浏览器起不来（比如没装）：退回 chromium，别丢了播放检测
                        print("浏览器 %s 起不来（%s），退回 %s" % (bname, str(e).strip().splitlines()[0][:80] if str(e).strip() else type(e).__name__, browser_pick.DEFAULT), file=sys.stderr)
                        pc = PlayChecker(proxy, browser_pick.DEFAULT)
                    else:
                        raise
                print("播放检测用的浏览器：%s" % pc.browser_name)
                if config.get("browser_fallback", True):
                    smoke_mod.set_browser_fetcher(pc.fetch)
            except Exception as e:  # 没装浏览器就跳过，不影响其它流程
                print("浏览器不可用，跳过播放检测和 403 回退：%s" % e, file=sys.stderr)
        def cleanup():  # noqa: F811
            smoke_mod.set_browser_fetcher(None)
            if pc:
                pc.close()
        try:
            ua_audit = ua_mod.audit(pc)   # UA 体检：真的发请求，核对 requests 和浏览器发出去的 UA / 客户端提示一致
            for name, ok, detail in ua_audit:
                print("UA 体检 %s：%s（%s）" % ("通过" if ok else "未通过", name, detail), file=sys.stderr)
            if config.get("learn", True):   # 没有任何来源能转的站点：看真实页面自己写规则（学到的照样要过下面的联网检测）
                from .check import autolearn
                learned_cache = load_json(args.learned_cache) if os.path.exists(args.learned_cache) else {}
                try:
                    learned_made = autolearn.learn_cands(
                        cands, session, network.new_session(None) if proxy else None, presets, learned_cache,
                        int(time.time()), config)
                except Exception as e:   # 学习只是补充，出任何问题都不能影响已有的订阅
                    print("自动学习出错，已跳过：%s" % e, file=sys.stderr)
            attach_search_hints(cands, config)

            def run_probe(c):
                probe(c, config.get("smoke_keyword", "葬送的芙莉莲"), session, presets, config, line_cache, line_presets)
                apply_probe(c)

            for c in cands:
                if c["source"] is None:
                    continue
                run_probe(c)
                time.sleep(1)
            history = load_json(args.health) if os.path.exists(args.health) else {}
            n, back = retry_unreachable(cands, history, config, run_probe)
            if n:
                print("补测近期通过过、这次打不开的候选：%d 个，恢复 %d 个" % (n, back), flush=True)
            if proxy and config.get("smoke_both_exits", True):
                print("海外直连对照检测（不经代理）……")
                direct_pass(cands, config, line_cache=line_cache, line_presets=line_presets)
            if proxy:
                bad, abroad, total = exit_degraded(cands, config.get("exit_degraded_min", DEFAULT_DEGRADED_MIN),
                                                   config.get("exit_degraded_ratio", DEFAULT_DEGRADED_RATIO))
                if bad:
                    exit_alert = (abroad, total)
                    print("::warning::国内出口异常：海外直连能通过的 %d 个候选里有 %d 个经代理打不开 / 被拦，本次沿用近期成绩" % (total, abroad), flush=True)
            keep_lines(cands, line_cache, config)
            keep_origins(cands, history, config)
            if pc:
                run_playchecks(cands, config, pc)
            if not exit_alert:   # 出口异常时比出来的浏览器优劣不可信
                run_browser_compare(cands, config, proxy, session, args.browser_state)
        except BaseException:
            cleanup()
            raise

    if args.smoke and learned_made:   # 检测明确失败的学习结果清掉，下次重学
        from .check import autolearn
        autolearn.finalize_cache(learned_made, learned_cache, int(time.time()))
    if args.smoke and learned_cache:
        os.makedirs(os.path.dirname(os.path.abspath(args.learned_cache)), exist_ok=True)
        save_state(args.learned_cache, learned_cache)

    if args.smoke and line_cache:
        os.makedirs(os.path.dirname(os.path.abspath(args.channel_cache)), exist_ok=True)
        save_state(args.channel_cache, line_cache)

    if any(c.get("needs_play") for c in cands):   # 从播放页学 play（或沿用缓存），仍然没有的不输出
        from .check import playlearn
        play_cache = load_json(args.play_cache) if os.path.exists(args.play_cache) else {}
        try:
            playlearn.learn_plays(cands, pc, network.new_session(proxy), play_cache, int(time.time()),
                                  config.get("play_wait_ms", 20000))
        except BaseException:
            cleanup()
            raise
        os.makedirs(os.path.dirname(os.path.abspath(args.play_cache)), exist_ok=True)
        save_state(args.play_cache, play_cache)
    official_mod.finalize(cands)
    if args.smoke:   # json-api 源：重放 play 请求，看取不取得到视频地址
        from .check import playlearn
        playlearn.check_plays(cands, network.new_session(proxy))

    if args.smoke:   # 没联网检测时不动历史
        history = load_json(args.health) if os.path.exists(args.health) else {}
        new_health = update_health(cands, history, int(time.time()), config.get("fail_threshold", DEFAULT_THRESHOLD),
                                   config.get("blind_carry_days", DEFAULT_CARRY_DAYS),
                                   config.get("play_none_grace", DEFAULT_PLAY_GRACE),
                                   config.get("blind_hold_days", DEFAULT_HOLD_DAYS), bool(exit_alert))

    chosen, decisions = merge(cands, config)
    apply_auto_tier(chosen, config)

    # 和官方订阅对一遍：官方已覆盖的同站源降档 / 剔除；官方那条失效而自有的能用就保留补位
    official_mode = config.get("official_dedupe", "demote")
    official_rows = []
    if official_sites and official_mode != "off":
        off_check = None
        if args.smoke:
            off_session = network.new_session(proxy)
            off_check = lambda src: _check(src, config, off_session)  # noqa: E731
        official_rows = official_mod.reconcile(chosen, official_sites, config, off_check)
        for r in official_rows:
            print("官方重叠 %s ↔ %s：%s（%s）" % (r["name"], r["official"], r["action"], r["note"]))
    if args.smoke:
        for c in chosen:   # 认出的官方镜像站记到同组每个候选上：换了胜出来源也还认得
            for m in c.get("group") or [c]:
                rec = new_health.get(cand_key(m))
                if rec is None or not official_rows and not official_sites:
                    continue   # 这次没和官方对过：记忆原样保留
                if c.get("mirror_of"):
                    rec["mirror_of"] = c["mirror_of"]
                else:
                    rec.pop("mirror_of", None)
        os.makedirs(os.path.dirname(os.path.abspath(args.health)), exist_ok=True)
        save_state(args.health, new_health)

    sources = []
    entries = []   # 写进订阅的 (候选, 最终 source)，报告里的数字都以它为准
    pruned = []
    for c in sorted(chosen, key=lambda c: c["source"]["id"]):
        if c.get("dropped"):   # 官方已覆盖、按 official_dedupe=exclude 剔除
            continue
        s = strip_private(c["source"])
        sm = c.get("smoke")
        warn = ""
        # 只有“能打开页面但选择器没选中”（fail）、且已连续失败到阈值的才在描述里警告；
        # blocked / unreachable 多半是 GitHub 海外服务器被拦或访问不了，国内用户未必有问题，
        # 原因只写在报告里；宽限期内（以前通过过、这次才第一次失败）也不警告、不剔除
        if sm and confirmed_fail(c) and config.get("drop_failed"):
            c["dropped"] = True
            continue
        if sm and prunable(c, config.get("prune_failed_after", 0)):   # 长期失效：不进订阅，通过检测后自动回来
            c["dropped"] = True
            c["pruned"] = True
            pruned.append(c)
            continue
        if sm and confirmed_fail(c):
            warn = sm["reason"]
        bad_lines = channels_mod.channel_tiers(c.get("line_play"), s["arguments"].get("tier"))
        if bad_lines and not s["arguments"].get("channelTiers"):
            s["arguments"]["channelTiers"] = bad_lines
        sources.append(normalize_source(c, s, config, warn))
        entries.append((c, sources[-1]))
    icon_results = []
    if args.icons_dir and args.smoke and config.get("icons", True):
        from . import icons as icons_mod
        try:
            get_html, get_image = icons_mod.make_fetchers(
                network.new_session(proxy), browser_bytes=(pc.fetch_bytes if pc and config.get("browser_fallback", True) else None))
            icon_results = icons_mod.resolve_icons(
                sources, args.icons_dir,
                config.get("icon_base_url", "https://raw.githubusercontent.com/nlhaiuy/aniyuan/main/icons"),
                get_html, get_image, enhance=icon_enhancer(config), ai_skip=set(config.get("icon_ai_skip") or []))
        except BaseException:
            cleanup()
            raise
    cleanup()
    ids = [s["id"] for s in sources]
    assert len(ids) == len(set(ids)), "出现重复 id：%s" % sorted({i for i in ids if ids.count(i) > 1})

    os.makedirs(args.out, exist_ok=True)
    sub = {"schemaVersion": 2, "mediaSources": sources, "exportedMediaSourceDataList": {"mediaSources": sources}}
    from . import changes
    changed = None
    if os.path.exists(args.prev):   # 上一次发布的订阅读不出来（第一次运行 / 文件坏了）就不写这一节
        try:
            changed = changes.diff(load_json(args.prev)["mediaSources"], sources)
        except (OSError, ValueError, KeyError, TypeError):
            changed = None
    with open(os.path.join(args.out, "all.json"), "w", encoding="utf-8") as f:
        json.dump(sub, f, ensure_ascii=False, indent=2)
        f.write("\n")

    label = {"ok": "完整", "partial": "有近似", "unsupported": "无法转换", "missing": "缺文件",
             "learned": "自动学习"}
    rep = ["# 订阅转换报告", "", "写入订阅 **%d** 个数据源（候选 %d 个，同站点合并后）。" % (len(sources), len(cands)), ""]
    if args.smoke:
        both = bool(proxy and any(c.get("smoke_direct") for c in cands))
        rep += ["检测出口：%s。" % ("国内出口（代理 %s）%s" % (network.describe(proxy), "，并用 GitHub 海外服务器直连也测了一遍（国内没通过、海外通过的照样采用，排名低一级），见「国内外出口对比」" if both else "")
                                  if proxy else "GitHub 海外服务器（国内站可能打不开或被拦）"), ""]
    live_ids = {x["id"] for x in sources}
    from .normalize import normalize_id   # 重叠记录里是归一化之前的 id
    live_overlap = [dict(r, id=normalize_id(r["id"])) for r in official_rows
                    if normalize_id(r["id"]) in live_ids or r["action"] == "drop"]
    rep += reporting.overview(entries, pruned, live_overlap, ua_audit, args.smoke)
    rep += reporting.attention(entries, args.smoke, exit_alert)
    if changed is not None:
        rep += changes.section(changed)
    rep += reporting.source_table(entries, live_overlap, args.smoke)
    if official_sites and official_mode != "off":
        total = len(sources) + sum(1 for r in live_overlap if r["action"] == "drop")
        rep += official_mod.report_section(live_overlap, total, official_mode)
    details = []   # 排查问题时才看的明细，折叠后放在最后
    multi = [d for d in decisions if len(d["members"]) > 1]
    if multi:
        sec = ["", "## 同站点取舍", "", "只列有多个来源、需要挑一个的站点。", "",
               "| 站点 | 最终 id | 采用 | 理由 | 候选（最后修改） |", "|---|---|---|---|---|"]
        sec += ["| %s | %s | %s | %s | %s |" % (d["site"], d["id"], d["winner"], d["reason"], "<br>".join(d["members"])) for d in multi]
        details += reporting.fold(sec)
    if pruned:
        rep += ["", "## 长期失效、已自动移出订阅", "",
                "这些站点连续 %d 次以上明确检测失败（页面能打开但选不出结果，或直接 404）、之后一次都没通过过，已不写进订阅；它们仍会每次检测，通过一次就自动回到订阅里（只是变成打不开 / 被拦不算）。" % config.get("prune_failed_after", 0), "",
                "| 来源:规则 | 站点 | 连续失败 | 原因 |", "|---|---|---|---|"]
        for c in pruned:
            rep.append("| %s:%s | %s | %d | %s |" % (c["origin"], c["key"], site_host(c["source"]),
                                                      int((c.get("health") or {}).get("fails", 0)),
                                                      ((c.get("smoke") or {}).get("reason") or "").replace("|", "/")))
    everything = ["", "## 全部候选", "", "| 来源 | 规则 | 版本 | 修改日期（依据） | 转换 | 自动检测 | 播放 | 采用 | 备注 |", "|---|---|---|---|---|---|---|---|---|"]
    for c in cands:
        sm = c.get("smoke") or {}
        remark = "；".join(c["notes"] + ([sm["reason"]] if sm.get("reason") and sm.get("status") != "ok" else [])
                           + ([sm["play_reason"]] if sm.get("play") not in (None, "ok") else []))
        everything.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            c["origin"], c["key"], c["version"], fmt_date(c["date"]) + ("（%s）" % c["date_basis"] if c.get("date_basis") else ""), label.get(c["status"], c["status"]),
            sm.get("status", "-") + ("（海外：%s）" % c["smoke_direct"]["status"] if c.get("smoke_direct") else "") + ("（已剔除）" if c.get("dropped") else ""), sm.get("play", "-"),
            "是" if c.get("chosen") else "否", remark.replace("|", "/")))
    details += reporting.fold(everything)
    if args.smoke:
        cats, diff = exit_compare(cands)
        if sum(cats.values()):
            compare = ["", "## 国内外出口对比", "",
                    "同一批候选分别用国内出口（代理）和 GitHub 海外服务器直连各测了一遍；表中「自动检测」列括号里是海外直连的结果。国内出口通过的按国内成绩排名；国内没通过、只有海外直连通过的也照样采用，只是排名和分档低一级。", "",
                    "| 国内 / 海外 | 个数 |", "|---|---|",
                    "| 两边都通过 | %d |" % cats["both_ok"], "| 只有国内通过 | %d |" % cats["cn_only"],
                    "| 只有海外通过 | %d |" % cats["abroad_only"], "| 两边都没通过 | %d |" % cats["neither"]]
            if diff:
                compare += ["", "| 候选 | 国内 | 海外 | 说明 | 入选 |", "|---|---|---|---|---|"]
                compare += ["| %s | %s | %s | %s | %s |" % (k, a, b, note, "是" if ch else "否") for k, a, b, note, ch in diff]
            details += reporting.fold(compare)
        blind = blind_spots([c for c, _ in entries])
        if blind:
            where = "国内出口" if proxy else "海外"
            rep += ["", "## %s盲区" % where,  "",
                    "最终入选的源里，有 %d 个这次在%s检测不出结论（被拦 / 打不开），不等于站点坏了：" % (len(blind), where), "",
                    "| 候选 | 状态 | 排名依据 |", "|---|---|---|"]
            rep += ["| %s | %s | %s |" % b for b in blind]
            if not proxy:
                why = (os.environ.get("ANIYUAN_PROXY_NOTE") or "").strip()
                rep += ["", ("出口代理没有启用：%s。" % why) if why else "想看到国内视角的结果：给工作流配置国内出口的代理（Secret `CLASH_NODE` 放 Clash 节点，或 `ANIYUAN_PROXY` 放 http / socks5 地址），见 README。"]
        if ua_audit:
            sec = ["", "## UA 体检", "", "| 检查项 | 结果 | 说明 |", "|---|---|---|"]
            sec += ["| %s | %s | %s |" % (n, "通过" if ok else "**未通过**", d.replace("|", "/")) for n, ok, d in ua_audit]
            details += reporting.fold(sec)
    if icon_results:
        names = {"new": "新存", "same": "没变", "cached": "沿用上次", "kept": "没取到（保留原地址）"}
        sec = ["", "## 站点图标", "", "%d 个没变；下面只列有变化或没取到的。" % sum(1 for r in icon_results if r[1] == "same"), "",
               "| 源 | 结果 | 说明 |", "|---|---|---|"]
        for sid, st, why in sorted((r for r in icon_results if r[1] != "same"), key=lambda r: (r[1] == "new", r[0])):
            sec.append("| %s | %s | %s |" % (sid, names.get(st, st), why.replace("|", "/")))
        details += reporting.fold(sec)
    rep += details
    if changed is not None:   # 一句话摘要，给工作流写提交说明用
        with open(os.path.join(args.out, "summary.txt"), "w", encoding="utf-8") as f:
            f.write(changes.summary(changed, len(sources)) + "\n")
    with open(os.path.join(args.out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(rep) + "\n")
    with open(os.path.join(args.out, "report.json"), "w", encoding="utf-8") as f:
        json.dump({"decisions": decisions, "official_overlap": official_rows,
                   "candidates": [{k: v for k, v in c.items() if k not in ("source", "lines", "group")} for c in cands]},
                  f, ensure_ascii=False, indent=2)
    print("\n".join(rep))
    skipped = [c["key"] for c in cands if c["source"] is None]
    if skipped:
        print("\n没有生成数据源：", ", ".join(skipped))


if __name__ == "__main__":
    main()
