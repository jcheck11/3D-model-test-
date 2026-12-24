from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Sequence

Vec3 = tuple[float, float, float]
Bounds = tuple[float, float, float, float, float, float]


def dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def subtract_vec(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def length(v: Vec3) -> float:
    return math.sqrt(dot(v, v))


def normalize(v: Vec3) -> Vec3:
    magnitude = length(v)
    if magnitude == 0:
        return (0.0, 0.0, 0.0)
    return (v[0] / magnitude, v[1] / magnitude, v[2] / magnitude)


def merge_bounds(a: Bounds, b: Bounds) -> Bounds:
    return (
        min(a[0], b[0]),
        min(a[1], b[1]),
        min(a[2], b[2]),
        max(a[3], b[3]),
        max(a[4], b[4]),
        max(a[5], b[5]),
    )


@dataclass(frozen=True)
class Frame:
    origin: Vec3 = (0.0, 0.0, 0.0)
    rotation: tuple[Vec3, Vec3, Vec3] = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

    @classmethod
    def from_euler(cls, origin: Vec3, rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> Frame:
        cx, sx = math.cos(rx), math.sin(rx)
        cy, sy = math.cos(ry), math.sin(ry)
        cz, sz = math.cos(rz), math.sin(rz)
        rotation = (
            (cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx),
            (sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx),
            (-sy, cy * sx, cy * cx),
        )
        return cls(origin, rotation)

    def to_local(self, point: Vec3) -> Vec3:
        delta = subtract_vec(point, self.origin)
        r = self.rotation
        return (
            r[0][0] * delta[0] + r[1][0] * delta[1] + r[2][0] * delta[2],
            r[0][1] * delta[0] + r[1][1] * delta[1] + r[2][1] * delta[2],
            r[0][2] * delta[0] + r[1][2] * delta[1] + r[2][2] * delta[2],
        )

    def to_world(self, point: Vec3) -> Vec3:
        r = self.rotation
        return (
            self.origin[0] + r[0][0] * point[0] + r[0][1] * point[1] + r[0][2] * point[2],
            self.origin[1] + r[1][0] * point[0] + r[1][1] * point[1] + r[1][2] * point[2],
            self.origin[2] + r[2][0] * point[0] + r[2][1] * point[1] + r[2][2] * point[2],
        )

    def transform_bounds(self, bounds: Bounds) -> Bounds:
        x0, y0, z0, x1, y1, z1 = bounds
        points = [
            self.to_world((x, y, z))
            for x in (x0, x1)
            for y in (y0, y1)
            for z in (z0, z1)
        ]
        return (
            min(p[0] for p in points),
            min(p[1] for p in points),
            min(p[2] for p in points),
            max(p[0] for p in points),
            max(p[1] for p in points),
            max(p[2] for p in points),
        )


@dataclass(frozen=True)
class Ellipsoid:
    center: Vec3
    radii: Vec3

    @property
    def bounds(self) -> Bounds:
        return (
            self.center[0] - self.radii[0],
            self.center[1] - self.radii[1],
            self.center[2] - self.radii[2],
            self.center[0] + self.radii[0],
            self.center[1] + self.radii[1],
            self.center[2] + self.radii[2],
        )

    def distance(self, x: float, y: float, z: float) -> float:
        qx = (x - self.center[0]) / self.radii[0]
        qy = (y - self.center[1]) / self.radii[1]
        qz = (z - self.center[2]) / self.radii[2]
        k0 = math.sqrt(qx * qx + qy * qy + qz * qz)
        if k0 == 0:
            return -min(self.radii)
        k1 = math.sqrt(
            (qx / self.radii[0]) ** 2
            + (qy / self.radii[1]) ** 2
            + (qz / self.radii[2]) ** 2
        )
        return k0 * (k0 - 1.0) / k1


@dataclass(frozen=True)
class Capsule:
    start: Vec3
    end: Vec3
    radius: float

    @property
    def bounds(self) -> Bounds:
        r = self.radius
        return (
            min(self.start[0], self.end[0]) - r,
            min(self.start[1], self.end[1]) - r,
            min(self.start[2], self.end[2]) - r,
            max(self.start[0], self.end[0]) + r,
            max(self.start[1], self.end[1]) + r,
            max(self.start[2], self.end[2]) + r,
        )

    def distance(self, x: float, y: float, z: float) -> float:
        px, py, pz = x - self.start[0], y - self.start[1], z - self.start[2]
        bx, by, bz = self.end[0] - self.start[0], self.end[1] - self.start[1], self.end[2] - self.start[2]
        denominator = bx * bx + by * by + bz * bz
        if denominator == 0:
            t = 0.0
        else:
            t = max(0.0, min(1.0, (px * bx + py * by + pz * bz) / denominator))
        dx, dy, dz = px - t * bx, py - t * by, pz - t * bz
        return math.sqrt(dx * dx + dy * dy + dz * dz) - self.radius


@dataclass(frozen=True)
class TaperedCapsule:
    start: Vec3
    end: Vec3
    start_radius: float
    end_radius: float

    @property
    def bounds(self) -> Bounds:
        r = max(self.start_radius, self.end_radius)
        return (
            min(self.start[0], self.end[0]) - r,
            min(self.start[1], self.end[1]) - r,
            min(self.start[2], self.end[2]) - r,
            max(self.start[0], self.end[0]) + r,
            max(self.start[1], self.end[1]) + r,
            max(self.start[2], self.end[2]) + r,
        )

    def distance(self, x: float, y: float, z: float) -> float:
        px, py, pz = x - self.start[0], y - self.start[1], z - self.start[2]
        bx, by, bz = self.end[0] - self.start[0], self.end[1] - self.start[1], self.end[2] - self.start[2]
        denominator = bx * bx + by * by + bz * bz
        if denominator == 0:
            t = 0.0
        else:
            t = max(0.0, min(1.0, (px * bx + py * by + pz * bz) / denominator))
        dx, dy, dz = px - t * bx, py - t * by, pz - t * bz
        radius = self.start_radius + (self.end_radius - self.start_radius) * t
        return math.sqrt(dx * dx + dy * dy + dz * dz) - radius


@dataclass(frozen=True)
class CylinderZ:
    center: Vec3
    radius: float
    height: float

    @property
    def bounds(self) -> Bounds:
        return (
            self.center[0] - self.radius,
            self.center[1] - self.radius,
            self.center[2] - self.height / 2,
            self.center[0] + self.radius,
            self.center[1] + self.radius,
            self.center[2] + self.height / 2,
        )

    def distance(self, x: float, y: float, z: float) -> float:
        dx = math.hypot(x - self.center[0], y - self.center[1]) - self.radius
        dz = abs(z - self.center[2]) - self.height / 2
        return min(max(dx, dz), 0.0) + math.hypot(max(dx, 0.0), max(dz, 0.0))


@dataclass(frozen=True)
class Box:
    center: Vec3
    half_size: Vec3

    @property
    def bounds(self) -> Bounds:
        return (
            self.center[0] - self.half_size[0],
            self.center[1] - self.half_size[1],
            self.center[2] - self.half_size[2],
            self.center[0] + self.half_size[0],
            self.center[1] + self.half_size[1],
            self.center[2] + self.half_size[2],
        )

    def distance(self, x: float, y: float, z: float) -> float:
        qx = abs(x - self.center[0]) - self.half_size[0]
        qy = abs(y - self.center[1]) - self.half_size[1]
        qz = abs(z - self.center[2]) - self.half_size[2]
        return min(max(qx, qy, qz), 0.0) + math.sqrt(
            max(qx, 0.0) ** 2 + max(qy, 0.0) ** 2 + max(qz, 0.0) ** 2
        )


@dataclass(frozen=True)
class TorusZ:
    center: Vec3
    major_radius: float
    minor_radius: float

    @property
    def bounds(self) -> Bounds:
        radius = self.major_radius + self.minor_radius
        return (
            self.center[0] - radius,
            self.center[1] - radius,
            self.center[2] - self.minor_radius,
            self.center[0] + radius,
            self.center[1] + radius,
            self.center[2] + self.minor_radius,
        )

    def distance(self, x: float, y: float, z: float) -> float:
        radial = math.hypot(x - self.center[0], y - self.center[1]) - self.major_radius
        dz = z - self.center[2]
        return math.hypot(radial, dz) - self.minor_radius


def polygon_distance(x: float, z: float, points: Sequence[tuple[float, float]]) -> float:
    px, pz = x, z
    distance_squared = (px - points[0][0]) ** 2 + (pz - points[0][1]) ** 2
    sign = 1.0
    previous = points[-1]
    for current in points:
        ax, az = previous
        bx, bz = current
        ex, ez = bx - ax, bz - az
        wx, wz = px - ax, pz - az
        denominator = ex * ex + ez * ez
        t = 0.0 if denominator == 0 else max(0.0, min(1.0, (wx * ex + wz * ez) / denominator))
        dx, dz = wx - t * ex, wz - t * ez
        distance_squared = min(distance_squared, dx * dx + dz * dz)
        if (pz >= az) != (pz >= bz):
            crossing_x = ax + (pz - az) * (bx - ax) / (bz - az)
            if px < crossing_x:
                sign = -sign
        previous = current
    return sign * math.sqrt(distance_squared)


@dataclass(frozen=True)
class ExtrudedPolygon:
    points: Sequence[tuple[float, float]]
    depth: float
    frame: Frame = Frame()

    @property
    def bounds(self) -> Bounds:
        local = (
            min(p[0] for p in self.points),
            -self.depth / 2,
            min(p[1] for p in self.points),
            max(p[0] for p in self.points),
            self.depth / 2,
            max(p[1] for p in self.points),
        )
        return self.frame.transform_bounds(local)

    def distance(self, x: float, y: float, z: float) -> float:
        local = self.frame.to_local((x, y, z))
        polygon = polygon_distance(local[0], local[2], self.points)
        vertical = abs(local[1]) - self.depth / 2
        return min(max(polygon, vertical), 0.0) + math.hypot(
            max(polygon, 0.0), max(vertical, 0.0)
        )


@dataclass(frozen=True)
class Transformed:
    primitive: object
    frame: Frame

    @property
    def bounds(self) -> Bounds:
        return self.frame.transform_bounds(self.primitive.bounds)

    def distance(self, x: float, y: float, z: float) -> float:
        local = self.frame.to_local((x, y, z))
        return self.primitive.distance(local[0], local[1], local[2])


@dataclass(frozen=True)
class Operation:
    primitive: object
    material: str
    mode: str = "union"
    smooth: float = 0.0


@dataclass
class Scene:
    operations: list[Operation] = field(default_factory=list)

    def add(self, primitive: object, material: str, smooth: float = 0.0) -> None:
        self.operations.append(Operation(primitive, material, "union", smooth))

    def subtract(self, primitive: object) -> None:
        self.operations.append(Operation(primitive, "", "subtract", 0.0))

    @property
    def bounds(self) -> Bounds:
        union_operations = [operation for operation in self.operations if operation.mode == "union"]
        result = union_operations[0].primitive.bounds
        for operation in union_operations[1:]:
            result = merge_bounds(result, operation.primitive.bounds)
        return result
