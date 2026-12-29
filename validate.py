"""Validate the restored Ship_Structure STEP assembly in its original XYZ frame."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import sys

from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

from reference import volume_mm3

DEFAULT_STEP = Path(__file__).parent / "STEP" / "Ship_Structure.STEP"
DENSITY_G_MM3 = 7800 / 1_000_000
LENGTH_TOL = 0.01  # mm
OVERLAP_TOL = 0.001  # mm³, ignore floating-point noise at touching faces


def children(shape, kind):
    explorer = TopExp_Explorer(shape, kind)
    while explorer.More():
        yield explorer.Current()
        explorer.Next()


def read_step(path):
    if not path.is_file():
        raise ValueError(f"File not found: {path}")
    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone:
        raise ValueError("Cannot parse STEP file")
    roots = reader.NbRootsForTransfer()
    if not roots or reader.TransferRoots() != roots:
        raise ValueError("Incomplete STEP transfer")
    shape = reader.OneShape()
    if shape.IsNull() or not BRepCheck_Analyzer(shape).IsValid():
        raise ValueError("Invalid STEP assembly")
    solids = list(children(shape, TopAbs_SOLID))
    if not solids:
        raise ValueError("STEP file contains no solids")
    return solids


def bounds(shape):
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, False, False)
    return box.CornerMin().Coord(), box.CornerMax().Coord()


def volume(shape):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props, True)
    return props.Mass()


def interferences(solids):
    """Return one-based occurrence indices and common volume, excluding contact."""
    hits = []
    for (i, a), (j, b) in combinations(enumerate(solids, 1), 2):
        op = BRepAlgoAPI_Common(a, b)
        if not op.IsDone() or op.Shape().IsNull():
            raise ValueError(f"Intersection failed for solids {i} and {j}")
        common = volume(op.Shape())
        if common > OVERLAP_TOL:
            hits.append((i, j, common))
    return hits


def frame_bores(solid, origin):
    # AP214 can split a single bore into multiple cylindrical faces.
    # Group by axis and radius within each frame, never across occurrences.
    rows = set()
    for face in children(solid, TopAbs_FACE):
        surface = BRepAdaptor_Surface(TopoDS.Face(face))
        if surface.GetType() != GeomAbs_Cylinder:
            continue
        cylinder = surface.Cylinder()
        x, _, z = cylinder.Location().Coord()
        axis_y = abs(cylinder.Axis().Direction().Y())
        rows.add(tuple(round(v, 6) for v in
                       (x - origin[0], z - origin[2], 2 * cylinder.Radius(), axis_y)))
    return sorted(rows)


@dataclass(frozen=True)
class Check:
    name: str
    expected: str
    actual: str
    passed: bool


def validate(solids):
    if not solids:
        raise ValueError("No solids to check")
    checks = []

    def compare(name, expected, actual, tol=0, decimals=2):
        passed = len(expected) == len(actual) and all(
            abs(a - b) <= tol for a, b in zip(expected, actual)
        )

        def fmt(values):
            return " / ".join(f"{n:,.{decimals}f}" for n in values) or "None"

        checks.append(Check(name, fmt(expected), fmt(actual), passed))

    boxes = [bounds(s) for s in solids]
    origin = tuple(map(min, zip(*(low for low, _ in boxes))))
    upper = tuple(map(max, zip(*(high for _, high in boxes))))
    size = tuple(b - a for a, b in zip(origin, upper))
    props = GProp_GProps()
    area = GProp_GProps()
    valid = 0
    for solid in solids:
        part = GProp_GProps()
        BRepGProp.VolumeProperties_s(solid, part, True)
        if part.Mass() > 0 and BRepCheck_Analyzer(solid).IsValid():
            valid += 1
        props.Add(part)
        surface = GProp_GProps()
        BRepGProp.SurfaceProperties_s(solid, surface)
        area.Add(surface)

    compare("Solid instances", [7], [len(solids)], decimals=0)
    compare("Valid positive-volume solids", [len(solids)], [valid], decimals=0)
    compare("X / Y / Z extents (mm)", [900, 1500, 250], size, LENGTH_TOL)
    compare("Volume (mm³)", [volume_mm3(120)], [props.Mass()], 0.01)
    compare("Calculated mass (g)", [157271.52], [props.Mass() * DENSITY_G_MM3], 0.005)
    compare("Sum of component areas (mm²)", [4359296.78], [area.Mass()], 0.005)
    compare("Centre of mass X / Y / Z (mm)", [-505.41, -522.12, -19.23],
            props.CentreOfMass().Coord(), 0.005)

    # Locate parts by their dimensions, independent of STEP traversal order.
    stiffeners, brackets, frames = [], [], []
    for solid, (low, high) in zip(solids, boxes):
        dims = tuple(round(b - a, 2) for a, b in zip(low, high))
        if dims == (8, 1480, 120):
            stiffeners.append((low[0] + high[0]) / 2 - origin[0])
        elif dims == (8, 150, 150):
            brackets.append(low[0] - origin[0])
        elif dims == (900, 10, 240):
            frames.append((low[1] - origin[1], solid))

    compare("Stiffener centres X (mm)", [300, 600], sorted(stiffeners), LENGTH_TOL)
    compare("Bracket left faces X (mm)", [10, 882], sorted(brackets), LENGTH_TOL)
    compare("Frame starts Y (mm)", [0, 1490], sorted(y for y, _ in frames), LENGTH_TOL)
    for i, (_, frame) in enumerate(sorted(frames, key=lambda pair: pair[0]), 1):
        bores = frame_bores(frame, origin)
        compare(f"Frame {i} bore diameters (mm)", [120] * 3, [b[2] for b in bores], LENGTH_TOL)
        compare(f"Frame {i} bore centres X (mm)", [150, 450, 750], [b[0] for b in bores], LENGTH_TOL)
        compare(f"Frame {i} bore centres Z (mm)", [120] * 3, [b[1] for b in bores], LENGTH_TOL)
        compare(f"Frame {i} axes parallel to Y", [1] * 3, [b[3] for b in bores], decimals=6)

    hits = interferences(solids)
    pairs = len(solids) * (len(solids) - 1) // 2
    compare(f"Overlapping pairs out of {pairs}", [0], [len(hits)], decimals=0)
    for i, j, amount in hits:
        compare(f"Overlap {i}–{j} (mm³)", [0], [amount], OVERLAP_TOL, 6)
    return checks


def report(path, checks):
    count = sum(c.passed for c in checks)
    lines = [
        "# TC-004 · STEP geometry validation", "",
        f"**{'PASS' if count == len(checks) else 'FAIL'} · {count} of {len(checks)} checks passed**",
        "", f"Input · `{path.name}`", "",
        f"SHA-256 · `{sha256(path.read_bytes()).hexdigest()}`", "",
        "| Check | Expected | Measured | Result |", "| --- | ---: | ---: | --- |",
    ]
    for c in checks:
        lines.append(f"| {c.name} | {c.expected} | {c.actual} | {'PASS' if c.passed else 'FAIL'} |")
    lines += ["", "Feature coordinates use the lower corner of the assembly bounding box. "
              "The centre of mass uses the original SOLIDWORKS coordinate system.",
              "", "Mass assumes uniform density of 7,800 kg/m³. Volumes and areas sum the individual solids. "
              "Coincident faces do not count as overlaps. See [test method](README.md#step-method) for tolerances."]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", nargs="?", type=Path, default=DEFAULT_STEP)
    parser.add_argument("--report", type=Path, help="Write a Markdown report")
    args = parser.parse_args()
    try:
        if args.report and args.report.suffix.lower() != ".md":
            parser.error("Choose a .md output path")
        checks = validate(read_step(args.step))
        result = report(args.step, checks)
        if args.report:
            args.report.write_text(result, encoding="utf-8")
        print(result)
        return 0 if all(c.passed for c in checks) else 1
    except (ValueError, OSError, RuntimeError) as error:
        print(f"Validation error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
