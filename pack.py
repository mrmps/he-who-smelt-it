"""Create a portable replay. Raw data retain native resolution in runs/."""

import base64
import json
import math
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from simulate import ROOT, cases, names


def encode(x):
    return base64.b64encode(zlib.compress(x.tobytes(), 5)).decode()


def pack(path, a=None, cfg=None, mask=None, engine="MAC"):
    if cfg is None:
        cfg = json.loads((path / "config.json").read_text())
    h = cfg["h"]
    nx, ny, nz = [math.floor(x / h + 0.5) for x in (2, 1.65, 2.5)]
    if mask is None:
        mask = (path / "air.bin").read_bytes()
    if a is None:
        a = np.memmap(path / "fields.bin", "<f4", "r").reshape(-1, 5, nz, ny, nx)
    stride = 1 if engine != "MAC" else 2
    c = a[::stride, 0]
    x = np.clip(np.round((np.log10(np.maximum(c, 1e-7)) + 7) * 42), 0, 255).astype("u1")
    x[1:] = x[1:] - x[:-1]
    # Full-resolution vertical section through the source, horizontal section at nose height.
    src = cfg["people"][names.index(cfg["source"])]
    i = int(src[0] / h)
    k = int(src[2] * 0.925 / h)

    def cut(a):
        b = a[:, 1:]
        return encode(
            np.clip(
                np.rint(
                    b * np.array([40, 300, 300, 300])[None, :, None, None]
                    + np.array([0, 128, 128, 128])[None, :, None, None]
                ),
                0,
                255,
            ).astype("u1")
        )

    lines = (path / "sensors.csv").read_text()
    return dict(
        engine=engine,
        mask=encode(np.frombuffer(mask, "u1")),
        config=cfg,
        csv=lines,
        volume=encode(x),
        size=[nx, ny, nz],
        side=cut(a[::stride, :, :, :, i]),
        top=cut(a[::stride, :, k, :, :]),
    )


def build(custom=None):
    out = ROOT / "output"
    out.mkdir(exist_ok=True)
    data = {}
    jobs = (
        [(k, s) for k in cases for s in names]
        if not custom
        else [("custom", json.loads((custom / "config.json").read_text())["source"])]
    )

    def load(pair):
        k, s = pair
        return k, s, pack(custom or ROOT / "runs" / f"{k}-{s}")

    with ThreadPoolExecutor(5) as pool:
        for k, s, rec in pool.map(load, jobs):
            data.setdefault(k, dict(label=cases.get(k, ("Custom",))[0], runs={}))[
                "runs"
            ][s] = rec
    p = ROOT / "tmp" / "bundle.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(data, separators=(",", ":")))
    print(p, p.stat().st_size)


if __name__ == "__main__":
    import sys

    build(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
