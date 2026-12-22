"""Report-model stress test with an untouched 8-cabin test set."""

import json

import numpy as np

from inverse import design, encode
from simulate import ROOT


def train():
    curves = np.array(
        [
            np.loadtxt(
                path / "sensors.csv", delimiter=",", skiprows=1, usecols=range(1, 7)
            )
            for path, _ in design()
        ]
    )
    n = 24 * 6
    train = curves[:n]
    test = curves[n:]
    trials = []
    scenarios = ["ideal", "sensitivity", "sniff_delay", "both", "source_silent"]
    for model in scenarios:
        rng = np.random.default_rng(5401)

        def reports(c, rep, silent=False):
            n = len(c)
            thresholds = (
                rng.lognormal(0, np.log(2), (rep, n, 6))
                if model in ["sensitivity", "both"]
                else np.ones((rep, n, 6))
            )
            crossings = c[None, :, :, :] >= thresholds[:, :, None, :]
            times = np.where(crossings.any(2), crossings.argmax(2) * 0.2, np.inf)
            if model in ["sniff_delay", "both"]:
                times += rng.uniform(0, 3, times.shape) + rng.uniform(0, 1, times.shape)
                times = np.round(times * 2) / 2
                times[times > 30] = np.inf
            if silent:
                times[:, np.arange(n), np.arange(n) % 6] = np.inf
            return times.reshape(-1, 6)

        # The silent-source stress test is unannounced to the estimator.
        ref = reports(train, 1 if model in ["ideal", "source_silent"] else 12)
        obs = reports(
            test,
            1 if model in ["ideal", "source_silent"] else 32,
            silent=model == "source_silent",
        )
        X = np.array([encode(t) for t in ref])
        Y = np.array([encode(t) for t in obs])
        unique, index = np.unique(Y, axis=0, return_inverse=True)
        weights = []
        for x in unique:
            w = np.exp(-abs(X - x).sum(axis=1) / 2)
            weights.append(w.reshape(-1, 6).sum(0))
        P = np.array(weights)[index]
        P /= P.sum(axis=1, keepdims=True)
        src = np.arange(len(obs)) % 6
        first = obs == obs.min(axis=1, keepdims=True)
        correct = np.isclose(P, P.max(axis=1, keepdims=True), rtol=1e-10, atol=1e-12)
        rates = []
        for a in [first, correct]:
            v = (
                (a[np.arange(len(obs)), src] / a.sum(axis=1))
                .reshape(-1, 8, 6)
                .mean(axis=(0, 2))
            )
            rates.append([v.mean(), v.min(), v.max()])
        trials.append(
            dict(
                scenario=model,
                training_cabins=24,
                test_cabins=8,
                held_out_releases=48,
                reports_per_release=len(obs) // 48,
                first_mean_min_max=rates[0],
                rank_mean_min_max=rates[1],
            )
        )
    return trials


if __name__ == "__main__":
    rows = train()
    (ROOT / "output" / "noise.json").write_text(json.dumps(rows, indent=2))
    for row in rows:
        print(
            row["scenario"],
            *[round(row[k][0], 3) for k in ("first_mean_min_max", "rank_mean_min_max")],
        )
