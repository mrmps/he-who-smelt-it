"""Build OpenFOAM v1912 cases from the same immersed geometry as the MAC solver."""

import shutil
from collections import defaultdict
from itertools import product

import numpy as np

from simulate import ROOT, names, people

foam = ROOT / "runs" / "foam"


def write(case, name, body, cls="dictionary"):
    f = case / name
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(
        "FoamFile\n{\n version 2.0; format ascii; class "
        + cls
        + "; object "
        + f.name
        + ";\n}\n"
        + body
        + "\n"
    )


def listing(rows):
    return f"{len(rows)}\n(\n" + "\n".join(map(str, rows)) + "\n)\n"


def vector(r):
    return "(" + " ".join(map(str, r)) + ")"


def buildmesh(case, air, h):
    coord = np.argwhere(air)
    lookup = np.full(air.shape, -1, int)
    lookup[air] = np.arange(len(coord))
    # Outward-oriented hexahedron faces for x,y,z.
    corners = list(product(range(2), repeat=3))
    verts = [
        [0, 1, 3, 2],
        [4, 6, 7, 5],
        [0, 4, 5, 1],
        [2, 3, 7, 6],
        [0, 2, 6, 4],
        [1, 5, 7, 3],
    ]
    points = {}
    patches = defaultdict(list)
    skin = [set() for _ in people]
    dims = air.shape
    for i, (x, y, z) in enumerate(coord.tolist()):
        for side in range(6):
            j = side // 2
            nb = [x, y, z]
            nb[j] += 1 if side % 2 else -1
            if 0 <= nb[j] < dims[j]:
                m = lookup[tuple(nb)]
                if m >= 0:
                    if m < i:
                        continue
                    label = "internal"
                else:
                    label = "passengers"
                    r = min(
                        range(6),
                        key=lambda k: (
                            ((x + 0.5) * h - people[k][0]) ** 2
                            + ((y + 0.5) * h - people[k][1]) ** 2
                        ),
                    )
                    skin[r].add(i)
            else:
                m = -1
                if (
                    side == 5
                    and abs((x + 0.5) * h - 1) < 0.351
                    and abs((y + 0.5) * h - 0.825) < 0.251
                ):
                    label = "supply"
                elif side in [0, 1] and (z + 0.5) * h < 0.201:
                    label = ["west", "east"][side]
                else:
                    label = "cabin"
            face = []
            for idx in verts[side]:
                a, b, c = corners[idx]
                face.append(points.setdefault((x + a, y + b, z + c), len(points)))
            patches[label].append((i, m, "4" + vector(face)))

    def mesh(k, v, c="labelList"):
        write(case, "constant/polyMesh/" + k, listing(v), c)

    mesh(
        "points",
        [vector([round(a * h, 6) for a in pt]) for pt in points],
        "vectorField",
    )
    faces = sorted(patches.pop("internal"))
    mesh("neighbour", [r[1] for r in faces])
    boundary = []
    for label, rows in patches.items():
        kind = "wall" if label in ["passengers", "cabin"] else "patch"
        boundary.append(
            f"{label}\n{{ type {kind}; nFaces {len(rows)}; startFace {len(faces)}; }}"
        )
        faces.extend(rows)
    mesh("boundary", boundary, "polyBoundaryMesh")
    mesh("faces", [r[2] for r in faces], "faceList")
    mesh("owner", [r[0] for r in faces])
    for k, ids in enumerate(skin):
        mesh("sets/body" + str(k), sorted(ids), "cellSet")
    xyz = (coord + 0.5) * h
    for k, (x, y, height, _) in enumerate(people):
        idx = np.where(
            np.linalg.norm(xyz - [x, y + 0.196, height * 0.49], axis=1) < 0.077
        )[0]
        mesh("sets/puff" + names[k], idx, "cellSet")
    return {k: len(v) * h * h for k, v in patches.items()}


def option(name, field, rate, window="", typ="scalar"):
    return f"""{name}_{field}
{{
 type {typ}SemiImplicitSource;
 active yes;
 {typ}SemiImplicitSourceCoeffs
 {{
  {window}
  selectionMode cellSet;
  cellSet {name};
  volumeMode absolute;
  injectionRateSuSp {{ {field} ({rate} 0); }}
 }}
}}
"""


def setup(case, s, areas, les):
    Q = 24 * 8.25 / 3600
    fixed = lambda v: "fixedValue; value uniform " + str(v)
    zero = "zeroGradient"
    fp = "fixedFluxPressure; value uniform 0"

    def field(name, dims, init, solid, inlet, out, other=None, vec=False):
        types = {
            "cabin": solid,
            "passengers": solid,
            "supply": inlet,
            "west": out,
            "east": other or out,
        }
        text = f"dimensions [{dims} 0 0 0];\ninternalField uniform {init};\nboundaryField\n{{\n"
        for k, b in types.items():
            text += f" {k} {{ type {b}; }}\n"
        write(
            case, "0/" + name, text + "}", "volVectorField" if vec else "volScalarField"
        )

    w = Q / (areas["west"] + areas["east"])
    field(
        "U",
        "0 1 -1 0",
        "(0 0 0)",
        "noSlip",
        fixed(vector([0, 0, -Q / areas["supply"]])),
        fixed(vector([-w, 0, 0])),
        fixed(vector([w, 0, 0])),
        True,
    )
    field("T", "0 0 0 1", 295.15, zero, fixed(295.15), zero)
    field("p_rgh", "0 2 -2 0", 0, fp, fp, fp)
    field("tracer", "0 0 0 0", 0, zero, fixed(0), zero)
    calc = "calculated; value uniform 0"
    field("alphat", "0 2 -1 0", 0, fixed(0), calc, calc)
    if les:
        field("nut", "0 2 -1 0", 0, fixed(0), calc, calc)
    write(
        case,
        "constant/g",
        "dimensions [0 1 -2 0 0 0 0];\nvalue (0 0 -9.81);",
        "uniformDimensionedVectorField",
    )
    write(
        case,
        "constant/transportProperties",
        f"""
transportModel Newtonian;
nu [0 2 -1 0 0 0 0] {1.51e-5 if les else 0.0012};
beta [0 0 0 -1 0 0 0] {1 / 295.15};
TRef [0 0 0 1 0 0 0] 295.15;
Pr [0 0 0 0 0 0 0] {0.71 if les else 0.8};
Prt [0 0 0 0 0 0 0] 0.85;
""",
    )
    write(
        case,
        "constant/turbulenceProperties",
        """
simulationType LES;
LES
{
 LESModel WALE;
 turbulence on;
 printCoeffs on;
 delta cubeRootVol;
 cubeRootVolCoeffs { deltaCoeff 1; }
}
"""
        if les
        else "simulationType laminar;",
    )
    release = "timeStart 20.001; duration 1;"
    write(
        case,
        "constant/fvOptions",
        "".join(option("body" + str(k), "T", 45 / 1206) for k in range(6))
        + option("puff" + s, "T", 0.001, release)
        + option("puff" + s, "U", "(0 0.000075 0)", release, "vector"),
    )
    write(
        case,
        "system/fvSchemes",
        """
ddtSchemes { default Euler; }
gradSchemes { default Gauss linear; }
divSchemes
{
 default none;
 div(phi,U) Gauss limitedLinearV 1;
 div(phi,T) Gauss limitedLinear 1;
 div(phi,tracer) Gauss vanLeer;
 div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear orthogonal; }
interpolationSchemes { default linear; }
snGradSchemes { default orthogonal; }
fluxRequired { default no; p_rgh; }
""",
    )
    write(
        case,
        "system/fvSolution",
        """
solvers
{
 p_rgh
 {
  solver GAMG;
  tolerance 1e-8;
  relTol 0.025;
  smoother GaussSeidel;
  nCellsInCoarsestLevel 30;
 }
 p_rghFinal { $p_rgh; relTol 0; }
 "(U|T|tracer).*"
 {
  solver smoothSolver;
  smoother symGaussSeidel;
  tolerance 1e-10;
  relTol 0;
 }
}
PIMPLE
{
 nOuterCorrectors 1;
 nCorrectors 2;
 nNonOrthogonalCorrectors 0;
 pRefCell 0;
 pRefValue 0;
}
""",
    )
    pts = "\n".join(vector([x, y - 0.16, z * 0.925]) for x, y, z, _ in people)
    write(
        case,
        "system/controlDict",
        """
application buoyantBoussinesqPimpleFoam;
startFrom startTime;
startTime 0;
stopAt endTime;
endTime 50;
deltaT 0.04;
writeControl timeStep;
writeInterval 125;
writeFormat binary;
writePrecision 10;
writeCompression off;
timeFormat general;
timePrecision 8;
runTimeModifiable false;
functions
{
 dispersion
 {
  type scalarTransport;
  libs ("libsolverFunctionObjects.so");
  field tracer;
  D 0.002;
  nCorr 1;
  fvOptions
  {
"""
        + option("puff" + s, "tracer", 0.0001, release)
        + """
  }
 }
 noses
 {
  type probes;
  libs ("libsampling.so");
  writeControl timeStep;
  writeInterval 5;
  fields (tracer U T);
  probeLocations
  (
"""
        + pts
        + """
  );
 }
 inventory
 {
  type volFieldValue;
  libs ("libfieldFunctionObjects.so");
  regionType all;
  operation volIntegrate;
  fields (tracer);
  writeFields false;
  writeControl timeStep;
  writeInterval 5;
 }
}
""",
    )
    (case / "elevator.foam").touch()


if __name__ == "__main__":
    base = foam / "E"
    air = (
        np.fromfile(ROOT / "runs" / "normal-E" / "air.bin", np.uint8)
        .reshape(50, 33, 40)
        .transpose(2, 1, 0)
        .astype(bool)
    )
    areas = buildmesh(base, air, 0.05)
    for s in ["E", "B", "A", "C", "D", "F", "WALE-E"]:
        folder = foam / s
        if folder != base:
            shutil.copytree(
                base / "constant/polyMesh",
                folder / "constant/polyMesh",
                dirs_exist_ok=True,
            )
        setup(folder, s[-1], areas, s.startswith("WALE"))
