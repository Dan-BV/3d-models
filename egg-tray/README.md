# Six-egg tray

A 2 × 3 egg tray made to stand next to an existing eight-egg (2 × 4) tray. Its shape was
measured from a 3D scan of that tray and corrected to the real tray (width 110 mm, egg hole
Ø40.5 mm, 9 mm between cells along the length): same hole size and pitch, the same width, walls and end
lobes, only one column of holes shorter.

| | |
|---|---|
| Size | 160.2 × 110 × 23.5 mm |
| Holes | 6 × Ø40.5 mm through, 9 mm web between cells along (pitch 49.5 × 50.2 mm), with a rounded bead 2 mm above the plate |
| Plate | 4 mm |
| Walls | 3.8 mm thick; long sides 14.5 mm high, end lobes 23.5 mm with a 10 mm dip and a notch in the middle |

## Files

- `egg_tray6.stl`: ready to print, mm, Z up, lying flat on the plate side.
- `egg_tray6.step`: solid for editing.
- `egg_tray6_fusion.py`: Fusion script that builds the model with all parameters at the top
  (`NX`, `NZ` change the number of holes).

## Printing

PETG on a Bambu Lab P2S (0.4 mm nozzle), plate side down, no supports.
`Egg tray 6 - 0.20mm @BBL P2S.json` is the process preset: it inherits 0.20mm Standard and sets
3 walls, 5 bottom / 4 top layers, 15 % gyroid infill, 0.15 mm elephant-foot compensation (keeps
the Ø40.5 holes true at the bed), seam at the back and no brim.

1. In Bambu Studio go to **File → Import → Import Configs…** and select the JSON.
2. Pick the printer *Bambu Lab P2S 0.4 nozzle*, your PETG filament and the process
   *Egg tray 6 - 0.20mm @BBL P2S*.
3. Textured PEI plate, no glue. On a smooth plate use a glue stick so PETG does not tear the coating.
