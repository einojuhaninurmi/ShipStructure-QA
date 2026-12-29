# ShipStructure QA

[![STEP validation](https://github.com/einojuhaninurmi/ShipStructure-QA/actions/workflows/validate.yml/badge.svg)](https://github.com/einojuhaninurmi/ShipStructure-QA/actions/workflows/validate.yml)

**Can two stiffeners be in the wrong place while the assembly still has the right mass?** Yes. Moving each stiffener 1 mm towards the centre preserves the panel’s mass, volume and centre of mass. A check on the stiffener positions catches the error.

This project pairs manual SOLIDWORKS tests with an independent Python validator for a seven-part steel panel. The validator reads the [STEP AP214 model](STEP/Ship_Structure.STEP) with Open CASCADE. You can run it without SOLIDWORKS.

| Deliberate overlap · 710,400 mm³ | Restored spacing · 0 overlaps |
| :---: | :---: |
| [![SOLIDWORKS highlights the overlap in red](evidence/tc-009-mirrored-overlap.png)](evidence/tc-009-mirrored-overlap.png) | [![SOLIDWORKS reports no interferences after restoration](evidence/tc-009-restored-interference.png)](evidence/tc-009-restored-interference.png) |

**[19 geometry checks](STEP-results.md)** · **[7 regression tests](test_validation.py)** · **[Manual test report](#solidworks-assembly-test-report)**

## What the tests catch

| Change | Expected behaviour | Evidence |
| --- | --- | --- |
| Increase six holes from Ø120 to Ø140 mm | Volume decreases by 245,044.23 mm³ | [SOLIDWORKS measurement](evidence/tc-008-d140-mass-properties.png) |
| Move both stiffeners inward by 148 mm each | One overlap of 4 × 120 × 1,480 mm | [SOLIDWORKS measurement](evidence/tc-009-mirrored-overlap.png) and Python replay |
| Move them inward by 146 mm each | Faces touch with zero shared volume | Python contact test |
| Move them inward by 1 mm each | Only the stiffener position check fails | Python placement test |
| Remove one bracket | Component count, mass and volume checks fail | Python missing-part test |

The Python tests change geometry in memory. The saved STEP file always represents the restored panel.

## Run locally

Use Python 3.13. From the repository root, create a virtual environment and activate it.

```sh
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS or Linux
# source .venv/bin/activate
```

```sh
python -m pip install -r requirements.txt
python validate.py
python -m pytest -q
```

To compare a fresh export with this specific panel, run `python validate.py path/to/panel.step --report result.md`. Exit codes are 0 for pass, 1 for a failed check and 2 for an input or processing error.

[GitHub Actions](.github/workflows/validate.yml) runs the tests, regenerates the validation report and checks it against the committed copy. The STEP file is stored byte for byte so its SHA-256 identifier remains consistent across platforms.

## SOLIDWORKS assembly test report

**Model** · `Ship_Structure.SLDASM` · **Configuration** · Default

The baseline checks and the 140 mm mass and volume check passed. Restoring the 120 mm holes returned the mass and volume to baseline. The restored assembly also passed the interference check. The recorded values come from the SOLIDWORKS screenshots linked below. The reference calculation uses the nominal dimensions of seven components.

| Test | Expected | Observed | Result |
| --- | ---: | ---: | --- |
| TC-003 · [Component interference](evidence/baseline-interference.png) | 0 overlaps | No Interferences | PASS |
| TC-005 · [Assembly volume](evidence/baseline-mass-properties.png) | 20,163,015.99 mm³ | 20,163,015.99 mm³ | PASS |
| TC-005 · [Assembly mass](evidence/baseline-mass-properties.png) | 157,271.52 g | 157,271.52 g | PASS |

### TC-003 · Component interference

Run Interference Detection on the full assembly with **Treat coincidence as interference** cleared. Contact between mating faces is expected. The result shows no reported overlaps. This check alone does not establish that all mates are fully defined or that no gaps exist.

### TC-005 · Volume and mass

Open Mass Properties for the full assembly with hidden bodies and components included. Compare the displayed values with the reference rounded to two decimal places. The mass calculation assumes a uniform density of 7,800 kg/m³. The observed mass is consistent with that assumption. Material assignments were not inspected individually.

| Component | Quantity | Net volume per part in mm³ |
| --- | ---: | --- |
| Base plate | 1 | 1,500 × 900 × 10 |
| Longitudinal stiffener | 2 | 1,480 × 120 × 8 |
| Transverse frame | 2 | (900 × 240 − 3 × π × 60²) × 10 |
| Triangular bracket | 2 | 150 × 150 × 8 ÷ 2 |

### TC-008 · Hole diameter change and restoration

**Status** · PASS. Mass and volume matched both sets of predictions and the restored assembly showed no interference.

Change the hole diameter in the shared transverse frame from 120 to 140 mm, keeping the centres fixed. Rebuild the assembly and compare [the 140 mm Mass Properties readout](evidence/tc-008-d140-mass-properties.png) with the predictions recorded before the test.

| Check | Expected | Observed | Result |
| --- | ---: | ---: | --- |
| 140 mm · Volume | 19,917,971.76 mm³ | 19,917,971.76 mm³ | PASS |
| 140 mm · Mass | 155,360.18 g | 155,360.18 g | PASS |
| 120 mm restored · Volume | 20,163,015.99 mm³ | 20,163,015.99 mm³ | PASS |
| 120 mm restored · Mass | 157,271.52 g | 157,271.52 g | PASS |
| 120 mm restored · [Interference](evidence/tc-008-d120-restored-interference.png) | 0 overlaps | No Interferences | PASS |

Volume decreased by 245,044.23 mm³ and mass by 1,911.34 g. The volume change matches the material removed from six holes through 10 mm plates, calculated as 6 × π × (70² − 60²) × 10. The STEP check below measures each restored bore and its position.

The [restored assembly](evidence/tc-008-d120-restored-mass-properties.png) matched the [baseline](evidence/baseline-mass-properties.png) to the displayed precision. Two additional observations also matched in the default coordinate system. The surface area was 4,359,296.78 mm² and the centre of mass was (−505.41, −522.12, −19.23) mm.

The final check covered the full Ship_Structure assembly with **Treat coincidence as interference** cleared, matching TC-003.

Run `python reference.py` to reproduce the mass and volume predictions. The calculation is independent of SOLIDWORKS and does not read CAD geometry.

### TC-009 · Detect a known overlap between longitudinal stiffeners

**Status** · PASS. SOLIDWORKS detected one 710,400 mm³ overlap and reported no interference after restoration.

The second longitudinal stiffener is mirrored. For a mirror plane at the centre of the 900 mm plate, keep the mirror active and change only the seed position. Record the original driving dimension first. Place the seed centre plane 2 mm from the mirror plane, on its original side. This puts the seed centre 448 mm from its plate edge. If the dimension runs from that edge to the nearest face of the 8 mm stiffener, change it from 296 to 444 mm.

Rebuild and verify that the two stiffeners span 444–452 mm and 448–456 mm measured from the same edge. Their centre planes are 4 mm apart.

The predicted overlap width is 452 − 448 = 4 mm. The expected volume is 4 × 120 × 1,480 = 710,400 mm³.

| Check | Expected | Observed | Result |
| --- | ---: | ---: | --- |
| Interferences with deliberate overlap | 1 | 1 | PASS |
| Interference volume | 710,400 mm³ | 710,400 mm³ | PASS |
| [Interferences after restoration](evidence/tc-009-restored-interference.png) | 0 | No Interferences | PASS |

The [SOLIDWORKS result](evidence/tc-009-mirrored-overlap.png) shows one entry, Interference1, with the overlap highlighted along the centre of the panel. The result tree is collapsed, so the component instance names are not visible. Coincident faces were excluded as in TC-003.

The repeat check covered the full Ship_Structure assembly with **Treat coincidence as interference** cleared. The result returned to the TC-003 baseline. The screenshot shows no overlaps. The exact mate dimension is outside the screenshot.

### TC-004 · STEP export validation

**Status** · PASS. The [AP214 export](STEP/Ship_Structure.STEP) contains seven valid solid instances. The [Python report](STEP-results.md) records the file hash, reference values and measured results. No solid volumes intersected across the 21 pairs.

## STEP method

[The validator](validate.py) reads the geometry through Open CASCADE with the OCP Python bindings. It uses the original SOLIDWORKS orientation and origin. It checks component placement, circular openings, bounding dimensions and mass properties. Cylindrical faces sharing an axis and radius are grouped per frame because the export splits each hole into two faces.

- The volume reference comes from [nominal dimensions](reference.py). The mass uses an assumed density of 7,800 kg/m³. Surface area and centre of mass are compared with the [SOLIDWORKS baseline](evidence/baseline-mass-properties.png).
- The project uses 0.01 mm for linear checks and 0.01 mm³ for volume. Component identification uses bounding dimensions rounded to 0.01 mm. For mass, area and centre coordinates the tolerance is half the last displayed unit (0.005 g, 0.005 mm² and 0.005 mm). Bore axes must be parallel to Y at six decimal places.
- A pair fails if its Boolean intersection exceeds 0.001 mm³. Surface contact is allowed. These thresholds apply to this regression test only.
- TC-009 is replayed in memory by translating the two stiffeners 148 mm each towards the centre and then moving them back. A separate test moves them just 1 mm each. Both changes preserve the total component volume. Only the larger move creates an overlap.

This verifies the selected properties of one model. It does not assess structural strength or certify every feature of arbitrary STEP files.
