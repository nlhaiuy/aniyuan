"""低清图标 AI 放大的自测（不联网、不下载模型：放大器用假的）。"""
import io, os, pickle, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image
from aniyuan.icons import enhance_file, png_meta, resolve_icons, verify_dir
from aniyuan.upscale import Upscaler, load_state

bad = 0
def check(name, ok):
    global bad
    print(("OK  " if ok else "BAD ") + name); bad += (not ok)


def png(size, color=(255, 0, 0, 255)):
    buf = io.BytesIO()
    Image.new("RGBA", (size, size), color).save(buf, "PNG")
    return buf.getvalue()


calls = []
def fake(im):
    calls.append(im.size)
    return im.resize((im.width * 4, im.height * 4), Image.NEAREST)


def src(sid):
    return {"id": sid, "arguments": {"name": sid, "iconUrl": "https://old.com/i.png",
                                     "searchConfig": {"searchUrl": "https://www.x.com/s?wd={keyword}"}}}


HOME = '<link rel="icon" href="/big.png" sizes="192x192"><link rel="icon" href="/small.png" sizes="16x16">'
gh = lambda url: (HOME, url)
images = {}
gi = lambda url, ref: images.get(url.split("x.com")[-1])

with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "aniyuan-a.png")
    images["/small.png"] = png(32)
    r = resolve_icons([src("aniyuan-a")], d, "https://cdn", gh, gi, enhance=fake)
    check("32px 图标放大到 128px，并记下原图尺寸", Image.open(path).size == (128, 128) and png_meta(path)[0] == 32 and "AI 放大" in r[0][2])
    before = open(path, "rb").read()
    resolve_icons([src("aniyuan-a")], d, "https://cdn", gh, gi, enhance=fake)
    check("原图没变：不重复跑模型，文件字节不变", len(calls) == 1 and open(path, "rb").read() == before)
    check("放大后的图标能过发布检查", verify_dir(d) == [])

    images["/big.png"] = png(180)
    resolve_icons([src("aniyuan-a")], d, "https://cdn", gh, gi, enhance=fake)
    check("取到高清原图就直接用，不放大", Image.open(path).size == (180, 180) and len(calls) == 1)
    sharp = open(path, "rb").read()
    del images["/big.png"]
    r = resolve_icons([src("aniyuan-a")], d, "https://cdn", gh, gi, enhance=fake)
    check("高清图这次下载失败：沿用上次的，不被小图覆盖", r[0][1] == "cached" and open(path, "rb").read() == sharp)

with tempfile.TemporaryDirectory() as d:
    images.clear(); images["/small.png"] = png(32); n = len(calls)
    resolve_icons([src("aniyuan-s")], d, "https://cdn", gh, gi, enhance=fake, ai_skip={"aniyuan-s"})
    check("跳过名单里的图标保持原样", len(calls) == n and Image.open(os.path.join(d, "aniyuan-s.png")).size == (32, 32))
    r = resolve_icons([src("aniyuan-s")], d, "https://cdn", gh, lambda u, ref: None, enhance=fake)
    check("这次完全取不到时，上次存的低清图标也会补做放大", Image.open(os.path.join(d, "aniyuan-s.png")).size == (128, 128))
    check("已处理过的文件不会再放大一次", not enhance_file(os.path.join(d, "aniyuan-s.png"), fake))

with tempfile.TemporaryDirectory() as d:
    def broken(url, path):
        raise OSError("下载失败")
    up = Upscaler(d, fetch=broken)
    check("模型下载失败：返回 None，不抛异常", up(Image.new("RGBA", (8, 8))) is None and up.error)
    up = Upscaler(d, fetch=lambda url, path: open(path, "wb").write(b"tampered"))
    check("模型校验值不对：拒绝加载", up(Image.new("RGBA", (8, 8))) is None and "校验" in up.error)

    class Evil:
        def __reduce__(self):
            return (os.system, ("echo pwned",))
    evil = os.path.join(d, "evil.pth")
    with zipfile.ZipFile(evil, "w") as z:
        z.writestr("archive/data.pkl", pickle.dumps(Evil()))
    try:
        load_state(evil); ok = False
    except pickle.UnpicklingError:
        ok = True
    check("权重文件里夹带的可执行对象被拒绝", ok)
sys.exit(1 if bad else 0)
