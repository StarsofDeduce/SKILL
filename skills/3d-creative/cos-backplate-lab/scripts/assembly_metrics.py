"""Physical relationships in scene millimetres. A check is not a visual rating."""
import math
from numbers import Real
import json


def require(value, message):
    if not value:
        raise ValueError(message)


def scalar(value, name="value", minimum=None):
    require(isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value),
            f"{name} must be finite")
    if minimum is not None:
        require(value >= minimum, f"{name} must be >= {minimum}")
    return float(value)


def band(value, name, minimum=None):
    require(isinstance(value, (list, tuple)) and len(value) == 2, f"{name} must be [min,max]")
    a, b = [scalar(x, name, minimum) for x in value]
    require(a <= b, f"{name} is reversed")
    return a, b


def vector(seq):
    require(isinstance(seq, (list, tuple)) and len(seq) == 3, "Expected 3 coordinates")
    return tuple(scalar(n, "coordinate") for n in seq)


def direction(seq):
    v = vector(seq)
    length = math.hypot(*v)
    require(length > 1e-12, "Zero axis")
    return tuple(x / length for x in v)


def dot(a, b):
    return math.fsum(x*y for x, y in zip(a, b))


def joint(spec, first, second):
    """Mount normals face one another. The pin and socket axes are undirected."""
    mount = spec["kind"] == "mount"
    require(mount or spec["kind"] == "drive", "Unknown joint type")
    a, ax = vector(first[0]), direction(first[1])
    b, bx = vector(second[0]), direction(second[1])
    delta = [x-y for x, y in zip(a, b)]
    axial = dot(delta, bx)
    lateral = math.hypot(*(x-axial*y for x, y in zip(delta, bx)))
    cosine = max(-1.0, min(1.0, dot(ax, bx)))
    cosine = -cosine if mount else abs(cosine)
    tilt = math.degrees(math.acos(cosine))
    tol = scalar(spec["radial_mm"], "radial_mm", 0)
    limit = scalar(spec["tilt_deg"], "tilt_deg", 0)
    require(limit <= (180 if mount else 90), "Invalid tilt limit")
    lo, hi = band(spec["axial_mm"], "axial_mm")
    errors = []
    if lateral > tol + 1e-4:
        errors.append("lateral-offset" if mount else "off-axis")
    if not lo - 1e-4 <= axial <= hi + 1e-4:
        errors.append("gap-or-overlap" if mount else "axial-position")
    if tilt > limit + 1e-6:
        errors.append("contact-angle" if mount else "axis-angle")
    return {"radial_mm": lateral, "axial_mm": axial, "tilt_deg": tilt,
            "a_world_mm": list(a), "b_world_mm": list(b)}, errors


def layout(spec):
    """Compute occupied and protected slots from a module's physical envelope."""
    n = spec["count"]
    require(type(n) is int and 1 <= n <= 100000, "Unsupported slot count")
    step = scalar(spec["step_mm"], "step_mm", 1e-6)
    width = scalar(spec["width_mm"], "width_mm", 1e-6)
    margin = scalar(spec.get("margin_mm", 0), "margin_mm", 0)
    start = scalar(spec.get("start_mm", 0), "start_mm")
    skip = spec.get("keepout_mm", [])
    require(isinstance(skip, list), "keepout_mm must be a list of intervals")
    ranges = sorted(band(interval, "keepout_mm") for interval in skip)
    require(all(l < r for l, r in ranges), "Reserved interval has no width")
    slots = {}
    cursor = 0
    for i in range(n):
        x = start + step*i
        a, b = x-width/2-margin, x+width/2+margin
        while cursor < len(ranges) and ranges[cursor][1] <= a:
            cursor += 1
        if cursor == len(ranges) or ranges[cursor][0] >= b:
            slots[i] = x
    require(bool(slots), "Every module would be excluded")
    return slots, ranges


def measure_row(spec, envelopes):
    """Check actual extents along the row, including intrusions by overhanging trim."""
    wanted, reserved = layout(spec)
    tol = scalar(spec["tolerance_mm"], "tolerance_mm", 0)
    width = scalar(spec["width_mm"], "width_mm", 0)
    margin = scalar(spec.get("margin_mm", 0), "margin_mm", 0)
    missing = sorted(wanted.keys()-envelopes.keys())
    extras = sorted(envelopes.keys()-wanted.keys())
    misplaced, wrong_width, intrusion, overlap = [], [], [], []
    max_delta = 0.0
    occupied = []
    for k, extent in envelopes.items():
        left, right = band(extent, "module extent")
        if k in wanted:
            delta = abs((left+right)/2-wanted[k])
            max_delta = max(max_delta, delta)
            if delta > tol:
                misplaced.append(k)
        if abs(right-left-width) > tol:
            wrong_width.append(k)
        if any(right+margin > a+1e-4 and left-margin < b-1e-4 for a, b in reserved):
            intrusion.append(k)
        occupied.append((left, right, k))
    last = None
    allow = scalar(spec.get("allow_overlap_mm", 0), "allow_overlap_mm", 0)
    for left, right, k in sorted(occupied):
        if last and last[0]-left > allow+1e-4:
            overlap.append([last[1], k])
        if not last or last[0] < right:
            last = (right, k)
    issues = {"missing_slots": missing, "extra_slots": extras,
              "outside_tolerance": sorted(misplaced), "width_mismatch": sorted(wrong_width),
              "keepout_intrusions": sorted(intrusion), "overlaps": overlap}
    metrics = {"expected_count": len(wanted), "observed_count": len(envelopes),
               "max_center_error_mm": max_delta, **issues}
    return metrics, [k for k, v in issues.items() if v]


def strict_json(data):
    def fields(pairs):
        result = {}
        for key, val in pairs:
            require(key not in result, "Duplicate JSON field " + key)
            result[key] = val
        return result
    def invalid(value):
        raise ValueError("Invalid JSON number " + value)
    return json.loads(data, object_pairs_hook=fields, parse_constant=invalid)


def validate(plan):
    require(isinstance(plan, dict) and plan.get("schema") == "cos-assembly-1", "Unknown assembly schema")
    require(not set(plan).difference({"schema","checks","note"}), "Unexpected plan fields")
    checks = plan["checks"]
    require(isinstance(checks, list) and checks, "No declared checks")
    ids = set()
    for item in checks:
        require(isinstance(item, dict), "Each check must be an object")
        key = item.get("id")
        require(isinstance(key, str) and key.strip() == key and key and key not in ids,
                "Expected a unique nonblank check id")
        require(item.get("kind") in ("mount","drive","shell","row","cloth"), f"{key}: unknown kind")
        shared = {"id","kind","note"}
        pair = {"a","b","radial_mm","axial_mm","tilt_deg"}
        expected = {
            "mount": pair, "drive": pair,
            "shell": {"object","closed","arc","radius_mm"},
            "row": {"object","count","step_mm","start_mm","width_mm","margin_mm",
                    "keepout_mm","allow_overlap_mm","tolerance_mm"},
            "cloth": {"object","collider","pin_group","pin_mm","sink_mm","drop_mm"}
        }[item["kind"]]
        unknown=set(item)-expected-shared
        require(not unknown,f"{key}: unexpected fields {sorted(unknown)}")
        ids.add(key)
    return checks
