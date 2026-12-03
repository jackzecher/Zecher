from pathlib import Path
import math, struct
import numpy as np
from scipy.ndimage import map_coordinates
from skimage.measure import marching_cubes
import fast_simplification

# Run with numpy, scipy, scikit-image and fast-simplification installed.
out = Path(__file__).resolve().parents[1] / "assets" / "meshes"
budget = {
    "roe": 10400,
    "stag": 13100,
    "fox": 9100,
    "hare": 8000,
    "squirrel": 7900,
    "heron": 11500,
    "mallard": 6800,
}


class Sculpt:
    def __init__(self, name, lo, hi, step):
        self.name = name
        self.lo = np.array(lo)
        self.step = step
        self.shape = tuple(np.ceil((np.array(hi) - self.lo) / step).astype(int) + 1)
        self.field = np.full(self.shape, 1.0, dtype=np.float32)

    def volume(self, low, high, blend, evaluate):
        a = np.maximum(
            0, np.floor((np.array(low) - self.lo - blend * 2) / self.step).astype(int)
        )
        b = np.minimum(
            self.shape,
            np.ceil((np.array(high) - self.lo + blend * 2) / self.step).astype(int) + 1,
        )
        samples = np.ogrid[tuple(slice(x, y) for x, y in zip(a, b))]
        xyz = [r.astype(np.float32) * self.step + i for r, i in zip(samples, self.lo)]
        d = evaluate(*xyz)
        f = self.field[tuple(slice(x, y) for x, y in zip(a, b))]
        h = np.maximum(0, blend - np.abs(f - d)) / blend
        f[:] = np.minimum(f, d) - h * h * blend * 0.25

    def oval(self, p, radius, blend=0.035, tilt=0, bank=0):
        x0, y0, z0 = p
        rx, ry, rz = radius
        a, b = math.cos(tilt), math.sin(tilt)
        c, d = math.cos(bank), math.sin(bank)

        def evaluate(x, y, z):
            x, y, z = x - x0, y - y0, z - z0
            yy, zz = y * a + z * b, -y * b + z * a
            xx, yy = x * c + yy * d, -x * d + yy * c
            return (
                np.sqrt((xx / rx) ** 2 + (yy / ry) ** 2 + (zz / rz) ** 2) - 1
            ) * min(radius)

        reach = np.array(
            [rx + abs(d) * ry, ry + abs(b) * rz + abs(d) * rx, rz + abs(b) * ry]
        )
        self.volume(np.array(p) - reach, np.array(p) + reach, blend, evaluate)

    def tube(self, a, b, start, end, blend=0.022, flat=1):
        a = np.array(a)
        b = np.array(b)
        d = b - a
        inv = 1 / max(np.dot(d, d), 1e-8)

        def evaluate(x, y, z):
            dx, dy, dz = x - a[0], y - a[1], z - a[2]
            t = np.clip((dx * d[0] + dy * d[1] + dz * d[2]) * inv, 0, 1)
            return np.sqrt(
                ((dx - d[0] * t) / flat) ** 2
                + (dy - d[1] * t) ** 2
                + (dz - d[2] * t) ** 2
            ) - (start + (end - start) * t)

        m = max(start, end)
        self.volume(
            np.minimum(a, b) - m * max(flat, 1),
            np.maximum(a, b) + m * max(flat, 1),
            blend,
            evaluate,
        )

    def chain(self, points, radii, blend, flat=1):
        for i in range(len(points) - 1):
            self.tube(points[i], points[i + 1], radii[i], radii[i + 1], blend, flat)

    def save(self):
        v, faces, _, _ = marching_cubes(self.field, 0, allow_degenerate=False)
        v, faces = fast_simplification.simplify(
            v.astype(np.float64), faces.astype(np.int32), target_count=budget[self.name]
        )
        coords = v * self.step + self.lo
        normals = np.stack(
            [map_coordinates(g, v.T, order=1) for g in np.gradient(self.field)], axis=-1
        )
        normals /= np.maximum(np.linalg.norm(normals, axis=-1, keepdims=True), 1e-7)
        faceNormals = np.cross(
            coords[faces[:, 1]] - coords[faces[:, 0]],
            coords[faces[:, 2]] - coords[faces[:, 0]],
        )
        if np.sum(faceNormals * normals[faces[:, 0]]) < 0:
            faces = faces[:, [0, 2, 1]]
        data = np.c_[coords, np.zeros((len(coords), 2))].astype(np.float32)
        lo = data.min(0)
        span = np.maximum(data.max(0) - lo, 1e-6)
        xyz = np.round((data - lo) / span * 65535).astype("<u2")
        normal = np.clip(np.round(normals * 127), -127, 127).astype("i1")
        i = faces.astype("<u2" if len(v) <= 65535 else "<u4")
        header = (
            struct.pack("<III", len(v), faces.size, faces.size)
            + lo.astype("<f4").tobytes()
            + span.astype("<f4").tobytes()
        )
        pad = bytes((-len(header) - xyz.nbytes - normal.nbytes) % i.dtype.itemsize)
        (out / f"animal-{self.name}.bin").write_bytes(
            header + xyz.tobytes() + normal.tobytes() + pad + i.tobytes()
        )
        print(
            self.name,
            len(coords),
            len(faces),
            np.min(coords, axis=0).round(3),
            np.max(coords, axis=0).round(3),
            flush=True,
        )


def deer(stag):
    g = Sculpt(
        "stag" if stag else "roe",
        (-0.44, -0.09, -0.75),
        (0.44, 1.85, 0.94),
        0.0095 if stag else 0.0075,
    )
    coat = 0.043
    g.oval((0, 0.731, -0.034), (0.149, 0.159, 0.397), coat, -0.05)
    g.oval((0, 0.717, 0.212), (0.135, 0.173, 0.207), coat, -0.22)
    g.oval((0, 0.713, -0.296), (0.151, 0.153, 0.176), coat, -0.20)
    g.oval((0, 0.651, 0.021), (0.108, 0.081, 0.26), coat)
    if stag:
        g.oval((0, 0.78, 0.278), (0.147, 0.176, 0.159), 0.053, -0.4)
    g.chain(
        [(0, 0.753, 0.257), (0, 0.827, 0.343), (0, 0.94, 0.400), (0, 1.042, 0.442)],
        [0.111, 0.098 if stag else 0.083, 0.064, 0.043],
        0.036,
        0.81,
    )
    g.oval((0, 1.053, 0.464), (0.062, 0.065, 0.084), 0.029, -0.13)
    g.oval((0, 1.017, 0.548), (0.044, 0.041, 0.071), 0.016, 0.16)
    g.oval((0, 1.000, 0.603), (0.036, 0.031, 0.029), 0.012)
    g.tube((0, 0.778, -0.413), (0, 0.737, -0.485), 0.026, 0.010, 0.014)
    for side in [-1, 1]:
        g.oval((side * 0.054, 1.065, 0.487), (0.015, 0.015, 0.018), 0.009)
        g.oval(
            (side * 0.068, 1.121, 0.426),
            (0.027, 0.081, 0.033),
            0.018,
            -0.27,
            -side * 0.55,
        )
        g.oval(
            (side * 0.104, 1.161, 0.401),
            (0.017, 0.041, 0.021),
            0.011,
            -0.31,
            -side * 0.49,
        )
        g.oval((side * 0.094, 0.703, 0.213), (0.066, 0.11, 0.105), 0.039, -0.31)
        g.chain(
            [
                (side * 0.092, 0.666, 0.236),
                (side * 0.093, 0.440, 0.239),
                (side * 0.091, 0.328, 0.262),
                (side * 0.087, 0.102, 0.230),
                (side * 0.086, 0.029, 0.260),
            ],
            [0.056, 0.032, 0.026, 0.018, 0.020],
            0.016,
            0.85,
        )
        g.oval((side * 0.085, 0.027, 0.276), (0.020, 0.028, 0.035), 0.010, -0.18)
        g.oval((side * 0.10, 0.676, -0.280), (0.076, 0.113, 0.106), 0.031, -0.36)
        g.chain(
            [
                (side * 0.098, 0.660, -0.286),
                (side * 0.108, 0.449, -0.196),
                (side * 0.102, 0.278, -0.351),
                (side * 0.089, 0.106, -0.349),
                (side * 0.086, 0.032, -0.317),
            ],
            [0.071, 0.036, 0.026, 0.017, 0.019],
            0.022,
            0.86,
        )
        g.oval((side * 0.085, 0.030, -0.300), (0.020, 0.028, 0.034), 0.010, -0.17)
        if stag:
            rack = [
                (side * 0.044, 1.111, 0.462),
                (side * 0.101, 1.228, 0.415),
                (side * 0.163, 1.386, 0.364),
                (side * 0.241, 1.517, 0.313),
                (side * 0.275, 1.650, 0.323),
                (side * 0.305, 1.763, 0.391),
            ]
            g.chain(rack, [0.023, 0.020, 0.017, 0.013, 0.011, 0.005], 0.014, 0.86)
            for k, (y, z, d) in {
                1: (1.34, 0.556, 0.029),
                2: (1.52, 0.497, 0.039),
                3: (1.68, 0.371, 0.068),
                4: (1.79, 0.282, 0.036),
            }.items():
                p = rack[k]
                g.chain(
                    [
                        p,
                        (p[0] + side * d * 0.53, (p[1] + y) * 0.52, (p[2] + z) * 0.5),
                        (p[0] + side * d, y, z),
                    ],
                    [0.014 - (k - 1) * 0.002, 0.009 - (k - 1) * 0.001, 0.0032],
                    0.012,
                    0.86,
                )
    g.save()


def fox():
    g = Sculpt("fox", (-0.27, -0.05, -0.86), (0.27, 0.73, 0.63), 0.0058)
    g.oval((0, 0.355, -0.002), (0.097, 0.110, 0.264), 0.036, -0.05)
    g.oval((0, 0.366, 0.173), (0.092, 0.111, 0.125), 0.031, -0.17)
    g.oval((0, 0.333, -0.205), (0.094, 0.097, 0.122), 0.034, -0.25)
    g.chain(
        [(0, 0.360, 0.201), (0, 0.395, 0.274), (0, 0.427, 0.331)],
        [0.076, 0.071, 0.052],
        0.031,
        0.88,
    )
    g.oval((0, 0.435, 0.347), (0.066, 0.059, 0.082), 0.022, -0.10)
    g.oval((0, 0.414, 0.434), (0.046, 0.036, 0.076), 0.017, -0.11)
    g.tube((0, 0.425, 0.443), (0, 0.418, 0.514), 0.033, 0.017, 0.017, 0.91)
    g.oval((0, 0.420, 0.524), (0.023, 0.020, 0.021), 0.014)
    g.chain(
        [
            (0, 0.348, -0.261),
            (0.012, 0.303, -0.373),
            (0.038, 0.259, -0.498),
            (0.053, 0.242, -0.629),
            (0.045, 0.218, -0.724),
            (0.025, 0.209, -0.794),
        ],
        [0.036, 0.064, 0.073, 0.063, 0.044, 0.010],
        0.027,
        1.07,
    )
    for side in [-1, 1]:
        g.oval((side * 0.053, 0.452, 0.367), (0.016, 0.014, 0.017), 0.009)
        g.chain(
            [
                (side * 0.041, 0.459, 0.338),
                (side * 0.053, 0.504, 0.325),
                (side * 0.068, 0.573, 0.318),
            ],
            [0.043, 0.035, 0.005],
            0.014,
            0.77,
        )
        g.oval((side * 0.066, 0.492, 0.348), (0.027, 0.034, 0.022), 0.011)
        g.oval((side * 0.065, 0.337, 0.160), (0.045, 0.081, 0.075), 0.030, -0.14)
        g.chain(
            [
                (side * 0.066, 0.333, 0.175),
                (side * 0.072, 0.187, 0.174),
                (side * 0.061, 0.084, 0.176),
                (side * 0.060, 0.027, 0.194),
            ],
            [0.042, 0.023, 0.014, 0.016],
            0.014,
            0.86,
        )
        g.oval((side * 0.060, 0.022, 0.207), (0.018, 0.021, 0.034), 0.012)
        g.oval((side * 0.070, 0.319, -0.205), (0.044, 0.075, 0.066), 0.028, -0.39)
        g.chain(
            [
                (side * 0.070, 0.314, -0.207),
                (side * 0.077, 0.186, -0.151),
                (side * 0.069, 0.093, -0.233),
                (side * 0.066, 0.025, -0.205),
            ],
            [0.046, 0.026, 0.016, 0.014],
            0.016,
            0.85,
        )
        g.oval((side * 0.066, 0.021, -0.190), (0.018, 0.021, 0.032), 0.014)
    g.save()


def hare():
    g = Sculpt("hare", (-0.24, -0.04, -0.45), (0.24, 0.66, 0.39), 0.0053)
    g.oval((0, 0.212, -0.058), (0.098, 0.104, 0.203), 0.037, -0.22)
    g.oval((0, 0.212, -0.174), (0.112, 0.110, 0.118), 0.039, -0.38)
    g.oval((0, 0.216, 0.082), (0.073, 0.08, 0.13), 0.032, -0.36)
    g.tube((0, 0.236, 0.104), (0, 0.300, 0.170), 0.066, 0.047, 0.023, 0.84)
    g.oval((0, 0.316, 0.192), (0.054, 0.055, 0.072), 0.026, -0.03)
    g.oval((0, 0.292, 0.239), (0.041, 0.034, 0.057), 0.016, 0.13)
    g.oval((0, 0.292, 0.285), (0.023, 0.021, 0.017), 0.010)
    g.oval((0, 0.240, -0.276), (0.036, 0.032, 0.056), 0.013, 0.32)
    for side in [-1, 1]:
        g.oval((side * 0.046, 0.333, 0.210), (0.015, 0.014, 0.018), 0.009)
        g.oval(
            (side * 0.045, 0.413, 0.154),
            (0.020, 0.103, 0.024),
            0.015,
            -0.29,
            -side * 0.14,
        )
        g.oval(
            (side * 0.058, 0.497, 0.124),
            (0.015, 0.051, 0.018),
            0.011,
            -0.23,
            -side * 0.13,
        )
        g.chain(
            [
                (side * 0.058, 0.207, 0.086),
                (side * 0.054, 0.121, 0.086),
                (side * 0.049, 0.021, 0.127),
            ],
            [0.028, 0.019, 0.012],
            0.014,
            0.81,
        )
        g.oval((side * 0.049, 0.018, 0.148), (0.015, 0.018, 0.033), 0.012)
        g.oval((side * 0.083, 0.135, -0.143), (0.057, 0.090, 0.093), 0.023, -0.55)
        g.chain(
            [
                (side * 0.089, 0.123, -0.158),
                (side * 0.090, 0.068, -0.193),
                (side * 0.080, 0.025, -0.093),
                (side * 0.076, 0.022, -0.024),
            ],
            [0.036, 0.028, 0.019, 0.013],
            0.017,
            0.83,
        )
    g.save()


def squirrel():
    g = Sculpt("squirrel", (-0.13, -0.035, -0.36), (0.13, 0.43, 0.25), 0.0039)
    g.oval((0, 0.079, 0.013), (0.042, 0.048, 0.090), 0.021, -0.22)
    g.oval((0, 0.078, -0.044), (0.043, 0.049, 0.057), 0.018)
    g.oval((0, 0.113, 0.077), (0.035, 0.039, 0.048), 0.018)
    g.oval((0, 0.116, 0.109), (0.032, 0.031, 0.042), 0.016)
    g.oval((0, 0.100, 0.146), (0.020, 0.018, 0.025), 0.012, 0.16)
    g.oval((0, 0.103, 0.165), (0.012, 0.010, 0.012), 0.008)
    g.chain(
        [
            (0, 0.086, -0.059),
            (0, 0.112, -0.144),
            (0.012, 0.186, -0.229),
            (0.023, 0.262, -0.239),
            (0.017, 0.314, -0.187),
            (0.003, 0.317, -0.123),
            (-0.011, 0.297, -0.085),
        ],
        [0.021, 0.043, 0.055, 0.055, 0.046, 0.031, 0.010],
        0.026,
        1.04,
    )
    for side in [-1, 1]:
        g.oval((side * 0.026, 0.125, 0.125), (0.011, 0.010, 0.012), 0.008)
        g.chain(
            [
                (side * 0.021, 0.133, 0.094),
                (side * 0.023, 0.162, 0.087),
                (side * 0.031, 0.191, 0.081),
            ],
            [0.016, 0.012, 0.0035],
            0.011,
            0.83,
        )
        g.tube(
            (side * 0.024, 0.068, 0.065),
            (side * 0.031, 0.015, 0.087),
            0.017,
            0.010,
            0.012,
        )
        g.oval((side * 0.031, 0.014, 0.099), (0.012, 0.014, 0.023), 0.010)
        g.oval((side * 0.030, 0.050, -0.037), (0.023, 0.038, 0.034), 0.012, -0.20)
        g.tube(
            (side * 0.030, 0.041, -0.050),
            (side * 0.037, 0.016, -0.015),
            0.018,
            0.011,
            0.011,
        )
        g.oval((side * 0.037, 0.013, 0.005), (0.011, 0.013, 0.023), 0.009)
    g.save()


def heron():
    g = Sculpt("heron", (-0.25, -0.045, -0.58), (0.25, 1.37, 0.66), 0.0048)
    g.oval((0, 0.640, -0.018), (0.118, 0.137, 0.242), 0.037, 0.11)
    g.oval((0, 0.645, 0.132), (0.104, 0.117, 0.133), 0.032, -0.3)
    g.chain(
        [(0, 0.655, -0.157), (0, 0.676, -0.272), (0, 0.691, -0.346)],
        [0.083, 0.054, 0.013],
        0.029,
        1.07,
    )
    neck = [
        (0, 0.696, 0.127),
        (0, 0.77, 0.225),
        (0, 0.839, 0.248),
        (0, 0.948, 0.200),
        (0, 1.027, 0.116),
        (0, 1.102, 0.142),
        (0, 1.142, 0.218),
        (0, 1.130, 0.304),
    ]
    g.chain(neck, [0.084, 0.067, 0.054, 0.047, 0.037, 0.036, 0.033, 0.041], 0.026, 0.80)
    g.oval((0, 1.132, 0.303), (0.045, 0.043, 0.082), 0.024, -0.11)
    g.chain(
        [(0, 1.122, 0.363), (0, 1.116, 0.431), (0, 1.098, 0.538)],
        [0.031, 0.019, 0.0029],
        0.014,
        1.02,
    )
    g.chain(
        [(0, 1.152, 0.262), (0, 1.166, 0.175), (0, 1.141, 0.101)],
        [0.014, 0.011, 0.0039],
        0.011,
        0.61,
    )
    for side in [-1, 1]:
        g.oval((side * 0.095, 0.653, -0.039), (0.046, 0.106, 0.205), 0.027, 0.15)
        g.oval((side * 0.039, 1.140, 0.325), (0.008, 0.009, 0.009), 0.006)
        x = side * 0.062
        g.chain(
            [
                (x, 0.554, 0.011),
                (x, 0.422, -0.011),
                (x, 0.292, -0.071),
                (x, 0.072, -0.05),
                (x, 0.026, -0.028),
            ],
            [0.031, 0.016, 0.013, 0.010, 0.009],
            0.019,
            0.92,
        )
        for v in [-1, 0, 1]:
            g.tube(
                (x, 0.024, -0.027),
                (x + v * 0.027, 0.008, 0.033 - abs(v) * 0.013),
                0.007,
                0.0037,
                0.007,
                0.67,
            )
        g.tube((x, 0.024, -0.027), (x + 0.01, 0.010, -0.063), 0.007, 0.0034, 0.006)
    g.save()


def mallard():
    g = Sculpt("mallard", (-0.26, -0.10, -0.43), (0.26, 0.50, 0.48), 0.0054)
    g.oval((0, 0.055, -0.028), (0.103, 0.103, 0.199), 0.031, 0.07)
    g.oval((0, 0.101, 0.104), (0.093, 0.105, 0.125), 0.031, -0.45)
    g.chain(
        [(0, 0.139, 0.152), (0, 0.210, 0.175), (0, 0.247, 0.186)],
        [0.063, 0.050, 0.045],
        0.018,
        0.93,
    )
    g.oval((0, 0.261, 0.196), (0.061, 0.048, 0.076), 0.022, -0.05)
    g.chain(
        [(0, 0.247, 0.243), (0, 0.224, 0.295), (0, 0.214, 0.343)],
        [0.033, 0.021, 0.011],
        0.013,
        1.55,
    )
    g.chain(
        [(0, 0.091, -0.173), (0, 0.119, -0.254), (0, 0.135, -0.282)],
        [0.067, 0.035, 0.014],
        0.022,
        1.07,
    )
    for side in [-1, 1]:
        g.oval((side * 0.071, 0.095, -0.036), (0.041, 0.071, 0.158), 0.022, 0.06)
        g.oval((side * 0.053, 0.275, 0.221), (0.009, 0.009, 0.011), 0.006)
    g.save()


deer(False)
deer(True)
fox()
hare()
squirrel()
heron()
mallard()
