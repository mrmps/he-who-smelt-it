"""Decode the v1912 binary cases and validate the restart against the uninterrupted run."""

import io
import json
import re

import numpy as np

from pack import pack
from simulate import ROOT, names

base = ROOT / "runs"


def probes(folder, start):
    p = folder / "postProcessing"
    nose = np.loadtxt(p / "noses" / str(start) / "tracer")
    inventory = max(
        (p / "inventory" / str(start)).glob("volFieldValue*.dat"),
        key=lambda k: k.stat().st_size,
    )
    mass = np.loadtxt(inventory)
    assert np.array_equal(nose[:, 0], mass[:, 0])
    a = np.column_stack((nose[:, 0] - 20, nose[:, 1:] * 1e6, mass[:, 1] * 1e6))
    return a[a[:, 0] > 0]


def field(path, size):
    data = path.read_bytes()
    if b"internalField   uniform 0;" in data:
        return np.zeros(size)
    offset = data.index(b"\n(", data.index(b"internalField")) + 2
    return np.frombuffer(data, "<f8", size, offset)


def extract(k, full=True):
    s = k[-1]
    folder = base / "frames" / k
    original = base / "foam" / k
    cfg = json.loads((base / ("normal-" + s) / "config.json").read_text())
    a = probes(folder, 20)
    length = 76 if full else min(len(a) // 2 + 1, 20)
    log = (folder / "solve.log").read_text()
    peak_cfl = max(map(float, re.findall(r"Courant Number mean: .*?max: (\S+)", log)))
    if full:
        assert (
            len(a) == 150
            and "Mesh OK" in (original / "mesh.log").read_text()
            and log.strip().endswith("End")
        )
        assert np.allclose(a[:, 0], np.arange(1, 151) / 5)
        assert (
            abs(a[4, -1] - 100) < 0.001
            and a[:, 1:].min() > -1e-4
            and a[:, -1].max() < 100.001
        )
    c = np.zeros((length, 5, 50, 33, 40), np.float32)
    mask = (base / "normal-E" / "air.bin").read_bytes()
    air = np.frombuffer(mask, "u1").reshape(50, 33, 40).T.astype(bool)
    count = air.sum()
    peakerr = 0
    for j in range(length):
        t = folder / f"{20 + j * 0.4:g}"
        q = c[j].transpose(3, 2, 1, 0)
        q[air, 0] = field(t / "tracer", count)
        q[air, 1] = field(t / "T", count) - 295.15
        q[air, 2:] = field(t / "U", 3 * count).reshape(-1, 3)
        if j:
            # v1912 writes the scalar file before the function object advances it.
            # The volume must lie between the adjacent post-step inventories.
            ml = q[..., 0].sum(dtype=float) * 125
            lo, hi = sorted(a[2 * j - 2 : 2 * j, -1])
            peakerr = max(peakerr, lo - ml, ml - hi)
            if j <= 2:
                assert abs(ml - (40 * j - 4)) < 0.001
    assert np.isfinite(c).all() and peakerr < 0.001, (k, peakerr)
    buf = io.StringIO()
    buf.write(
        "t,A,B,C,D,E,F,injected_ml,remaining_ml,removed_ml\n0,0,0,0,0,0,0,0,0,0\n"
    )
    for row in a:
        ml = min(row[0], 1) * 100
        buf.write(
            ",".join(f"{v:.12g}" for v in [*row[:-1], ml, row[-1], ml - row[-1]]) + "\n"
        )
    (folder / "sensors.csv").write_text(buf.getvalue())
    if full:
        ref = probes(original, 0)
        diff = np.max(abs(a[:, 1:7] - ref[:, 1:7]))
        info = dict(
            first_at_1ppm_s=[
                round(float(min(a[a[:, i] >= 1, 0])), 2) if max(a[:, i]) >= 1 else None
                for i in range(1, 7)
            ],
            peaks_ppm=list(a[:, 1:7].max(0)),
            peak_Co=peak_cfl,
            restart_max_delta_ppm=diff,
            inventory_bracket_violation_ml=peakerr,
            remaining_ml=a[-1, -1],
            dose_at_1s_ml=a[4, -1],
            min_tracer_ppm=float(c[:, 0].min() * 1e6),
            max_T_rise=float(c[:, 1].max()),
        )
        print(k, info, flush=True)
        (folder / "audit.json").write_text(json.dumps(info, indent=2))
    return pack(folder, c, cfg, mask, "WALE" if k.startswith("WALE") else "OpenFOAM")


if __name__ == "__main__":
    bundle = ROOT / "tmp" / "bundle.json"
    data = json.loads(bundle.read_text())
    runs = {s: extract(s) for s in names}
    les = extract("WALE-E")
    data.update(
        foam=dict(label="OpenFOAM · 24 ACH", runs=runs),
        les=dict(label="WALE · E only", runs=dict(E=les)),
    )
    data = {"foam": data.pop("foam"), **data}
    bundle.write_text(json.dumps(data, separators=(",", ":")))
