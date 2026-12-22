"""Out-of-condition attribution using detection order only, with explicit censoring."""

import csv
import json
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations

import numpy as np

from simulate import ROOT, names, people, run

folder = ROOT / "runs" / "blind"


def design():
    rng = np.random.default_rng(4129)
    for b in range(32):
        layout = [
            [
                x + rng.uniform(-0.035, 0.035),
                y + rng.uniform(-0.055, 0.055),
                rng.uniform(1.57, 1.9),
                rng.uniform(-32, 32),
            ]
            for x, y, z, a in people
        ]
        p = dict(
            people=layout,
            ach=rng.uniform(0, 72),
            watts=rng.uniform(30, 60),
            diffusivity=rng.uniform(0.001, 0.004),
            speed=rng.uniform(0.2, 1.5),
            ml=rng.uniform(50, 160),
            duration=rng.uniform(0.5, 1.6),
            delta_K=rng.uniform(4, 14),
            spin=rng.uniform(12, 28),
            door=rng.choice([-1.0, -1.0, rng.uniform(6, 16)]),
        )
        for s in names:
            yield (folder / f"{b:02}-{s}", dict(**p, source=s))


def encode(t):
    heard = np.isfinite(t)
    return np.array(
        [
            *heard,
            *[
                int(t[i] < t[j]) - int(t[i] > t[j])
                for i, j in combinations(range(6), 2)
            ],
        ],
        float,
    )


def score(threshold):
    X = []
    Y = []
    first = []
    last = []
    counts = []
    for path, params in design():
        a = np.genfromtxt(path / "sensors.csv", delimiter=",", names=True)
        s = names.index(params["source"])
        t = np.array([min(a["t"][a[k] >= threshold], default=np.inf) for k in names])
        counts.append(np.isfinite(t).sum())
        X.append(encode(t))
        Y.append(s)

        def credit(time):
            return float(t[s] == time) / sum(t == time)

        first.append(credit(min(t)))
        last.append(credit(max(t[np.isfinite(t)], default=np.inf)))
    # Leave a whole six-source cabin out. A Hamming-distance kernel weights
    # compatible ranks in the remaining physics library. Ties split credit.
    X = np.array(X)
    Y = np.array(Y)
    pred = []
    for j, x in enumerate(X):
        w = np.exp(-np.sum(abs(x - X), axis=1) / 2)
        w[j // 6 * 6 : j // 6 * 6 + 6] = 0
        pred.append(np.bincount(Y, weights=w) / w.sum())
    p = np.array(pred)
    ties = np.isclose(p, p.max(axis=1, keepdims=True), atol=1e-12, rtol=1e-12)
    accuracy = ties[np.arange(len(p)), Y] / ties.sum(axis=1)
    out = ROOT / "output" / f"order-{threshold:g}.csv"
    with out.open("w") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "block",
                "source",
                "detectors",
                "first_correct",
                "last_observed_correct",
                "rank_correct",
                *names,
            ]
        )
        for i, row in enumerate(p):
            writer.writerow(
                [i // 6, names[Y[i]], counts[i], first[i], last[i], accuracy[i], *row]
            )
    rng = np.random.default_rng(23)
    idx = rng.integers(0, 32, (5000, 32))

    def report(values):
        v = np.array(values).reshape(32, 6).mean(1)
        return [v.mean(), *np.percentile(v[idx].mean(1), [2.5, 97.5])]

    return dict(
        n=len(X),
        none=counts.count(0),
        complete=counts.count(6),
        first=report(first),
        last_observed=report(last),
        rank=report(accuracy),
        difference=report(accuracy - first),
    )


if __name__ == "__main__":
    import sys

    if "--score-only" not in sys.argv:
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda job: run(*job, fields=False), design()))
    result = {v: score(v) for v in [0.1, 1, 10]}
    (ROOT / "output" / "attribution.json").write_text(json.dumps(result, indent=2))
    print(result)
