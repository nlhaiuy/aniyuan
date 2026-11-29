"""requests 连接出错 / 超时后改用浏览器的自测（不联网：假的 session 和浏览器）。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests
from aniyuan.check import smoke

smoke.RETRY_WAIT = 0
bad = 0
def check(name, ok):
    global bad
    print(("OK  " if ok else "BAD ") + name); bad += (not ok)


class Broken:
    def __init__(self, error): self.error = error
    def get(self, *a, **kw): raise self.error


calls = []
def browser(page):
    def fetch(url, ua=None, timeout_ms=20000):
        calls.append(timeout_ms)
        if isinstance(page, Exception):
            raise page
        return (page[0], page[1], url)
    return fetch


def get(error, url="https://a.com/s"):
    try:
        return smoke._get(url, Broken(error), 1)
    except requests.RequestException as e:
        return e


for err in (requests.exceptions.SSLError("EOF occurred"), requests.ReadTimeout(), requests.ConnectionError()):
    smoke.set_browser_fetcher(browser((200, "<html>ok</html>")))
    r = get(err)
    check("%s：浏览器能打开就用浏览器的结果" % type(err).__name__, getattr(r, "text", "") == "<html>ok</html>")
check("给浏览器更长的等待时间", calls[-1] == smoke.SLOW_TIMEOUT_MS)

cert = requests.exceptions.SSLError("[SSL: CERTIFICATE_VERIFY_FAILED] expired")
n = len(calls)
check("证书无效：不回退，保留原错误", get(cert) is cert and len(calls) == n)
e = requests.TooManyRedirects()
check("不是连接类错误：不回退", get(e) is e and len(calls) == n)

for page in ((403, "no"), (200, "<title>Just a moment</title>"), RuntimeError("timeout")):
    smoke.set_browser_fetcher(browser(page))
    e = requests.ReadTimeout()
    check("浏览器被拦 / 出错：仍按打不开处理", get(e) is e)

smoke.set_browser_fetcher(browser(RuntimeError("timeout")))
n = len(calls)
for _ in range(5):
    get(requests.ReadTimeout())
check("同一主机浏览器连续失败后不再反复等待", len(calls) - n == smoke.SLOW_HOST_FAILS)
get(requests.ReadTimeout(), "https://b.com/s")
check("不影响其它主机", len(calls) - n == smoke.SLOW_HOST_FAILS + 1)

smoke.set_browser_fetcher(None)
e = requests.ReadTimeout()
check("没有浏览器（海外对照检测）：行为和以前一样", get(e) is e)
import contextlib, io

def logged(page, error):
    smoke.set_browser_fetcher(browser(page))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        get(error)
    return out.getvalue()

check("日志写明证书原因", "证书校验失败" in logged((200, "x"), cert))
check("日志写明状态码", "浏览器拿到 HTTP 403" in logged((403, "no"), requests.ReadTimeout()))
check("日志写明拦截页", "拦截页" in logged((200, "<title>Just a moment</title>"), requests.ReadTimeout()))
line = logged(RuntimeError("net::ERR_CONNECTION_CLOSED at https://a.com/s?wd=x\nCall log"), requests.ReadTimeout())
check("日志带浏览器错误、不带网址参数和多余行", "ERR_CONNECTION_CLOSED" in line and "wd=x" not in line and "Call log" not in line)

# 跳转到的新域名：打不开的轮次沿用，不换回旧域名
from aniyuan.build import keep_origins
from aniyuan.check.health import update_health

def cand(status, moved=None, origin="https://old.com"):
    c = {"origin": "k", "key": "m", "notes": [], "smoke": {"status": status},
         "source": {"factoryId": "web-selector", "arguments": {"searchConfig": {"searchUrl": origin + "/s?wd={keyword}", "rawBaseUrl": origin}}}}
    if moved:
        c["moved"] = moved
    return c

url = lambda c: c["source"]["arguments"]["searchConfig"]["searchUrl"]
hist = update_health([cand("ok", ["https://old.com", "https://new.com"], "https://new.com")], {}, 1000)
check("检测通过时记下跳转", hist["k:m"]["moved"] == ["https://old.com", "https://new.com"])
for st in ("blocked", "unreachable"):
    c = cand(st); keep_origins([c], hist, {})
    check("%s：沿用新域名" % st, url(c).startswith("https://new.com/") and c["source"]["arguments"]["searchConfig"]["rawBaseUrl"] == "https://new.com")
    hist = update_health([c], hist, 2000)
    check("%s 之后记录还在" % st, "moved" in hist["k:m"])
c = cand("fail"); keep_origins([c], hist, {})
check("明确失败：不沿用", url(c).startswith("https://old.com/"))
c = cand("unreachable", origin="https://upstream.com"); keep_origins([c], hist, {})
check("上游自己换了域名：以上游为准", url(c).startswith("https://upstream.com/"))
c = cand("unreachable"); keep_origins([c], hist, {"follow_redirects": False})
check("关闭跟随跳转：不改", url(c).startswith("https://old.com/"))
check("之后不跳转了：清掉记录", "moved" not in update_health([cand("ok")], hist, 3000)["k:m"])
sys.exit(1 if bad else 0)
