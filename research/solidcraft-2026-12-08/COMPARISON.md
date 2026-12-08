# SolidCraft — setup in this repo, and comparison vs the existing tools

Date: 2026-12-08 · SolidCraft **0.58.0** (release 2026-12-07, commit `4fffc659fa86`)
· Repo: <https://github.com/tangency-labs/solidcraft> (MIT OR Apache-2.0; branding separate)

## What was installed where

| Piece | Location | How |
|---|---|---|
| Desktop app + CLI (portable ZIP) | `C:/Users/tukum/Blender/solidcraft-0.58.0-windows-x64-portable/solidcraft-0.58.0-windows-x64-portable/` (`solidcraft.exe` 0.58.0, `solidcraft-cli.exe`) | GitHub release asset, **SHA-256 verified** against `SHA256SUMS.txt` before extraction (`6bbdc565…2950`). Portable = no admin MSI install. Windows binaries are **unsigned** (upstream docs): expect a SmartScreen prompt on first GUI launch. |
| OpenCode MCP (this repo) | `opencode.json` at repo root → `solidcraft` server, headless, `--allow-path …/research/solidcraft-2026-12-08/mcp-out` | Project-scoped, so any agent opening this repo gets the 8 core SolidCraft tools. Writes are confined to the eval `mcp-out/` dir. |
| Bridge probe | `research/solidcraft-2026-12-08/export_to_solidcraft.py` | Compiles a homedesign spec and emits every wall fragment / floor slab / tread as a `solid.box` command script. Probe only — not wired into the `homedesign` CLI. |

Not installed: the Rust source tree (no cargo on this machine; 33k commits — vendoring
that into a Python repo would be wrong), and the 0.53.0 PyPI wheel initially tried via
`uvx`/`uv tool install` (removed again: PyPI lags the releases — 0.53.0 vs 0.58.0).

Launch the GUI: `…\solidcraft.exe` (add `--control 7878` + enable
Preferences → Assistant → "Let AI agents connect" to bridge MCP to the open window
instead of a headless session). Update = download the next portable ZIP, verify its
SHA-256, swap the folder. Headless CLI needs nothing else.

## Measured probes (this machine: i5-8250U, Intel UHD 620, 2018 driver, CPU-only rendering)

| Probe | Result |
|---|---|
| Command registry | `solidcraft-cli commands` → **1,124 commands** (820 enabled in an empty design). Same command set drives GUI, CLI scripts and MCP. |
| Analytic smoke (`analytic-box.json`: XY sketch 40×30, extrude 20) | 3 commands in **64 ms** total; `eval` of the exported STEP returns **exactly 24,000 mm³**, 6 faces. |
| Bridge: `spec/examples/tubehouse-mini.json` → 121 `solid.box` commands (walls w/ openings subtracted + floor slabs − voids + treads; roof/joinery/furniture out of scope) | Kernel time **2,988 ms** summed; full `run` incl. STEP (**708,143 B**) + GLB (**180,916 B**) + `.sc` save (**115,443 B**) = **29.5 s wall**. SolidCraft's measured total volume **71,629,250,000 mm³** and bbox **x[−100,4100] y[−100,12100] z[−50,9200]** match the Python-side box sums **exactly** (121 bodies, 726 faces, all closed). |
| Snapshot PNG (iso, 1280×960) | Rendered by the **GPU renderer** — `solidcraft-cli gpu` picks the UHD 620 Vulkan/DX12 hardware tier (Blender 4.5 EEVEE Next is unusable on this iGPU; SolidCraft is not). Flat-shaded product view, correct openings/partitions. |
| MCP handshake (`mcp_probe.py`, fresh stdio process) | `initialize` → server 0.58.0 headless; `tools/list` → 8 core tools; `solid.box` 50×40×30 measured **exactly 60,000 mm³**; STEP export into the allow-path only. Also verified live in this session via the project `opencode.json` (inspect/find_commands answered). |
| Same fixture through the existing pipeline (`homedesign build tubehouse-mini`) | **155.0 s** for plans set + `.blend` + 2 furnished/textured preview renders. (Flagship `contractor-as-drawn`: ~45 min for the 12-view final EEVEE gallery; Cycles CPU ≈17 h estimated at 512 spp.) |

## Comparison

| Dimension | homedesign + Blender 4.1 (current, this repo) | FreeCAD pipeline (retired, `docs/archive/`) | SolidCraft 0.58 (new) |
|---|---|---|---|
| Domain model | Architecture semantics: rooms, storeys, openings, stairs, finishes, checks (Blondel, daylight, support…) | Generic CAD; semantics lived in the deleted generator scripts | Generic parametric CAD parts/assemblies/sheet-metal; **no building semantics** |
| Geometry kernel | None — boolean-free box fragments (`rects.wall_face_fragments`); boxes/bevels only | OCCT B-rep | Own Rust B-rep (SMLib, per `measured_by`) + own constraint solver; watertight tessellation, fillet/chamfer/shell/loft/sweep/threads, assemblies |
| Parametric editing | Spec JSON → recompile (hash-stamped model) | Feature tree in FreeCAD | Feature timeline + parameters with unit expressions; change a value, model rebuilds |
| Exchange formats | SVG/DXF drawings, `.blend`, GLB mesh + viewer, A3 PDF brief. **No STEP/IGES** | STEP etc. via OCCT | STEP AP242, IGES, 3MF, STL, OBJ, GLB in/out; `.sc` design containers; URDF for assemblies |
| Drawings | Full construction set: plans/elevations/sections with dimensions, level tags, title blocks, schedules | None (was export-only) | Current-view DXF export + drawing checks; **no automatic dimensioned plan/elevation/section set** |
| Rendering | Photoreal path: legacy EEVEE 4.1 pinned (4.5 EEVEE Next renders blood-red on this iGPU), Cycles CPU-only slow, PBR textures/HDRI/furniture assets | None usable headless here | GPU (Vulkan/DX12) product viewport + PNG snapshots on this exact iGPU; flat fixed lighting, metalness/roughness/IOR, **no textures/HDRI/photoreal path** (upstream: "not implemented") |
| Automation | Python CLI; Blender invoked headless per build; BlenderMCP GUI addon (local fork, fragile) | FreeCAD MCP addon (deleted with pipeline, commit `8a8e206`) | CLI scripts = same commands as GUI; **built-in MCP server** (headless or bridged, path-scoped) — agent-native by design |
| Hardware fit here | Works only pinned to Blender 4.1.1 legacy EEVEE; Cycles has no GPU device | Heavy install; was the stated reason for retirement | Runs well: hardware GPU tier selected, analytic part in 64 ms, 121-body house structure in 3 s of kernel time |
| Maturity / licence | This repo, 329 tests passing | Archived 2026-08-01, kept for reference | Pre-1.0 but fast-moving (0.58.0 released 2026-12-07; 20.4k★); MIT OR Apache-2.0 |

## What SolidCraft does *not* replace here

- **The drawing set and brief.** No dimensioned SVG/DXF plan set, no A3 architect
  brief, no fidelity ledger — `plan2d`/`elevation`/`pdf` have no equivalent.
- **Renders and the viewer.** No PBR texture/HDRI pipeline, no furniture planners or
  asset library, no three.js floor viewer. Its snapshot is a CAD viewport, not a
  client render.
- **Building semantics.** A bridged house is 121 loose box bodies named
  `wall_F0_W001_0`… — no rooms/storeys/openings to schedule or check. Editing at
  house scale (join semantics for touching fragments, reattachment after parameter
  changes) is untested by this probe.
- **Stability.** 0.x with rapid releases (PyPI wheel already 5 minors behind the
  release); upstream warns command schemas are *not* pinned by the MCP protocol
  revision. Pin 0.58.0 and re-run the probes in this folder on every upgrade.

## Recommendation

Adopt SolidCraft as a **complementary downstream CAD kernel**, not a replacement:

1. Keep the homedesign spec/compiler as the source of truth (drawings, checks,
   renders, brief, publish chain all stay on Blender 4.1).
2. Use the bridge when a deliverable needs real CAD: STEP/B-rep handoff, exact
   mass properties, or client-side editing. To adopt, promote
   `export_to_solidcraft.py` into `src/homedesign/` with a test asserting the
   volume/bbox identity measured here.
3. Use the MCP server (already registered in `opencode.json`) for agent-built
   parts and details — brackets, joinery, site furniture, small mechanisms —
   where its `measure`-verified parametric modelling beats emitting Blender boxes.
4. Revisit only if upstream ships textured/photoreal rendering or architectural
   drawing output; until then Blender remains the presentation path.

## Reproduce

```powershell
$cli = 'C:/Users/tukum/Blender/solidcraft-0.58.0-windows-x64-portable/solidcraft-0.58.0-windows-x64-portable/solidcraft-cli.exe'
& $cli run research/solidcraft-2026-12-08/analytic-box.json --out analytic-box.step
python -X utf8 research/solidcraft-2026-12-08/export_to_solidcraft.py spec/examples/tubehouse-mini.json research/solidcraft-2026-12-08/tubehouse-mini.sc.json
& $cli run research/solidcraft-2026-12-08/tubehouse-mini.sc.json --out tubehouse-mini.step --out tubehouse-mini.glb --save tubehouse-mini.sc
& $cli snapshot research/solidcraft-2026-12-08/tubehouse-mini.sc --out tubehouse-mini.png --view iso
python -X utf8 research/solidcraft-2026-12-08/mcp_probe.py $cli research/solidcraft-2026-12-08/mcp-out
```

Artifacts in this folder: `analytic-box.step`, `tubehouse-mini.{sc,step,glb,png}`,
`*‑measure.json`, `analytic-box.json`, `tubehouse-mini.sc.json`, `export_to_solidcraft.py`,
`mcp_probe.py`, `mcp-out/mcp-probe-box.step`.
