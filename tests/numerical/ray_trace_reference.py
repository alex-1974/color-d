"""Independent 80-digit Ray Trace reference for the bounded R0.8 corpus.

Uses real arithmetic, rational sRGB matrices, and the published decimal Oklab
matrices. Does not execute color-d or emulate rounding after every operation.
Requires mpmath (qualified with 1.4.1); ordinary D units need no Python packages.
"""

import argparse
import csv
import json

import mpmath as mp

mp.mp.dps = 80
RGB_TO_XYZ = mp.matrix([
    [mp.mpf(n) / d for n, d in row]
    for row in [
        [(506752, 1228815), (87881, 245763), (12673, 70218)],
        [(87098, 409605), (175762, 245763), (12673, 175545)],
        [(7918, 409605), (87881, 737289), (1001167, 1053270)],
    ]
])
XYZ_TO_RGB = RGB_TO_XYZ**-1


def matrix(rows):
    return mp.matrix([[mp.mpf(v) for v in row.split()] for row in rows])


XYZ_TO_LMS = matrix([
    ".8190224379967030 .3619062600528904 -.1288737815209879",
    ".0329836539323885 .9292868615863434 .0361446663506424",
    ".0481771893596242 .2642395317527308 .6335478284694309",
])
LMS_TO_LAB = matrix([
    ".2104542683093140 .7936177747023054 -.0040720430116193",
    "1.9779985324311684 -2.4285922420485799 .4505937096174110",
    ".0259040424655478 .7827717124575296 -.8086757549230774",
])
LAB_TO_LMS = matrix([
    "1 .3963377773761749 .2158037573099136",
    "1 -.1055613458156586 -.0638541728258133",
    "1 -.0894841775298119 -1.2914855480194092",
])
LMS_TO_XYZ = matrix([
    "1.2268798758459243 -.5578149944602171 .2813910456659647",
    "-.0405757452148008 1.1122868032803170 -.0717110580655164",
    "-.0763729366746601 -.4214933324022432 1.5869240198367816",
])


def lab(rgb):
    lms = XYZ_TO_LMS * RGB_TO_XYZ * mp.matrix(rgb)
    roots = [mp.sign(x) * abs(x)**(mp.mpf(1) / 3) for x in lms]
    return LMS_TO_LAB * mp.matrix(roots)


def rgb(lch):
    lightness, chroma, hue = map(mp.mpf, lch)
    radians = hue * mp.pi / 180
    cartesian = [lightness, chroma * mp.cos(radians), chroma * mp.sin(radians)]
    roots = LAB_TO_LMS * mp.matrix(cartesian)
    return XYZ_TO_RGB * LMS_TO_XYZ * mp.matrix([x**3 for x in roots])


def clip(rgb):
    return mp.matrix([min(mp.mpf(1), max(mp.mpf(0), v)) for v in rgb])


def ray(lch, epsilon):
    """Four intersections, including parallel/no-finite-intersection fallback.

    This reference is deliberately bounded to the positive-chroma R0.8 inputs;
    it does not qualify canonicalization, huge chroma, or special-value policy.
    """
    lightness, chroma, hue = map(mp.mpf, lch)
    if not (0 < lightness < 1 and chroma > 0 and 0 <= hue < 360):
        raise ValueError("outside the bounded reference domain")
    anchor = rgb([lightness, 0, hue])
    current = rgb([lightness, chroma, hue])
    if all(0 <= v <= 1 for v in current):
        return current
    last = current
    for iteration in range(4):
        if iteration:
            cartesian = lab(current)
            chroma = mp.sqrt(cartesian[1]**2 + cartesian[2]**2)
            current = rgb([lightness, chroma, hue])
        direction = current - anchor
        near, far = -mp.inf, mp.inf
        for start, step in zip(anchor, direction):
            if abs(step) > epsilon:
                first, second = -start / step, (1 - start) / step
                near = max(near, min(first, second))
                far = min(far, max(first, second))
            elif start < 0 or start > 1:
                return clip(last)
        if near > far or far < 0:
            return clip(last)
        distance = far if near < 0 else near
        if not mp.isfinite(distance):
            return clip(last)
        hit = anchor + direction * distance
        if iteration and all(epsilon <= v <= 1 - epsilon for v in current):
            anchor = current
        current = last = hit
    return clip(current)


# Exact binary32/binary64 inputs from the original R0.8 corpus: first failure,
# paired maxima, and independent DMD/LDC error maxima. No random regeneration.
FIXTURES = [
    (10, "float", [.31134533882141113, .39985591173171997, 239.57923889160156]),
    (388, "float", [.94580352306365967, .34207090735435486, 121.17549133300781]),
    (1262, "float", [.93999683856964111, .39800342917442322, 96.03839111328125]),
    (1563, "double", [.91422252041851693, .45683335648775875, 100.59310256051671]),
    (4019, "double", [.5108175764234778, .39468071543022076, 262.26461235952206]),
    (1280, "float", [.94843310117721558, .23986853659152985, 101.69516754150391]),
    (1280, "double", [.948433081362963, .23986853117585846, 101.69517019337397]),
]


def epsilon(scalar):
    return mp.mpf("1e-6" if scalar == "float" else "1e-12")


def audit(path):
    output = {}
    with open(path) as stream:
        for row in csv.DictReader(stream):
            if row["method"] != "ray":
                continue
            scalar = row["type"]
            entry = output.setdefault(scalar, dict(count=0, maxima={}, worst_index={}))
            expected = ray([mp.mpf(float(row[k])) for k in ("l", "c", "h")],
                           epsilon(scalar))
            entry["count"] += 1
            expected_lab = lab(expected)
            routes = [("reference", ("rref", "gref", "bref")),
                      ("production", ("rprod", "gprod", "bprod"))]
            for route, keys in routes:
                value = mp.matrix([mp.mpf(float(row[k])) for k in keys])
                errors = dict(rgb=max(abs(a - b) for a, b in zip(expected, value)),
                              delta=mp.norm(expected_lab - lab(value)))
                for metric, error in errors.items():
                    key = route + "-" + metric
                    if error > mp.mpf(entry["maxima"].get(key, "0")):
                        entry["maxima"][key] = str(error)
                        entry["worst_index"][key] = row["index"]
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", help="CSV emitted by the retained context audit")
    args = parser.parse_args()
    if args.audit:
        output = audit(args.audit)
    else:
        output = [dict(index=index, scalar=scalar, input=values,
                       expected=[str(v) for v in ray(values, epsilon(scalar))])
                  for index, scalar, values in FIXTURES]
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
