"""Inspect time-ordered perspective camera samples. See references/motion.md."""
import argparse
import json
import math
import sys
from pathlib import Path


def numbers(values, size):
    return (isinstance(values, list) and len(values) == size
            and all(type(x) in (int, float) and math.isfinite(x) for x in values))


def pose(row, index):
    if not isinstance(row, dict):
        raise ValueError(f"sample {index}: expected an object")
    t, p, q, mm = (row.get(k) for k in ("t", "p", "q", "mm"))
    cut = row.get("cut", False)
    if (not numbers([t, mm], 2) or mm <= 0 or not numbers(p, 3)
            or not numbers(q, 4) or not isinstance(cut, bool)):
        raise ValueError(f"sample {index}: check t, p[3], q[4], mm > 0 and cut")
    norm = math.hypot(*q)
    if not norm or not math.isfinite(norm):
        raise ValueError(f"sample {index}: invalid quaternion")
    return t, p, [v / norm for v in q], mm, cut


def check(samples, limits=None):
    """Return measured peaks, stationary intervals and over-limit transitions."""
    if not isinstance(samples, list) or len(samples) < 2:
        raise ValueError("expected a JSON array with at least two samples")
    if limits is not None and (not numbers(limits, 3) or min(limits) < 0):
        raise ValueError("limits must be three finite nonnegative rates")
    keys = ("units_s", "deg_s", "mm_s")
    peaks = {}
    holds, jumps, cuts = [], [], []
    t0, p0, q0, mm0, _ = pose(samples[0], 0)
    for i, row in enumerate(samples[1:], 1):
        t, p, q, mm, cut = pose(row, i)
        dt = t - t0
        if dt <= 0 or not math.isfinite(dt):
            raise ValueError(f"sample {i}: times must increase, including cuts")
        if cut:
            cuts.append(i)
        else:
            # q and -q encode the same rotation. Chord length is stable near zero.
            chord = min(math.dist(q, q0), math.dist(q, [-v for v in q0]))
            angle = math.degrees(4 * math.asin(chord / 2))
            step = math.dist(p, p0)
            zoom = abs(mm - mm0)
            rates = [step / dt, angle / dt, zoom / dt]
            if not numbers(rates, 3):
                raise ValueError(f"sample {i}: rates outside numeric range")
            for key, value in zip(keys, rates):
                if key not in peaks or value > peaks[key]["value"]:
                    peaks[key] = {"end": i, "value": value}
            if step <= 1e-8 and angle <= 1e-6 and zoom <= 1e-8:
                holds.append(i)
            if limits is not None:
                # Differencing sampled poses can put a constant rate just above its limit.
                over = {
                    key: rate for key, rate, limit in zip(keys, rates, limits)
                    if rate > limit and not math.isclose(rate, limit, rel_tol=1e-12, abs_tol=0.0)
                }
                if over:
                    jumps.append({"end": i, **over})
        t0, p0, q0, mm0 = t, p, q, mm
    return {"samples": len(samples), "checked": len(samples) - 1 - len(cuts),
            "cuts": cuts, "peaks": peaks, "holds": holds, "limits": limits,
            "jumps": jumps if limits is not None else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="UTF-8 JSON file, or - for stdin")
    parser.add_argument("--limits", type=float, nargs=3,
                        metavar=("UNITS_PER_SEC", "DEG_PER_SEC", "MM_PER_SEC"))
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read() if args.source == "-" else Path(args.source).read_bytes()
        report = check(json.loads(raw.decode("utf-8-sig")), args.limits)
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
