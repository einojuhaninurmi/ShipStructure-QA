"""Regression cases for the restored SOLIDWORKS export. Never edit the input file."""

import subprocess
import sys
from pathlib import Path

import pytest
from OCP.gp import gp_Trsf, gp_Vec
from OCP.TopLoc import TopLoc_Location

from validate import DEFAULT_STEP, bounds, interferences, read_step, validate, volume


@pytest.fixture(scope="module")
def panel():
    return read_step(DEFAULT_STEP)


def stiffeners(panel):
    positions = []
    for i, solid in enumerate(panel):
        lo, hi = bounds(solid)
        if tuple(round(b - a) for a, b in zip(lo, hi)) == (8, 1480, 120):
            positions.append((lo[0], i))
    assert len(positions) == 2
    return [i for _, i in sorted(positions)]


def shift_x(solid, dx):
    transform = gp_Trsf()
    transform.SetTranslation(gp_Vec(dx, 0, 0))
    return solid.Moved(TopLoc_Location(transform))


def test_restored_export(panel):
    results = validate(panel)
    assert len(results) == 19
    assert [row.name for row in results if not row.passed] == []


def test_repeated_instances_survive_import(panel):
    # Four part designs are instantiated seven times.
    assert sorted(volume(s) for s in panel) == pytest.approx(
        [90000, 90000, 1420800, 1420800, 1820707.9934123, 1820707.9934123, 13500000],
        abs=0.01,
    )


def test_known_mirrored_overlap_and_recovery(panel):
    left, right = stiffeners(panel)
    moved = panel.copy()
    moved[left] = shift_x(panel[left], 148)
    moved[right] = shift_x(panel[right], -148)
    hits = interferences(moved)
    assert len(hits) == 1
    i, j, common = hits[0]
    assert {i, j} == {left + 1, right + 1}
    assert common == pytest.approx(710400, abs=0.001)
    checks = validate(moved)
    assert any("Overlapping pairs" in c.name and not c.passed for c in checks)
    moved[left] = shift_x(moved[left], -148)
    moved[right] = shift_x(moved[right], 148)
    assert interferences(moved) == []


def test_touching_faces_are_allowed(panel):
    left, right = stiffeners(panel)
    # 300 mm centre spacing reduced to exactly the 8 mm strip thickness.
    pair = [shift_x(panel[left], 146), shift_x(panel[right], -146)]
    assert interferences(pair) == []


def test_symmetric_misplacement_preserves_mass_but_fails_spacing(panel):
    left, right = stiffeners(panel)
    moved = panel.copy()
    moved[left] = shift_x(panel[left], 1)
    moved[right] = shift_x(panel[right], -1)
    failures = [row.name for row in validate(moved) if not row.passed]
    assert failures == ["Stiffener centres X (mm)"]


def test_missing_bracket_fails(panel):
    incomplete = panel.copy()
    bracket = next(i for i, s in enumerate(panel) if volume(s) < 90001)
    incomplete.pop(bracket)
    failures = {row.name for row in validate(incomplete) if not row.passed}
    assert {"Solid instances", "Volume (mm³)", "Calculated mass (g)"} <= failures


def test_invalid_step_is_rejected(tmp_path):
    path = tmp_path / "invalid.step"
    path.write_text("not a STEP document", encoding="ascii")
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("validate.py")), str(path)],
        capture_output=True,
    )
    assert proc.returncode == 2
    assert b"Cannot parse STEP" in proc.stderr
