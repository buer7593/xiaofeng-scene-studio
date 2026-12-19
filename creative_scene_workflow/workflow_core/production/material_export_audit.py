"""Read-only audit for glTF material fields used by the web delivery gate.

This module never edits a GLB. It reports whether each referenced material has
an explicit Base Color source and whether the common PBR channels are present.
Missing Base Color is reported as a visual review issue because glTF defaults
it to white when neither ``baseColorFactor`` nor ``baseColorTexture`` exists.
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path
from typing import Any


def read_glb_json(path: Path) -> dict[str, Any]:
    with path.open("rb") as fh:
        header = fh.read(12)
        if len(header) != 12:
            raise ValueError("GLB header truncated")
        magic, version, total = struct.unpack("<4sII", header)
        if magic != b"glTF" or version != 2 or total != path.stat().st_size:
            raise ValueError("invalid GLB header")
        chunk_header = fh.read(8)
        if len(chunk_header) != 8:
            raise ValueError("JSON chunk header truncated")
        length, kind = struct.unpack("<I4s", chunk_header)
        if kind != b"JSON" or length <= 0 or length % 4:
            raise ValueError("invalid GLB JSON chunk")
        return json.loads(fh.read(length))


def _texture_ref(block: dict[str, Any], key: str) -> int | None:
    value = block.get(key)
    return value.get("index") if isinstance(value, dict) else None


def _material_usage(data: dict[str, Any]) -> dict[int, list[str]]:
    usage: dict[int, list[str]] = {}
    meshes = data.get("meshes", [])
    nodes = data.get("nodes", [])
    for node in nodes:
        mesh_index = node.get("mesh")
        if not isinstance(mesh_index, int) or not (0 <= mesh_index < len(meshes)):
            continue
        node_name = node.get("name", f"node_{len(usage)}")
        for primitive in meshes[mesh_index].get("primitives", []):
            material_index = primitive.get("material")
            if isinstance(material_index, int):
                usage.setdefault(material_index, []).append(str(node_name))
    return usage


def audit(data: dict[str, Any], names: set[str] | None = None) -> dict[str, Any]:
    usage = _material_usage(data)
    materials = data.get("materials", [])
    rows: list[dict[str, Any]] = []
    for index, material in enumerate(materials):
        name = str(material.get("name", f"material_{index}"))
        if names and name not in names:
            continue
        pbr = material.get("pbrMetallicRoughness") or {}
        fields = {
            "baseColorFactor": "baseColorFactor" in pbr,
            "baseColorTexture": _texture_ref(pbr, "baseColorTexture") is not None,
            "metallicFactor": "metallicFactor" in pbr,
            "roughnessFactor": "roughnessFactor" in pbr,
            "metallicRoughnessTexture": _texture_ref(pbr, "metallicRoughnessTexture") is not None,
            "normalTexture": _texture_ref(material, "normalTexture") is not None,
            "occlusionTexture": _texture_ref(material, "occlusionTexture") is not None,
            "emissiveFactor": "emissiveFactor" in material,
            "emissiveTexture": _texture_ref(material, "emissiveTexture") is not None,
        }
        missing: list[str] = []
        if not (fields["baseColorFactor"] or fields["baseColorTexture"]):
            missing.append("baseColor")
        if not (fields["metallicFactor"] or fields["metallicRoughnessTexture"]):
            missing.append("metallic")
        if not (fields["roughnessFactor"] or fields["metallicRoughnessTexture"]):
            missing.append("roughness")
        rows.append(
            {
                "index": index,
                "name": name,
                "usedByNodes": sorted(set(usage.get(index, []))),
                "fields": fields,
                "missing": missing,
                "visualRisk": "missing_base_color" in {f"missing_{item}" for item in missing},
            }
        )
    missing_base = [row["name"] for row in rows if "baseColor" in row["missing"]]
    return {
        "schema": "material-export-audit/1",
        "materialCount": len(materials),
        "checkedCount": len(rows),
        "missingBaseColor": missing_base,
        "status": "review" if missing_base else "ok",
        "materials": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only GLB material field audit")
    parser.add_argument("glb", type=Path)
    parser.add_argument("--names", nargs="*", default=[])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = audit(read_glb_json(args.glb), set(args.names) or None)
    result["input"] = str(args.glb.resolve())
    payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 0 if result["status"] == "ok" else 2


if __name__ == "__main__":
    raise SystemExit(main())
