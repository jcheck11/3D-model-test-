# Dharok the Wretched — printable 3D model

A detailed, procedural fan-art figurine of Dharok the Wretched from RuneScape. The model is designed as one fused, watertight solid for FDM printing rather than as a collection of intersecting primitive shells.

## Character details

- Four curved helm horns and a recessed narrow eye slit
- Layered dark plate armor with raised gold-colored trim and rivets
- Oversized spiked pauldrons and bare, articulated forearms
- Armored tassets, large knee plates, ridged greaves, and heavy boots
- A double-bladed greataxe with raised edge trim and a reinforced grip
- A circular rune-decorated plinth that supports the figure and axe

The OBJ and MTL files include reference colors. The STL is intentionally single-material for printing.

## Files

Running the generator creates:

- `artifacts/dharok.stl` — binary STL in millimeters
- `artifacts/dharok.obj` and `artifacts/dharok.mtl` — colored reference mesh
- `artifacts/dharok-front.png` and `artifacts/dharok-three-quarter.png` — rendered previews
- `artifacts/validation.json` — topology, dimensions, mass estimate, bed contact, and overhang measurements
- `artifacts/stl-validation.json` — independent exported-STL read-back validation

## Included generation

- [Printable binary STL](artifacts/dharok.stl)
- [Colored OBJ](artifacts/dharok.obj) and [materials](artifacts/dharok.mtl)
- [Front preview](artifacts/dharok-front.png) and [three-quarter preview](artifacts/dharok-three-quarter.png)
- [Printing guide](PRINTING.md) and [exported-STL validation](artifacts/stl-validation.json)

The included mesh measures 162.2236 × 100.3616 × 192.5357 mm and contains 974,576 triangles in one watertight, correctly oriented component.

## Regenerate

Python 3.10 or newer is required. There are no third-party dependencies.

```bash
python3 scripts/generate_dharok.py --output-dir artifacts --voxel 0.8 --preview-size 900
```

The voxel size is in millimeters. Smaller values preserve more detail but increase generation time and file size. The generator exits with an error if the resulting mesh is not one oriented, watertight component or if the binary STL structure is invalid.

Run the unit tests with:

```bash
python3 -m unittest discover -s tests -v
python3 scripts/validate_stl.py artifacts/dharok.stl --output artifacts/stl-validation.json
```

## Printing

1. Import `artifacts/dharok.stl` and confirm that your slicer interprets the units as millimeters.
2. Place the circular base flat on the build plate; no rotation is needed.
3. Use a 0.4 mm or smaller nozzle and 0.16–0.20 mm layers for the helm and armor detail.
4. Enable supports where your slicer indicates them, particularly beneath the axe head, horns, and shoulder spikes. The axe shaft is fused to the grip and plinth to avoid a loose or fragile connection.
5. Inspect the sliced layers before printing. Uniformly scaling below 75% can make the raised trim and horn tips too fragile.

The mesh is solid and has no intended enclosed hollow cavities. Infill and perimeter settings remain slicer choices. Automated topology checks do not replace reviewing supports, clearances, and the first layers in your slicer. See [PRINTING.md](PRINTING.md) for the included model's measurements and recommended settings.

## Reference and attribution

Character reference: [Dharok the Wretched's equipment — OSRS Wiki](https://oldschool.runescape.wiki/w/Dharok_the_Wretched%27s_equipment).

This is unofficial fan art. RuneScape and related marks belong to their respective owner; this project is not affiliated with or endorsed by Jagex.
