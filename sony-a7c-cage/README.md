# Sony a7C cage

A printable copy of the SmallRig 3212 / 3212B cage for the Sony a7C, plus a lighter variant:
the same side grip on a bottom plate instead of the full cage. Both were fitted to a model of
the camera and checked so the camera slides in from the rear without touching anything.

| File | What |
|---|---|
| `a7c_cage.stl` | the cage in one piece, ready to print (frame + grip) |
| `a7c_cage_frame.step` / `.stl` | the cage frame alone |
| `a7c_cage_blender.blend` / `.stl` | the same cage built in Blender (frame, grip, camera stand-in, materials, view cameras) |
| `a7c_grip.step` / `.stl` | the cage's side grip alone (e.g. to print it in TPU) |
| `a7c_platform_grip.step` / `.stl` | the grip on a bottom plate, one body |
| `a7c_grip_original.step` / `.stl` | the grip fitted onto the downloaded plate, which stays untouched |

All files are in millimetres in the camera's coordinates: X across (grip side at −X), Y up
(camera bottom at 0), Z front-back (rear face of the body at 0, lens side +Z). They are not
oriented for printing yet.

## Cage

140 × 90.5 × 65.5 mm, the published size of the original. Measured on the product's four-view
photo with a millimetre grid scaled to that size, and checked against the camera:

- base: Arca-Swiss plate 38.5 mm wide, flush with the body front, a 45° dovetail groove front
  and rear; a frame round the battery door under the grip; 1/4"-20 holes, pockets and a bay for
  a flat key underneath; recess for a 1 mm rubber pad on top;
- camera screw: 1/4" through a ±2.5 mm slot (z 21…26) with a counterbore for the head;
- top bar in front of the hot shoe with 1/4"-20 ×4 and an ARRI 3/8"-16 with pin holes on the
  optical axis, two 1/4"-20 on the arm over the dials, a cold shoe open to the front;
- under the grip, the rear outer corner bevelled at ~48° (from z 4.4 on the side face to x −53.8
  on the rear face, re-measured on the bottom view) and the bevel carried up the side plate's
  rear edge; a strap slot in through the side (z 9.5…21.5) and out through the bottom round a
  2.5 mm bar; two 1 mm reliefs along the rear bottom edge;
- side columns with 1/4"-20 and 3/8"-16 rows, oblique strap slots, the side-lock slider on the
  grip side and a pocket that takes the strap lug as the camera slides in (anti-twist).

Holes are tap-drill size (5.2 mm for 1/4"-20, 8.1 mm for 3/8"-16, 2.1 mm for M2.5): tap them
or fit inserts.

## Grip

A loft through horizontal sections (`grip_sections.py` → `grip_sections.json`), one top surface
over it and R5 / R3 rounded top and bottom edges; the camera pocket is cut into it with 0.6 mm
clearance.

The cage grip (`sections` / `pockets` in the JSON) was re-measured on the four-view product
photo, scaled on the cage's own features (base, top bar, 140 mm width):

- plan outline: the grip's silhouette on the bottom view (`PLAN_CAGE`);
- side profile: the front edge on the grip-side view (`FRONT_PHOTO`): a flared lip at 56–60 mm,
  the finger groove under it (deepest at ~43 mm), the flat front below and a rounded bottom;
  each section's front is compressed in depth to follow it, the waist pulls the sides in;
- top: level across the grip and falling away towards the lens with a large radius, as on
  photos 1 and 2; the top rounding is held 0.8 mm short of the pocket where the wall is thin;
- pocket: per height, from slices of the camera model (`camera_grip_sections.py` →
  `a7c_camera_grip_sections.json`) instead of one outline for the whole grip, so it follows
  the camera grip's own finger recess.

Wherever the photo's shape would leave less than 1.2 mm over the camera model's grip, the
section is grown to keep that wall. That happens in two places, so the grip differs from the
photo there: the groove stays up to ~2 mm shallower at 36–45 mm height (camera model's grip
front 52.3–53.0 there), and the front corner on the lens side is fuller near the base. The
camera model is not exact (its grip was already 1.7 mm too deep, see below), so check on the
real camera: if its grip is slimmer there, `CAGE_WALL` and the camera sections can be revised.
Checked on the Blender model: no point of the camera grip inside the cage, 0.5 mm closest.

The camera model's grip was 1.7 mm deeper than the real camera: screen to the front of the
grip is 54.0 mm measured (55.7 in the model, Sony states 53.5). The pocket is scaled to the
measurement; `measure_grip_depth.png` shows the dimension.

`a7c_grip.step` / `.stl`, and with it `a7c_cage.stl`, are still the earlier grip built in
Fusion by `grip_fusion.py`: the Fusion connection was not available for this change. The
current grip is in `a7c_cage_blender.blend` / `.stl`. The platform and original-plate variants
keep their own sections, unchanged.

## Grip on a plate

`a7c_platform_grip` is the grip without the cage, on a bottom plate rebuilt after a downloaded
a7C plate (`grip_a7c.stl`, not included), all one body. The plate follows that plate: its
outline, the recessed seat at y = -2 with the rims the camera stands on (up to y = 0 along the
rear and side under the grip and at the right end, -0.45 along the front), the 1/4" hole on the
optical axis at z 27.4 and the Ø22 counterbore underneath. It is cut to the grip's bottom (9.5 mm
thick, the original is 17), its rear edge step is eased into a slope, and inside the grip the
pocket floor carries on at the seat's level. The grip wraps the camera's side back towards the
rear, growing out of the plate's rounded rear corner and staying under the strap lug. In the plate
zone it differs from the original by under 0.5 cm³ (the original's bottom edge is chamfered and
its right end relieved underneath; here the bottom is flat for the print bed).
132.6 × 72.5 × 60 mm, 65 cm³. It covers the battery door like the original plate.

## Grip on the untouched original plate

`a7c_grip_original` is our grip made to be united with the downloaded `grip_a7c.stl` without
changing it: the plate keeps its full 17 mm, its seat, rims and its own small grip, and the
camera sits in it where that grip lets it — 1.5 mm further back than the guess above, so its
1/4" hole is at z = 28.9. Our grip goes down to the plate's bottom, wraps the plate's own grip
with a 1.5 mm skin (flaring a little at the bottom over the plate's front lobe), runs along the
camera side to the plate's rear corner, and is hollow wherever the camera stands, so inside that
footprint only the original remains. `python platform_hybrid.py --original` places the plate,
`grip_fusion.run(ctx, 'original')` builds the grip, `python platform_hybrid.py --finish-original`
unites them into `a7c_original_grip.stl` (not in the repository: it contains the downloaded file).
Checked: every vertex of the original is on the united part's surface or inside our grip, and the
camera goes in from the rear without touching.

## Blender model

`cage_blender.py` builds the cage natively in Blender 5.2 from the same measurements: the frame
from extruded profiles and filleted outlines with boolean modifiers (Manifold solver), the grip
lofted through the `grip_sections.json` sections with R5 / R3 rounded top and bottom edges, the
camera pocket and the battery opening cut into it. `a7c_cage_blender.blend` holds the frame and
the grip as separate objects (anodised metal, pebbled rubber), a rough a7C stand-in in its own
collection (hidden in renders by default), sun lights and seven view cameras; 1 unit = 1 mm,
Z up, lens towards -Y. `a7c_cage_blender.stl` is frame + grip as one body in the cage
coordinates below, 140 × 90.5 × 65.9 mm, 80.5 cm³, watertight. Its frame matches `cage.py`'s
to 0.02 mm on average; its grip is the newer one described under Grip. `renders/` has the views.

When the third-party a7C model `D:/3d/Sony a7c/camera_sony_a7c.FBX` is on the machine (or
another path is given with `-- --camera PATH`), the script also writes
`a7c_cage_with_camera.blend`: the same scene with that camera seated in the cage. The FBX is
already in the cage's coordinates (the cage was fitted to this mesh: its lens axis is at
x 17.70, height 38.77), so it goes in as it is; the strap, lens hood and front cap are hidden
and the lens, which loses its Corona materials on import, is painted black. That file (34 MB)
and the FBX are not in the repository.

![cage](renders/hero.jpg) ![with the camera](renders/hero_right_camera.jpg)

## Rebuilding

```
blender -b -P cage_blender.py -- --export-camera-body body.stl   # camera body (needs the FBX)
python camera_grip_sections.py body.stl      # per-height camera grip slices
python grip_sections.py                      # sections for the grip loft
# in Fusion (script, or Fusion MCP):
#   grip_fusion.run(ctx, 'cage')             -> a7c_grip.step / .stl
#   grip_fusion.run(ctx, 'platform')         -> a7c_platform_grip.step / .stl
#     (needs a7c_plate.json from: python platform_hybrid.py [path/to/grip_a7c.stl])
python cage.py                               # frame STEP/STL and the one-piece cage STL
blender -b --factory-startup -P cage_blender.py -- --render   # Blender model, STL, renders/
python platform_hybrid.py --finish           # makes the platform STL watertight
```

`cage.py` needs build123d, shapely, trimesh and manifold3d. `a7c_outline_y0-62.json` is the
camera body outline the frame and the grip are fitted to.

## Not verified

- The tripod socket position. The cage slot covers z 21…26 (from the photos); the downloaded
  plate puts it at 27.4. Check on the camera before printing the cage.
- Nothing has been printed yet: print a test fit of the grip first.
