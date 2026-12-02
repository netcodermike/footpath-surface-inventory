"""Report surveyed and outstanding footpath length by route and surface."""
import argparse
from collections import defaultdict
from decimal import Decimal
import json
from pathlib import Path
import re


def centimeters(value, label):
    if type(value) in (int, float, Decimal, str) and re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,2})?", str(value)):
        length = Decimal(str(value))
        if length <= 1_000_000:
            return int(length * 100)
    raise ValueError(f"{label} must be from 0 to 1000000 metres with at most two decimal places")


def field(row, key, label):
    value = row.get(key)
    if not isinstance(value, str) or not value.strip() or any(not char.isprintable() for char in value):
        raise ValueError(f"{label} needs a printable and nonblank {key}")
    return value.strip()


def inventory(rows):
    if not isinstance(rows, list):
        raise ValueError("Expected a list of segment objects")
    group = defaultdict(lambda: [0, 0, 0, 0])
    missing = []
    seen = set()
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f"Segment row {number} must be an object")
        label = f"Segment row {number}"
        segment = field(row, "id", label)
        route = field(row, "route", label)
        surface = field(row, "surface", label).casefold()
        key = route, segment
        if key in seen:
            raise ValueError(f"Duplicate segment {segment} on route {route}")
        seen.add(key)
        length = centimeters(row.get("length_m"), f"{label} length_m")
        if length == 0:
            raise ValueError(f"{label} length_m must be greater than zero")
        reading = row.get("inspected_m")
        inspected = 0 if reading is None else centimeters(reading, f"{label} inspected_m")
        if inspected > length:
            raise ValueError(f"Inspected length exceeds measured length on {route} / {segment}")
        outstanding = length - inspected
        for group_key in [("surface", surface), ("route", route), ("total", "")]:
            values = group[group_key]
            values[0] += length
            values[1] += inspected
            values[2] += outstanding
            values[3] += reading is None
        if outstanding:
            missing.append({"route": route, "id": segment, "remaining_cm": outstanding,
                            "inspection": "unrecorded" if reading is None else "open"})

    def result(values):
        return dict(zip(("measured_cm", "inspected_cm", "remaining_cm", "unrecorded_segments"), values))

    def split(kind):
        return {key: result(group[(name, key)]) for name, key in sorted(group) if name == kind}

    return {"totals": result(group[("total", "")]), "by_surface": split("surface"), "by_route": split("route"),
            "inspection_queue": sorted(missing, key=lambda entry: (-entry["remaining_cm"], entry["route"], entry["id"]))}


def render(report):
    def distance(value):
        return f"{value // 100}.{value % 100:02}"

    lines = ["SURFACE                 MEASURED M   INSPECTED M    REMAINING M"]
    for surface, row in report["by_surface"].items():
        lines.append(f"{surface:22}  {distance(row['measured_cm']):>10}   {distance(row['inspected_cm']):>11}"
                     f"    {distance(row['remaining_cm']):>11}")
    lines.append(f"Total remaining  {distance(report['totals']['remaining_cm'])} m")
    lines.append("INSPECTION QUEUE")
    for row in report["inspection_queue"]:
        lines.append(f"{row['route']} / {row['id']}   {distance(row['remaining_cm'])} m   {row['inspection']}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--json", action="store_true", help="write the full report as JSON, using centimetres")
    args = parser.parse_args()
    try:
        report = inventory(json.loads(args.file.read_text(encoding="utf-8"), parse_float=Decimal))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2) if args.json else render(report))


if __name__ == "__main__":
    main()
