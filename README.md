# freecad-blender (`homedesign`)

Pure-Python and headless-Blender home-design generator for 4x25m Vietnamese tubehouses. A JSON house specification compiles into a geometric model and outputs 2D architectural drawings (SVG/DXF), headless Blender renders, interactive GLB web viewers, and architect-brief PDFs.

The original FreeCAD pipeline is retired and archived under `docs/archive/`. All active code lives in the `homedesign` Python package.

## Pipeline

```mermaid
flowchart LR
    Spec["JSON Spec (spec/)"]
    Comp["homedesign Compiler and Checks"]
    CAD["2D Plans, Elevations, Sections (SVG / DXF)"]
    Blend["Headless Blender (src/homedesign/blender/)"]
    Out["Renders, GLB Web Viewers (docs/), PDF Brief"]

    Spec --> Comp
    Comp --> CAD
    Comp --> Blend
    Blend --> Out
```

- A SolidCraft 0.58 probe sits beside this pipeline, not in it: `research/solidcraft-2026-12-08/` bridges a homedesign spec to SolidCraft CAD commands, and `opencode.json` registers its MCP server. The comparison with this pipeline is in `research/solidcraft-2026-12-08/COMPARISON.md`.

## Repository layout

| Path | Purpose |
|---|---|
| `src/homedesign/` | Core Python package (compiler, validation checks, 2D plan/elevation/section exporters, camera fitting, PDF export) |
| `src/homedesign/blender/` | Headless Blender scripts (`build_scene`, materials, joinery, railings, roof, procedural furniture) |
| `spec/` | House design JSON specifications |
| `scripts/` | Utility scripts (`regen_viewer.py`, `make_share_pack.py`, `fetch_assets.py`, `sale_waterfall.py`) |
| `docs/` | Published interactive 3D viewers (`tubehouse-dream.html`, `contractor-as-drawn.html`), construction review pages, and `lessons-learned.md` |
| `tests/` | Automated geometry, drawing, and PDF regression suite |
| `reports/` | Render fidelity reports and contractor drawing reviews |

## Setup and usage

Requires Python 3.11+ and Blender 4.1+ (for 3D scene building and renders; `bpy` is executed via `blender --background --python ...`).

```powershell
pip install -e ".[dev]"
homedesign --help
```

Run tests and linter:

```powershell
pytest
ruff check .
```

- SolidCraft is optional and separate: the setup above does not change. Its MCP server is configured in `opencode.json` at the repo root, and `research/solidcraft-2026-12-08/COMPARISON.md` lists the probe commands to reproduce the check.
