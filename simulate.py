"""Run and audit one matched cabin experiment or any JSON configuration."""

import argparse
import json
import math
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
names = "ABCDEF"
settings = dict(
    h=0.05,
    ach=24,
    watts=45,
    diffusivity=0.002,
    door=-1,
    ml=100,
    duration=1,
    speed=0.75,
    delta_K=10,
    spin=20,
    seconds=30,
    dt=0.04,
)
people = [
    [0.39, 1.14, 1.76, 0],
    [1, 1.14, 1.71, 0],
    [1.61, 1.14, 1.82, 0],
    [0.39, 0.46, 1.64, 0],
    [1, 0.46, 1.78, 0],
    [1.61, 0.46, 1.69, 0],
]
cases = {
    "normal": ("Ceiling supply", {}),
    "boost": ("High flow", {"ach": 72}),
    "idle": ("Fan off", {"ach": 0}),
    "door": ("Door exchange", {"door": 8}),
    "cold": ("No body heat", {"watts": 0}),
    "turn": (
        "Turned passengers",
        {"people": [r[:3] + [a] for r, a in zip(people, [30, 15, -35, 20, -15, -25])]},
    ),
}


def compile_solver():
    subprocess.run(
        [
            os.getenv("CXX", "c++"),
            "-std=c++17",
            "-O3",
            "-march=native",
            str(ROOT / "solver.cpp"),
            "-o",
            str(ROOT / "solver"),
        ],
        check=True,
    )


def run(path, params, fields=True):
    path = Path(path).resolve()
    path.mkdir(exist_ok=True, parents=True)
    cfg = {**settings, "people": people, "source": "E", **params}
    if set(cfg) - set(settings) - {"people", "source"}:
        raise ValueError("unknown input")
    p = cfg["people"]
    src = names.index(cfg["source"]) if p else -1
    if p and (
        len(p) != 6
        or any(
            len(r) != 4
            or not (
                0.28 <= r[0] <= 1.72
                and 0.28 <= r[1] <= 1.37
                and 1.35 <= r[2] <= 2.15
                and math.isfinite(r[3])
            )
            for r in p
        )
    ):
        raise ValueError("need six [x, y, height, yaw in degrees] inside the cabin")
    if not all(math.isfinite(cfg[k]) for k in settings) or not (
        0.025 <= cfg["h"] <= 0.1
        and 0 <= cfg["ach"] <= 100
        and 0 <= cfg["watts"] <= 120
        and 0 <= cfg["diffusivity"] <= 0.02
        and 0.001 <= cfg["dt"] <= 0.06
        and 0.2 <= cfg["seconds"] <= 120
        and 0 <= cfg["spin"] <= 120
        and 0 < cfg["duration"] <= cfg["seconds"]
        and 0 <= cfg["ml"] <= 500
        and 0 <= cfg["speed"] <= 5
        and 0 <= cfg["delta_K"] <= 20
    ):
        raise ValueError("parameter outside supported range")
    if abs(cfg["seconds"] * 5 - round(cfg["seconds"] * 5)) > 1e-8:
        raise ValueError("end at a 0.2 s multiple")
    text = " ".join(str(cfg[k]) for k in settings) + f" {src} {len(p)}\n"
    text += "".join(f"{x} {y} {z} {math.radians(angle)}\n" for x, y, z, angle in p)
    (path / "config.json").write_text(json.dumps(cfg, indent=2))
    env = os.environ.copy()
    if not fields:
        env["NO_FIELDS"] = "1"
    subprocess.run(
        [ROOT / "solver"], input=text.encode(), env=env, cwd=path, check=True
    )
    a = np.genfromtxt(path / "sensors.csv", delimiter=",", names=True)
    assert np.isfinite(a.tolist()).all() and len(a) == round(cfg["seconds"] * 5) + 1
    assert all(a[i][0] == 0 and a[i].min() >= 0 for i in names)
    balance = abs(a["injected_ml"] - a["remaining_ml"] - a["exhausted_ml"])
    assert (
        balance.max() < 0.00002 * max(1, cfg["ml"]) and abs(a["net_m3s"]).max() < 1e-6
    )
    if fields:
        n = (path / "air.bin").stat().st_size
        assert (path / "fields.bin").stat().st_size == n * 5 * 4 * len(a)
    print(
        path.name,
        "steps",
        int(a["steps"][-1]),
        "peak ppm",
        *[round(a[k].max(), 2) for k in names],
        flush=True,
    )
    return a


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--suite", action="store_true")
    ap.add_argument("--config", type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "runs" / "custom")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--probes-only", action="store_true")
    args = ap.parse_args()
    compile_solver()
    if args.suite:
        jobs = [
            (ROOT / "runs" / f"{k}-{s}", dict(**p, source=s))
            for k, (_, p) in cases.items()
            for s in names
        ]
        with ThreadPoolExecutor(args.jobs) as pool:
            list(pool.map(lambda job: run(*job, fields=not args.probes_only), jobs))
    else:
        run(
            args.out,
            json.loads(args.config.read_text()) if args.config else {},
            not args.probes_only,
        )
