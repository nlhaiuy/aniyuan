"""用 AI 超分模型把低清图标放大（Real-ESRGAN 动漫版，BSD-3，https://github.com/xinntao/Real-ESRGAN）。

在 GitHub Actions 的 CPU 上直接跑，不需要 API key、不调用外部服务，也不需要装 PyTorch：
图标很小，这里只用 numpy 做前向推理。权重从官方 Release 下载，按固定的 SHA-256 校验；
.pth 是 pickle，用只放行张量重建的受限反序列化读取，不会执行文件里的任意代码。
"""
import hashlib
import io
import os
import pickle
import zipfile

MODEL_URL = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth"
MODEL_SHA256 = "f872d837d3c90ed2e05227bed711af5671a6fd1c9f7d7e91c911a61f155e99da"
MODEL_TAG = "realesrgan-anime6b-v1"   # 处理方式变了就改这个版本号，已处理过的图标会重做
MAX_INPUT = 127                       # 短边小于 128px 才放大
MAX_INPUT_LONG = 256                  # 长边超过这个不处理（避免异常长条图耗尽内存）


def load_state(path):
    """读 .pth 里的权重，返回 {名字: float32 数组}。"""
    import numpy as np
    from collections import OrderedDict
    with zipfile.ZipFile(path) as z:
        pkl = next(n for n in z.namelist() if n.endswith("/data.pkl"))
        root = pkl[:-len("data.pkl")]

        def rebuild(storage, offset, size, stride, *_):
            n = int(np.prod(size))
            expect, step = [], 1
            for s in reversed(size):
                expect.insert(0, step)
                step *= s
            if tuple(stride) != tuple(expect):
                raise ValueError("不支持非连续张量")
            return storage[offset:offset + n].reshape(size)

        class Restricted(pickle.Unpickler):
            def find_class(self, module, name):
                if (module, name) == ("collections", "OrderedDict"):
                    return OrderedDict
                if (module, name) == ("torch._utils", "_rebuild_tensor_v2"):
                    return rebuild
                if (module, name) == ("torch", "FloatStorage"):
                    return "float32"
                raise pickle.UnpicklingError("权重文件里有不允许的对象：%s.%s" % (module, name))

            def persistent_load(self, pid):
                if pid[0] != "storage" or pid[1] != "float32":
                    raise pickle.UnpicklingError("不支持的存储类型")
                return np.frombuffer(z.read(root + "data/" + pid[2]), dtype="<f4")

        data = Restricted(io.BytesIO(z.read(pkl))).load()
    return data.get("params_ema") or data.get("params") or data


def _conv(x, state, name):
    """3x3 卷积，padding=1。x: (C, H, W)。按行分块做，省内存。"""
    import numpy as np
    w, b = state[name + ".weight"], state[name + ".bias"]
    cout, cin = w.shape[:2]
    _, h, width = x.shape
    p = np.pad(x, ((0, 0), (1, 1), (1, 1)))
    kernel = w.transpose(0, 2, 3, 1).reshape(cout, -1)          # (cout, 3*3*cin)
    out = np.empty((cout, h, width), np.float32)
    for y0 in range(0, h, 64):
        y1 = min(y0 + 64, h)
        cols = np.concatenate([p[:, y0 + i:y1 + i, j:j + width] for i in range(3) for j in range(3)], axis=0)
        # cols 的顺序是 (i, j, c)，和 kernel 一致
        out[:, y0:y1] = (kernel @ cols.reshape(9 * cin, -1) + b[:, None]).reshape(cout, y1 - y0, width)
    return out


def _lrelu(x):
    import numpy as np
    return np.where(x > 0, x, 0.2 * x)


def _forward(x, state):
    """RRDBNet（6 个 RRDB 块，放大 4 倍）。x: (3, H, W)，取值 0~1。"""
    import numpy as np
    feat = _conv(x, state, "conv_first")
    body = feat
    blocks = 1 + max(int(k.split(".")[1]) for k in state if k.startswith("body."))
    for i in range(blocks):
        rrdb = body
        for d in (1, 2, 3):
            feats = [rrdb]
            for c in range(1, 6):
                y = _conv(np.concatenate(feats, axis=0), state, "body.%d.rdb%d.conv%d" % (i, d, c))
                feats.append(_lrelu(y) if c < 5 else y)
            rrdb = feats[-1] * 0.2 + rrdb
        body = rrdb * 0.2 + body
    feat = feat + _conv(body, state, "conv_body")
    for name in ("conv_up1", "conv_up2"):
        feat = _lrelu(_conv(feat.repeat(2, axis=1).repeat(2, axis=2), state, name))
    return np.clip(_conv(_lrelu(_conv(feat, state, "conv_hr")), state, "conv_last"), 0, 1)


def _bleed(rgb, alpha):
    """把边缘颜色向透明区域扩开：透明像素常常是黑色，直接送进模型会在边缘留下黑边。"""
    import numpy as np
    rgb = rgb.copy()
    known = alpha > 0.03
    for _ in range(8):
        if known.all():
            break
        total, count = np.zeros_like(rgb), np.zeros(alpha.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = np.pad(known, 1)[1 + dy:1 + dy + known.shape[0], 1 + dx:1 + dx + known.shape[1]]
            v = np.pad(rgb, ((1, 1), (1, 1), (0, 0)), mode="edge")[1 + dy:1 + dy + known.shape[0], 1 + dx:1 + dx + known.shape[1]]
            total += v * k[..., None]
            count += k
        new = ~known & (count > 0)
        rgb[new] = total[new] / count[new][:, None]
        known = known | new
    return rgb


def upscale(im, state):
    """PIL 图片放大 4 倍，返回 RGBA。透明通道单独过一遍模型。"""
    import numpy as np
    from PIL import Image
    a = np.asarray(im.convert("RGBA"), np.float32) / 255
    rgb, alpha = a[..., :3], a[..., 3]
    transparent = alpha.min() < 1
    if transparent:
        rgb = _bleed(rgb, alpha)

    def run(img):   # 四周镜像垫几个像素再裁掉，边缘更干净
        pad = 6
        p = np.pad(img, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
        y = _forward(np.ascontiguousarray(p.transpose(2, 0, 1)), state)
        return y[:, pad * 4:-pad * 4, pad * 4:-pad * 4].transpose(1, 2, 0)

    out = run(rgb)
    if transparent:
        big = run(np.repeat(alpha[..., None], 3, axis=2)).mean(axis=2)
    else:
        big = np.ones(out.shape[:2], np.float32)
    res = np.dstack([out, big])
    return Image.fromarray((res * 255 + 0.5).astype(np.uint8), "RGBA")


def default_cache_dir():
    return os.environ.get("ANIYUAN_MODEL_DIR") or os.path.join(os.path.expanduser("~"), ".cache", "aniyuan")


class Upscaler:
    """第一次真正用到时才下载 / 加载权重。拿不到模型只打印一次警告，之后原样放行，不影响构建。"""

    def __init__(self, cache_dir, fetch=None):
        self.path = os.path.join(cache_dir, os.path.basename(MODEL_URL))
        self.fetch = fetch or _download
        self.state = None
        self.error = None

    def __call__(self, im):
        if self.error:
            return None
        try:
            if self.state is None:
                if not (os.path.exists(self.path) and _sha(self.path) == MODEL_SHA256):
                    os.makedirs(os.path.dirname(self.path), exist_ok=True)
                    self.fetch(MODEL_URL, self.path)
                if _sha(self.path) != MODEL_SHA256:
                    raise ValueError("模型文件校验值不对")
                self.state = load_state(self.path)
            return upscale(im, self.state)
        except Exception as e:
            self.error = "%s: %s" % (type(e).__name__, e)
            print("AI 图标放大不可用，这次保留原图：%s" % self.error)
            return None


def _sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _download(url, path):
    import requests
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    with open(path, "wb") as f:
        f.write(r.content)
