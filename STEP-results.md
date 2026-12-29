# TC-004 · STEP geometry validation

**PASS · 19 of 19 checks passed**

Input · `Ship_Structure.STEP`

SHA-256 · `d7c7c21e128e942569765df89067437ea43704e42aab09b0ad4a770f39917700`

| Check | Expected | Measured | Result |
| --- | ---: | ---: | --- |
| Solid instances | 7 | 7 | PASS |
| Valid positive-volume solids | 7 | 7 | PASS |
| X / Y / Z extents (mm) | 900.00 / 1,500.00 / 250.00 | 900.00 / 1,500.00 / 250.00 | PASS |
| Volume (mm³) | 20,163,015.99 | 20,163,015.99 | PASS |
| Calculated mass (g) | 157,271.52 | 157,271.52 | PASS |
| Sum of component areas (mm²) | 4,359,296.78 | 4,359,296.78 | PASS |
| Centre of mass X / Y / Z (mm) | -505.41 / -522.12 / -19.23 | -505.41 / -522.12 / -19.23 | PASS |
| Stiffener centres X (mm) | 300.00 / 600.00 | 300.00 / 600.00 | PASS |
| Bracket left faces X (mm) | 10.00 / 882.00 | 10.00 / 882.00 | PASS |
| Frame starts Y (mm) | 0.00 / 1,490.00 | 0.00 / 1,490.00 | PASS |
| Frame 1 bore diameters (mm) | 120.00 / 120.00 / 120.00 | 120.00 / 120.00 / 120.00 | PASS |
| Frame 1 bore centres X (mm) | 150.00 / 450.00 / 750.00 | 150.00 / 450.00 / 750.00 | PASS |
| Frame 1 bore centres Z (mm) | 120.00 / 120.00 / 120.00 | 120.00 / 120.00 / 120.00 | PASS |
| Frame 1 axes parallel to Y | 1.000000 / 1.000000 / 1.000000 | 1.000000 / 1.000000 / 1.000000 | PASS |
| Frame 2 bore diameters (mm) | 120.00 / 120.00 / 120.00 | 120.00 / 120.00 / 120.00 | PASS |
| Frame 2 bore centres X (mm) | 150.00 / 450.00 / 750.00 | 150.00 / 450.00 / 750.00 | PASS |
| Frame 2 bore centres Z (mm) | 120.00 / 120.00 / 120.00 | 120.00 / 120.00 / 120.00 | PASS |
| Frame 2 axes parallel to Y | 1.000000 / 1.000000 / 1.000000 | 1.000000 / 1.000000 / 1.000000 | PASS |
| Overlapping pairs out of 21 | 0 | 0 | PASS |

Feature coordinates use the lower corner of the assembly bounding box. The centre of mass uses the original SOLIDWORKS coordinate system.

Mass assumes uniform density of 7,800 kg/m³. Volumes and areas sum the individual solids. Coincident faces do not count as overlaps. See [test method](README.md#step-method) for tolerances.
