# 3D models

3D-printable models designed or prepared in Autodesk Fusion, each with its print
profiles. Every project lives in its own folder with a README that describes the model
and how to print it.

| Folder | Model | Material |
|---|---|---|
| [`citroen-cold-air-intake/`](citroen-cold-air-intake/) | Cold air intake duct for a Citroën engine bay: three parts, a clip and a mouth stencil | PETG |
| [`window-stop/`](window-stop/) | 98.5 × 71 × 25 mm lattice window stop | PETG |
| [`oralb-holder/`](oralb-holder/) | Wall holder for four Oral-B brushes with the chargers and cords hidden inside: wall plate, base and slide-off cover, plus a cradle fit test (Bambu P2S profile) | PETG |
| [`naruto/`](naruto/) | 120 mm Naruto figurine | PLA |
| [`sherlock/`](sherlock/) | 75 mm Sherlock bust on a podium | PLA |
| [`skeleton/`](skeleton/) | Print-in-place skeleton plate, 100 / 70 / 50 % | PLA |
| [`bed-lamp-mount/`](bed-lamp-mount/) | Lamp arm with a Ø22 ball joint and a clamp for a 32 mm bed headboard: arm, clamp frame, socket nut, bolt and pad (Bambu P2S profile) | PETG |
| [`sony-a7c-cage/`](sony-a7c-cage/) | Cage for the Sony a7C after the SmallRig 3212, and its grip on a bottom plate | PETG / TPU |
| [`bar-chew-guard/`](bar-chew-guard/) | Snap-on C-section chew guard for a Ø15 wooden bar, 250 mm, plus fit-test rings (Bambu P2S profile) | PETG |
| [`snowflake/`](snowflake/) | 26 × 29 mm snowflake ornament from a snowflake chain, with hanging loops lying on the bed; a variant with rings on the ray tips | PLA |
| [`hex-shelf/`](hex-shelf/) | 235 × 250 × 200 mm stand shelf: a plate with 11 × 12 hex holes on three V-braced frames with flat-cut feet, filleted joints, parametric SolidCraft model | PETG |
| [`cotton-pad-dispenser/`](cotton-pad-dispenser/) | Closed wall dispenser for Ø60 cotton pads: round tube with a bottom dispensing window, mounted with 12 mm silicone tape, and a round push-in lid; parametric SolidCraft model | PETG |
| [`bauble-goofy/`](bauble-goofy/) | Goofy-series Christmas bauble with two movable eyes, by AGo3D: Bambu Studio project, three single-colour plates for a printer without AMS | PLA |
| [`tree-goofy-2/`](tree-goofy-2/) | Christmas tree companion to the Goofy bauble: movable eyes, raised hands, the same cap; parametric Blender script | PLA |

[`tools/cura_slice/`](tools/cura_slice/) is the CuraEngine harness used to check profiles and supports.

## Conventions

- All STL files are in millimetres and already oriented for printing.
- Profiles are for a Creality Ender 3 Pro in Cura (`.curaprofile`, import via
  Preferences → Profiles → Import). Profiles that set `adhesion_z_offset` need the Z Offset Setting
  plugin from the Cura Marketplace; adjust it to your own printer.
- STLs too large for GitHub are stored zipped (`*.stl.zip`).
