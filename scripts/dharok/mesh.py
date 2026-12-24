from __future__ import annotations

import math
import struct
from array import array
from dataclasses import dataclass
from pathlib import Path

from .geometry import Scene, Vec3, cross, dot, normalize, subtract_vec


@dataclass
class VoxelGrid:
    values: array
    materials: array
    dimensions: tuple[int, int, int]
    origin: Vec3
    spacing: float
    material_names: list[str]


@dataclass
class Mesh:
    vertices: list[Vec3]
    triangles: list[tuple[int, int, int]]
    triangle_materials: list[int]
    material_names: list[str]


def voxelize(scene: Scene, spacing: float, material_names: list[str]) -> VoxelGrid:
    if spacing <= 0:
        raise ValueError("Voxel spacing must be positive")
    material_indices = {name: index for index, name in enumerate(material_names)}
    bounds = scene.bounds
    padding = spacing * 4
    origin = (
        math.floor((bounds[0] - padding) / spacing) * spacing,
        math.floor((bounds[1] - padding) / spacing) * spacing,
        math.floor((bounds[2] - padding) / spacing) * spacing,
    )
    dimensions = tuple(
        int(math.ceil((bounds[index + 3] + padding - origin[index]) / spacing)) + 1
        for index in range(3)
    )
    nx, ny, nz = dimensions
    count = nx * ny * nz
    values = array("f", [100.0]) * count
    materials = array("i", [-1]) * count
    stride_y = nx
    stride_z = nx * ny

    for operation in scene.operations:
        primitive = operation.primitive
        primitive_bounds = primitive.bounds
        margin = spacing * 1.5 + operation.smooth
        lower = [
            max(0, int(math.floor((primitive_bounds[index] - margin - origin[index]) / spacing)) - 1)
            for index in range(3)
        ]
        upper = [
            min(
                dimensions[index] - 1,
                int(math.ceil((primitive_bounds[index + 3] + margin - origin[index]) / spacing)) + 1,
            )
            for index in range(3)
        ]
        material_index = material_indices.get(operation.material, -1)
        for iz in range(lower[2], upper[2] + 1):
            z = origin[2] + iz * spacing
            for iy in range(lower[1], upper[1] + 1):
                y = origin[1] + iy * spacing
                index = iz * stride_z + iy * stride_y + lower[0]
                for ix in range(lower[0], upper[0] + 1):
                    x = origin[0] + ix * spacing
                    distance = primitive.distance(x, y, z)
                    previous = values[index]
                    if operation.mode == "subtract":
                        values[index] = max(previous, -distance)
                    else:
                        if operation.smooth > 0:
                            h = max(operation.smooth - abs(previous - distance), 0.0) / operation.smooth
                            value = min(previous, distance) - h * h * operation.smooth * 0.25
                        else:
                            value = min(previous, distance)
                        values[index] = value
                        if distance < previous or value < previous:
                            materials[index] = material_index
                    index += 1
    epsilon = spacing * 0.01
    for index, value in enumerate(values):
        if abs(value) < epsilon * 4:
            hashed = (index * 2654435761 + 1013904223) & 0xFFFFFFFF
            unit = ((hashed >> 8) & 0xFFFF) / 65535.0
            sign = -1.0 if value < 0 else 1.0
            if value == 0:
                x = index % nx
                y = (index // nx) % ny
                neighbors = []
                if x > 0:
                    neighbors.append(index - 1)
                if x + 1 < nx:
                    neighbors.append(index + 1)
                if y > 0:
                    neighbors.append(index - stride_y)
                if y + 1 < ny:
                    neighbors.append(index + stride_y)
                if index >= stride_z:
                    neighbors.append(index - stride_z)
                if index + stride_z < count:
                    neighbors.append(index + stride_z)
                sign = -1.0 if sum(values[neighbor] for neighbor in neighbors) < 0 else 1.0
            values[index] = sign * epsilon * (1.0 + unit)
    return VoxelGrid(values, materials, dimensions, origin, spacing, material_names)


def sample_grid(grid: VoxelGrid, point: Vec3) -> float:
    nx, ny, nz = grid.dimensions
    coordinates = [
        (point[index] - grid.origin[index]) / grid.spacing for index in range(3)
    ]
    lower = [
        max(0, min(size - 2, int(math.floor(value))))
        for value, size in zip(coordinates, grid.dimensions)
    ]
    fraction = [max(0.0, min(1.0, value - base)) for value, base in zip(coordinates, lower)]
    x, y, z = lower
    fx, fy, fz = fraction
    stride_y = nx
    stride_z = nx * ny
    indices = (
        z * stride_z + y * stride_y + x,
        z * stride_z + y * stride_y + x + 1,
        z * stride_z + (y + 1) * stride_y + x,
        z * stride_z + (y + 1) * stride_y + x + 1,
        (z + 1) * stride_z + y * stride_y + x,
        (z + 1) * stride_z + y * stride_y + x + 1,
        (z + 1) * stride_z + (y + 1) * stride_y + x,
        (z + 1) * stride_z + (y + 1) * stride_y + x + 1,
    )
    values = grid.values
    c00 = values[indices[0]] * (1 - fx) + values[indices[1]] * fx
    c10 = values[indices[2]] * (1 - fx) + values[indices[3]] * fx
    c01 = values[indices[4]] * (1 - fx) + values[indices[5]] * fx
    c11 = values[indices[6]] * (1 - fx) + values[indices[7]] * fx
    c0 = c00 * (1 - fy) + c10 * fy
    c1 = c01 * (1 - fy) + c11 * fy
    return c0 * (1 - fz) + c1 * fz


def gradient_at(grid: VoxelGrid, point: Vec3) -> Vec3:
    nx, ny, nz = grid.dimensions
    coordinates = [int(round((point[index] - grid.origin[index]) / grid.spacing)) for index in range(3)]
    x = max(1, min(nx - 2, coordinates[0]))
    y = max(1, min(ny - 2, coordinates[1]))
    z = max(1, min(nz - 2, coordinates[2]))
    stride_y = nx
    stride_z = nx * ny
    index = z * stride_z + y * stride_y + x
    values = grid.values
    scale = 0.5 / grid.spacing
    return (
        (values[index + 1] - values[index - 1]) * scale,
        (values[index + stride_y] - values[index - stride_y]) * scale,
        (values[index + stride_z] - values[index - stride_z]) * scale,
    )


def project_vertices(vertices: list[list[float]], grid: VoxelGrid) -> None:
    for vertex in vertices:
        point = (vertex[0], vertex[1], vertex[2])
        distance = sample_grid(grid, point)
        gradient = gradient_at(grid, point)
        magnitude_squared = dot(gradient, gradient)
        if magnitude_squared < 1e-12:
            continue
        step = max(-grid.spacing, min(grid.spacing, distance / magnitude_squared))
        vertex[0] -= gradient[0] * step
        vertex[1] -= gradient[1] * step
        vertex[2] -= gradient[2] * step


def compact_mesh(
    vertices: list[Vec3],
    triangles: list[tuple[int, int, int]],
    triangle_materials: list[int],
    material_names: list[str],
) -> Mesh:
    used = sorted({index for triangle in triangles for index in triangle})
    mapping = {old: new for new, old in enumerate(used)}
    compact_vertices = [vertices[index] for index in used]
    compact_triangles = [tuple(mapping[index] for index in triangle) for triangle in triangles]
    return Mesh(compact_vertices, compact_triangles, triangle_materials, material_names)


def remove_micro_artifacts(
    mesh: Mesh,
    max_volume_mm3: float = 0.05,
    max_diagonal_mm: float = 2.0,
) -> tuple[Mesh, int]:
    parent = list(range(len(mesh.vertices)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(a: int, b: int) -> None:
        root_a = find(a)
        root_b = find(b)
        if root_a != root_b:
            parent[root_b] = root_a

    for triangle in mesh.triangles:
        union(triangle[0], triangle[1])
        union(triangle[1], triangle[2])
    components: dict[int, list[int]] = {}
    for face_index, triangle in enumerate(mesh.triangles):
        root = find(triangle[0])
        components.setdefault(root, []).append(face_index)
    removed_faces: set[int] = set()
    removed_components = 0
    for face_indices in components.values():
        vertex_indices = {index for face_index in face_indices for index in mesh.triangles[face_index]}
        points = [mesh.vertices[index] for index in vertex_indices]
        bounds = [
            (min(point[axis] for point in points), max(point[axis] for point in points))
            for axis in range(3)
        ]
        diagonal = math.sqrt(sum((high - low) ** 2 for low, high in bounds))
        volume = abs(
            sum(
                dot(
                    mesh.vertices[mesh.triangles[face_index][0]],
                    cross(
                        mesh.vertices[mesh.triangles[face_index][1]],
                        mesh.vertices[mesh.triangles[face_index][2]],
                    ),
                )
                / 6
                for face_index in face_indices
            )
        )
        if volume <= max_volume_mm3 and diagonal <= max_diagonal_mm:
            removed_faces.update(face_indices)
            removed_components += 1
    if not removed_faces:
        return mesh, 0
    triangles = [
        triangle for index, triangle in enumerate(mesh.triangles) if index not in removed_faces
    ]
    materials = [
        material
        for index, material in enumerate(mesh.triangle_materials)
        if index not in removed_faces
    ]
    return compact_mesh(mesh.vertices, triangles, materials, mesh.material_names), removed_components


def signed_volume(vertices: list[Vec3], triangles: list[tuple[int, int, int]]) -> float:
    volume = 0.0
    for a, b, c in triangles:
        volume += dot(vertices[a], cross(vertices[b], vertices[c])) / 6.0
    return volume


def triangle_normal(vertices: list[Vec3], triangle: tuple[int, int, int]) -> Vec3:
    a, b, c = (vertices[index] for index in triangle)
    return cross(subtract_vec(b, a), subtract_vec(c, a))


def validate_mesh(mesh: Mesh) -> dict[str, float | int | bool | list[float]]:
    edge_stats: dict[tuple[int, int], list[int]] = {}
    parent = list(range(len(mesh.vertices)))
    sizes = [1] * len(mesh.vertices)

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(a: int, b: int) -> None:
        root_a = find(a)
        root_b = find(b)
        if root_a == root_b:
            return
        if sizes[root_a] < sizes[root_b]:
            root_a, root_b = root_b, root_a
        parent[root_b] = root_a
        sizes[root_a] += sizes[root_b]

    area = 0.0
    overhang_area = 0.0
    bed_area = 0.0
    degenerate = 0
    minimum_z = min(vertex[2] for vertex in mesh.vertices)
    for triangle in mesh.triangles:
        normal = triangle_normal(mesh.vertices, triangle)
        double_area = math.sqrt(dot(normal, normal))
        if double_area < 1e-10:
            degenerate += 1
            continue
        triangle_area = double_area / 2
        area += triangle_area
        unit_normal = (normal[0] / double_area, normal[1] / double_area, normal[2] / double_area)
        centroid_z = sum(mesh.vertices[index][2] for index in triangle) / 3
        if unit_normal[2] < -0.7071 and centroid_z > minimum_z + 0.2:
            overhang_area += triangle_area
        if all(abs(mesh.vertices[index][2] - minimum_z) < 1e-4 for index in triangle):
            bed_area += triangle_area
        for a, b in ((triangle[0], triangle[1]), (triangle[1], triangle[2]), (triangle[2], triangle[0])):
            key = (min(a, b), max(a, b))
            stats = edge_stats.setdefault(key, [0, 0])
            stats[0] += 1
            stats[1] += 1 if a < b else -1
            union(a, b)

    used_vertices = {index for triangle in mesh.triangles for index in triangle}
    components = len({find(index) for index in used_vertices})
    boundary_edges = sum(1 for stats in edge_stats.values() if stats[0] == 1)
    non_manifold_edges = sum(1 for stats in edge_stats.values() if stats[0] > 2)
    orientation_conflicts = sum(1 for stats in edge_stats.values() if stats[0] == 2 and stats[1] != 0)
    volume = signed_volume(mesh.vertices, mesh.triangles)
    bounds = (
        min(vertex[0] for vertex in mesh.vertices),
        min(vertex[1] for vertex in mesh.vertices),
        min(vertex[2] for vertex in mesh.vertices),
        max(vertex[0] for vertex in mesh.vertices),
        max(vertex[1] for vertex in mesh.vertices),
        max(vertex[2] for vertex in mesh.vertices),
    )
    watertight = (
        boundary_edges == 0
        and non_manifold_edges == 0
        and orientation_conflicts == 0
        and components == 1
        and degenerate == 0
        and volume > 0
    )
    return {
        "watertight_single_solid": watertight,
        "vertices": len(mesh.vertices),
        "triangles": len(mesh.triangles),
        "connected_components": components,
        "boundary_edges": boundary_edges,
        "non_manifold_edges": non_manifold_edges,
        "orientation_conflicts": orientation_conflicts,
        "degenerate_triangles": degenerate,
        "bounds_mm": [round(value, 4) for value in bounds],
        "dimensions_mm": [round(bounds[index + 3] - bounds[index], 4) for index in range(3)],
        "surface_area_mm2": round(area, 4),
        "volume_mm3": round(volume, 4),
        "estimated_mass_g_at_1_24_g_cm3": round(volume * 1.24 / 1000, 3),
        "bed_contact_area_mm2": round(bed_area, 4),
        "downward_overhang_area_mm2": round(overhang_area, 4),
        "downward_overhang_area_percent": round(100 * overhang_area / area, 4) if area else 0.0,
    }


def write_binary_stl(path: Path, mesh: Mesh) -> None:
    with path.open("wb") as handle:
        header = b"Dharok the Wretched - procedural fan art - units: mm"
        handle.write(header.ljust(80, b" ")[:80])
        handle.write(struct.pack("<I", len(mesh.triangles)))
        for triangle in mesh.triangles:
            normal = normalize(triangle_normal(mesh.vertices, triangle))
            coordinates = normal + mesh.vertices[triangle[0]] + mesh.vertices[triangle[1]] + mesh.vertices[triangle[2]]
            handle.write(struct.pack("<12fH", *coordinates, 0))


def read_binary_stl(path: Path) -> tuple[Mesh, float]:
    data = path.read_bytes()
    if len(data) < 84:
        raise ValueError("Binary STL is shorter than its header")
    triangle_count = struct.unpack_from("<I", data, 80)[0]
    expected_size = 84 + triangle_count * 50
    if len(data) != expected_size:
        raise ValueError(f"Binary STL size is {len(data)}, expected {expected_size}")
    vertices: list[Vec3] = []
    triangles: list[tuple[int, int, int]] = []
    vertex_indices: dict[Vec3, int] = {}
    maximum_normal_error = 0.0
    offset = 84
    for _ in range(triangle_count):
        record = struct.unpack_from("<12fH", data, offset)
        offset += 50
        if not all(math.isfinite(value) for value in record[:12]):
            raise ValueError("Binary STL contains a non-finite coordinate or normal")
        normal = record[:3]
        normal_length = math.sqrt(sum(value * value for value in normal))
        maximum_normal_error = max(maximum_normal_error, abs(normal_length - 1.0))
        coordinates = record[3:12]
        triangle = []
        for start in (0, 3, 6):
            vertex = coordinates[start : start + 3]
            index = vertex_indices.get(vertex, -1)
            if index < 0:
                index = len(vertices)
                vertices.append(vertex)
                vertex_indices[vertex] = index
            triangle.append(index)
        triangles.append((triangle[0], triangle[1], triangle[2]))
    mesh = Mesh(vertices, triangles, [0] * len(triangles), ["stone"])
    return mesh, maximum_normal_error


def write_obj(
    path: Path,
    mesh: Mesh,
    material_colors: dict[str, tuple[float, float, float]] | None = None,
) -> None:
    material_path = path.with_suffix(".mtl")
    colors = material_colors or {}
    with material_path.open("w", encoding="utf-8") as handle:
        for name in mesh.material_names:
            handle.write(f"newmtl {name}\n")
            if name in colors:
                red, green, blue = colors[name]
                handle.write(f"Kd {red:.6f} {green:.6f} {blue:.6f}\n")
                handle.write("Ka 0.000000 0.000000 0.000000\n")
                handle.write("Ks 0.180000 0.180000 0.180000\n")
                handle.write("illum 2\n")
    with path.open("w", encoding="utf-8") as handle:
        handle.write("mtllib " + material_path.name + "\n")
        for vertex in mesh.vertices:
            handle.write(f"v {vertex[0]:.6f} {vertex[1]:.6f} {vertex[2]:.6f}\n")
        for material_index, name in enumerate(mesh.material_names):
            handle.write(f"usemtl {name}\n")
            for triangle, triangle_material in zip(mesh.triangles, mesh.triangle_materials):
                if triangle_material != material_index:
                    continue
                handle.write(
                    f"f {triangle[0] + 1} {triangle[1] + 1} {triangle[2] + 1}\n"
                )
