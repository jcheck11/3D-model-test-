from __future__ import annotations

import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from dharok.geometry import Capsule, Ellipsoid, ExtrudedPolygon, Scene
from dharok.mesh import Mesh, read_binary_stl, remove_micro_artifacts, validate_mesh, voxelize, write_binary_stl
from dharok.tetra import extract_mesh


class GeometryTests(unittest.TestCase):
    def test_capsule_distance(self) -> None:
        capsule = Capsule((0, 0, 0), (0, 0, 10), 2)
        self.assertAlmostEqual(capsule.distance(0, 0, 5), -2)
        self.assertAlmostEqual(capsule.distance(3, 0, 5), 1)
        self.assertAlmostEqual(capsule.distance(0, 0, 12), 0)

    def test_extruded_polygon_distance(self) -> None:
        polygon = ExtrudedPolygon([(-2, -2), (2, -2), (2, 2), (-2, 2)], 2)
        self.assertAlmostEqual(polygon.distance(0, 0, 0), -1)
        self.assertAlmostEqual(polygon.distance(3, 0, 0), 1)
        self.assertAlmostEqual(polygon.distance(0, 2, 0), 1)


class MeshTests(unittest.TestCase):
    def make_sphere(self) -> Mesh:
        scene = Scene()
        scene.add(Ellipsoid((0, 0, 0), (5, 5, 5)), "stone")
        grid = voxelize(scene, 0.8, ["stone"])
        mesh, removed = remove_micro_artifacts(extract_mesh(grid))
        self.assertEqual(removed, 0)
        return mesh

    def test_sphere_is_one_watertight_solid(self) -> None:
        mesh = self.make_sphere()
        result = validate_mesh(mesh)
        self.assertTrue(result["watertight_single_solid"], result)
        self.assertEqual(result["connected_components"], 1)
        self.assertEqual(result["boundary_edges"], 0)
        self.assertEqual(result["orientation_conflicts"], 0)
        self.assertGreater(result["volume_mm3"], 500)

    def test_binary_stl_has_expected_structure(self) -> None:
        mesh = self.make_sphere()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sphere.stl"
            write_binary_stl(path, mesh)
            data = path.read_bytes()
            self.assertEqual(len(data), 84 + 50 * len(mesh.triangles))
            self.assertEqual(struct.unpack("<I", data[80:84])[0], len(mesh.triangles))
            exported, maximum_normal_error = read_binary_stl(path)
            self.assertLess(maximum_normal_error, 1e-6)
            self.assertTrue(validate_mesh(exported)["watertight_single_solid"])

    def test_micro_artifact_cleanup_preserves_large_component(self) -> None:
        vertices = [
            (0, 0, 0),
            (10, 0, 0),
            (0, 10, 0),
            (0, 0, 10),
            (20, 0, 0),
            (20.1, 0, 0),
            (20, 0.1, 0),
            (20, 0, 0.1),
        ]
        triangles = [
            (0, 2, 1),
            (0, 1, 3),
            (1, 2, 3),
            (2, 0, 3),
            (4, 6, 5),
            (4, 5, 7),
            (5, 6, 7),
            (6, 4, 7),
        ]
        mesh = Mesh(vertices, triangles, [0] * len(triangles), ["stone"])
        cleaned, removed = remove_micro_artifacts(mesh)
        self.assertEqual(removed, 1)
        self.assertEqual(len(cleaned.vertices), 4)
        self.assertEqual(len(cleaned.triangles), 4)


if __name__ == "__main__":
    unittest.main()
