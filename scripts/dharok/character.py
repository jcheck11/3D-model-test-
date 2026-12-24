from __future__ import annotations

import math

from .geometry import Box, Capsule, CylinderZ, Ellipsoid, ExtrudedPolygon, Frame, Scene, TorusZ, TaperedCapsule, Transformed

MATERIALS = {
    "armor": (0.15, 0.19, 0.14),
    "trim": (0.67, 0.53, 0.25),
    "bone": (0.78, 0.74, 0.57),
    "skin": (0.48, 0.53, 0.43),
    "leather": (0.20, 0.12, 0.08),
    "steel": (0.42, 0.46, 0.48),
    "haft": (0.15, 0.10, 0.07),
    "stone": (0.25, 0.27, 0.29),
}


def add_horn(scene: Scene, points: list[tuple[float, float, float]], radii: list[float]) -> None:
    for index in range(len(points) - 1):
        scene.add(
            TaperedCapsule(points[index], points[index + 1], radii[index], radii[index + 1]),
            "bone",
        )
    for point, radius in zip(points, radii):
        scene.add(Ellipsoid(point, (radius, radius, radius)), "bone")


def add_line(scene: Scene, points: list[tuple[float, float, float]], radius: float, material: str = "trim") -> None:
    for start, end in zip(points, points[1:]):
        scene.add(Capsule(start, end, radius), material)
    for point in points:
        scene.add(Ellipsoid(point, (radius, radius, radius)), material)


def add_base(scene: Scene) -> None:
    scene.add(CylinderZ((0, 0, 1.627), 50, 4), "stone")
    scene.add(CylinderZ((0, 0, 5), 46, 6), "stone")
    scene.add(TorusZ((0, 0, 7), 46, 1.5), "trim")
    scene.add(TorusZ((0, 0, 2.2), 49, 1.2), "stone")
    for degrees in (205, 235, 265, 295, 325):
        angle = math.radians(degrees)
        radial = (math.cos(angle), math.sin(angle), 0.0)
        tangent = (-math.sin(angle), math.cos(angle), 0.0)
        center = (41 * radial[0], 41 * radial[1], 8.1)

        def point(u: float, v: float) -> tuple[float, float, float]:
            return (
                center[0] + tangent[0] * u + radial[0] * v,
                center[1] + tangent[1] * u + radial[1] * v,
                center[2],
            )

        add_line(scene, [point(-3, -2), point(0, 2), point(3, -2)], 1.25, "trim")
        add_line(scene, [point(-2, 0), point(2, 0)], 1.25, "trim")


def add_legs(scene: Scene) -> None:
    for side in (-1, 1):
        hip = (side * 17, 0, 77)
        knee = (side * 23, -1, 49)
        ankle = (side * 20, -2, 18)
        scene.add(Capsule(hip, knee, 11.5), "skin", 1.2)
        scene.add(Ellipsoid(knee, (11, 10, 10)), "skin", 1.0)
        scene.add(Capsule(knee, ankle, 9.5), "skin", 1.0)
        scene.add(Capsule((side * 18, 1, 73), (side * 23, 0, 54), 12.2), "armor")
        scene.add(Capsule((side * 23, -1, 45), (side * 20, -2, 20), 11.3), "armor")
        scene.add(Ellipsoid((side * 23, -8, 50), (10.5, 6.5, 8.5)), "trim")
        scene.add(Ellipsoid((side * 23, -12, 50), (7.2, 3.2, 5.8)), "bone")
        add_line(
            scene,
            [(side * 23, -12.5, 43), (side * 21, -12, 25)],
            1.6,
            "trim",
        )
        scene.add(Ellipsoid((side * 20, -8, 13), (12.5, 18, 8)), "leather", 0.8)
        scene.add(Ellipsoid((side * 20, -22, 12), (12, 9, 6)), "leather", 0.8)
        scene.add(Ellipsoid((side * 20, -24, 13), (10.5, 6, 4.5)), "armor")
        add_line(scene, [(side * 20 - 10, -15, 17), (side * 20 + 10, -15, 17)], 2.0, "trim")
        for offset in (-5, 0, 5):
            scene.add(
                Ellipsoid((side * 20 + offset, -27, 11), (2.4, 3.2, 2.8)),
                "armor",
            )


def add_tassets(scene: Scene) -> None:
    scene.add(Ellipsoid((0, 0, 78), (29, 17, 15)), "armor", 1.0)
    scene.add(TorusZ((0, 0, 82), 25, 2.2), "trim")
    front_frame = Frame((0, -14, 0))
    panels = [
        [(-28, 80), (-10, 80), (-12, 61), (-20, 57), (-27, 63)],
        [(-9, 80), (9, 80), (7, 59), (0, 55), (-7, 59)],
        [(10, 80), (28, 80), (27, 63), (20, 57), (12, 61)],
    ]
    for panel in panels:
        scene.add(ExtrudedPolygon(panel, 5, front_frame), "armor")
        add_line(scene, [(panel[0][0], -17, panel[0][1]), (panel[1][0], -17, panel[1][1])], 1.4)
    for side in (-1, 1):
        side_frame = Frame.from_euler((side * 27, 0, 69), ry=side * 0.18)
        panel = [(-10, 10), (10, 10), (8, -12), (0, -16), (-8, -12)]
        scene.add(Transformed(ExtrudedPolygon(panel, 5), side_frame), "armor")


def add_torso(scene: Scene) -> None:
    scene.add(Ellipsoid((0, 1, 93), (26, 16, 21)), "skin", 1.4)
    scene.add(Ellipsoid((0, 2, 116), (34, 17, 23)), "skin", 1.6)
    scene.add(Ellipsoid((0, 0, 116), (38, 22, 26)), "armor")
    scene.add(Ellipsoid((0, -1, 94), (26, 16, 19)), "armor")
    for side in (-1, 1):
        scene.add(Ellipsoid((side * 16, -19, 119), (17, 6, 12)), "armor")
        add_line(
            scene,
            [(side * 30, -16, 131), (side * 15, -23, 127), (0, -23, 124)],
            1.8,
            "trim",
        )
        triangle = [(side * 3, 108), (side * 21, 108), (side * 17, 91)]
        frame = Frame((0, -17, 0))
        scene.add(ExtrudedPolygon(triangle, 5, frame), "trim")
        add_line(
            scene,
            [(triangle[0][0], -20.5, triangle[0][1]), (triangle[1][0], -20.5, triangle[1][1]), (triangle[2][0], -20.5, triangle[2][1])],
            1.25,
            "bone",
        )
        for x, y, z in ((side * 27, -17, 122), (side * 18, -20, 102), (side * 15, -17, 86)):
            scene.add(Ellipsoid((x, y, z), (2.0, 1.8, 2.0)), "trim")
    add_line(scene, [(0, -23, 124), (0, -18, 108)], 1.8, "trim")
    scene.add(Capsule((0, 1, 132), (0, 0, 143), 10.5), "skin", 0.8)
    scene.add(TorusZ((0, 0, 135), 11.5, 2.0), "trim")


def add_shoulders_and_arms(scene: Scene) -> None:
    for side in (-1, 1):
        shoulder = (side * 36, 1, 124)
        scene.add(Ellipsoid(shoulder, (18 if side < 0 else 17, 18, 15)), "armor")
        scene.add(Ellipsoid((side * 38, -5, 127), (15, 12, 10)), "armor")
        add_line(
            scene,
            [(side * 23, -8, 130), (side * 36, -14, 133), (side * 49, -8, 128)],
            1.8,
            "trim",
        )
        add_horn(
            scene,
            [(side * 38, 2, 133), (side * 45, 4, 145), (side * 47, 6, 156)],
            [5.2, 3.8, 2.2],
        )
        add_horn(
            scene,
            [(side * 46, 5, 125), (side * 56, 8, 134), (side * 62, 10, 143)],
            [4.8, 3.4, 2.1],
        )
        for z in (119, 124):
            scene.add(Ellipsoid((side * 43, -13, z), (2.2, 2.0, 2.2)), "trim")

    scene.add(Capsule((-37, 0, 119), (-50, -7, 107), 9.2), "skin", 1.0)
    scene.add(Capsule((-48, -5, 113), (-50, -7, 104), 10.2), "armor")
    scene.add(Capsule((-50, -7, 107), (-44, 3, 96), 7.4), "skin", 0.8)
    scene.add(Capsule((-47, -3, 103), (-45, 1, 98), 8.4), "trim")
    scene.add(Ellipsoid((-44, 6, 96), (9, 10, 10)), "skin", 0.8)
    for index in range(4):
        z = 89 + index * 4
        scene.add(Capsule((-51, 7, z), (-39, 7, z + 1), 2.2), "skin")
    scene.add(Capsule((-48, 1, 99), (-39, 11, 91), 2.5), "skin")

    scene.add(Capsule((37, 0, 119), (46, -2, 98), 9.2), "skin", 1.0)
    scene.add(Capsule((40, -1, 113), (45, -2, 103), 10.2), "armor")
    add_horn(scene, [(44, 1, 110), (52, 2, 116), (55, 3, 123)], [4.0, 3.0, 2.0])
    scene.add(Capsule((46, -2, 98), (42, -10, 77), 7.4), "skin", 0.8)
    scene.add(Capsule((45, -4, 94), (43, -8, 82), 8.3), "trim")
    scene.add(Ellipsoid((42, -11, 69), (8.5, 8, 10)), "skin", 0.8)
    for index in range(4):
        scene.add(
            Ellipsoid((37 + index * 3.2, -17, 70 - abs(index - 1.5)), (2.2, 2.5, 2.8)),
            "skin",
        )


def add_head(scene: Scene) -> None:
    scene.add(Ellipsoid((0, -2, 149), (15, 13, 17)), "skin", 0.8)
    scene.add(Ellipsoid((0, 1, 155), (18, 16, 18)), "armor")
    scene.add(Ellipsoid((0, -10, 149), (16, 8, 15)), "armor")
    scene.add(Ellipsoid((0, -10, 139), (14, 7, 6)), "armor")
    for side in (-1, 1):
        scene.add(Capsule((side * 14, -8, 153), (side * 12, -11, 139), 3.4), "armor")
    scene.subtract(Box((0, -17, 152), (13.5, 6.0, 1.35)))
    for side in (-1, 1):
        scene.subtract(
            Transformed(
                Box((0, 0, 0), (4.2, 5.0, 1.8)),
                Frame.from_euler((side * 6.5, -18, 152), ry=side * 0.12),
            )
        )
    scene.add(Capsule((0, -18, 156), (0, -19, 143), 2.2), "trim")
    add_line(scene, [(-15, -13, 157), (0, -18, 159), (15, -13, 157)], 1.8, "trim")
    add_line(scene, [(-12, -14, 138), (0, -17, 136), (12, -14, 138)], 1.7, "trim")
    for side in (-1, 1):
        add_horn(
            scene,
            [
                (side * 14, 2, 159),
                (side * 25, 3, 165),
                (side * 34, 5, 174),
                (side * 33, 7, 184),
                (side * 26, 8, 190),
            ],
            [5.5, 4.8, 3.8, 2.9, 2.2],
        )
        add_horn(
            scene,
            [(side * 7, 4, 167), (side * 11, 6, 176), (side * 8, 8, 184)],
            [4.2, 3.1, 2.1],
        )
        scene.add(Ellipsoid((side * 14, -11, 145), (1.9, 1.6, 1.9)), "trim")


def add_greataxe(scene: Scene) -> None:
    frame = Frame.from_euler((-52, 14, 166), ry=-0.10)
    bottom = frame.to_world((0, 0, -160))
    top = frame.to_world((0, 0, 14))
    scene.add(Capsule(bottom, top, 3.4), "haft")
    scene.add(Capsule(frame.to_world((0, 0, -158)), frame.to_world((0, 0, -145)), 4.1), "trim")
    scene.add(Capsule(frame.to_world((0, 0, -82)), frame.to_world((0, 0, -72)), 4.0), "trim")
    scene.add(Transformed(Box((0, 0, 0), (8, 4.2, 15)), frame), "armor")
    right_blade = [
        (4, 14),
        (14, 20),
        (28, 19),
        (39, 12),
        (45, 2),
        (44, -9),
        (36, -18),
        (23, -21),
        (11, -15),
        (4, -8),
    ]
    left_blade = [(-x, z) for x, z in reversed(right_blade)]
    for blade in (right_blade, left_blade):
        scene.add(ExtrudedPolygon(blade, 5.6, frame), "steel")
        edge = blade[2:8]
        for side in (-1, 1):
            points = [frame.to_world((x, side * 3.0, z)) for x, z in edge]
            add_line(scene, points, 1.25, "trim")
        root = [blade[0], blade[1], blade[-2], blade[-1]]
        for x, z in root:
            center = frame.to_world((x * 0.82, -3.1, z * 0.82))
            scene.add(Ellipsoid(center, (1.8, 1.4, 1.8)), "trim")
    scene.add(Transformed(Ellipsoid((0, -4.4, 0), (4.5, 1.8, 7.5)), frame), "trim")
    scene.add(Transformed(Ellipsoid((0, 4.4, 0), (4.5, 1.8, 7.5)), frame), "trim")


def build_scene() -> Scene:
    scene = Scene()
    add_base(scene)
    add_legs(scene)
    add_tassets(scene)
    add_torso(scene)
    add_shoulders_and_arms(scene)
    add_head(scene)
    add_greataxe(scene)
    return scene
