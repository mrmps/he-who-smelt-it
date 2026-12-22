import csv

import numpy as np

from foam_replay import base, probes
from inverse import design, encode
from simulate import names


def signature(matrix):
    times = np.array(
        [min(matrix[matrix[:, i] >= 1, 0], default=np.inf) for i in range(1, 7)]
    )
    return encode(times), times


if __name__ == "__main__":
    library = np.array(
        [
            signature(np.loadtxt(path / "sensors.csv", delimiter=",", skiprows=1))[0]
            for path, p in design()
        ]
    )
    with open("output/independent.csv", "w") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "case",
                "source",
                "first",
                "order_estimate",
                *["time_" + s for s in names],
                *["weight_" + s for s in names],
            ]
        )
        for k in [*names, "WALE-E"]:
            x, t = signature(probes(base / "foam" / k, 0))
            votes = np.exp(-abs(library - x).sum(1) / 2).reshape(-1, 6).sum(axis=0)
            row = [
                k,
                k[-1],
                names[t.argmin()],
                names[votes.argmax()],
                *[round(v, 1) if np.isfinite(v) else "" for v in t],
                *(votes / votes.sum()),
            ]
            print(row[:4])
            w.writerow(row)
