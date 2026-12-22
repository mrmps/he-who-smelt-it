"""Secondary analyses on archived 30 s rides, with whole-cabin holdouts."""

import csv
import json
from pathlib import Path

import numpy as np

from inverse import encode, folder, names

paths = [folder / f"{b:02}-{s}" for b in range(32) for s in names]
cfg = [json.loads((p / "config.json").read_text()) for p in paths]
c = np.stack(
    [np.loadtxt(p / "sensors.csv", skiprows=1, delimiter=",")[:, 1:7] for p in paths]
)
n = len(c)
i = np.arange(n)
src = i % 6
assert all(x["source"] == names[j] for x, j in zip(cfg, src))
pos = np.array([x["people"] for x in cfg])
dist = np.linalg.norm(pos[:, :, :2] - pos[i, src, None, :2], axis=2)
far = dist.argmax(1)
other = dist > 0
near = np.where(other, dist, np.inf).argmin(1)
dose = np.trapezoid(c, dx=0.2, axis=1)


def times(c, k):
    return np.where((c >= k).any(1), (c >= k).argmax(1) * 0.2, np.inf)


t = times(c, 1)


def leader(t):
    tied = t == t.min(1)[:, None]
    return tied / tied.sum(1)[:, None]


def estimate(x, query=None):
    if query is None:
        query = x
    w = np.exp(-np.abs(query[:, None] - x[None, :]).sum(2) / 2)
    w[i[:, None] // 6 == i[None, :] // 6] = 0
    return leader(-w.reshape(n, -1, 6).sum(1))


def run(t):
    x = np.stack([encode(z) for z in t])
    hide = t.copy()
    hide[i, src] = np.inf
    hx = np.stack([encode(z) for z in hide])
    flag = np.isfinite(t).astype(int)
    obs = np.stack([encode(z) for z in np.where(flag, 0, np.inf)])
    return {
        k: v[i, src]
        for k, v in dict(
            first=leader(t),
            set_only=estimate(flag),
            set_same_encoding=estimate(obs),
            sequence=estimate(x),
            silent_naive=estimate(x, hx),
            silent_aware=estimate(hx),
        ).items()
    }


rng = np.random.default_rng(23)
boot = rng.integers(0, 32, (10000, 32))


def stat(x):
    a = x.reshape(32, 6).mean(1)
    return np.round(
        100 * np.array([a.mean(), *np.percentile(a[boot].mean(1), [2.5, 97.5])]), 2
    ).tolist()


rates = run(t)
assert abs(rates["sequence"].sum() - 163) < 1e-8
held = np.loadtxt("output/order-1.csv", delimiter=",", skiprows=1, usecols=[3, 5])
assert np.allclose(held, np.stack([rates["first"], rates["sequence"]], axis=1))
hits = np.isfinite(t)
first = t.min(1)
count = (t == first[:, None]).sum(1)
winner = t[i, src] == first


def tally(mask):
    return dict(
        n=int(mask.sum()),
        sole_first=int((winner[mask] & (count[mask] == 1)).sum()),
        tied_first=int((winner[mask] & (count[mask] > 1)).sum()),
        other_ahead=int((~winner[mask]).sum()),
        source_missed=int((~hits[i, src][mask]).sum()),
        nobody=int((~hits[mask].any(1)).sum()),
        all_six=int(hits[mask].all(1).sum()),
        median_s=float(np.median(first[mask])),
    )


bypos = {
    k: tally(v)
    for k, v in dict(
        all=i >= 0,
        back=src < 3,
        front=src >= 3,
        **{s: src == j for j, s in enumerate(names)},
    ).items()
}
farther = dict(
    farthest_lower=int((dose[i, far] < dose[i, near]).sum()),
    farthest_higher=int((dose[i, far] > dose[i, near]).sum()),
    farthest_minimum=int((dose[i, far] == np.where(other, dose, np.inf).min(1)).sum()),
    near_first_bystander=int(
        ((t[i, near] == np.where(other, t, np.inf).min(1)) & hits[i, near]).sum()
    ),
    any_bystander=int((hits & other).any(1).sum()),
)
result = dict(
    by_position=bypos,
    accuracy_percent={k: stat(v) for k, v in rates.items()},
    distance=farther,
    threshold_sweep={
        k: {m: round(100 * v.mean(), 1) for m, v in run(times(c, k)).items()}
        for k in [0.1, 1, 10]
    },
    order_gain_vs_detected_set=stat(rates["sequence"] - rates["set_same_encoding"]),
    hits_by_source_and_receiver=hits.reshape(32, 6, 6).sum(0).tolist(),
    first_credit_by_source_and_receiver=leader(t)
    .reshape(32, 6, 6)
    .sum(0)
    .round(2)
    .tolist(),
)
print(json.dumps(result))
Path("output/secondary.json").write_text(json.dumps(result, indent=2))
with open("output/rides.csv", "w") as f:
    w = csv.writer(f)
    w.writerow(
        [
            "block",
            "source",
            *["time_" + s for s in names],
            *rates.keys(),
            "nearest",
            "farthest",
            "nearest_ppm_s",
            "farthest_ppm_s",
        ]
    )
    for j in i:
        w.writerow(
            [
                j // 6,
                names[src[j]],
                *[round(z, 1) if np.isfinite(z) else "" for z in t[j]],
                *[v[j] for v in rates.values()],
                names[near[j]],
                names[far[j]],
                dose[j, near[j]],
                dose[j, far[j]],
            ]
        )


def rowcounts(tt):
    lead = tt.min(1)
    sole = (tt == lead[:, None]).sum(1) == 1
    m = np.zeros((6, 6), int)
    np.add.at(m, (src[sole], tt.argmin(1)[sole]), 1)
    return dict(
        unique_first=m.tolist(),
        ties=np.bincount(src[~sole & np.isfinite(lead)], minlength=6).tolist(),
        none=np.bincount(src[~np.isfinite(lead)], minlength=6).tolist(),
    )


result["first_by_threshold"] = {k: rowcounts(times(c, k)) for k in [0.1, 1, 10]}
result["reading_guide"] = (
    "First matrices use source rows, first probe columns A-F. Accuracy arrays are percent, lower and upper 95% block bootstrap endpoints. Dose is 30 s integrated tracer concentration at each nose. Rows with tied first reports are separated in first_by_threshold."
)
Path("output/secondary.json").write_text(json.dumps(result, indent=2))
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

m = np.array(result["first_by_threshold"][1]["unique_first"])
ties = result["first_by_threshold"][1]["ties"]
assert m.sum() + sum(ties) == 192
print(m, ties)
fig, ax = plt.subplots(figsize=(11.2, 7.1), facecolor="#071624")
fig.subplots_adjust(0, 0, 1, 1)
ax.set(xlim=(0, 11.2), ylim=(0, 7.1))
ax.axis("off")


def label(x, y, s, size=12, color="#e9f5ff", bold=False, align="center"):
    ax.text(
        x,
        y,
        s,
        fontsize=size,
        color=color,
        weight="bold" if bold else "normal",
        ha=align,
        va="center",
    )


muted = "#adc4d6"
teal = "#69ecdc"
amber = "#ffb277"
label(0.45, 6.65, "Who smells it first?", 22, bold=True, align="left")
label(
    0.45,
    6.20,
    "192 simulated releases   /   32 per source   /   1 ppm tracer threshold   /   30 seconds",
    12,
    muted,
    align="left",
)
label(0.46, 5.56, "Source", 12, muted, align="left")
label(4.46, 5.56, "First nose probe to cross the threshold", 12, muted)
label(7.86, 5.56, "Ties", 12, muted)
for j in range(6):
    x = 2.27 + j * 0.875
    label(x, 5.11, names[j], 13, bold=True)
for j, arr in enumerate(m):
    y = 4.61 - 0.59 * j
    label(
        0.46,
        y,
        names[j]
        + "   "
        + [
            "Back left",
            "Back center",
            "Back right",
            "Front left",
            "Front center",
            "Front right",
        ][j],
        11,
        align="left",
    )
    for k, v in enumerate(arr):
        x = 2.27 + k * 0.875
        color = teal if j == k else amber
        ax.add_patch(
            FancyBboxPatch(
                (x - 0.411, y - 0.262),
                0.822,
                0.524,
                boxstyle="round,pad=0.008,rounding_size=.05",
                fc=color if v else "#173045",
                alpha=(0.13 + 0.8 * (v / 32) ** 0.72) if v else 0.6,
                ec="none",
            )
        )
        label(
            x,
            y,
            str(v),
            13,
            ("#071624" if v >= 16 else "#f5fcff") if v else "#658197",
            bool(v),
        )
    label(7.86, y, str(ties[j]), 12, muted)
for i2, s in enumerate(["A", "B", "C", "D", "E", "F"]):
    x = 8.90 + (i2 % 3) * 0.72
    y = 4.46 - (i2 // 3) * 0.73
    ax.add_patch(plt.Circle((x, y), 0.27, facecolor="#18354e", edgecolor="#649ab9"))
    label(x, y, s, 12, bold=True)
label(9.62, 5.15, "Back wall", 11, muted)
ax.plot([8.81, 10.43], [3.24, 3.24], lw=2, c=teal)
label(9.62, 2.95, "Doors", 11, muted)
label(9.62, 2.18, "Source first", 11, teal, True)
label(9.62, 1.82, "Bystander first", 11, amber, True)
label(
    0.46,
    0.89,
    "When B released the tracer, a back corner detected it first in 22 of 32 rides.",
    13,
    bold=True,
    align="left",
)
label(
    0.46,
    0.45,
    "Custom solver, six fixed positions with small variations. Ties have their own column. No human subjects.",
    10.5,
    muted,
    align="left",
)
fig.savefig("output/first-detector.png", dpi=160)
