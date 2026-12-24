from __future__ import annotations

from .geometry import Vec3, cross, dot, subtract_vec
from .mesh import Mesh, VoxelGrid, compact_mesh, project_vertices, signed_volume

TETRAHEDRA = (
    (0, 1, 3, 7),
    (0, 1, 5, 7),
    (0, 2, 3, 7),
    (0, 2, 6, 7),
    (0, 4, 5, 7),
    (0, 4, 6, 7),
)

def orient_triangles(
    vertices: list[Vec3],
    triangles: list[tuple[int, int, int]],
) -> list[tuple[int, int, int]]:
    edge_owners: dict[tuple[int, int], list[tuple[int, int]]] = {}
    adjacency: list[list[tuple[int, bool]]] = [[] for _ in triangles]
    for face_index, triangle in enumerate(triangles):
        for a, b in ((triangle[0], triangle[1]), (triangle[1], triangle[2]), (triangle[2], triangle[0])):
            key = (min(a, b), max(a, b))
            direction = 1 if a < b else -1
            owners = edge_owners.setdefault(key, [])
            for other_index, other_direction in owners:
                same_direction = direction == other_direction
                adjacency[face_index].append((other_index, same_direction))
                adjacency[other_index].append((face_index, same_direction))
            owners.append((face_index, direction))

    flips: list[bool | None] = [None] * len(triangles)
    components: list[list[int]] = []
    for start in range(len(triangles)):
        if flips[start] is not None:
            continue
        flips[start] = False
        stack = [start]
        component = []
        while stack:
            current = stack.pop()
            component.append(current)
            for neighbor, same_direction in adjacency[current]:
                required = flips[current] ^ same_direction
                if flips[neighbor] is None:
                    flips[neighbor] = required
                    stack.append(neighbor)
        components.append(component)

    oriented = [
        (triangle[0], triangle[2], triangle[1]) if flips[index] else triangle
        for index, triangle in enumerate(triangles)
    ]
    for component in components:
        volume = sum(
            dot(vertices[oriented[index][0]], cross(vertices[oriented[index][1]], vertices[oriented[index][2]])) / 6
            for index in component
        )
        if volume < 0:
            for index in component:
                triangle = oriented[index]
                oriented[index] = (triangle[0], triangle[2], triangle[1])
    return oriented


def extract_mesh(grid: VoxelGrid) -> Mesh:
    nx, ny, nz = grid.dimensions
    values = grid.values
    stride_y = nx
    stride_z = nx * ny
    vertices: list[list[float]] = []
    triangles: list[tuple[int, int, int]] = []
    triangle_materials: list[int] = []
    edge_vertices: dict[tuple[int, int], int] = {}

    def grid_point(index: int) -> Vec3:
        x = index % nx
        y = (index // nx) % ny
        z = index // stride_z
        return (
            grid.origin[0] + x * grid.spacing,
            grid.origin[1] + y * grid.spacing,
            grid.origin[2] + z * grid.spacing,
        )

    def edge_vertex(a: int, b: int) -> int:
        key = (min(a, b), max(a, b))
        existing = edge_vertices.get(key)
        if existing is not None:
            return existing
        value_a = values[a]
        value_b = values[b]
        fraction = value_a / (value_a - value_b)
        point_a = grid_point(a)
        point_b = grid_point(b)
        vertices.append(
            [
                point_a[0] + (point_b[0] - point_a[0]) * fraction,
                point_a[1] + (point_b[1] - point_a[1]) * fraction,
                point_a[2] + (point_b[2] - point_a[2]) * fraction,
            ]
        )
        index = len(vertices) - 1
        edge_vertices[key] = index
        return index

    def intersection(tetra_ids: tuple[int, int, int, int], a: int, b: int) -> int:
        return edge_vertex(tetra_ids[a], tetra_ids[b])

    for z in range(nz - 1):
        for y in range(ny - 1):
            grid_index = z * stride_z + y * stride_y
            for x in range(nx - 1):
                cube_ids = (
                    grid_index + x,
                    grid_index + x + 1,
                    grid_index + x + stride_y,
                    grid_index + x + stride_y + 1,
                    grid_index + x + stride_z,
                    grid_index + x + stride_z + 1,
                    grid_index + x + stride_z + stride_y,
                    grid_index + x + stride_z + stride_y + 1,
                )
                cube_values = tuple(values[index] for index in cube_ids)
                mask = 0
                for corner, value in enumerate(cube_values):
                    if value < 0:
                        mask |= 1 << corner
                if mask == 0 or mask == 255:
                    continue
                for tetrahedron in TETRAHEDRA:
                    tetra_ids = tuple(cube_ids[corner] for corner in tetrahedron)
                    inside = [corner for corner in range(4) if values[tetra_ids[corner]] < 0]
                    outside = [corner for corner in range(4) if values[tetra_ids[corner]] >= 0]
                    if not inside or not outside:
                        continue
                    material = grid.materials[tetra_ids[inside[0]]]
                    if len(inside) == 1 or len(inside) == 3:
                        if len(inside) == 1:
                            source = inside[0]
                            targets = outside
                        else:
                            source = outside[0]
                            targets = inside
                        triangle = tuple(intersection(tetra_ids, source, target) for target in targets)
                        triangles.append((triangle[0], triangle[1], triangle[2]))
                        triangle_materials.append(material)
                        continue
                    first_inside, second_inside = inside
                    first_outside, second_outside = outside
                    quad = (
                        intersection(tetra_ids, first_inside, first_outside),
                        intersection(tetra_ids, first_inside, second_outside),
                        intersection(tetra_ids, second_inside, second_outside),
                        intersection(tetra_ids, second_inside, first_outside),
                    )
                    triangles.append((quad[0], quad[1], quad[2]))
                    triangles.append((quad[0], quad[2], quad[3]))
                    triangle_materials.extend((material, material))

    project_vertices(vertices, grid)
    minimum_z = min(vertex[2] for vertex in vertices)
    for vertex in vertices:
        vertex[2] -= minimum_z
        if abs(vertex[2]) < 1e-7:
            vertex[2] = 0.0

    filtered_triangles = []
    filtered_materials = []
    for triangle, material in zip(triangles, triangle_materials):
        a, b, c = (vertices[index] for index in triangle)
        normal = cross(subtract_vec(b, a), subtract_vec(c, a))
        if dot(normal, normal) < 1e-24:
            continue
        filtered_triangles.append(triangle)
        filtered_materials.append(material)
    oriented = orient_triangles(
        [(vertex[0], vertex[1], vertex[2]) for vertex in vertices],
        filtered_triangles,
    )
    return compact_mesh(
        [(vertex[0], vertex[1], vertex[2]) for vertex in vertices],
        oriented,
        filtered_materials,
        grid.material_names,
    )
