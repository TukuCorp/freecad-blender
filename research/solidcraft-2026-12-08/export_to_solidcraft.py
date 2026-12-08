"""Bridge probe: homedesign compiled model -> SolidCraft command script.

Every structural box the Blender builder would emit for walls (boolean-free
fragments, openings already subtracted), floor slabs and stair treads becomes
one `solid.box` command. Roof, joinery, furniture and finishes are out of
scope for this probe (see COMPARISON.md).

Usage:
    python export_to_solidcraft.py <spec.json> <out-script.json>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from homedesign.compiler import compile_spec  # noqa: E402
from homedesign.constants import (  # noqa: E402
    FLOOR_SLAB_THICKNESS_MM,
    OPEN_ROOM_TYPES,
)
from homedesign.rects import subtract_rects, wall_face_fragments  # noqa: E402

TREAD_THICKNESS_MM = 50.0  # mirrors build_scene.build_floors_and_stairs (0.05 m)


def model_boxes(model) -> list[dict]:
    """All boxes, in millimetres: name + min corner (x, y, z) + size (w, d, h)."""
    boxes: list[dict] = []
    data = model.to_dict()
    for storey in data["storeys"]:
        base_z = storey["base_z"]
        room_types = {r["id"]: r["type"] for r in storey["rooms"]}
        opening_wall_ids = {o["wall_id"] for o in storey["openings"]}

        # Walls: same skip rule and fragment math as blender/build_scene.build_walls.
        for wall in storey["walls"]:
            if (
                wall.get("room_id")
                and room_types.get(wall["room_id"]) in OPEN_ROOM_TYPES
                and wall["id"] not in opening_wall_ids
            ):
                continue
            span = wall["h"] if wall["orientation"] == "vertical" else wall["w"]
            holes = [
                (o["offset_mm"], o["sill_mm"], o["width_mm"], o["head_mm"] - o["sill_mm"])
                for o in storey["openings"]
                if o["wall_id"] == wall["id"]
            ]
            for i, (fs, ft, fw, fh) in enumerate(wall_face_fragments(span, storey["height_mm"], holes)):
                if wall["orientation"] == "vertical":
                    x, y, w, d = wall["x"], wall["y"] + fs, wall["thickness"], fw
                else:
                    x, y, w, d = wall["x"] + fs, wall["y"], fw, wall["thickness"]
                boxes.append({
                    "name": f"wall_{wall['id']}_{i}",
                    "x": x, "y": y, "z": base_z + ft, "w": w, "d": d, "h": fh,
                })

        # Floor slabs: room rects minus floor voids (build_floors_and_stairs).
        voids_mm = [(v["x"], v["y"], v["w"], v["d"]) for v in storey.get("floor_voids", [])]
        for room in storey["rooms"]:
            r = room["rect"]
            fragments = (
                subtract_rects(r["x"], r["y"], r["w"], r["d"], voids_mm)
                if voids_mm
                else [(r["x"], r["y"], r["w"], r["d"])]
            )
            for i, (fx, fy, fw, fd) in enumerate(fragments):
                boxes.append({
                    "name": f"floor_{room['id']}_{i}",
                    "x": fx, "y": fy, "z": base_z - FLOOR_SLAB_THICKNESS_MM,
                    "w": fw, "d": fd, "h": FLOOR_SLAB_THICKNESS_MM,
                })

        # Stair treads: 50 mm boxes under each tread top (compiler z is absolute).
        stairs = storey.get("stairs")
        if stairs:
            for i, t in enumerate(stairs["treads"]):
                boxes.append({
                    "name": f"tread_{storey['level']}_{i}",
                    "x": t["x"], "y": t["y"], "z": base_z + t["z"] - TREAD_THICKNESS_MM,
                    "w": t["w"], "d": t["d"], "h": TREAD_THICKNESS_MM,
                })
    return boxes


def to_script(boxes: list[dict]) -> dict:
    return {
        "commands": [
            {
                "command": "solid.box",
                "params": {
                    "length": b["w"],
                    "width": b["d"],
                    "height": b["h"],
                    "corner": [b["x"], b["y"], b["z"]],
                    "body_name": b["name"],
                },
            }
            for b in boxes
        ]
    }


def expected_totals(boxes: list[dict]) -> dict:
    volume = sum(b["w"] * b["d"] * b["h"] for b in boxes)
    bbox = {
        "x": [min(b["x"] for b in boxes), max(b["x"] + b["w"] for b in boxes)],
        "y": [min(b["y"] for b in boxes), max(b["y"] + b["d"] for b in boxes)],
        "z": [min(b["z"] for b in boxes), max(b["z"] + b["h"] for b in boxes)],
    }
    return {"boxes": len(boxes), "volume_mm3": volume, "bbox_mm": bbox}


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 2:
        print(__doc__)
        return 2
    spec = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    model = compile_spec(spec)
    boxes = model_boxes(model)
    out = Path(argv[1])
    out.write_text(json.dumps(to_script(boxes), indent=2), encoding="utf-8")
    print(json.dumps(expected_totals(boxes), indent=2))
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
