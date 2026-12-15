"""Snowflake ornament: one snowflake taken out of a print-in-place snowflake chain,
with its tilted chain links replaced by hanging loops.

    python build.py [path/to/Snowflake+chain+-+.stl]

Writes stl/snowflake_half_ears.stl (the main variant), stl/snowflake_ray_rings.stl
and preview.png. Every STL is centred on the snowflake's centre, lying on Z = 0.

The chain STL is 61 loose snowflakes. The snowflake body is a straight 3 mm extrusion
of its top face, apart from the two tilted half-links; so the body is rebuilt from the
top-face outline and the loops are added as new solids.
"""
import sys
from pathlib import Path

import manifold3d as m3
import numpy as np
from PIL import Image, ImageDraw
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = Path(__file__).parent
SRC = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "Downloads/Snowflake+chain+-+.stl")

PICK = (153.72455, 109.207)  # centre of the snowflake taken (the chain's inner end), chain coordinates
H = 3.0                      # snowflake thickness
EDGE_R = 0.3                 # rounding of the loops' top and bottom edges

# Variant 1, "half ears": oval loops in the notch of the two Y arms, as wide as the old links
EAR_RO, EAR_RI = 1.94, 0.75  # outer / inner radius of the loop
EAR_H = 1.5                  # loop height: half the snowflake
EAR_Y = 12.678               # loop centre from the snowflake centre
EAR_LEG = 3.5                # straight legs running down into the notch

# Variant 2, "ray rings": the Y arms get the tip ray of the other arms, ending in a ring
TIP = 15.0                   # tip of the other rays from the centre; the ring ends here too
RING_RI, RING_W = 0.7, 0.85  # ring hole radius / band width

STL_DT = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])


def load_snowflake():
    """The triangles of the loose part nearest PICK, moved so that PICK is the origin."""
    v = np.fromfile(SRC, dtype=STL_DT, offset=84)["v"].astype(float)
    n = len(v)
    q = np.round(v.reshape(-1, 3) * 1e4).astype(np.int64)
    _, vid = np.unique(q, axis=0, return_inverse=True)
    vid = vid.reshape(n, 3)
    rows = np.repeat(np.arange(n), 3)
    cols = vid.ravel() + n
    size = n + vid.max() + 1
    _, lab = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(size, size)), directed=False)
    lab = lab[:n]
    nearest = np.argmin(np.linalg.norm(v.mean(1)[:, :2] - PICK, axis=1))
    part = v[lab == lab[nearest]]
    part[:, :, 0] -= PICK[0]
    part[:, :, 1] -= PICK[1]
    return part


def top_outline(v):
    """Union of the triangles lying flat on the top face, Z = H."""
    tris = v[np.all(abs(v[:, :, 2] - H) < 1e-4, axis=1)][:, :, :2]
    e1, e2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    flip = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0] < 0
    tris[flip] = tris[flip][:, ::-1]
    return m3.CrossSection.batch_boolean([m3.CrossSection([t.tolist()]) for t in tris], m3.OpType.Add)


def rounded_profile(r_in, width, height):
    """Loop cross-section (radius, z) with rounded corners."""
    sq = m3.CrossSection.square([width, height]).translate([r_in, 0])
    return sq.offset(-EDGE_R, m3.JoinType.Round).offset(EDGE_R, m3.JoinType.Round, quality=32)


def both_ends(m, y):
    """m placed at +y and mirrored to -y."""
    return m.translate([0, y, 0]) + m.mirror([0, 1, 0]).translate([0, -y, 0])


def half_ears(outline):
    body = m3.Manifold.extrude(outline, H)
    prof = rounded_profile(EAR_RI, EAR_RO - EAR_RI, EAR_H)
    leg = lambda p: m3.Manifold.extrude(p, EAR_LEG).rotate([90, 0, 0])
    loop = m3.Manifold.revolve(prof, 128, 180.0) + leg(prof) + leg(prof.mirror([1, 0]))
    ears = both_ends(loop, EAR_Y)
    # keep the loops themselves, not the bits of the legs that poke out under the arms
    pieces = (ears - body).decompose()
    big = max(p.volume() for p in pieces)
    keep = [p for p in pieces if p.volume() > 0.5 * big]
    # ...and carry them 0.3 mm into the body so that no seam is left where they meet it
    zone = m3.CrossSection.batch_boolean([p.project() for p in keep], m3.OpType.Add).offset(0.3, m3.JoinType.Round)
    return body + (ears ^ m3.Manifold.extrude(zone, H))


def ray_rings(outline):
    # the snowflake is six-fold symmetric but for the two Y arms' tips: the union of its
    # six rotations gives those arms the tip ray of the others
    full = m3.CrossSection.batch_boolean([outline.rotate(a) for a in range(0, 360, 60)], m3.OpType.Add)
    ro = RING_RI + RING_W
    yc = TIP - ro  # ring centre: its outer edge lands on the other rays' tips
    prof = rounded_profile(RING_RI, RING_W, H)
    half = m3.Manifold.revolve(prof, 160, 180.0)
    ring = half + half.mirror([0, 1, 0])
    # the ray must not show inside the hole or through the upper half of the band
    upper = m3.CrossSection.circle(ro + 0.05, 160) ^ m3.CrossSection.square([2 * ro + 1, ro + 1]).translate([-ro - 0.5, 0])
    void = m3.Manifold.extrude(m3.CrossSection.circle(RING_RI + EDGE_R, 160) + upper, H) - ring
    beyond = m3.CrossSection.square([4, 3]).translate([-2, TIP])
    full = full - beyond - beyond.mirror([0, 1])
    return (m3.Manifold.extrude(full, H) - both_ends(void, yc)) + both_ends(ring, yc)


def save_stl(solid, path, header):
    mesh = solid.to_mesh()
    tri = np.array(mesh.vert_properties)[:, :3][np.array(mesh.tri_verts)]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-30
    rec = np.zeros(len(tri), dtype=STL_DT)
    rec["n"], rec["v"] = n, tri
    with open(path, "wb") as f:
        f.write(header.encode().ljust(80, b" "))
        f.write(np.uint32(len(rec)).tobytes())
        rec.tofile(f)


def preview(solids, path, scale=16):
    w, pad = 34, 2
    im = Image.new("RGB", (int((w * len(solids) + pad) * scale), int((w + pad) * scale)), "white")
    dr = ImageDraw.Draw(im)
    for i, s in enumerate(solids):
        ox = (i * w + w / 2 + pad / 2) * scale
        oy = im.height / 2
        for z, colour in ((H - 0.01, (150, 150, 150)), (0.01, (0, 0, 0))):
            for p in s.slice(z).to_polygons():
                dr.polygon([(ox + x * scale, oy - y * scale) for x, y in p], outline=colour)
    im.save(path)


def main():
    outline = top_outline(load_snowflake())
    (HERE / "stl").mkdir(exist_ok=True)
    out = {}
    for name, build in (("snowflake_half_ears", half_ears), ("snowflake_ray_rings", ray_rings)):
        s = build(outline)
        assert s.status() == m3.Error.NoError and len(s.decompose()) == 1 and s.genus() == 15, name
        save_stl(s, HERE / "stl" / f"{name}.stl", name)
        lo, hi = np.array(s.bounding_box()).reshape(2, 3)
        print(f"{name}: {s.volume():.1f} mm3, {hi[0] - lo[0]:.2f} x {hi[1] - lo[1]:.2f} x {hi[2] - lo[2]:.2f} mm")
        out[name] = s
    preview(list(out.values()), HERE / "preview.png")


if __name__ == "__main__":
    main()
