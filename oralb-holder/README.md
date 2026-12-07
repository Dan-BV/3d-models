# Oral-B holder for four brushes

A holder for four Oral-B electric toothbrushes and their 3757 inductive chargers, made from
the original three-brush holder (`oralb3_original.stl`). The original is cut into slot cells
and put back together at a 60 mm pitch instead of 70 mm, with a fourth slot and without the
pins between the slots; its base, charger seats, clips, wall-mount rails and all roundings
stay as they were. A slope, one piece with the body, covers the chargers, and under every
hole a bore brings the brush onto the charger peg.

![Sections through a brush and between two slots](renders/oralb4_section.png)

## Part

`oralb4_body.stl`: 240 × 81.5 × 100.3 mm, millimetres, Z up, standing on its base as it
prints. It fits the 256 × 256 mm bed of a Bambu Lab P2S.

- **Body.** The original's cells are identical at ±30 mm from a slot, so they join without
  a step: the left end, two middle cells and the right end. The pins between the slots
  were outside those cells and are gone.
- **Slope.** It runs 28° from the corner of the clip gussets (z 54 mm) down to the front top
  edge of the base (27 mm); its side and front edges are rounded R5, as the vertical
  edges of the wall. It starts below the base's top
  fillet, where the base sides are still vertical, so the base and the slope form one flat
  face with no groove; at the ends it also fills the rounded front corner of the wall end
  below the slope, so each end is one flat face. It is solid: the slicer fills it with
  infill, and the gussets under the clips disappear into it.
- **Clips.** Each clip (cup and the bracket under it) is rebuilt as one smooth piece. In
  plan it is the cup's outer circle (Ø33.5) joined to the 20 mm pillar with a rounded
  inside corner; from the side its underside is one curve, a quarter ellipse from the
  corner of the wall and the slope that levels out at the front end of the cup (z 85.3).
  Every convex edge is rounded R4 by a true offset (shrunk by 4 mm, grown back with a
  4 mm ball), so the bracket sweeps into the cup and the cup's bottom edge is rounded with
  it. The brush bore (Ø29.2) and the front opening (42°–138°) are the original's; the two
  ends of the C have round noses. Where the bore leaves only the thin ring, the rounding
  would lift its bottom by up to 1 mm; the build measures that and lowers the profile
  there, so seen from the side the underside is the arc to within 0.2 mm. The underside
  under the cup is nearly level and prints
  on supports.
- **Over each seat.** A pocket as wide as the seat hole (+0.25 mm) leaves 1.5 mm above the
  charger top. From its roof a round bore follows the handle with 0.75 mm of radial
  clearance up through the slope, so the brush foot is guided all round right above the
  peg, whichever way the brush is turned: 10 mm of bore at the front, 24 mm at the back,
  and the clip above.
- **Chargers and cables.** As in the original: the chargers snap into the seats from
  below, the cables leave backwards under the wall-mount rails.

Proxy models of the charger and the brush (`proxies.py`) check the fit. The charger follows
the seat hole (24.5 mm tall, its top 4 mm above the seat, peg copied from the original
pins); the brush is an Oral-B Vitality Pro: Ø25 × 3 mm foot, widening to 29.5 × 28 mm
92 mm above the foot, the rest estimated. Neither clashes with the body, apart from
0.08 cm³ of the seat latches gripping the charger.

## Files

| File | What |
|---|---|
| `holder4.py` | Builds `oralb4_body.stl` from `oralb3_original.stl`, checks clearances (`python holder4.py`) |
| `oralb3_original.stl` | The original three-brush holder, 200 × 81.5 × 100.3 mm |
| `proxies.py` | Charger and brush proxies, the handle sections the tunnels follow |
| `concepts.py` | The rough variants A–D the slope was chosen from |
| `oralb_fit_test.stl` | The printed single-brush fit test the seat and clip come from, 58 × 71.5 × 100.3 mm |
| `oralb_single_test.stl` | The full middle slot of the three-brush holder, 80 × 81.5 × 100.3 mm |
| `trim_test.py` | Makes `oralb_fit_test.stl` from `oralb_single_test.stl` |
| `OralB test - 0.20mm @BBL P2S.json` | Bambu Studio process preset for the P2S with a 0.4 mm nozzle |

Python scripts need `trimesh` and `manifold3d`.

## Printing (Bambu Lab P2S, Bambu PLA Basic)

1. In Bambu Studio choose the printer **Bambu Lab P2S 0.4 nozzle** and the filament
   **Bambu PLA Basic @BBL P2S**. Use the stock filament preset as is.
2. Go to **File → Import → Import Configs…** and select `OralB test - 0.20mm @BBL P2S.json`.
   The preset appears under user presets in the Process list.
3. Load `oralb4_body.stl`; it already stands as it should print.

The preset is based on `0.20mm Standard @BBL P2S` and changes the following:

| Setting | Value | Why |
|---|---|---|
| Layer height | 0.20 mm | |
| Walls / top / bottom | 3 / 4 / 4 | stiffer clips and tunnels |
| Infill | 12 % gyroid | |
| Supports | on, tree (auto), 35°, not limited to the build plate | the cups of the clips, the wall-mount rails and the pocket roofs over the chargers |
| Seam | back | the seam stays on the wall side |
| Brim | auto | |

Plate: Textured PEI or Cool Plate SuperTack, as the PLA Basic preset expects.

# Wall holder with the chargers inside

A second, wall-mounted design after the concept renders: a closed box with a sloped top and
four round openings, in three parts. All four chargers are hidden inside, and their cords leave
through the back wall into a channel behind it, where they run together as one bundle. It is
built in Fusion by `wall_holder_fusion.py`. The charger sizes are measured: 46.7 mm wide,
59.7 mm long without the cord tab, 24.3 mm tall, with a 30 × 3.6 mm tab at the back. Its
outline is the scan's from the Fusion design, scaled to those sizes. The brush handle is
measured too: Ø25 at the bottom, 28 × 29.3 mm at 97 mm up, 30.4 × 31.3 mm at 131 mm up. The plug
(44 × 35 × 13 mm) comes from the scan.

![Wall holder with the four reference brushes](renders/wall_holder.png)

## Parts

- **Wall plate.** Screwed to the wall.
- **Base** (back wall and bottom plate). Slides down onto the plate and carries the chargers.
- **Cover** (front, sides and sloped top with the brush tubes). Slides down onto the base on
  two dovetail rails and closes the box right up to the wall.

To clean out water and toothpaste, take the brushes out, lift the cover about 150 mm and take
it off forwards; the chargers and their cords stay where they are. Lifting the base 30 mm takes
the rest off the wall.

| File | Part | Size | Prints |
|---|---|---|---|
| `wall_holder_cover.stl` | Cover | 222 × 81 × 175 mm | standing on its open bottom, as exported |
| `wall_holder_base.stl` | Base: back wall + bottom plate | 217 × 78 × 165 mm | standing on its plate, as exported |
| `wall_holder_plate.stl` | Wall plate | 180 × 33 × 6 mm | flat on its back, as exported |
| `wall_holder_cradle_test.stl` | Fit test: one cradle with its spring tongues, its piece of the plate and 10 mm of the back wall with the cord slot | 52 × 72 × 18 mm | flat on its plate, as exported |
| `wall_holder.step` | All three bodies, as assembled | | |
| `wall_holder_fusion.py` | Builds the component "Wall holder" in the active Fusion design | | |

- **Overall.** 222 × 81 mm in plan, front corners R30. The back is 175 mm high and the front
  94 mm, and the top is a 45° slope with R2 edges (sharp where it meets the wall). The slots
  are at a 54 mm pitch, 45.8 mm from the wall. The cord tab ends 2.3 mm in front of the
  base's back wall, clear of the corner fillet. Seen from above, the openings keep about 18.7 mm
  to the front edge (the charger's length sets that) and 13.5 mm to the sides.
- **Cover.** 2.4 mm walls, open at the bottom and at the back. Its sides and roof run right up
  to the wall, so they hide the base's back wall and the cord channel behind it. Under each
  Ø33 opening (R2.5 lead-in) a tube runs down to 4 mm above the charger top. At its bottom a
  Ø26.5 ring centres the Ø25 brush foot over the peg (0.7 mm play), widening in a 10 mm cone
  to the bore. Under the roof the handle is at most about 30.7 mm wide, so it keeps at least
  1.3 mm of clearance all round.
- **Wall plate.** 180 × 33 × 6 mm, after the original holder's plate (`2.stl` in the source
  set), only thinner. It takes two countersunk Ø4 wood screws at x ±45. In its front are three
  vertical dovetail grooves (x −70, 0, +70; 10 mm wide at the face, 45° flanks, 4 mm deep). The
  grooves are open at the top; their floors slope up at 45° toward the wall, matching the
  tongues' undersides. Its top is 158 mm above the
  holder's bottom edge.
- **Base.**
  - Back wall: 4 mm thick, standing 6 mm off the wall, with its top under the cover's roof.
    Three dovetail tongues on its back slide down into the plate's grooves (0.3 mm clearance)
    and sit on the sloped groove floors.
  - Bottom plate: 3 mm, inside the cover walls with 0.25 mm all round.
  - Gussets: three 5 mm gussets tie the plate to the back wall in the webs between the cord
    holes (x 0 and ±55), 20 mm along the plate (stopping short of the cradles) and 90 mm up
    the wall. They carry the weight
    of the chargers and brushes.
  - Stiffening rib: a 6 × 4 mm rib runs along the front of the back wall just above the cord
    holes (31 mm up). It ties the webs together and gives back the stiffness the holes take
    away.
  - Inside corners are rounded where they carry load:
    - back wall to plate R2.2 (R3 would touch the cord tabs), gussets to the wall R2.2, gussets
      to the plate R1.5;
    - a 3.5 mm 45° chamfer under the rib, which also takes away its overhang in print;
    - cradle walls to the plate R1.5, inside and out (the charger's own bottom edge is R4);
    - spring tongue roots R1;
    - in the cover, the rail posts to the side walls R2.
  - Mating faces stay sharp: dovetails, grooves and clamp pins only have their lead-in
    chamfers.
- **Cords.** Behind each charger a 44 × 18 mm obround hole (11–29 mm up) goes through the
  back wall, behind the cord tab. The holes start at the height of the cradle walls, so a plug
  slides straight in over the cradles and through. Under each hole a 6 mm slot runs down to
  the plate, right behind the tab. The cord leaves the tab level and goes straight out through
  it; the corner fillet is cut away in front of the slot. The inner two holes sit 2 mm outboard of their chargers (x ±29), so there is
  room for the channel between them; the outer two sit right behind theirs (x ±81). A plug goes through a hole end first. Behind the back
  wall, the 6 mm gap to the wall holds the cords:
  - Each cord comes out of its hole, loops up over a T-hook (x ±45 at 65 mm up for the inner
    chargers, x ±100 at 95 mm for the outer ones), and comes down into the channel. Any slack
    winds round the hooks.
  - The channel runs down the middle from 50 mm to the bottom edge. Two strips with 3.5 mm
    lips leave it 16 mm wide, so the four cords (Ø3.7) lie in it flat, side by side, and leave
    at the bottom as one bundle.
  - Hooks and strips stop 0.5 mm short of the wall. Behind the lips there is 4.3 mm for the
    cords.
  - The upper hooks sit outboard of the wall plate, so they do not stop the base lifting off.
- **Charger cradles.** Each charger clicks into a cradle on the plate:
  - The wall is 2 mm thick and 8 mm high and follows the charger's widest outline, 0.3 mm
    off it. It has a 33 mm notch at the back for the 30 mm cord tab, and at the front it is
    trimmed to the plate edge (about 2 mm left there).
  - On both long sides a spring tongue (1.6 × 10 mm, 15 mm tall) carries a hook. The hook
    sits 14 mm up, on the charger's side where it already tapers (about 9° per side above its
    widest band).
  - Seated, the hooks squeeze the charger by about 0.1 mm and press it down onto the plate.
    Pushing it in or pulling it out bends each tongue at most about 0.6 mm (well under 1 %
    strain).

![The chargers clicked into their cradles](renders/wall_holder_chargers.png)

![Cradle fit test: print it first to check the charger clicks in and its cord leaves straight back](renders/wall_holder_cradle_test.png)
- **Rails.** Two vertical dovetail rails on the front of the back wall (x ±103.6, 5 → 7.5 mm
  wide, 4 mm deep) run from 33 mm up to 150 mm. They start above the cord holes and the rib,
  so the outer holes can sit right behind their chargers. They slide in grooves in two 12 × 10 mm
  posts that run up inside the cover's back corners into its roof.
  - The clearance is 0.3 mm per side, and the rail tops and groove mouths have 0.8 mm lead-in
    chamfers.
  - The grooves are closed at the top, so the cover hangs on the rail tops with its bottom
    edge level with the plate.
- **Top clamps.** Two Ø4 pins on the back wall (x ±40, 150 mm up) have 45° conical heads.
  - Two tabs under the cover's roof come down in front of them, each with a slot open at the
    bottom and a wedge on its front face (1.9 → 2.9 mm thick).
  - In the last 3 mm of the cover's travel the pin heads run up the wedges; seated, they
    squeeze the tabs 0.15 mm against the back wall, which takes up the rails' play.
  - Above the pin head a 45° gusset ties each tab into the roof.
- **Checked in the model:**
  - nothing overlaps when assembled, apart from the intended squeeze at the clamp pins and the
    charger hooks;
  - the cover lifts straight up and is free to come forward only after about 148 mm;
  - the base lifts off the plate after 30 mm, and while its tongues are in the grooves it
    cannot come forward;
  - a plug (44 × 35 × 13 mm, R2 corners) pushed straight in from inside the box passes over the
    cradles and through every cord hole;
  - a Ø4 cord runs straight back from each tab through its slot;
  - the base lifts off the plate without the hooks catching on it;
  - the tubes clear the chargers all the way up.

![The base from behind: mount tongues, T-hooks, the cord channel and the cord holes](renders/wall_holder_back.png)

![The base with its cradles, rails, clamp pins, gussets and stiffening rib](renders/wall_holder_base.png)

![Rounded inside corners at the gussets, the back wall and the cradles](renders/wall_holder_fillets.png)

Printing on the Bambu Lab P2S (0.4 nozzle): `Wall holder - 0.20mm @BBL P2S.json` is a process
preset based on `0.20mm Standard @BBL P2S` (import it through File → Import → Import Configs…).
It sets 3 walls, 4 top and bottom layers, 15 % gyroid infill, the seam at the back, no
supports and no brim. The stock `0.20mm Standard @BBL P2S` works as well, as long as supports
are off. PETG suits the spring tongues and the bathroom better than PLA; print the fit test in
the same filament as the final base.

Print `wall_holder_cradle_test.stl` first, flat on its plate as exported: it needs no supports
(the hooks have 45° ramps on both sides). Check that the charger clicks in, sits without play,
comes out with a firm pull, and that its cord leaves straight back through the slot.

Print the cover standing on its open bottom with tree supports (auto): only the tube bottoms
(31.5 mm up) and the clamp tabs under the roof (136 mm up) start in mid-air; the 45° roof itself
prints without them. The base prints
standing on its plate, so the cradles and tongues come out vertical. The clamp pins point
forward; their heads are 45° cones, and under each pin a narrow 45° wedge (it passes through
the clamp tab's slot) carries it, with the head's underside roofed off at 45° beside it. The
undersides of the mount tongues, the T-hooks and the rail ends rise at 45° from the wall too,
so nothing starts in mid-air and the base needs no supports. The wall plate prints flat on its back; its
groove flanks are 45° overhangs.

# Closed wall box with the chargers inside (`box4_*`)

The second variant follows the "box" concept: a white wall box with four holes in a flat
top, a front that leans out towards the top, and the four chargers and their cables
**inside**. Only one mains cable leaves the box. It is built around the brush and charger
models of the design Blender scene (`scene/*.stl`: charger, handle and head in the local
frames of the scene objects).

![Assembly](renders/box4_iso.png)
![Cutaway: the chargers on the shelf](renders/box4_cutaway.png)

Size: 216.8 × 86 × 150 mm (front leans from 79 mm deep at the bottom to 86 mm at the top),
slot pitch 54 mm, brush holes Ø35 with a 38 mm guide tube under each (the handle passes
with 0.9 mm radial clearance). The brushes stand on the chargers' pegs 53 mm above the
bottom, so the box covers the handle up to just under the button.

| Part | File | Print |
|---|---|---|
| Shell | `box4_shell.stl` | upside down, on its flat top (already oriented). Holes print open to the bed; bosses and keyhole housings have 45° gussets, so it needs no supports. |
| Base | `box4_base.stl` | flat. Bottom plate, 4 spacer tubes, 4 drain tubes, the junction chamber and the cable tie-down. |
| Shelf | `box4_shelf.stl` | flat, pins up. Locating pins for the chargers, a cable notch behind each, drain holes with sockets for the drain tubes. |

## Assembly and wiring

1. Stand the chargers on the shelf between the pins, with the cable tab towards the
   wall; push each cable down through the notch behind it.
2. Under the shelf the cables run along the back to the junction chamber at the right
   end of the base and enter it through the two holes in its back wall (high up, away
   from any water). Cut them to length.
3. In the chamber join the four chargers and the outgoing mains cable with two
   **WAGO 221-415** (5-way, one for L, one for N). The outgoing cable (Ø ≤ 7 mm) comes in
   through the hole in the bottom plate and is held by a zip tie through the tie-down
   tunnel.
4. Lay the shelf on the spacer and drain tubes, slide the shell over it from above and
   screw the base on from below with four **M3 × 40** self-tapping screws (base → spacer
   tube → shelf → boss in the shell).
5. Hang the box on two screws (head ≤ Ø9 mm, shank ≤ 4.5 mm, 140 mm apart) through the
   keyholes in the back; the screws end up 129 mm above the bottom of the box.

Water dripping off the brushes runs off the chargers onto the shelf and leaves through a
drain hole in front of every slot and its tube straight out of the bottom. The chamber
with the connections is closed on all sides by the base, the shelf and the shell end
wall. **This is mains voltage**: the junction must be made by someone qualified, and the
box should not hang where it can be splashed directly.

## Files

| File | What |
|---|---|
| `box4.py` | Builds the three parts and checks charger and handle clashes (`python box4.py`) |
| `box4_blender.py` | Puts the parts together with four chargers and brushes from the design scene: `blender -b --factory-startup -P box4_blender.py -- <scene.blend> [--render]` |
| `oralb4_box.blend` | The assembly: box parts, brushes, chargers, a cutaway collection, cameras |
| `scene/` | Charger, handle and head meshes from the design scene, and the parts in assembly position |
| `renders/box4_*.png` | Front, side, top, iso and cutaway renders |
