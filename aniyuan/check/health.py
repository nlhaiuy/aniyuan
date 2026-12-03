"""检测历史：避免一次偶发的检测失败就让订阅换来源、或给描述加警告。

每个候选（来源:规则）在 state/health.json 里记录：
  fails    连续“明确失败”（status=fail：页面能打开但选择器没选中）的次数，通过一次就清零
  last_ok  最近一次检测通过的时间
  play     最近一次检测通过时的播放检测结果（用来在宽限期内维持原来的排名）
  play_none 播放检测连续“没抓到视频地址”的次数；以前能播的，不到 play_grace 次不降档（播放宽限）
  lines    逐条线路的同一套宽限：{线路名: 连续没抓到的次数}，只记能播过的线路
blocked / unreachable / skipped / 没检测 都不算失败，也不会清零，记录原样保留。

海外盲区（carry）：检测跑在海外服务器上，国内站常常打不开（unreachable）或被 403 / 验证码拦住（blocked），
这不代表站坏了。以前通过过、且 carry_days（默认 14）天内通过的，这次被拦就按上次通过的成绩排名分档，
不让“偶然看不见”把它压到没结论那一档；超过期限还看不见，就回到没结论（站可能真的挂了）。

出口异常（degraded）：国内出口节点能连上、但大批站点经它打不开时（海外直连反而通过），这次的“打不开”说明
不了站点的问题。见 exit_degraded()。判定异常的那次构建：沿用期限内的旧成绩不被“只有海外通过”压低一级，
播放宽限的计数也不增加。平时单个站点偶尔打不开也一样：hold_days 天内在国内出口实测能播过的，先沿用旧档位，
超过这个天数仍然只有海外通过才降一级，避免档位每天来回跳。

宽限期（grace）：这次 fail，但以前通过过，且连续失败次数还没到阈值（config.fail_threshold，默认 2）。
宽限期内按“上次通过”的成绩排名、不加警告前缀、不被 drop_failed 剔除；到阈值才真正降级。
一直没通过过的候选（没有 last_ok）第一次失败就算数。
"""

DEFAULT_THRESHOLD = 2
DEFAULT_CARRY_DAYS = 14   # 海外盲区：被拦 / 打不开时，最多沿用多少天内的“上次通过”成绩
EXIT = "海外"   # 检测出口的叫法，进备注里；走国内代理时 build 会改成“国内出口”
DAY = 86400
# 检测通过后按播放检测结果排名：能播 > 没检测 > 没抓到 > 认不出（和 build.merge 里一致）
PLAY_TIER = {"ok": 3, "error": 2, "none": 1.8, "blocked": 1.6, "mismatch": 1.5}
KEEP = ("fails", "last_ok", "last_fail", "play", "last", "blind", "play_none", "lines", "moved", "fp", "mirror_of")
DEFAULT_PLAY_GRACE = 3   # 播放检测：以前能播、这次只是没抓到视频，连续这么多次才真的降档
BLIND = ("blocked", "unreachable")
DEFAULT_HOLD_DAYS = 2      # 国内出口刚打不开：这么多天内实测通过过的，先不按“只有海外通过”降级
DEFAULT_DEGRADED_MIN = 6   # 出口异常：至少这么多个“只有海外通过”……
DEFAULT_DEGRADED_RATIO = 0.45   # ……并且占海外也通过的那些的比例达到这个值


def exit_degraded(cands, minimum=DEFAULT_DEGRADED_MIN, ratio=DEFAULT_DEGRADED_RATIO):
    """国内出口这次是不是整体出了问题。只看两个出口都通过 / 只有海外通过的候选：
    正常时“只有海外通过（国内打不开或被拦）”是少数。返回 (是否异常, 只有海外通过的个数, 海外通过且两边都测了的个数)。
    minimum <= 0 = 关闭判定。"""
    both = abroad = 0
    for c in cands:
        if c.get("source") is None or (c.get("smoke_direct") or {}).get("status") != "ok":
            continue
        st = (c.get("smoke") or {}).get("status")
        if st == "ok":
            both += 1
        elif st in BLIND:
            abroad += 1
    total = both + abroad
    return bool(minimum > 0 and abroad >= minimum and abroad >= ratio * total), abroad, total


def recently_ok(history, key, now, days):
    last = (history.get(key) or {}).get("last_ok")
    return bool(last and (now - last) / DAY <= days)


def held(c):
    """这个源这次国内打不开，但旧成绩还新（或出口整体异常）、而且比“只有海外通过”好：按旧成绩算。"""
    h = c.get("health") or {}
    return bool(h.get("hold") and h.get("carry") and PLAY_TIER.get(h.get("play"), 2) > ABROAD_TIER)


def cand_key(c):
    return "%s:%s" % (c["origin"], c["key"])


def line_grace(c, past, play_grace, frozen=False):
    """逐条线路的播放宽限，和整个源的 play_none 一个道理：能播过的线路偶尔没抓到视频，连续 play_grace 次才排到后面，
    免得 channelTiers 每次构建都在变。直接改 c["line_play"]；返回新的记录。这次没测到的线路记录原样保留。"""
    tested = c.get("line_play") or {}
    names = {n for n, _ in c.get("lines") or []}
    rec = {n: v for n, v in (past or {}).items() if not names or n in names}   # 页面上已经没有的线路不再记
    held = []
    for name, st in list(tested.items()):
        if st == "ok":
            rec[name] = 0
        elif st == "none" and name in rec and play_grace and play_grace > 0:
            if not frozen:   # 出口异常时的“没抓到”不计数
                rec[name] += 1
            if rec[name] < play_grace:
                tested[name] = "ok"
                held.append("%s（%d/%d）" % (name, rec[name], play_grace))
            else:
                del rec[name]
        else:   # 认不出 / 被拦 / 出错：不给宽限，也不清掉以前的记录
            continue
    if held:
        c["notes"].append("这次没抓到视频、但以前能播的线路暂不降级：" + "、".join(held))
    return rec


def update_health(cands, history, now, threshold=DEFAULT_THRESHOLD, carry_days=DEFAULT_CARRY_DAYS,
                  play_grace=DEFAULT_PLAY_GRACE, hold_days=DEFAULT_HOLD_DAYS, degraded=False):
    """按这次的检测结果更新历史，并给每个候选写上 c["health"]。返回新的历史（只保留这次出现的候选）。"""
    new = {}
    for c in cands:
        if c.get("source") is None:
            continue
        key = cand_key(c)
        rec = {k: v for k, v in (history.get(key) or {}).items() if k in KEEP}
        sm = c.get("smoke") or {}
        st = sm.get("status")
        play_note = None
        if st == "ok":
            play = sm.get("play")
            if play == "none" and rec.get("play") == "ok" and play_grace and play_grace > 0:
                # 播放宽限：以前能播，这次只是等满时间没抓到视频地址（广告、CDN 抖动都会这样），
                # 连续 play_grace 次才算真的不能播；宽限期内按“能播”排名。blocked / mismatch / error 不在此列。
                n = int(rec.get("play_none", 0)) + (0 if degraded else 1)
                if n < play_grace:
                    sm["play_raw"] = "none"
                    sm["play"], play = "ok", "ok"
                    play_note = "播放检测这次没抓到视频地址（连续 %d/%d 次），以前能播，暂按能播排名" % (n, play_grace)
                rec["play_none"] = n
            else:
                rec["play_none"] = 0
            rec.update(fails=0, last_ok=now, play=play)
            if sm.get("fp"):
                rec["fp"] = sm["fp"]
            if c.get("moved"):   # 记住确认过的新域名，打不开的轮次沿用（见 build.keep_origins）
                rec["moved"] = c["moved"]
            else:
                rec.pop("moved", None)
        elif st == "fail":
            rec["fails"] = int(rec.get("fails", 0)) + 1
            rec["last_fail"] = now
        if c.get("line_play"):
            lines = line_grace(c, rec.get("lines"), play_grace, degraded)
            if lines:
                rec["lines"] = lines
            else:
                rec.pop("lines", None)
        if st in BLIND:
            rec["blind"] = int(rec.get("blind", 0)) + 1
        elif st:
            rec["blind"] = 0
        if st:
            rec["last"] = st
        grace = bool(st == "fail" and rec.get("last_ok") and rec["fails"] < threshold)
        age = (now - rec["last_ok"]) / DAY if rec.get("last_ok") else None
        # 上次通过之后已经连续明确失败到阈值的，旧成绩作废，不能因为这次打不开就又沿用
        carry = bool(st in BLIND and age is not None and age <= carry_days and int(rec.get("fails", 0)) < threshold)
        hold = bool(carry and (degraded or age <= hold_days))
        c["health"] = dict(rec, grace=grace, carry=carry, carry_age=round(age, 1) if carry else None, hold=hold)
        if carry:
            c["notes"].append("%s检测%s（连续 %d 次），%.0f 天前通过过，暂按上次的成绩排名" % (
                EXIT, "被拦" if st == "blocked" else "打不开", rec["blind"], age))
        if play_note:
            c["notes"].append(play_note)
        if grace:
            c["notes"].append("自动检测未通过（连续 %d/%d 次），以前通过过，暂不降级、不加警告" % (rec["fails"], threshold))
        if rec:
            new[key] = rec
    return new


ABROAD_TIER = 2.2   # 只有海外直连通过时的排名档位：低于国内出口通过且播放验证成功（3），高于没结论 / 播放有疑点的


def abroad_ok(c):
    """国内出口没通过（被拦 / 打不开 / 选择器没选中），但 GitHub 海外服务器直连通过：这个源海外能用，照样采用，
    只是不如国内出口也通过的可靠，排名和分档都低一级。"""
    return (c.get("smoke") or {}).get("status") not in (None, "ok") and (c.get("smoke_direct") or {}).get("status") == "ok"


def confirmed_fail(c):
    """检测明确失败，并且已经不在宽限期内。海外直连通过的不算失败（不剔除、不加警告）。"""
    return (c.get("smoke") or {}).get("status") == "fail" and not (c.get("health") or {}).get("grace") and not abroad_ok(c)


def prunable(c, after):
    """长期失效：已连续明确失败 after 次以上（每天跑一次 ≈ after 天），之后一次都没通过过。
    这种源订阅里只会白占位置、还会在搜索时拖慢 Animeko，所以直接不写进订阅。
    移出后只有检测通过（或海外直连通过）才回来：这次变成打不开 / 被拦不算恢复，否则会进进出出。
    它仍然每次被检测，通过一次 fails 清零，那次构建就回到订阅里。after <= 0 = 关闭。"""
    if not after or after <= 0 or abroad_ok(c) or (c.get("health") or {}).get("grace"):
        return False
    if (c.get("smoke") or {}).get("status") not in ("fail",) + BLIND:
        return False
    return int((c.get("health") or {}).get("fails", 0)) >= after


def auto_tier(c):
    """按联网检测结果给 Animeko 的优先级分档（0 最高，4 最低）；没有检测结果返回 (None, "")。
    自动分档只用 1-4（0 不自动给）：
      1  搜索和剧集通过，播放检测也能抓到视频
      2  搜索和剧集通过，播放没有验证出结论（没跑播放检测 / 没抓到 / 出错）
      3  播放有疑点（认不出视频地址 / 验证码），或没有结论（无法访问、被拦、跳过）
      4  明确失败（已过宽限期），或搜索地址是推测且没验证过
    宽限期内（以前通过过、这次才第一次失败）按上次通过时的播放成绩算。"""
    sm = c.get("smoke") or {}
    st = sm.get("status")
    if st is None:
        return None, ""
    if st == "ok":
        play, basis = sm.get("play"), "检测通过"
    elif abroad_ok(c) and not held(c):
        return 2, "国内出口%s，GitHub 海外直连通过，照样采用（排名低一级）" % st
    elif st == "fail":
        h = c.get("health") or {}
        if not h.get("grace"):
            return 4, "检测明确失败"
        play, basis = h.get("play"), "检测未通过但在宽限期内，按上次通过的成绩"
    elif (c.get("health") or {}).get("carry"):
        h = c["health"]
        play, basis = h.get("play"), "%s检测%s，沿用 %s 天前通过时的成绩" % (EXIT, "被拦" if st == "blocked" else "打不开", h.get("carry_age"))
    else:
        return (4, "搜索地址是推测的且没验证过") if c.get("guess") else (3, "检测没有结论（%s）" % st)
    t = PLAY_TIER.get(play, 2)
    tier = 1 if t >= 3 else 2 if t >= 1.8 else 3
    return tier, "%s，播放检测：%s" % (basis, play or "未检测")


def smoke_tier(c):
    """给 merge 用的“实测档位”：通过的按播放结果分档；明确失败为 0；宽限期内按上次通过的成绩；
    其余（没有结论 / 没检测）为 1。"""
    sm = c.get("smoke") or {}
    st = sm.get("status")
    if st == "ok":
        return PLAY_TIER.get(sm.get("play"), 2)
    if abroad_ok(c) and not held(c):
        return ABROAD_TIER
    if st == "fail":
        h = c.get("health") or {}
        return PLAY_TIER.get(h.get("play"), 2) if h.get("grace") else 0
    if st in BLIND and (c.get("health") or {}).get("carry"):
        return PLAY_TIER.get(c["health"].get("play"), 2)
    return None   # 交给调用方：推测的搜索地址排后面，其余为 1


def blind_spots(cands):
    """海外盲区清单：检测被拦 / 打不开的候选 -> [(来源:规则, 状态, 说明)]。没做联网检测的不算。"""
    out = []
    for c in cands:
        st = (c.get("smoke") or {}).get("status")
        if st not in BLIND or c.get("source") is None:
            continue
        h = c.get("health") or {}
        if h.get("carry"):
            note = "沿用 %s 天前通过时的成绩" % h.get("carry_age")
        elif h.get("last_ok"):
            note = "以前通过过，但已超过沿用期限"
        else:
            note = "从没检测通过过，没有可沿用的成绩"
        out.append((cand_key(c), st, note))
    return out
