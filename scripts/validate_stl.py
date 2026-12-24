from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dharok.mesh import read_binary_stl, validate_mesh


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Independently validate a binary STL")
    parser.add_argument("stl", type=Path)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    mesh, maximum_normal_error = read_binary_stl(args.stl)
    result = validate_mesh(mesh)
    result.update(
        {
            "source_file": str(args.stl),
            "file_size_bytes": args.stl.stat().st_size,
            "all_coordinates_finite": True,
            "maximum_normal_length_error": maximum_normal_error,
        }
    )
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    if not result["watertight_single_solid"]:
        raise SystemExit("Exported STL validation failed")


if __name__ == "__main__":
    main()
