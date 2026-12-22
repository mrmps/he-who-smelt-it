import hashlib
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
out = root / "output"


def include(z, p):
    z.write(p, Path("Elevator") / p.relative_to(root))


with zipfile.ZipFile(
    out / "Elevator-models.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=4
) as z:
    for p in root.iterdir():
        if p.suffix in [".cpp", ".py", ".sh", ".json", ".txt", ".md"]:
            include(z, p)
    for folder in ["lab", "launch", "media"]:
        for p in (root / folder).glob("*"):
            if p.is_file() and p.suffix in [
                ".js",
                ".mjs",
                ".html",
                ".py",
                ".sh",
                ".jpg",
                ".gif",
            ]:
                include(z, p)
    for p in out.iterdir():
        if p.suffix in [".csv", ".json"] or p.name in [
            "Elevator.html",
            "Six-sources.png",
            "Elevator.mp4",
            "first-detector.png",
        ]:
            include(z, p)
    for p in (root / "runs").rglob("*"):
        if not p.is_file():
            continue
        a = p.relative_to(root / "runs").parts
        if a[0] in ["custom", "pilot"]:
            continue
        if a[0] == "foam":
            if a[2] in ["0", "constant", "system", "elevator.foam"]:
                include(z, p)
        elif a[0] == "frames":
            if p.name in ["sensors.csv", "audit.json"]:
                include(z, p)
        elif p.name in ["sensors.csv", "config.json", "air.bin"]:
            include(z, p)
    for lib in ["three", "fflate"]:
        z.write(root / "node_modules" / lib / "LICENSE", f"Elevator/licenses/{lib}.txt")
with zipfile.ZipFile(out / "Elevator-models.zip") as z:
    assert z.testzip() is None
    print(
        len(z.namelist()), len([s for s in z.namelist() if s.endswith("sensors.csv")])
    )
    assert len([s for s in z.namelist() if s.endswith("sensors.csv")]) == 245
    assert all(
        f"Elevator/runs/foam/{s}/constant/polyMesh/points" in z.namelist()
        for s in "ABCDEF"
    )
    print(hashlib.sha256((out / "Elevator-models.zip").read_bytes()).hexdigest())
