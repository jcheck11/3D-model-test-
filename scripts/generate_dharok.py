from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dharok.character import MATERIALS, build_scene
from dharok.mesh import remove_micro_artifacts, validate_mesh, voxelize, write_binary_stl, write_obj
from dharok.render import render_mesh
from dharok.tetra import extract_mesh


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a printable Dharok the Wretched figurine")
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts"))
    parser.add_argument("--voxel", type=float, default=1.0, help="Voxel size in millimeters")
    parser.add_argument("--preview-size", type=int, default=800)
    parser.add_argument("--skip-preview", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    started = time.monotonic()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    material_names = list(MATERIALS)
    print("Building Dharok scene", flush=True)
    scene = build_scene()
    print(f"Voxelizing at {args.voxel} mm", flush=True)
    grid = voxelize(scene, args.voxel, material_names)
    print(f"Grid: {grid.dimensions}", flush=True)
    print("Extracting and projecting the continuous surface", flush=True)
    mesh = extract_mesh(grid)
    mesh, removed_artifacts = remove_micro_artifacts(mesh)
    print(f"Mesh: {len(mesh.vertices)} vertices, {len(mesh.triangles)} triangles", flush=True)
    validation = validate_mesh(mesh)
    validation.update(
        {
            "model": "Dharok the Wretched",
            "units": "millimeters",
            "voxel_size_mm": args.voxel,
            "micro_artifacts_removed": removed_artifacts,
            "micro_artifact_limit_mm3": 0.05,
            "generator": "scripts/generate_dharok.py",
            "reference": "https://oldschool.runescape.wiki/w/Dharok_the_Wretched%27s_equipment",
            "print_orientation": "Base flat on the build plate; no rotation required",
            "designed_minimums_mm": {
                "horn_tips": 4.2,
                "raised_trim_diameter": 2.5,
                "axe_shaft_diameter": 6.8,
                "axe_blade_thickness": 5.6,
                "base_thickness": 8.0,
            },
            "generation_seconds": round(time.monotonic() - started, 3),
        }
    )
    stl_path = args.output_dir / "dharok.stl"
    obj_path = args.output_dir / "dharok.obj"
    write_binary_stl(stl_path, mesh)
    write_obj(obj_path, mesh, MATERIALS)
    expected_stl_size = 84 + 50 * len(mesh.triangles)
    actual_stl_size = stl_path.stat().st_size
    validation["binary_stl_size_bytes"] = actual_stl_size
    validation["binary_stl_size_valid"] = actual_stl_size == expected_stl_size
    if not args.skip_preview:
        print("Rendering previews", flush=True)
        render_mesh(
            mesh,
            args.output_dir / "dharok-front.png",
            (0, -420, 110),
            (-12, 0, 96),
            args.preview_size,
        )
        render_mesh(
            mesh,
            args.output_dir / "dharok-three-quarter.png",
            (-280, -360, 230),
            (-12, 0, 96),
            args.preview_size,
        )
    validation["generation_seconds"] = round(time.monotonic() - started, 3)
    (args.output_dir / "validation.json").write_text(
        json.dumps(validation, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(validation, indent=2, sort_keys=True), flush=True)
    if not validation["watertight_single_solid"] or not validation["binary_stl_size_valid"]:
        raise SystemExit("Mesh validation failed; inspect validation.json")


if __name__ == "__main__":
    main()
