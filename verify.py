"""Run end-to-end conservation, symmetry, diffusion and resolution comparisons."""

import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from simulate import ROOT, cases, names, people, run

out = ROOT / "runs" / "checks"
jobs = {
    "diffusion": dict(
        people=[], watts=0, ach=0, delta_K=0, speed=0, spin=0, seconds=5, duration=0.2
    ),
    "mirror-A": dict(source="A", people=[r[:2] + [1.75, 0] for r in people]),
    "mirror-C": dict(source="C", people=[r[:2] + [1.75, 0] for r in people]),
    "fine-E": dict(h=0.025, dt=0.02),
    "halfdt-E": dict(dt=0.02),
    "longspin-E": dict(spin=60),
    "weakmix-E": dict(diffusivity=0.001),
    "strongmix-E": dict(diffusivity=0.004),
    "repeat-E": {},
    "fine-B": dict(source="B", h=0.025, dt=0.02),
}


def metrics(a):
    return dict(
        peak_ppm=[round(a[k].max(), 6) for k in names],
        first_at_1ppm_s=[
            float(t[0]) if (t := a["t"][a[k] >= 1]).size else None for k in names
        ],
        remaining_ml=a["remaining_ml"][-1],
        max_mass_error_ml=max(
            abs(a["injected_ml"] - a["remaining_ml"] - a["exhausted_ml"])
        ),
        max_div_s=max(a["div_max"]),
        max_net_m3s=max(abs(a["net_m3s"])),
        max_stability_number=max(a["CFL"]),
    )


def load(path):
    return np.genfromtxt(path / "sensors.csv", delimiter=",", names=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda k: run(out / k, jobs[k], False), jobs))
    a = load(out / "diffusion")
    assert a["peak_mps"].max() == 0
    est = [np.polyfit(a["t"][1:], a[x][1:], 1)[0] / 2 for x in ("x2", "y2", "z2")]
    assert max(abs(np.array(est) / 0.002 - 1)) < 0.001
    L, R = map(load, [out / "mirror-A", out / "mirror-C"])
    mirror = max(abs(L[i] - R[j]).max() for i, j in zip(names, "CBAFED")) / max(
        L[k].max() for k in names
    )
    assert mirror < 0.01, mirror
    assert np.array_equal(load(out / "repeat-E"), load(ROOT / "runs" / "normal-E"))
    report = {
        "estimated_D": est,
        "mirrored_max_error_over_peak": mirror,
        "exact_repeat": True,
        "trials": {
            x.name: metrics(load(x))
            for x in list(out.iterdir())
            + [ROOT / "runs" / f"{k}-{s}" for k in cases for s in names]
        },
    }
    (ROOT / "output" / "checks.json").write_text(json.dumps(report, indent=2))
    print(est, mirror)
