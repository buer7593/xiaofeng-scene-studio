"""Read-only Blender source-material audit.

Run inside Blender 5.3.1 with a blend file opened. The script only reads
materials and writes a JSON report to the requested output path.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import bpy


def inspect(names: set[str] | None = None) -> dict:
    rows = []
    for material in bpy.data.materials:
        if names and material.name not in names:
            continue
        row = {"name": material.name, "use_nodes": bool(material.use_nodes), "baseColor": None, "linked": False}
        bsdf = None
        if material.node_tree:
            bsdf = next((n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        socket = bsdf.inputs.get("Base Color") if bsdf else None
        if socket:
            row["linked"] = bool(socket.is_linked)
            if not socket.is_linked:
                row["baseColor"] = [round(float(v), 6) for v in socket.default_value]
            else:
                row["sourceNodes"] = [link.from_node.name for link in socket.links]
        rows.append(row)
    return {"schema": "material-source-audit/1", "checkedCount": len(rows), "materials": rows}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--names", nargs="*", default=[])
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = inspect(set(args.names) or None)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
