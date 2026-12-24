from __future__ import annotations

import math
import struct
import zlib
from array import array
from pathlib import Path

from .character import MATERIALS
from .geometry import Vec3, cross, dot, normalize, subtract_vec
from .mesh import Mesh, triangle_normal


def png_chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def write_png(path: Path, width: int, height: int, pixels: bytearray) -> None:
    raw = bytearray()
    stride = width * 3
    for row in range(height):
        raw.append(0)
        raw.extend(pixels[row * stride : (row + 1) * stride])
    data = b"\x89PNG\r\n\x1a\n"
    data += png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    data += png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    data += png_chunk(b"IEND", b"")
    path.write_bytes(data)


def render_mesh(mesh: Mesh, path: Path, camera: Vec3, target: Vec3, size: int = 800) -> None:
    forward = normalize(subtract_vec(target, camera))
    right = normalize(cross(forward, (0.0, 0.0, 1.0)))
    up = normalize(cross(right, forward))
    light = normalize(
        (
            -forward[0] * 0.85 + up[0] * 0.55 - right[0] * 0.35,
            -forward[1] * 0.85 + up[1] * 0.55 - right[1] * 0.35,
            -forward[2] * 0.85 + up[2] * 0.55 - right[2] * 0.35,
        )
    )
    projected = []
    horizontal = []
    vertical = []
    for vertex in mesh.vertices:
        u = dot(vertex, right)
        v = dot(vertex, up)
        depth = dot(vertex, forward)
        horizontal.append(u)
        vertical.append(v)
        projected.append((u, v, depth))
    minimum_u = min(horizontal)
    maximum_u = max(horizontal)
    minimum_v = min(vertical)
    maximum_v = max(vertical)
    margin = size * 0.07
    scale = min(
        (size - 2 * margin) / max(maximum_u - minimum_u, 1e-6),
        (size - 2 * margin) / max(maximum_v - minimum_v, 1e-6),
    )
    center_u = (minimum_u + maximum_u) / 2
    center_v = (minimum_v + maximum_v) / 2
    screen = [
        (
            size / 2 + (u - center_u) * scale,
            size / 2 - (v - center_v) * scale,
            depth,
        )
        for u, v, depth in projected
    ]
    pixels = bytearray(size * size * 3)
    for y in range(size):
        shade = int(246 - 10 * y / size)
        for x in range(size):
            index = (y * size + x) * 3
            pixels[index] = shade
            pixels[index + 1] = min(255, shade + 2)
            pixels[index + 2] = min(255, shade + 4)
    depth_buffer = array("f", [float("inf")]) * (size * size)

    for triangle, material_index in zip(mesh.triangles, mesh.triangle_materials):
        normal = triangle_normal(mesh.vertices, triangle)
        magnitude = math.sqrt(dot(normal, normal))
        if magnitude < 1e-12:
            continue
        unit_normal = (normal[0] / magnitude, normal[1] / magnitude, normal[2] / magnitude)
        if dot(unit_normal, forward) >= -1e-6:
            continue
        a, b, c = (screen[index] for index in triangle)
        minimum_x = max(0, int(math.floor(min(a[0], b[0], c[0]))))
        maximum_x = min(size - 1, int(math.ceil(max(a[0], b[0], c[0]))))
        minimum_y = max(0, int(math.floor(min(a[1], b[1], c[1]))))
        maximum_y = min(size - 1, int(math.ceil(max(a[1], b[1], c[1]))))
        if minimum_x > maximum_x or minimum_y > maximum_y:
            continue
        denominator = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(denominator) < 1e-10:
            continue
        material_name = mesh.material_names[material_index] if 0 <= material_index < len(mesh.material_names) else "stone"
        base_color = MATERIALS.get(material_name, (0.4, 0.4, 0.4))
        diffuse = max(0.0, dot(unit_normal, light))
        intensity = min(1.18, 0.30 + 0.78 * diffuse)
        if material_name in ("steel", "trim"):
            intensity += 0.08 * diffuse
        color = tuple(max(0, min(255, int(255 * channel * intensity))) for channel in base_color)
        for y in range(minimum_y, maximum_y + 1):
            py = y + 0.5
            for x in range(minimum_x, maximum_x + 1):
                px = x + 0.5
                weight_a = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) / denominator
                weight_b = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) / denominator
                weight_c = 1.0 - weight_a - weight_b
                if weight_a < 0 or weight_b < 0 or weight_c < 0:
                    continue
                depth = weight_a * a[2] + weight_b * b[2] + weight_c * c[2]
                buffer_index = y * size + x
                if depth >= depth_buffer[buffer_index]:
                    continue
                depth_buffer[buffer_index] = depth
                pixel_index = buffer_index * 3
                pixels[pixel_index] = color[0]
                pixels[pixel_index + 1] = color[1]
                pixels[pixel_index + 2] = color[2]
    write_png(path, size, size, pixels)
