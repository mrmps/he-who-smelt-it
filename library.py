import json

import numpy as np

from inverse import design
from simulate import ROOT

rows = []
for path, p in design():
    m = np.loadtxt(path / "sensors.csv", delimiter=",", skiprows=1)
    assert m.shape[0] == 151
    rows.append(
        [
            [float(min(m[m[:, j] >= v, 0], default=31)) for j in range(1, 7)]
            for v in [0.1, 1, 10, 50]
        ]
    )
(ROOT / "output/library.json").write_text(json.dumps(rows, separators=(",", ":")))
