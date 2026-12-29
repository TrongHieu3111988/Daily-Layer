// Sculpt original cute animals with the Sculpt Studio v2 engine (same brushes as the app) and export print files.
// usage: node animals2.js <outdir> [name ...]
const S1 = require("./core.js");
const S2 = require("./core2.js");
const fs = require("fs"), path = require("path");

const COL = { orange: "#F28C3A", white: "#FBFBF8", ink: "#24283A", pink: "#F7A1B5", cream: "#F4E9D4",
              green: "#7CC56B", lime: "#D9F0B5", rose: "#F7A9C4", magenta: "#E0609A", grey: "#A9AFBF", slate: "#7C8396", brown: "#7A4E33", ginger: "#C27C43", red: "#D9443F", pine: "#2F8A57", skin: "#F6CBAA", gold: "#E8B93C", caramel: "#B88554" };
const NAMES = Object.keys(COL), L = n => NAMES.indexOf(n);
const BASE = { fox: "orange", frog: "green", axolotl: "rose", kitten: "grey", gingerbread: "ginger", reindeer: "ginger", snowman: "white", santa: "red", goat: "white", panda: "white", puppy: "cream", lovelotl: "white", capybara: "caramel", highland: "ginger" };

function kit(s) {
  const k = {
    blob: (p, r, col) => s.brush({ tool: "blob", p, r, color: L(col) }),
    line: (a, b, r0, r1, col, n = 14) => {
      const at = t => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
      for (let i = 0; i <= n; i++) { const t = i / n; k.blob(at(t), r0 + (r1 - r0) * t, col); }
      // sweep the Smooth brush along the chain, as a sculptor would, so the blobs read as one form
      for (let pass = 0; pass < 3; pass++) for (let i = 0; i <= n; i++) { const t = i / n, rr = r0 + (r1 - r0) * t; s.brush({ tool: "smooth", p: at(t), r: rr * 1.5, s: 0.6 }); }
    },
    mirror: fn => { fn(1); fn(-1); },
    // find the surface by casting a ray towards the model, like a finger touching the screen
    hit: (x, y, from = [0, 0, 1]) => s.raycast([x + from[0] * 2, y + from[1] * 2, from[2] * 2], [-from[0], -from[1], -from[2]].map((v, _, a) => v / Math.hypot(...a))),
    stroke: (tool, pts, r, sPow, opts = {}) => {
      for (const [x, y] of pts) { const h = k.hit(x, y, opts.from); if (h) s.brush({ tool, p: h.p, n: h.n, r, s: sPow, invert: !!opts.invert, color: L(opts.color || "ink") }); }
    },
    arc: (cx, cy, rx, ry, a0, a1, n = 16) => { const out = []; for (let i = 0; i <= n; i++) { const a = a0 + (a1 - a0) * i / n; out.push([cx + rx * Math.cos(a), cy + ry * Math.sin(a)]); } return out; },
    eye: (x, y, z, r) => { k.blob([x, y, z], r, "ink"); k.blob([x + 0.3 * r * Math.sign(x || 1), y + 0.35 * r, z + 0.68 * r], r * 0.28, "white"); },
    smoothAll: (passes, region = [[0, 0, 0], 1.2]) => { for (let i = 0; i < passes; i++) s.brush({ tool: "smooth", p: region[0], r: region[1], s: 0.35 }); },
    paint: (p, r, col) => s.brush({ tool: "paint", p, r, s: 1, color: L(col) }),
    // mouth: carve a soft groove, then ink it so it still reads after smoothing and on the print
    smile: (pts, r, depth = 0.7) => {
      const dense = []; for (let i = 0; i < pts.length - 1; i++) for (let t = 0; t < 1; t += 0.25) dense.push([pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t]);
      dense.push(pts[pts.length - 1]);
      k.stroke("dam", dense, r, depth); k.stroke("paint", dense, r * 1.05, 1, { color: "ink" });
    },
  };
  return k;
}

const ANIMALS = {
  highland(s, k) {
    // chibi Highland cow (our own design): shaggy ginger coat, a long swoopy fringe with the eyes peeking out under it,
    // cream horns sweeping out and up, fluffy ears, a wide pink muzzle, a pink flower in the hair, dark hooves
    k.blob([0, -0.35, 0], 0.37, "ginger");                                                       // body
    k.blob([0, 0.05, 0.03], 0.32, "ginger");                                                     // head
    // horns: out from the sides of the head, then up; thick enough to print (about 6 mm)
    k.mirror(sx => {
      k.line([0.17 * sx, 0.27, -0.02], [0.37 * sx, 0.31, -0.02], 0.075, 0.066, "cream", 12);
      k.line([0.37 * sx, 0.31, -0.02], [0.47 * sx, 0.4, -0.01], 0.066, 0.056, "cream", 8);
      k.line([0.47 * sx, 0.4, -0.01], [0.485 * sx, 0.51, 0.0], 0.056, 0.042, "cream", 8);
    });
    // fluffy ears under the horns, drooping a little
    k.mirror(sx => { k.line([0.27 * sx, 0.15, 0.02], [0.45 * sx, 0.08, 0.05], 0.08, 0.055, "ginger", 10); k.blob([0.44 * sx, 0.04, 0.05], 0.045, "ginger"); });
    k.mirror(sx => { for (let t = 0; t <= 1; t += 0.2) { const h = k.hit((0.34 + 0.08 * t) * sx, 0.125 - 0.03 * t); if (h) k.paint(h.p, 0.034, "pink"); } });
    // wide soft muzzle
    k.mirror(sx => k.line([0.07 * sx, -0.07, 0.24], [0.075 * sx, -0.08, 0.33], 0.125, 0.115, "skin", 8));
    k.blob([0, -0.085, 0.335], 0.112, "skin");                                                   // fills the crease, so the smile reads as one line
    { const pts = []; for (let x = -0.19; x <= 0.1901; x += 0.02) for (let y = -0.2; y <= 0.05; y += 0.02) if ((x / 0.19) ** 2 + ((y + 0.075) / 0.115) ** 2 < 1) pts.push([x, y]); k.stroke("paint", pts, 0.035, 1, { color: "skin" }); }
    k.mirror(sx => { const h = k.hit(0.075 * sx, -0.025); if (h) { k.blob([h.p[0], h.p[1], h.p[2] - 0.016], 0.034, "brown"); k.paint(h.p, 0.034, "brown"); } });   // nostrils
    k.smile(k.arc(0, -0.085, 0.08, 0.055, Math.PI * 1.08, Math.PI * 1.92, 16), 0.028, 0.6);
    // bead eyes with a white sparkle, peeking out under the fringe
    k.mirror(sx => { const h = k.hit(0.16 * sx, 0.085); if (h) { k.blob([h.p[0], h.p[1], h.p[2] + 0.004], 0.05, "ink"); k.blob([h.p[0] + 0.012 * sx, h.p[1] + 0.012, h.p[2] + 0.038], 0.0135, "white"); } });
    k.mirror(sx => { const h = k.hit(0.235 * sx, 0.0); if (h) k.paint(h.p, 0.045, "pink"); });   // rosy cheeks
    // the fringe: a crown of hair and tapered locks that fall over the forehead, each following the head
    k.blob([0, 0.34, 0.03], 0.13, "caramel");
    const lock = (x0, x1, y1, r) => { const n = 12; for (let i = 0; i <= n; i++) { const t = i / n, x = x0 + (x1 - x0) * t * t, y = 0.37 + (y1 - 0.37) * t, dy = (y - 0.05) / 0.32, dx = x / 0.32, z = 0.03 + 0.32 * Math.sqrt(Math.max(0.02, 1 - dx * dx - dy * dy)); k.blob([x, y, z + 0.012], r * (1 - 0.45 * t * t), "caramel"); } };
    lock(-0.1, -0.25, 0.17, 0.062); lock(0.1, 0.25, 0.17, 0.062);
    lock(-0.06, -0.15, 0.19, 0.06); lock(0.06, 0.15, 0.19, 0.06);
    lock(-0.02, -0.065, 0.1, 0.062); lock(0.03, 0.05, 0.075, 0.064);
    // chest ruff: overlapping pointed locks, longest in the middle, sunk into the chest so it reads as fur
    for (const [x, len, r] of [[-0.17, 0.07, 0.07], [0.17, 0.07, 0.07], [-0.085, 0.13, 0.078], [0.085, 0.13, 0.078], [0, 0.18, 0.082]])
      for (let i = 0; i <= 8; i++) { const t = i / 8, y = -0.21 - len * t, xx = x * (1 - 0.15 * t), z = Math.sqrt(Math.max(0.01, 0.37 * 0.37 - xx * xx - (y + 0.35) ** 2)); k.blob([xx, y, z - 0.012 - 0.012 * t], r * (1 - 0.55 * t * t), "caramel"); }
    // front legs and feet with dark hooves
    k.mirror(sx => { k.line([0.28 * sx, -0.27, 0.1], [0.2 * sx, -0.43, 0.3], 0.085, 0.072, "ginger", 8); k.blob([0.185 * sx, -0.46, 0.335], 0.062, "brown"); });
    k.mirror(sx => { k.line([0.17 * sx, -0.62, 0.14], [0.2 * sx, -0.64, 0.28], 0.1, 0.09, "ginger", 6); k.blob([0.2 * sx, -0.64, 0.35], 0.078, "brown"); });
    k.line([0, -0.38, -0.36], [0.02, -0.5, -0.39], 0.05, 0.05, "ginger", 6); k.blob([0.02, -0.54, -0.38], 0.07, "caramel");   // tail with a tassel
    // a pink flower tucked in the hair by one horn
    { const c = [0.17, 0.335, 0.2], u = [0.86, -0.18, -0.47], v = [0.0, 0.93, -0.36];
      for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2 + 0.3; k.blob([0, 1, 2].map(j => c[j] + 0.062 * (u[j] * Math.cos(a) + v[j] * Math.sin(a))), 0.043, "magenta"); }
      k.blob([c[0] + 0.018, c[1] + 0.014, c[2] + 0.034], 0.036, "gold"); }
  },
  capybara(s, k) {
    // chibi capybara (our own design): barrel body, big boxy snout, small round ears, calm bead eyes,
    // rosy cheeks, both paws resting on a cream tummy, and a lucky mandarin orange with a leaf on its head
    k.blob([0, -0.36, 0], 0.37, "caramel");                                                      // body
    k.blob([0, 0.03, 0.0], 0.31, "caramel");                                                     // head
    k.mirror(sx => k.blob([0.09 * sx, 0.02, 0.1], 0.25, "caramel"));                             // wide cheeks
    k.mirror(sx => { k.blob([0.25 * sx, 0.25, -0.05], 0.075, "caramel"); });                     // small round ears
    k.mirror(sx => { const h = k.hit(0.265 * sx, 0.265); if (h) k.paint(h.p, 0.048, "brown"); });
    // the boxy capybara snout: a wide rounded block, darker at the end
    k.mirror(sx => k.line([0.075 * sx, -0.01, 0.24], [0.075 * sx, -0.03, 0.37], 0.135, 0.125, "caramel", 8));
    k.mirror(sx => k.blob([0.06 * sx, 0.03, 0.38], 0.1, "caramel"));
    { const pts = []; for (let x = -0.1; x <= 0.1001; x += 0.02) for (let y = 0.015; y <= 0.1; y += 0.02) if ((x / 0.115) ** 2 + ((y - 0.055) / 0.055) ** 2 < 1) pts.push([x, y]); k.stroke("paint", pts, 0.03, 1, { color: "brown" }); }   // dark nose pad
    k.mirror(sx => { const h = k.hit(0.045 * sx, 0.062); if (h) k.paint(h.p, 0.026, "ink"); });   // nostrils
    k.smile(k.arc(0, -0.022, 0.088, 0.062, Math.PI * 1.08, Math.PI * 1.92, 16), 0.029, 0.7);
    // calm bead eyes with a white sparkle, set high and wide
    k.mirror(sx => { const h = k.hit(0.165 * sx, 0.15); if (h) { k.blob([h.p[0], h.p[1], h.p[2] + 0.002], 0.047, "ink"); k.blob([h.p[0] + 0.012 * sx, h.p[1] + 0.02, h.p[2] + 0.036], 0.0135, "white"); } });
    k.mirror(sx => { const h = k.hit(0.255 * sx, 0.03); if (h) k.paint(h.p, 0.058, "pink"); });  // rosy cheeks
    // cream tummy, then arms with paws resting on it
    { const pts = []; for (let x = -0.18; x <= 0.1801; x += 0.03) for (let y = -0.58; y <= -0.24; y += 0.03) if ((x / 0.19) ** 2 + ((y + 0.42) / 0.18) ** 2 < 1) pts.push([x, y]); k.stroke("paint", pts, 0.045, 1, { color: "cream" }); }
    k.mirror(sx => { k.line([0.28 * sx, -0.2, 0.08], [0.17 * sx, -0.36, 0.31], 0.085, 0.07, "caramel", 10); k.blob([0.13 * sx, -0.375, 0.345], 0.062, "brown"); });
    k.mirror(sx => { k.line([0.17 * sx, -0.62, 0.14], [0.2 * sx, -0.64, 0.3], 0.095, 0.085, "caramel", 6); k.paint([0.2 * sx, -0.63, 0.39], 0.06, "brown"); });   // feet
    // the lucky mandarin: slightly squashed, sunk into the head so it prints as one piece, with a stem and one leaf
    for (let a = 0; a < 12; a++) { const t = a / 12 * Math.PI * 2; k.blob([0.05 * Math.cos(t), 0.405, 0.05 * Math.sin(t)], 0.115, "orange"); }
    k.blob([0, 0.53, 0], 0.045, "pine");
    k.line([0.02, 0.52, 0.01], [0.13, 0.545, 0.05], 0.036, 0.046, "pine", 6); k.line([0.13, 0.545, 0.05], [0.2, 0.52, 0.075], 0.046, 0.03, "pine", 6);
  },
  lovelotl(s, k) {
    // chibi Valentine axolotl (our own design): round white body, wide smiling head, three pink gill stalks each side
    // that end in little magenta hearts, rosy cheeks, a finned tail, and both arms hugging a big red heart
    k.blob([0, -0.36, 0], 0.36, "white");                                                        // body
    k.blob([0, 0.04, 0.03], 0.32, "white");                                                      // head
    k.mirror(sx => k.blob([0.12 * sx, 0.02, 0.05], 0.28, "white"));                              // wide axolotl cheeks
    // gill stalks, thick enough to print, each ending in a heart
    k.mirror(sx => {
      for (const [ang, len] of [[1.15, 0.27], [0.5, 0.29], [-0.14, 0.26]]) {
        const c = Math.cos(ang), q = Math.sin(ang), a = [0.27 * sx * (ang > 0.8 ? 0.72 : 1), 0.07 + 0.2 * q, -0.02], b = [a[0] + sx * len * c, a[1] + len * q, -0.04];
        k.line(a, b, 0.065, 0.046, "pink", 10);
        // heart: two lobes at the outer end, the point towards the head
        const px = -q * sx, py = c;                                                              // across the stalk
        for (const m of [1, -1]) for (let t = 0; t <= 1.001; t += 0.2) k.blob([b[0] + sx * c * (0.062 - 0.115 * t) + px * m * 0.055 * (1 - t), b[1] + q * (0.062 - 0.115 * t) + py * m * 0.055 * (1 - t), b[2] + 0.015], 0.05 - 0.016 * t, "magenta");
      }
    });
    k.mirror(sx => { const h = k.hit(0.17 * sx, 0.1); if (h) { k.blob([h.p[0], h.p[1], h.p[2] - 0.005], 0.047, "ink"); k.blob([h.p[0] + 0.012 * sx, h.p[1] + 0.018, h.p[2] + 0.034], 0.015, "white"); } });
    k.mirror(sx => { const h = k.hit(0.255 * sx, -0.01); if (h) k.paint(h.p, 0.055, "pink"); });   // rosy cheeks
    k.smile(k.arc(0, 0.035, 0.1, 0.055, Math.PI * 1.12, Math.PI * 1.88, 14), 0.025);             // wide smile
    // arms round the sides, pink hands holding the heart's edges
    k.mirror(sx => { k.line([0.27 * sx, -0.2, 0.04], [0.25 * sx, -0.32, 0.26], 0.08, 0.07, "white", 10); k.blob([0.23 * sx, -0.34, 0.31], 0.064, "pink"); });
    // the heart, one piece with the body
    const hz = 0.37, hy = -0.32;
    k.mirror(sx => k.blob([0.085 * sx, hy + 0.05, hz], 0.1, "red"));
    k.mirror(sx => { for (let t = 0; t <= 1.0001; t += 0.1) k.blob([0.1 * sx * (1 - t), hy + 0.03 - 0.2 * t, hz - 0.01 * t], 0.085 - 0.055 * t, "red"); });
    k.blob([0, hy - 0.02, hz - 0.02], 0.1, "red");
    k.mirror(sx => k.paint([0.1 * sx, hy + 0.1, hz + 0.09], 0.022, "pink"));                    // shine on a lobe
    k.mirror(sx => { k.line([0.16 * sx, -0.64, 0.14], [0.19 * sx, -0.66, 0.29], 0.085, 0.075, "white", 6); k.paint([0.19 * sx, -0.65, 0.36], 0.05, "pink"); });   // feet
    // tail curling to one side, resting on the bed, with a pink fin ridge
    k.line([0.05, -0.5, -0.28], [0.27, -0.56, -0.42], 0.13, 0.1, "white", 10);
    k.line([0.27, -0.56, -0.42], [0.47, -0.57, -0.3], 0.1, 0.055, "white", 10);
    for (let t = 0; t <= 1; t += 0.08) k.paint([0.08 + 0.38 * t, -0.38 - 0.13 * t, -0.33 - 0.1 * Math.sin(Math.PI * t)], 0.055, "pink");
  },
  puppy(s, k) {
    // chibi Valentine puppy (our own design): round cream body, long floppy brown ears, a brown patch round one eye,
    // white muzzle with a black button nose, a tiny pink tongue, brown paws hugging a big red heart, and a wagging tail
    k.blob([0, -0.34, 0], 0.37, "cream");                                                        // body
    k.blob([0, 0.08, 0.03], 0.32, "cream");                                                      // head
    // floppy ears: start at the top of the head, hang down along the cheeks, thick enough to print
    k.mirror(sx => { k.line([0.2 * sx, 0.3, 0.0], [0.33 * sx, 0.18, 0.04], 0.085, 0.08, "brown", 10); k.line([0.33 * sx, 0.18, 0.04], [0.34 * sx, -0.02, 0.08], 0.08, 0.075, "brown", 10); });
    // brown patch round the left eye (the puppy's right), painted on
    { const pts = []; for (let a = 0; a < 18; a++) { const t = a / 18 * Math.PI * 2; pts.push([-0.125 + 0.07 * Math.cos(t), 0.155 + 0.075 * Math.sin(t)]); } pts.push([-0.125, 0.155]);
      k.stroke("paint", pts, 0.05, 1, { color: "brown" }); }
    k.mirror(sx => { const h = k.hit(0.12 * sx, 0.15); if (h) { k.blob([h.p[0], h.p[1], h.p[2] + 0.005], 0.042, "ink"); k.blob([h.p[0] + 0.012 * sx, h.p[1] + 0.016, h.p[2] + 0.037], 0.014, "white"); } });
    k.line([0, 0.0, 0.27], [0, -0.02, 0.34], 0.1, 0.085, "white", 8);                           // muzzle
    const muz = []; for (let x = -0.09; x <= 0.0901; x += 0.02) for (let y = -0.08; y <= 0.05; y += 0.02) if ((x / 0.095) ** 2 + ((y + 0.015) / 0.07) ** 2 < 1) muz.push([x, y]);
    k.stroke("paint", muz, 0.035, 1, { color: "white" });
    k.blob([0, 0.035, 0.41], 0.032, "ink");                                                      // button nose
    k.mirror(sx => k.paint([0.2 * sx, 0.02, 0.26], 0.045, "pink"));                              // rosy cheeks
    k.smile([[-0.06, -0.035], [-0.03, -0.065], [0, -0.045], [0.03, -0.065], [0.06, -0.035]], 0.022, 0.7);
    { const h = k.hit(0.0, -0.075); if (h) k.blob([h.p[0], h.p[1] - 0.005, h.p[2] - 0.01], 0.03, "pink"); }   // little tongue
    // brown arms round the sides, paws holding the heart's edges
    k.mirror(sx => { k.line([0.27 * sx, -0.18, 0.04], [0.25 * sx, -0.3, 0.26], 0.085, 0.075, "cream", 10); k.blob([0.23 * sx, -0.32, 0.31], 0.068, "brown"); });
    // the heart, one piece with the body
    const hz = 0.37, hy = -0.3;
    k.mirror(sx => k.blob([0.085 * sx, hy + 0.05, hz], 0.1, "red"));
    k.mirror(sx => { for (let t = 0; t <= 1.0001; t += 0.1) k.blob([0.1 * sx * (1 - t), hy + 0.03 - 0.2 * t, hz - 0.01 * t], 0.085 - 0.055 * t, "red"); });
    k.blob([0, hy - 0.02, hz - 0.02], 0.1, "red");
    k.mirror(sx => k.paint([0.1 * sx, hy + 0.1, hz + 0.09], 0.022, "pink"));                    // shine on a lobe
    // feet with brown toes
    k.mirror(sx => { k.line([0.16 * sx, -0.62, 0.14], [0.18 * sx, -0.64, 0.3], 0.09, 0.08, "cream", 6); k.paint([0.18 * sx, -0.63, 0.38], 0.05, "brown"); });
    k.line([0.0, -0.36, -0.35], [0.12, -0.24, -0.47], 0.07, 0.05, "brown", 10);                // wagging tail
  },
  panda(s, k) {
    // chibi Valentine panda (our own design): round white body, black ears, eye patches, arms and legs,
    // hugging a big red heart against its tummy, pink cheeks and a little smile
    k.blob([0, -0.34, 0], 0.37, "white");                                                        // body
    k.blob([0, 0.08, 0.03], 0.32, "white");                                                      // head
    k.mirror(sx => k.blob([0.22 * sx, 0.33, -0.02], 0.1, "ink"));                                // round ears
    // tear-drop eye patches tilted outwards, eyes with a white sparkle
    k.mirror(sx => { for (let t = 0; t <= 1; t += 0.2) k.paint([0.1 * sx + 0.05 * sx * t, 0.17 - 0.07 * t, 0.29], 0.065 - 0.015 * t, "ink"); });
    k.mirror(sx => { const h = k.hit(0.115 * sx, 0.15); if (h) { k.blob([h.p[0], h.p[1], h.p[2] + 0.005], 0.04, "ink"); k.blob([h.p[0] + 0.012 * sx, h.p[1] + 0.015, h.p[2] + 0.035], 0.013, "white"); } });
    k.line([0, 0.0, 0.27], [0, -0.01, 0.33], 0.085, 0.07, "white", 8);                          // small muzzle
    k.blob([0, 0.035, 0.39], 0.03, "ink");                                                       // nose
    k.mirror(sx => k.paint([0.2 * sx, 0.02, 0.26], 0.045, "pink"));                              // rosy cheeks
    k.smile([[-0.06, -0.04], [-0.03, -0.07], [0, -0.05], [0.03, -0.07], [0.06, -0.04]], 0.022, 0.7);
    // black band over the shoulders like a real panda
    for (let a = 0; a < 40; a++) { const t = a / 40 * Math.PI * 2, h = s.raycast([2 * Math.sin(t), -0.2, 2 * Math.cos(t)], [-Math.sin(t), 0, -Math.cos(t)]); if (h && Math.cos(t) < 0.3) { k.paint(h.p, 0.07, "ink"); } }
    // black arms coming round the sides, paws holding the heart's edges
    k.mirror(sx => { k.line([0.27 * sx, -0.18, 0.04], [0.25 * sx, -0.3, 0.26], 0.085, 0.075, "ink", 10); k.blob([0.23 * sx, -0.32, 0.31], 0.068, "ink"); });
    // the heart: two clear lobes with a notch and a point, in front of the tummy, one piece with the body
    const hz = 0.37, hy = -0.3;
    k.mirror(sx => k.blob([0.085 * sx, hy + 0.05, hz], 0.1, "red"));
    k.mirror(sx => { for (let t = 0; t <= 1.0001; t += 0.1) k.blob([0.1 * sx * (1 - t), hy + 0.03 - 0.2 * t, hz - 0.01 * t], 0.085 - 0.055 * t, "red"); });
    k.blob([0, hy - 0.02, hz - 0.02], 0.1, "red");
    k.mirror(sx => k.paint([0.1 * sx, hy + 0.1, hz + 0.09], 0.022, "pink"));                    // shine on a lobe
    // black feet with pink pads
    k.mirror(sx => { k.line([0.16 * sx, -0.62, 0.14], [0.18 * sx, -0.64, 0.3], 0.09, 0.08, "ink", 6); k.paint([0.18 * sx, -0.63, 0.38], 0.045, "pink"); });
    k.blob([0, -0.36, -0.37], 0.07, "white");                                                    // tail
  },
  goat(s, k) {
    // chibi lucky goat for the Year of the Goat (our own design): round white body, cream muzzle, short curled horns,
    // floppy ears with pink insides, a little chin tuft, a red festive scarf with a gold bell, slate hooves
    k.blob([0, -0.34, 0], 0.37, "white");                                                        // body
    k.blob([0, 0.07, 0.04], 0.33, "white");                                                      // head
    // floppy ears sticking out sideways and drooping a little
    k.mirror(sx => k.line([0.25 * sx, 0.14, 0.02], [0.45 * sx, 0.07, 0.06], 0.08, 0.05, "white", 12));
    k.mirror(sx => { for (let t = 0; t <= 1; t += 0.25) k.paint([0.3 * sx + 0.13 * sx * t, 0.12 - 0.05 * t, 0.11], 0.04, "pink"); });
    // short horns curling back and down, thick enough to print (about 4-5 mm)
    k.mirror(sx => {
      k.line([0.1 * sx, 0.33, 0.02], [0.15 * sx, 0.45, -0.06], 0.06, 0.05, "ginger", 10);
      k.line([0.15 * sx, 0.45, -0.06], [0.2 * sx, 0.43, -0.18], 0.05, 0.043, "ginger", 10);
      k.line([0.2 * sx, 0.43, -0.18], [0.22 * sx, 0.33, -0.2], 0.043, 0.04, "ginger", 8);
    });
    // fluffy forelock between the horns
    for (const [x, y, z, r] of [[0, 0.36, 0.06, 0.07], [0.05, 0.34, 0.1, 0.055], [-0.05, 0.34, 0.1, 0.055]]) k.blob([x, y, z], r, "white");
    k.line([0, 0.02, 0.28], [0, -0.01, 0.39], 0.12, 0.095, "cream", 10);                       // muzzle
    const muzzle = []; for (let x = -0.11; x <= 0.1101; x += 0.025) for (let y = -0.09; y <= 0.07; y += 0.025) muzzle.push([x, y]);
    k.stroke("paint", muzzle, 0.045, 1, { color: "cream" });
    k.blob([0, 0.03, 0.46], 0.035, "pink");                                                      // little nose
    k.mirror(sx => k.eye(0.13 * sx, 0.17, 0.3, 0.047));
    k.mirror(sx => k.paint([0.22 * sx, 0.03, 0.26], 0.05, "pink"));                              // rosy cheeks
    k.smile(k.arc(0, -0.04, 0.05, 0.028, Math.PI * 1.15, Math.PI * 1.85, 10), 0.026);
    k.line([0, -0.12, 0.33], [0, -0.2, 0.35], 0.055, 0.04, "cream", 8);                        // chin tuft
    // red festive scarf round the neck, with a gold bell at the front
    for (let a = 0; a < 26; a++) { const t = a / 26 * Math.PI * 2; k.blob([0.31 * Math.sin(t), -0.24 + 0.015 * Math.cos(2 * t), 0.3 * Math.cos(t)], 0.07, "red"); }
    { const h = k.hit(0, -0.31); if (h) k.blob([h.p[0], h.p[1], h.p[2] - 0.005], 0.065, "gold"); }
    { const h = k.hit(0, -0.31); if (h) k.paint(h.p, 0.02, "red"); }
    k.mirror(sx => { k.line([0.15 * sx, -0.63, 0.16], [0.17 * sx, -0.66, 0.3], 0.085, 0.075, "white", 6); k.paint([0.17 * sx, -0.64, 0.36], 0.08, "slate"); });   // hooves
    k.blob([0, -0.32, -0.37], 0.07, "white");                                                    // little tail
  },
  santa(s, k) {
    // chibi Santa (our own design): round red suit, peach face with a fluffy white beard and moustache, red hat with a white cuff
    // bending back to a pompom, black belt with a gold buckle, white fur trim down the front, mittens and black boots
    k.blob([0, -0.34, 0], 0.37, "red");                                                          // body
    k.blob([0, 0.08, 0.03], 0.3, "skin");                                                        // head
    // beard: soft clumps hugging the lower face and chin, falling onto the chest
    for (const [x, y, z, r] of [[0, -0.1, 0.24, 0.17], [0.13, -0.05, 0.2, 0.14], [-0.13, -0.05, 0.2, 0.14], [0.2, 0.03, 0.14, 0.11], [-0.2, 0.03, 0.14, 0.11],
                                [0, -0.2, 0.26, 0.14], [0.08, -0.17, 0.25, 0.12], [-0.08, -0.17, 0.25, 0.12]]) k.blob([x, y, z], r, "white");
    k.smoothAll(1, [[0, -0.1, 0.22], 0.3]);
    k.mirror(sx => k.line([0.015 * sx, 0.04, 0.33], [0.13 * sx, 0.025, 0.28], 0.055, 0.04, "white", 8));   // moustache
    k.blob([0, 0.075, 0.33], 0.05, "skin");                                                       // button nose
    k.paint([0, 0.08, 0.37], 0.045, "pink");
    k.mirror(sx => k.eye(0.105 * sx, 0.155, 0.29, 0.047));
    k.mirror(sx => k.paint([0.19 * sx, 0.09, 0.23], 0.045, "pink"));                              // rosy cheeks
    // hat: a red cone that bends back, a white fur cuff and a pompom resting on the back of the hat
    k.line([0, 0.27, -0.01], [0, 0.42, -0.06], 0.25, 0.15, "red", 12);
    k.line([0, 0.42, -0.06], [0, 0.5, -0.17], 0.15, 0.09, "red", 10);
    for (let a = 0; a < 30; a++) { const t = a / 30 * Math.PI * 2; k.blob([0.26 * Math.sin(t), 0.26, 0.01 + 0.26 * Math.cos(t)], 0.06, "white"); }
    k.blob([0, 0.5, -0.26], 0.075, "white");
    for (let y = 0.33; y <= 0.6; y += 0.012) for (let a = 0; a < 48; a++) { const t = a / 48 * Math.PI * 2, h = s.raycast([2 * Math.sin(t), y, 2 * Math.cos(t)], [-Math.sin(t), 0, -Math.cos(t)]); if (h && h.p[1] > 0.325 && Math.hypot(h.p[1] - 0.5, h.p[2] + 0.26) > 0.09) k.paint(h.p, 0.03, "red"); }
    // black belt with a gold buckle
    for (let a = 0; a < 40; a++) { const t = a / 40 * Math.PI * 2, h = s.raycast([2 * Math.sin(t), -0.4, 2 * Math.cos(t)], [-Math.sin(t), 0, -Math.cos(t)]); if (h) { k.paint(h.p, 0.05, "ink"); k.paint([h.p[0], h.p[1] + 0.03, h.p[2]], 0.04, "ink"); } }
    { const h = k.hit(0, -0.39); if (h) k.blob([h.p[0], h.p[1], h.p[2] - 0.01], 0.06, "gold"); }
    { const h = k.hit(0, -0.39); if (h) k.paint(h.p, 0.03, "ink"); }
    // white fur trim down the front of the coat, under the beard and below the belt
    for (const y of [-0.27, -0.31, -0.49, -0.53, -0.57, -0.61]) { const h = k.hit(0, y); if (h) k.paint(h.p, 0.065, "white"); }
    // stubby arms with white cuffs and dark mittens, hugging the tummy
    k.mirror(sx => { k.line([0.27 * sx, -0.2, 0.04], [0.33 * sx, -0.36, 0.14], 0.09, 0.08, "red", 8); k.blob([0.33 * sx, -0.39, 0.16], 0.075, "white"); k.blob([0.32 * sx, -0.45, 0.2], 0.07, "pine"); });
    // boots
    k.mirror(sx => { k.line([0.15 * sx, -0.63, 0.14], [0.17 * sx, -0.65, 0.3], 0.09, 0.08, "ink", 6); });
  },
  snowman(s, k) {
    // chibi snowman (our own design): big round head, red knitted beanie with a pompom, carrot nose, coal eyes and buttons, red scarf, mitten arms
    k.blob([0, -0.38, 0], 0.36, "white");                                                       // bottom snowball
    k.blob([0, 0.07, 0.02], 0.3, "white");                                                      // head
    k.line([0, 0.27, -0.01], [0, 0.41, -0.03], 0.24, 0.15, "red", 12);                          // beanie
    for (let a = 0; a < 28; a++) { const t = a / 28 * Math.PI * 2; k.blob([0.255 * Math.sin(t), 0.255, 0.01 + 0.255 * Math.cos(t)], 0.055, "white"); }   // cuff
    k.blob([0, 0.53, -0.04], 0.075, "white");                                                    // pompom
    for (let a = 0; a < 28; a++) { const t = a / 28 * Math.PI * 2; k.paint([0.27 * Math.sin(t), 0.255, 0.01 + 0.27 * Math.cos(t)], 0.065, "white"); }
    k.paint([0, 0.55, -0.04], 0.1, "white");
    for (let y = 0.315; y <= 0.57; y += 0.012) for (let a = 0; a < 48; a++) { const t = a / 48 * Math.PI * 2, h = s.raycast([2 * Math.sin(t), y, 2 * Math.cos(t)], [-Math.sin(t), 0, -Math.cos(t)]); if (h && h.p[1] > 0.31) k.paint(h.p, 0.035, "red"); }
    k.line([0, 0.08, 0.29], [0, 0.065, 0.43], 0.055, 0.035, "orange", 10);                      // carrot nose
    k.mirror(sx => k.eye(0.115 * sx, 0.16, 0.27, 0.045));
    k.mirror(sx => k.paint([0.2 * sx, 0.02, 0.24], 0.05, "pink"));                              // rosy cheeks
    k.smile(k.arc(0, 0.0, 0.075, 0.045, Math.PI * 1.15, Math.PI * 1.85, 10), 0.028);
    // red scarf round the neck with a tail down the front
    for (let a = 0; a < 26; a++) { const t = a / 26 * Math.PI * 2; k.blob([0.27 * Math.sin(t), -0.185 + 0.015 * Math.cos(2 * t), 0.01 + 0.27 * Math.cos(t)], 0.07, "red"); }
    k.line([0.13, -0.2, 0.27], [0.17, -0.35, 0.32], 0.065, 0.055, "red", 10);
    // coal buttons
    for (const [y, z] of [[-0.31, 0.345], [-0.44, 0.355]]) k.blob([-0.06, y, z], 0.035, "ink");
    // stubby arms hugging the body, red mittens
    k.mirror(sx => { k.line([0.27 * sx, -0.24, 0.06], [0.33 * sx, -0.38, 0.14], 0.085, 0.075, "white", 8); k.blob([0.33 * sx, -0.41, 0.17], 0.075, "red"); });
  },
  reindeer(s, k) {
    // chibi reindeer (our own design): round fawn body, cream muzzle and belly, branching antlers, red berry nose, green knitted scarf
    k.blob([0, -0.32, 0], 0.37, "ginger");                                                       // body
    k.blob([0, 0.06, 0.04], 0.33, "ginger");                                                     // head
    k.mirror(sx => k.line([0.26 * sx, 0.18, 0.0], [0.43 * sx, 0.27, -0.03], 0.075, 0.03, "ginger", 12));   // leaf ears
    k.mirror(sx => k.stroke("pinch", [[0.41 * sx, 0.26]], 0.06, 0.6, { from: [0, 0.2, 1] }));
    k.mirror(sx => { for (let t = 0; t <= 1; t += 0.25) k.paint([0.3 * sx + 0.1 * sx * t, 0.2 + 0.06 * t, 0.07], 0.045, "pink"); });
    // antlers: a main beam and two tines each side, thick enough to print (about 4 mm)
    k.mirror(sx => {
      k.line([0.11 * sx, 0.32, -0.04], [0.2 * sx, 0.6, -0.06], 0.055, 0.042, "brown", 14);
      k.line([0.15 * sx, 0.45, -0.05], [0.3 * sx, 0.53, -0.06], 0.045, 0.038, "brown", 10);
      k.line([0.19 * sx, 0.56, -0.06], [0.12 * sx, 0.66, -0.06], 0.04, 0.036, "brown", 8);
    });
    k.line([0, 0.02, 0.28], [0, 0.0, 0.4], 0.12, 0.09, "cream", 10);                          // muzzle
    const muzzle = []; for (let x = -0.11; x <= 0.1101; x += 0.025) for (let y = -0.08; y <= 0.08; y += 0.025) muzzle.push([x, y]);
    k.stroke("paint", muzzle, 0.045, 1, { color: "cream" });
    k.blob([0, 0.05, 0.47], 0.055, "red");                                                        // berry nose
    k.mirror(sx => k.eye(0.13 * sx, 0.17, 0.3, 0.047));
    k.mirror(sx => k.paint([0.22 * sx, 0.02, 0.26], 0.055, "pink"));                             // rosy cheeks
    k.smile(k.arc(0, -0.03, 0.055, 0.03, Math.PI * 1.15, Math.PI * 1.85, 10), 0.03);
    for (let y = -0.62; y <= -0.3; y += 0.06) k.paint([0, y, 0.34], 0.15, "cream");               // belly
    // knitted scarf round the neck with a tail down the front
    for (let a = 0; a < 26; a++) { const t = a / 26 * Math.PI * 2; k.blob([0.31 * Math.sin(t), -0.24 + 0.015 * Math.cos(2 * t), 0.3 * Math.cos(t)], 0.07, "pine"); }
    k.line([0.14, -0.26, 0.29], [0.2, -0.42, 0.31], 0.065, 0.055, "pine", 10);
    k.mirror(sx => { k.line([0.15 * sx, -0.63, 0.16], [0.17 * sx, -0.66, 0.3], 0.085, 0.075, "ginger", 6); k.paint([0.17 * sx, -0.64, 0.36], 0.08, "brown"); });   // hooves
    k.blob([0, -0.4, -0.37], 0.08, "cream");                                                     // little tail
  },
  gingerbread(s, k) {
    // chubby gingerbread buddy (our own design): round head, stubby limbs, white icing trim, gumdrop buttons, knitted scarf
    k.blob([0, -0.24, 0], 0.31, "ginger");                        // body
    k.blob([0, -0.06, 0.0], 0.27, "ginger");
    k.blob([0, 0.27, 0.0], 0.3, "ginger");                        // head
    k.mirror(sx => k.line([0.2 * sx, -0.1, 0.0], [0.46 * sx, -0.02, 0.04], 0.13, 0.115, "ginger", 12));   // arms
    k.mirror(sx => k.line([0.13 * sx, -0.42, 0.0], [0.19 * sx, -0.66, 0.03], 0.15, 0.135, "ginger", 12)); // legs
    k.smoothAll(2, [[0, -0.1, 0], 0.9]);
    // icing squiggles across wrists and ankles (painted zig-zags)
    k.mirror(sx => { const pts = []; for (let i = 0; i <= 6; i++) pts.push([0.4 * sx + (i % 2 ? 0.04 : -0.04) * sx, 0.06 - 0.03 * i]); k.stroke("paint", pts, 0.04, 1, { color: "white" }); });
    k.mirror(sx => { const pts = []; for (let i = 0; i <= 6; i++) pts.push([0.09 * sx + 0.033 * i * sx, -0.6 + (i % 2 ? 0.04 : -0.04)]); k.stroke("paint", pts, 0.04, 1, { color: "white" }); });
    // icing wave around the top of the head
    k.stroke("paint", k.arc(0, 0.27, 0.235, 0.235, Math.PI * 0.2, Math.PI * 0.8, 18).map(([x, y], i) => [x, y + (i % 2 ? 0.025 : -0.025)]), 0.036, 1, { color: "white" });
    k.mirror(sx => k.eye(0.1 * sx, 0.31, 0.25, 0.048));
    k.mirror(sx => k.paint([0.19 * sx, 0.2, 0.22], 0.05, "red"));               // rosy cheeks
    // icing smile: carve a soft groove, then fill it white
    const sm = k.arc(0, 0.2, 0.1, 0.06, Math.PI * 1.12, Math.PI * 1.88, 14), dense = [];
    for (let i = 0; i < sm.length - 1; i++) for (let t = 0; t < 1; t += 0.25) dense.push([sm[i][0] + (sm[i + 1][0] - sm[i][0]) * t, sm[i][1] + (sm[i + 1][1] - sm[i][1]) * t]);
    k.stroke("dam", dense, 0.026, 0.6); k.stroke("paint", dense, 0.028, 1, { color: "white" });
    // knitted scarf round the neck with a tail hanging down the front
    for (let a = 0; a < 24; a++) { const t = a / 24 * Math.PI * 2; k.blob([0.235 * Math.sin(t), 0.02 + 0.015 * Math.cos(2 * t), 0.235 * Math.cos(t)], 0.075, "pine"); }
    k.line([0.13, 0.0, 0.22], [0.2, -0.15, 0.24], 0.07, 0.06, "pine", 10);   // scarf stripe dots
    // three gumdrop buttons
    for (const y of [-0.1, -0.25, -0.4]) { const h = k.hit(-0.03, y); if (h) k.blob([h.p[0], h.p[1], h.p[2] - 0.01], 0.045, "red"); }
  },
  fox(s, k) {
    k.blob([0, -0.32, 0], 0.38, "orange");                       // body
    k.blob([0, 0.08, 0.04], 0.33, "orange");                     // head
    k.mirror(sx => k.line([0.2 * sx, 0.06, 0.16], [0.36 * sx, 0.0, 0.08], 0.12, 0.05, "orange", 10));   // cheek fluff
    k.mirror(sx => k.line([0.17 * sx, 0.3, 0.0], [0.27 * sx, 0.6, -0.04], 0.12, 0.03, "orange", 16)); // ears
    k.mirror(sx => k.stroke("pinch", [[0.25 * sx, 0.55]], 0.08, 0.8, { from: [0, 0.2, 1] }));
    k.line([0, 0.0, 0.3], [0, -0.03, 0.42], 0.11, 0.06, "white", 10);      // muzzle
    // repaint the muzzle surface so carving the smile cannot expose orange underneath
    const muzzle = []; for (let x = -0.1; x <= 0.1001; x += 0.025) for (let y = -0.1; y <= 0.06; y += 0.025) muzzle.push([x, y]);
    k.stroke("paint", muzzle, 0.045, 1, { color: "white" });
    k.blob([0, 0.0, 0.47], 0.04, "ink");                          // nose
    k.mirror(sx => k.eye(0.13 * sx, 0.14, 0.32, 0.045));
    k.stroke("paint", muzzle.filter(([x, y]) => y < -0.02), 0.04, 1, { color: "white" });
    k.mirror(sx => { for (let t = 0; t <= 1; t += 0.2) k.paint([0.25 * sx, 0.55 - 0.18 * t, 0.06 - 0.04 * t], 0.06, "ink"); });  // dark ear tips
    k.mirror(sx => { for (let t = 0; t <= 1.01; t += 0.25) k.paint([0.14 * sx * (1 - t), 0.03 - 0.06 * t, 0.36], 0.08, "white"); });
    k.smile(k.arc(0, -0.06, 0.06, 0.035, Math.PI * 1.15, Math.PI * 1.85, 10), 0.032);   // smile (after the white repaint)
    k.paint([0, -0.3, 0.36], 0.2, "white");                       // chest
    // big fluffy tail curling around the side
    k.line([0.22, -0.55, -0.25], [0.48, -0.45, 0.0], 0.13, 0.17, "orange", 12);
    k.line([0.48, -0.45, 0.0], [0.42, -0.42, 0.22], 0.17, 0.11, "orange", 10);
    for (let t = 0; t <= 1; t += 0.25) k.paint([0.42 + 0.02 * t, -0.42, 0.22 + 0.06 * t], 0.12, "white");
    k.mirror(sx => k.line([0.14 * sx, -0.64, 0.18], [0.17 * sx, -0.66, 0.3], 0.08, 0.07, "orange", 6));  // paws
    k.mirror(sx => k.paint([0.17 * sx, -0.63, 0.36], 0.08, "brown"));
  },
  frog(s, k) {
    k.blob([0, -0.38, 0], 0.4, "green");
    for (let y = -0.3; y <= 0.0; y += 0.05) k.blob([0, y, 0.02], 0.36 - (y + 0.3) * 0.25, "green");
    k.mirror(sx => { k.blob([0.17 * sx, 0.1, 0.12], 0.14, "green"); k.blob([0.17 * sx, 0.14, 0.23], 0.085, "white"); k.blob([0.18 * sx, 0.15, 0.3], 0.05, "ink"); k.blob([0.2 * sx, 0.18, 0.345], 0.016, "white"); });
    k.mirror(sx => k.paint([0.25 * sx, -0.08, 0.28], 0.06, "pink"));
    k.stroke("paint", [[0, -0.29], [0, -0.33], [0, -0.38], [0, -0.46], [0, -0.54], [0, -0.6], [-0.06, -0.4], [0.06, -0.4], [-0.06, -0.52], [0.06, -0.52]], 0.17, 1, { color: "lime" });   // belly
    k.smile(k.arc(0, -0.02, 0.19, 0.07, Math.PI * 1.08, Math.PI * 1.92, 22), 0.026);   // wide smile, above the belly
    k.mirror(sx => { k.line([0.3 * sx, -0.6, 0.12], [0.36 * sx, -0.66, 0.32], 0.1, 0.07, "green", 8); k.blob([0.36 * sx, -0.67, 0.36], 0.08, "green"); });   // feet
    k.mirror(sx => k.line([0.32 * sx, -0.25, 0.18], [0.18 * sx, -0.42, 0.36], 0.08, 0.06, "green", 10)); // arms
  },
  axolotl(s, k) {
    k.blob([0, -0.38, -0.05], 0.36, "rose");
    k.blob([0, -0.02, 0.05], 0.34, "rose");
    k.mirror(sx => {                                              // three feathery gills each side
      for (const [ang, len] of [[0.35, 0.3], [0.0, 0.33], [-0.35, 0.28]]) {
        const a = [0.28 * sx, 0.06, -0.02], b = [a[0] + sx * len * Math.cos(ang), a[1] + len * Math.sin(ang) + 0.06, -0.06];
        k.line(a, b, 0.06, 0.035, "magenta", 12);
      }
    });
    k.mirror(sx => k.eye(0.15 * sx, 0.04, 0.33, 0.045));
    k.smile(k.arc(0, -0.07, 0.1, 0.05, Math.PI * 1.12, Math.PI * 1.88, 14), 0.026);   // smile
    k.mirror(sx => k.paint([0.24 * sx, -0.06, 0.28], 0.055, "magenta"));
    k.line([0, -0.3, -0.35], [0, -0.42, -0.62], 0.16, 0.06, "rose", 14);                        // tail
    k.line([0, -0.2, -0.32], [0, -0.32, -0.6], 0.03, 0.02, "magenta", 10);                       // tail fin ridge
    k.mirror(sx => k.line([0.24 * sx, -0.58, 0.12], [0.3 * sx, -0.66, 0.26], 0.07, 0.055, "rose", 6));
    for (let y = -0.62; y <= -0.25; y += 0.06) k.paint([0, y, 0.34], 0.16, "cream");
  },
  kitten(s, k) {
    k.blob([0, -0.34, 0], 0.37, "grey");
    k.blob([0, 0.08, 0.04], 0.34, "grey");
    k.mirror(sx => k.line([0.18 * sx, 0.3, 0.02], [0.27 * sx, 0.52, 0.0], 0.11, 0.03, "grey", 14));
    k.mirror(sx => k.stroke("pinch", [[0.26 * sx, 0.47]], 0.07, 0.7, { from: [0, 0.2, 1] }));
    k.mirror(sx => { for (let t = 0; t <= 1; t += 0.25) k.paint([0.2 * sx + 0.05 * sx * t, 0.34 + 0.12 * t, 0.12], 0.04, "pink"); });
    k.mirror(sx => k.blob([0.06 * sx, -0.02, 0.36], 0.065, "white"));                             // muzzle puffs
    k.blob([0, 0.04, 0.39], 0.03, "pink");                                                        // nose
    k.mirror(sx => k.eye(0.14 * sx, 0.13, 0.31, 0.05));
    k.smile([[0, 0.01], [0, -0.035]], 0.024, 0.5);
    k.mirror(sx => k.smile(k.arc(0.04 * sx, -0.04, 0.04, 0.03, Math.PI * 1.0, Math.PI * 2.0, 10), 0.024, 0.3));   // little w-shaped smile
    // tabby stripes on the forehead and back
    for (const dx of [-0.07, 0, 0.07]) k.stroke("paint", [[dx, 0.3], [dx * 1.1, 0.24]], 0.022, 1, { color: "slate", from: [0, 0.4, 1] });
    for (const y of [-0.15, -0.3, -0.45]) k.stroke("paint", k.arc(0, y, 0.3, 0.02, Math.PI * 0.75, Math.PI * 1.25, 10), 0.03, 1, { color: "slate", from: [0, 0, -1] });
    k.paint([0, -0.32, 0.36], 0.18, "white");
    k.mirror(sx => { k.line([0.15 * sx, -0.63, 0.16], [0.17 * sx, -0.65, 0.3], 0.085, 0.075, "grey", 6); k.paint([0.17 * sx, -0.63, 0.36], 0.08, "white"); });
    k.line([-0.25, -0.62, -0.2], [-0.45, -0.55, 0.05], 0.07, 0.06, "grey", 12);                   // tail wrapped to the front
    k.line([-0.45, -0.55, 0.05], [-0.33, -0.6, 0.26], 0.06, 0.055, "grey", 10);
  },
};

function exportAnimal(name, outDir, N, heightMM) {
  const s = new S2(N);
  s.f.fill(s.clamp); s.c.fill(L(BASE[name]));
  const k = kit(s);
  ANIMALS[name](s, k);
  const out = s.printable({ heightMM, baseFrac: 0.04, thicken: 0.4, relax: 0 });
  const body = s.toPrint(out.mesh, out.pf.cut, out.pf.top, heightMM);
  const raw = s.colourParts(out.pf, { web: true });
  const parts = raw.map(p => ({ label: p.label, ...s.toPrint(p.mesh, out.pf.cut, out.pf.top, heightMM, body.centre), check: S1.check(p.mesh.idx),
                                web: s.toPrint(p.web, out.pf.cut, out.pf.top, heightMM, body.centre) }));
  const dir = path.join(outDir, name); fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, "body.stl"), S1.stl(body.pos, body.idx, name));
  const meta = { name, resolution: N, body: out.check, parts: [] };
  for (const p of parts) {
    const cname = NAMES[p.label];
    fs.writeFileSync(path.join(dir, `part_${cname}.stl`), S1.stl(p.pos, p.idx, cname));
    fs.writeFileSync(path.join(dir, `web_${cname}.stl`), S1.stl(p.web.pos, p.web.idx, cname));
    meta.parts.push({ colour: cname, hex: COL[cname], check: p.check });
  }
  const pal = {}; NAMES.forEach((nm, i) => { pal[i] = COL[nm]; });
  const fld = s.colourField(out.pf, pal);
  const pv = s.previewMesh(out.pf, fld), pvp = s.toPrint(pv, out.pf.cut, out.pf.top, heightMM, body.centre);
  fs.writeFileSync(path.join(dir, "preview.bin"), S1.paintBin(pvp.pos, pvp.idx, pv.shares, fld.cols, fld.L));
  fs.writeFileSync(path.join(dir, "body_paint.bin"), S1.paintBin(body.pos, body.idx, s.sampleShares(fld, out.mesh.pos), fld.cols, fld.L));
  fs.writeFileSync(path.join(dir, "meta.json"), JSON.stringify(meta, null, 1));
  return meta;
}

if (require.main === module) {
  const outDir = process.argv[2], names = process.argv.slice(3).length ? process.argv.slice(3) : Object.keys(ANIMALS);
  for (const n of names) {
    const t0 = Date.now(); const m = exportAnimal(n, outDir, 160, 70);
    console.log(n, (Date.now() - t0) + "ms", "body", m.body.watertight, m.body.triangles, "parts", m.parts.map(p => p.colour + (p.check.watertight ? "" : "!")).join(","));
  }
}
module.exports = { ANIMALS, COL };
