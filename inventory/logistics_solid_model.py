"""Convert the installed Logistics Pipes solid frame and cover plates to model faces."""
from collections import defaultdict
from itertools import pairwise


# Corner order follows Minecraft's FaceDirection, from the first UV corner.
CORNERS = {
    "down": ((0, 0, 1), (0, 0, 0), (1, 0, 0), (1, 0, 1)),
    "up": ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
    "north": ((1, 1, 0), (1, 0, 0), (0, 0, 0), (0, 1, 0)),
    "south": ((0, 1, 1), (0, 0, 1), (1, 0, 1), (1, 1, 1)),
    "west": ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)),
    "east": ((1, 1, 1), (1, 0, 1), (1, 0, 0), (1, 1, 0)),
}
NORMALS = (("west", "east"), ("down", "up"), ("north", "south"))


def edge(a, b, point):
    return (b[0] - a[0]) * (point[1] - a[1]) - (b[1] - a[1]) * (point[0] - a[0])


def contains(triangle, point):
    edges = [edge(a, b, point) for a, b in zip(triangle, triangle[1:] + triangle[:1])]
    return min(edges) >= -1e-6 or max(edges) <= 1e-6


def texture_transform(vertices, uv, axes):
    result = []
    for channel in range(2):
        for axis in axes:
            difference = max(vertices, key=lambda p: abs(p[axis] - vertices[0][axis]))
            other = vertices.index(difference)
            gradient = (uv[other][channel] - uv[0][channel]) / (difference[axis] - vertices[0][axis])
            intercept = uv[0][channel] - gradient * vertices[0][axis]
            if all(abs(gradient * p[axis] + intercept - t[channel]) < 1e-5 for p, t in zip(vertices, uv)):
                result.append((axis, round(gradient, 7), round(intercept, 5)))
                break
        else:
            raise ValueError("Expected axis-aligned Logistics Pipes texture coordinates")
    return tuple(result)


def model_face(bounds, face, transform):
    coords = [tuple(bounds[axis][bit] for axis, bit in enumerate(corner)) for corner in CORNERS[face]]
    uv = [tuple(round((p[axis] * slope + offset) * 16, 4)
                for axis, slope, offset in transform) for p in coords]
    for quarter in range(4):
        first, second, third, fourth = uv[-quarter:] + uv[:-quarter] if quarter else uv
        if first[0] == second[0] and third[0] == fourth[0] and first[1] == fourth[1] and second[1] == third[1]:
            return {"texture": "#atlas", "uv": [*first, *third], "rotation": quarter * 90}
    raise ValueError("Expected rectangular Logistics Pipes UVs")


def solid_elements(obj):
    positions, texcoords = [], []
    planes = defaultdict(list)
    group = None
    for line in obj.splitlines():
        fields = line.split()
        if not fields:
            continue
        kind, *values = fields
        if kind == "g":
            group = values[1]
        elif kind == "v":
            x, y, z = map(float, values)
            positions.append((x, y, z + 100))
        elif kind == "vt":
            u, v = map(float, values)
            texcoords.append((u, (1 - v) * 0.75))
        elif kind == "f" and (group == "Block" or group.startswith(("OutSide_", "Inside_"))):
            indices = [tuple(int(index) - 1 for index in corner.split("/")[:2]) for corner in values]
            vertices = [positions[pos] for pos, _ in indices]
            uv = [texcoords[tex] for _, tex in indices]
            axes = tuple(axis for axis in range(3) if len({p[axis] for p in vertices}) > 1)
            a, b = axes
            fixed = 3 - a - b
            triangle = tuple((p[a], p[b]) for p in vertices)
            normal = edge(*triangle) * (-1 if fixed == 1 else 1)
            face = NORMALS[fixed][normal > 0]
            planes[fixed, vertices[0][fixed], face, texture_transform(vertices, uv, axes)].append(triangle)

    elements = []
    for (fixed, depth, face, transform), triangles in planes.items():
        axes = tuple(axis for axis in range(3) if axis != fixed)
        x, y = (sorted({point[dim] for triangle in triangles for point in triangle}) for dim in range(2))
        area = 0
        for left, right in pairwise(x):
            for low, high in pairwise(y):
                center = ((left + right) / 2, (low + high) / 2)
                if not any(contains(triangle, center) for triangle in triangles):
                    continue
                bounds = [(depth, depth)] * 3
                bounds[axes[0]], bounds[axes[1]] = (left, right), (low, high)
                area += (right - left) * (high - low)
                elements.append({
                    "from": [round(lo * 0.16, 6) for lo, _ in bounds],
                    "to": [round(hi * 0.16, 6) for _, hi in bounds],
                    "faces": {face: model_face(bounds, face, transform)},
                })
        expected = sum(abs(edge(*triangle)) / 2 for triangle in triangles)
        if abs(expected - area) > 0.01:
            raise ValueError(f"Logistics Pipes face area differs on {face} at {depth}: {area} vs {expected}")
    return elements
