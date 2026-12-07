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
| [`egg-tray/`](egg-tray/) | Six-egg 2 × 3 tray matching a scanned eight-egg tray | PLA / PETG |
| [`knife-sharpener/`](knife-sharpener/) | Roller knife sharpener: body with press-fit 6202 bearings, two snap-in rollers and a 15° / 20° angle block | PETG |
| [`rat-house/`](rat-house/) | Winter house for two rats under the cage ladder, 254 × 203 mm: snow-block walls, a snap-on fish-scale roof, a brick vent with a mushroom cap and a door arch, pressed together; printed bolts and wing nuts fix it to the cage | PETG, PLA roof |
| [`bed-lamp-mount/`](bed-lamp-mount/) | Lamp arm with a Ø22 ball joint and a clamp for a 32 mm bed headboard: arm, clamp frame, socket nut, bolt and pad (Bambu P2S profile) | PETG |
| [`sony-a7c-cage/`](sony-a7c-cage/) | Cage for the Sony a7C after the SmallRig 3212, and its grip on a bottom plate | PETG / TPU |

[`tools/cura_slice/`](tools/cura_slice/) is the CuraEngine harness used to check profiles and supports.

## Conventions

- All STL files are in millimetres and already oriented for printing.
- Profiles are for a Creality Ender 3 Pro in Cura (`.curaprofile`, import via
  Preferences → Profiles → Import). Profiles that set `adhesion_z_offset` need the Z Offset Setting
  plugin from the Cura Marketplace; adjust it to your own printer.
- STLs too large for GitHub are stored zipped (`*.stl.zip`).
