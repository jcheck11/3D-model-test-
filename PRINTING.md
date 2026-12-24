# Printing Dharok

## Generated model

The included STL was generated at a 0.8 mm voxel size and is already oriented for printing.

| Measurement | Value |
| --- | ---: |
| Width × depth × height | 162.2236 × 100.3616 × 192.5357 mm |
| Triangles | 974,576 |
| Connected components | 1 |
| Boundary edges | 0 |
| Non-manifold edges | 0 |
| Orientation conflicts | 0 |
| Degenerate triangles | 0 |
| Bed-contact area | 7,586.053 mm² |
| Solid volume | 371,695.7676 mm³ |
| Downward overhang area | 3,683.0609 mm² (5.0578% of surface area) |

See `artifacts/validation.json` for generator-side measurements and `artifacts/stl-validation.json` for an independent read-back check of the exported STL.

## Recommended FDM setup

- Place the circular plinth flat on the build plate. Do not rotate the model onto its side.
- Use a bed at least 180 × 180 mm, or larger if your slicer adds a brim or supports.
- A 0.4 mm nozzle with 0.16–0.20 mm layers preserves the helm, trim, and armor detail.
- Three or four perimeters and 10–20% infill are reasonable starting points. The mass estimate in the JSON is for a completely solid fill, not a particular slicer configuration.
- Expect to add supports beneath the axe head, horns, shoulder spikes, and some armor ledges. Confirm every support location in the sliced-layer preview.
- A brim is optional; the plinth already provides a large first-layer contact area.

The overhang measurement identifies downward-facing triangles steeper than 45 degrees and excludes the bed-contact surface. It is a diagnostic measurement, not a replacement for your slicer's support and layer inspection.

## Designed feature sizes

| Feature | Minimum designed size |
| --- | ---: |
| Horn-tip diameter | 4.2 mm |
| Raised trim diameter | 2.5 mm |
| Axe-shaft diameter | 6.8 mm |
| Axe-blade thickness | 5.6 mm |
| Base thickness | Approximately 8 mm |

The axe shaft is fused to both the gripping hand and the plinth. The figure, armor, horns, weapon, and base form one connected solid; there are no intended loose pieces or enclosed hollow cavities.

Print at 100% when possible. Uniform scaling to 75% may be acceptable on a well-tuned printer, but smaller scales can make the raised trim and horn tips fragile.
