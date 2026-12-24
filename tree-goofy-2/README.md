# Christmas tree — Goofy series

Christmas tree character, a companion to the [bauble](../bauble-goofy/) by AGo3D: four tiers of
branches, a smile, raised hands with three soft fingers, slipper feet and two movable eyes. It leans
the opposite way to the bauble and takes the same cap. Stands on a shelf or hangs by the cap's loop;
the parts snap together without glue.

![The bauble and the tree](preview_variants.png)

## Files

| File | What's inside | Print |
|---|---|---|
| `stl/tree_body_small_eyes.stl` | Body, 76 × 65 × 55 mm | 1, green |
| `stl/eye_small.stl` | Eyeball, Ø22 mm | 2, white |
| `stl/pupil_small.stl` | Pupil | 2, black |
| `build_tree.py` | Parametric Blender 5.0 script that builds the body; sizes and variants are at the top | |
| `preview_hands.png` | The hand shapes that were tried (`HANDS` in the script) | |

The cap is the bauble's own: the second body part on plate 2 of
[`3plate_3color_NO_AMS.3mf`](../bauble-goofy/3plate_3color_NO_AMS.3mf). To run the script, export the
bauble's parts from that project to `../bauble-goofy/stl/` as `body`, `body_part2`, `eye_a`, `eye_b`,
`pupil_a` and `pupil_b` (`.stl`).

## Printing

The body stands on its flat base and is designed to print without supports; the shallowest overhangs
are the roofs of the eye sockets and the hems of the branches, so look through those layers in the
slicer. Not test-printed yet. Lift the print off the plate by the body, not by the fingers.

Clean the sockets before pressing the eyes in.

## Fit

- Eyes: the bauble's at 85 %, not interchangeable with them. Socket R11.30, throat R10.95 for an
  R11.05 ball, so the eye snaps in with the same relative squeeze as on the bauble and turns freely.
- Cap: the joint is cut from the bauble's mesh, so the caps are interchangeable. It sits 2.2 mm deep
  in the crown.

The eyes, the cap joint and the style come from AGo3D's bauble (MakerWorld, "Goofy series – BAUBLE
Movable Eyes NOAMS CHRISTMAS").
