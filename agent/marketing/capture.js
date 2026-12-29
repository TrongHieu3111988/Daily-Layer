// Records a game as a vertical 1080x1920 clip, frame by frame on a fake clock (smooth 30 fps whatever the machine speed).
// usage: node capture.js <game id> <out frames dir> [seconds cap]
// Each game has a small "director" below: what to tap and when. A new game adds its own director.
const { chromium } = require("playwright"); const { spawn } = require("child_process"); const fs = require("fs"), path = require("path");
const [gid, outDir] = process.argv.slice(2), FPS = 30, DT = 1000 / FPS;
const PUBLIC = process.env.PUBLIC || "/home/claude/repo/public", FONTS = path.join(__dirname, "fonts");
const FONT_CSS = `@font-face{font-family:"Baloo 2";font-weight:400 800;src:url(/__fonts/Baloo2.ttf)}@font-face{font-family:"Nunito";font-weight:200 1000;src:url(/__fonts/Nunito.ttf)}`;

const DIRECTORS = {
  // Toy Easter Egg Hatch: one wrong egg giggles, then every egg of rounds 1 and 2 is found, cracked in three taps and hatched
  async hatch(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    const tapEgg = async wrong => { const [x, y] = await s.page.evaluate(w => { const e = w ? eggs.find(o => o !== cur && !o.open) : cur, r = e.el.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height * 0.6]; }, wrong); await s.page.mouse.click(x, y); };
    await s.page.addStyleTag({ content: ".room{margin-bottom:245px}" });   // leaves a free band for captions (cap_y 1300) above the URL tag
    await s.page.clock.pauseAt(await s.page.evaluate(() => Date.now() + 200));
    await hold(20); await s.tap("#startBtn"); await hold(4);
    for (let r = 0; r < 2; r++) {
      const n = [3, 4][r];
      for (let i = 0; i < n; i++) {
        await until(() => running && !busy, 160); await hold(i === 0 ? 24 : 12);
        if (r === 0 && i === 1) { await tapEgg(true); s.mark("wrong"); await hold(32); }
        for (let t = 0; t < 3; t++) { await tapEgg(false); if (t < 2) { if (r === 0 && i === 0) s.mark("crack"); await hold(r === 0 && i === 0 ? 18 : 11); } }
        s.mark("hello"); await hold(10);
      }
      await until(() => document.querySelector(".egg.cheer"), 160); s.mark("all"); await hold(r === 1 ? 55 : 30);
    }
  },
  // Hide and Seek: turn towards each hidden toy, tap it, then show the collection
  async hide(s) {
    await s.waitFor(() => window.__game && window.__game.hidden().length > 0);
    await s.page.evaluate(() => { window.__spot = k => {
        const G = __game, T = G.THREE, h = G.hidden()[k], p = h.mesh.position.clone(); p.y += h.mesh.scale.x * 0.45;
        let root = h.mesh; while (root.parent) root = root.parent; root.updateMatrixWorld(true);   // a fresh room has not been rendered yet
        const base = Math.atan2(-p.x, -p.z), ray = new T.Raycaster(), cam = G.cam, keep = cam.position.clone(), tg = G.controls.target, cands = [];
        for (let i = 0; i < 24; i++) for (const pol of [1.25, 1.05, 0.85]) for (const dist of [4.5, 3.5, 2.5]) {
          let da = i * Math.PI / 12; if (da > Math.PI) da -= 2 * Math.PI; cands.push({ da, pol, dist, cost: Math.abs(da) + (4.5 - dist) * 0.05 + Math.abs(pol - 1.05) * 0.2 }); }
        cands.sort((x, y) => x.cost - y.cost); let pick = null;
        for (const c of cands) {
          const a = base + c.da, r = Math.sin(c.pol) * c.dist, y = tg.y + Math.cos(c.pol) * c.dist;
          cam.position.set(Math.sin(a) * r, y, Math.cos(a) * r); cam.lookAt(tg); cam.updateMatrixWorld();
          const v = p.clone().project(cam); if (Math.abs(v.x) > 0.55 || v.y < -0.4 || v.y > 0.45) continue;   // clear of the panels and buttons
          ray.setFromCamera(new T.Vector2(v.x, v.y), cam);
          const hit = ray.intersectObjects([...G.solids(), h.mesh], false)[0];
          if (hit && hit.object === h.mesh) { pick = { a, r, y }; break; }
        }
        cam.position.copy(keep); cam.lookAt(tg); cam.updateMatrixWorld(); return pick; }; });
    for (let tries = 0; tries < 8; tries++) {
      for (let f = 0; f < 4; f++) { await s.page.clock.runFor(DT); await s.page.evaluate(() => __flushRAF()); }   // let the new room render once
      const ok = await s.page.evaluate(() => __game.hidden().every((_, k) => __spot(k)));
      if (ok) break; await s.page.evaluate(() => __game.newRoom()); await s.waitFor(() => __game.hidden().length > 0);
    }
    await s.hold(20); await s.tap("#startBtn"); await s.hold(15);
    const n = await s.page.evaluate(() => window.__game.hidden().length);
    for (let k = 0; k < n; k++) {
      const best = await s.page.evaluate(k => __spot(k), k);
      console.log("toy", k, best ? "visible" : "hidden everywhere"); if (!best) continue;
      const from = await s.page.evaluate(() => { const c = __game.cam.position; return { a: Math.atan2(c.x, c.z), r: Math.hypot(c.x, c.z), y: c.y }; });
      let d = best.a - from.a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI;
      for (let f = 1; f <= 36; f++) { const e = 0.5 - 0.5 * Math.cos(Math.PI * f / 36), a = from.a + d * e, r = from.r + (best.r - from.r) * e, y = from.y + (best.y - from.y) * e;
        await s.page.evaluate(([a, r, y]) => { __game.cam.position.set(Math.sin(a) * r, y, Math.cos(a) * r); __game.controls.update(); }, [a, r, y]); await s.frame(); }
      await s.hold(8);
      const pt = await s.page.evaluate(k => { const h = __game.hidden()[k], v = h.mesh.position.clone(); v.y += h.mesh.scale.x * 0.45; v.project(__game.cam); return [v.x, v.y]; }, k);
      const before = await s.page.evaluate(() => __game.found());
      await s.tapAt(pt); await s.frame();
      const got = await s.page.evaluate(() => __game.found()) > before; console.log("tap", k, pt.map(v => v.toFixed(2)).join(","), got); if (got) s.mark(await s.page.evaluate(() => __game.found() === __game.hidden().length) ? "allfound" : "found");
      await s.hold(32);
    }
    await s.hold(45);
  },
  // Toy Memory: one wrong guess (it just flips back), then every twin in rounds 1 and 2. CSS flips are stepped by hand so they follow the fake clock.
  async memory(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const click = async i => { await s.tap(`.cardx:nth-child(${i + 1})`); await hold(16); };
    await hold(20); await s.tap("#startBtn"); await hold(30);
    for (let r = 0; r < 2; r++) {
      const keys = await s.page.evaluate(() => cards.map(c => c.item.key)), n = keys.length;
      if (r === 0) { const b = keys.findIndex((v, k) => k && v !== keys[0]); await click(0); await click(b); await hold(36); }
      const done = new Set();
      for (let i = 0; i < n; i++) { if (done.has(i)) continue; const j = keys.findIndex((v, k) => k !== i && v === keys[i]);
        await click(i); await click(j); done.add(i); done.add(j); s.mark("match"); await hold(26); }
      if (r === 0) { s.mark("next"); await s.waitFor(() => cards.length === 8 && !cards.some(c => c.done), 200); await hold(30); }
    }
    s.mark("allfound"); await hold(60);
  },
  // Count and Print: count each toy in the pile with a tap (a number pops up on each), then tap the right number; 3 rounds
  async count(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    await hold(20); await s.tap("#startBtn"); await hold(36);
    for (let r = 0; r < 3; r++) {
      const n = await s.page.evaluate(() => document.querySelectorAll(".pile button").length);
      for (let i = 1; i <= n; i++) { await s.tap(`.pile button:nth-child(${i})`); if (r === 0) s.mark("count"); await hold(16); }
      await hold(14); await s.tap(`.nums button:nth-child(${n})`); s.mark("yes"); await hold(66);
    }
    await hold(40);
  },
  // Peekaboo Cups: friends hide under cups (they swap in round 3); tap the cup with the named friend; round 2 lifts a wrong cup first
  // Toy Dress-up Hats: drag a hat onto the friend of the same colour (one drag shown slowly), a wrong try in round 2, the hat party in round 3
  async hats(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    const idx = () => s.page.evaluate(() => { const h = hats.find(o => !o.el.classList.contains("used")); return { hi: hats.indexOf(h), pi: pals.findIndex(o => o.toy === h.toy), wi: pals.findIndex(o => o.toy !== h.toy && !o.done) }; });
    const box = async (sel, i) => (await s.page.$$(sel))[i].boundingBox();
    await hold(24); await s.tap("#startBtn"); await hold(30);
    for (let r = 0; r < 3; r++) {
      await until(() => running && !locked && document.querySelector(".hat:not(.used)"));
      const n = await s.page.evaluate(() => pals.length);
      for (let k = 0; k < n; k++) {
        await until(() => !locked); await hold(k === 0 ? 14 : 8);
        const { hi, pi, wi } = await idx();
        if (r === 1 && k === 0 && wi >= 0) {
          const h = await box(".hat", hi); await s.page.mouse.click(h.x + h.width / 2, h.y + h.height / 2); await hold(10);
          const w = await box(".pal", wi); await s.page.mouse.click(w.x + w.width / 2, w.y + w.height / 2); s.mark("oops"); await hold(36);
          await until(() => !locked); await s.page.evaluate(() => { if (sel) select(null); }); await hold(6);
        }
        const a = await box(".hat", hi), c = await box(".pal", pi), ax = a.x + a.width / 2, ay = a.y + a.height / 2, cx = c.x + c.width / 2, cy = c.y + c.height * 0.4;
        await s.page.mouse.move(ax, ay); await s.page.mouse.down();
        const steps = r === 0 && k === 0 ? 26 : 14;
        for (let t = 1; t <= steps; t++) { const e = t / steps, q = e * e * (3 - 2 * e); await s.page.mouse.move(ax + (cx - ax) * q, ay + (cy - ay) * q); await fr(); }
        await s.page.mouse.up(); s.mark("hat"); await hold(30);
      }
      s.mark("party"); await hold(r === 2 ? 70 : 50);
    }
    await hold(10);
  },
  // Toy Blossom Garden: tap each friend's pot four times; the branch grows, buds, then bursts into apricot or peach flowers
  async blossom(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await hold(24); await s.tap("#startBtn"); await hold(30);
    for (let r = 0; r < 3; r++) {
      await until(() => running && plots.length && plots.every(o => o.s === 0)); await hold(r === 0 ? 20 : 12);
      const n = await s.page.evaluate(() => plots.length);
      for (let k = 0; k < n; k++) {
        for (let t = 0; t < 4; t++) {
          await s.tap(`.plot:nth-child(${k + 1})`);
          if (t === 0 && (r === 0 || k === 0)) s.mark("grow");
          if (t === 3) s.mark("bloom");
          await hold(t < 3 ? (r === 0 ? 11 : 7) : (r === 0 ? 38 : 26));
        }
      }
      s.mark("party"); await hold(r === 2 ? 40 : 36);
    }
    await until(() => !document.getElementById("over").hidden, 200); await hold(50);
  },
  // Toy Heart Caterpillar Parade: tap the friend holding the next heart's colour and it hops onto the caterpillar (one wrong friend giggles in round 1)
  async caterpillar(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await hold(24); await s.tap("#startBtn"); await hold(30);
    for (let r = 0; r < 3; r++) {
      await until(() => running && !busy && pals.length && filled === 0); await hold(r === 0 ? 24 : 14);
      const n = await s.page.evaluate(() => pals.length);
      for (let k = 0; k < n; k++) {
        await until(() => running && !busy && order[filled]); if (r === 0 && k < 2) s.mark("want"); await hold(r === 0 ? 22 : 18);
        const ix = await s.page.evaluate(() => ({ ok: pals.indexOf(order[filled]), no: pals.findIndex(o => o !== order[filled] && !o.done) }));
        if (r === 0 && k === 0 && ix.no >= 0) { await s.tap(`.pal >> nth=${ix.no}`); s.mark("oops"); await hold(34); }
        await s.tap(`.pal >> nth=${ix.ok}`); s.mark(k === n - 1 ? "full" : "hop"); await hold(r === 0 ? 44 : 40);
      }
      s.mark("party"); await hold(r === 2 ? 70 : 60);
    }
    await until(() => !document.getElementById("over").hidden, 200); await hold(50);
  },
  // Toy Capybara Train: tap the capybara to add seats, ring too early once ("more seats, please"), then ride; rounds 1 and 2 (one spare seat for an extra friend)
  async ride(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await s.page.addStyleTag({ content: ".room{margin-bottom:158px}" });   // keep the bell above the Shorts overlay and the URL tag
    await s.page.clock.pauseAt(await s.page.evaluate(() => Date.now() + 200));
    await hold(20); await s.tap("#startBtn"); await hold(4);
    for (let r = 0; r < 2; r++) {
      await until(() => running && !busy && seats() === 0, 120); await hold(r === 0 ? 14 : 8);
      const n = await s.page.evaluate(() => pals.length);
      for (let i = 0; i < n + r; i++) {
        if (r === 0 && i === n - 1) { await s.tap("#bell"); s.mark("oops"); await hold(34); }
        await s.tap("#pull"); s.mark(i === n ? "extra" : "seat"); await hold(i === n ? 26 : 17);
      }
      await hold(6); await s.tap("#bell"); s.mark("aboard");
      await until(() => trip && trip.out, 260); s.mark("ride"); await until(() => !trip || !trip.out, 90);
    }
  },
  // Toy Mandarin Balance: tap the friend in the picture, its mandarin lands on the capybara's stack (one wrong friend giggles); rounds 1 and 2
  async balance(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await s.page.addStyleTag({ content: ".room{margin-bottom:158px}" });   // keep the friends above the Shorts overlay and the URL tag
    await s.page.clock.pauseAt(await s.page.evaluate(() => Date.now() + 200));   // real time must not leak into the fake clock, or the bath scene is cut short
    await hold(24); await s.tap("#startBtn"); await hold(6);
    for (let r = 0; r < 2; r++) {
      await until(() => running && !busy && filled === 0); await hold(r === 0 ? 26 : 16);
      const n = await s.page.evaluate(() => pals.length);
      for (let k = 0; k < n; k++) {
        await until(() => running && !busy); await hold(k ? 9 : 4);
        const ix = await s.page.evaluate(() => ({ ok: pals.indexOf(order[filled]), no: pals.findIndex(o => o !== order[filled] && !o.done) }));
        if (r === 0 && k === 1 && ix.no >= 0) { await s.tap(`.pal >> nth=${ix.no}`); s.mark("oops"); await hold(32); }
        await s.tap(`.pal >> nth=${ix.ok}`); await until(() => busy && stack.length && !stack.at(-1).free, 60); s.mark("plop");
      }
      await until(() => document.getElementById("say").textContent === K.t("count"), 90); s.mark("count");
      await until(() => floating, 160); s.mark("ahh"); await hold(r === 0 ? 40 : 64);
      if (r === 0) await until(() => round === 1, 200);
    }
  },
  // Toy Hop Race: hold to squash the spring, let go to hop one pad; long holds flip; rounds 1 and 2, a hug at the end of each
  async hop(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await s.page.addStyleTag({ content: ".room{margin-bottom:158px}" });   // keep the pads above the Shorts overlay and the URL tag
    await hold(24); await s.tap("#startBtn"); await hold(6);
    for (let r = 0; r < 2; r++) {
      const n = await s.page.evaluate(() => stops.length - 1);
      for (let k = 0; k < n; k++) {
        await until(() => running && !busy); await hold(k ? 3 : 18);
        const big = r === 0 ? k === 0 || k === 2 : k === 1 || k === 3, bb = await (await s.page.$("#room")).boundingBox();
        await s.page.mouse.move(bb.x + bb.width / 2, bb.y + bb.height * 0.6); await s.page.mouse.down(); if (big) s.mark("squash"); await hold(big ? 26 : 8);
        await s.page.mouse.up(); s.mark(big ? "big" : "hop");
        if (k < n - 1) await until(() => !busy, 90); else { await until(() => pal.classList.contains("dance"), 90); s.mark("hug"); }
      }
      if (r === 0) await until(() => round === 1, 200); else await hold(62);
    }
  },
  // Toy Wiggle Pals Dance: tap the friend holding pieces in the head's colour; they click on and the pal dances (one wrong friend giggles in round 1)
  async wiggle(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await s.page.addStyleTag({ content: ".room{margin-bottom:158px}" });   // keep the friends above the Shorts overlay and the URL tag
    await hold(24); await s.tap("#startBtn"); await hold(6);
    for (let r = 0; r < 2; r++) {
      const n = await s.page.evaluate(() => pals.length);
      for (let k = 0; k < n; k++) {
        await until(() => running && !busy && cur); if (r === 0 && k < 2) s.mark("want"); await hold(r === 0 ? 26 : 16);
        const ix = await s.page.evaluate(() => ({ ok: pals.indexOf(order[filled]), no: pals.findIndex(o => o !== order[filled] && !o.done) }));
        if (r === 0 && k === 1 && ix.no >= 0) { await s.tap(`.pal >> nth=${ix.no}`); s.mark("oops"); await hold(34); }
        await s.tap(`.pal >> nth=${ix.ok}`); await until(() => cur && cur.el.querySelector(".pop"), 60);
        await until(() => !cur || cur.el.classList.contains("jig"), 60); s.mark("dance");
        await until(() => !cur, 90);
      }
      await until(() => dancers.length === pals.length && dancers[0].el.classList.contains("jig"), 60); s.mark("party");
      if (r === 0) await until(() => round === 1, 200); else await hold(66);
    }
  },
  // Toy Lucky Door Signs: a friend walks up with a red sign; tap the house with the same colour (one wrong house giggles in round 1)
  async doors(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await s.page.addStyleTag({ content: ".room{margin-bottom:158px}" });   // keep the walking friend above the Shorts overlay and the URL tag
    await hold(24); await s.tap("#startBtn"); await hold(6);
    for (let r = 0; r < 3; r++) {
      const n = await s.page.evaluate(() => homes.length);
      for (let k = 0; k < n; k++) {
        if (k === 0 || r === 0) s.mark("walk");
        await until(() => running && !busy); await hold(r === 0 ? 16 : 6);
        const ix = await s.page.evaluate(() => ({ ok: homes.indexOf(order[at]), no: homes.findIndex(o => o !== order[at] && !o.done) }));
        if (r === 0 && k === 1 && ix.no >= 0) { await s.tap(`.house >> nth=${ix.no}`); s.mark("oops"); await hold(34); }
        await s.tap(`.house >> nth=${ix.ok}`); await until(() => order[at - 1] && order[at - 1].el.classList.contains("open") && !walker, 80);
        s.mark("home"); if (k < n - 1) await until(() => walker, 80);
      }
      await until(() => homes.every(o => o.el.classList.contains("party")), 80); s.mark("party");
      const last = r === 2; await until(last ? () => !document.getElementById("over").hidden : () => homes.every(o => !o.done), 200);
    }
    await hold(40);
  },
  // Toy Axolotl Heart Pond: an axolotl pops up with 1 to 5 hearts; tap the lily pad with the same number (one wrong pad giggles in round 1)
  async pond(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await s.page.addStyleTag({ content: ".room{margin-bottom:158px}" });   // keep the lily pads above the Shorts overlay and the URL tag
    await hold(24); await s.tap("#startBtn"); await hold(4);
    for (let r = 0; r < 3; r++) {
      const n = await s.page.evaluate(() => pads.length);
      for (let k = 0; k < n; k++) {
        if (k === 0 || r === 0) s.mark("pop");
        await until(() => running && !busy); await hold(r === 0 ? 18 : 7);
        const ix = await s.page.evaluate(() => ({ ok: pads.indexOf(order[at]), no: pads.findIndex(o => o !== order[at] && !o.done), n: order[at].n }));
        if (r === 0 && k === 1 && ix.no >= 0) { await s.tap(`.pad >> nth=${ix.no}`); s.mark("oops"); await hold(32); }
        await s.tap(`.pad >> nth=${ix.ok}`); await hold(6); s.mark("n" + ix.n);
        const done = await s.page.evaluate(() => at); for (let i = 0; i < 90 && await s.page.evaluate(() => at) === done; i++) await fr();
        if (k < n - 1) { await until(() => axo.firstChild.style.transform === "translateY(105%)", 80); }
      }
      await until(() => pads.every(o => o.el.classList.contains("party")), 90); s.mark("party");
      const last = r === 2; await until(last ? () => !document.getElementById("over").hidden : () => pads.every(o => !o.done), 200);
    }
    await hold(40);
  },
  // Toy Valentine Mailbox Hugs: tap the heart mailbox, a card flies out with a toy's picture; tap that friend for a hug (one wrong friend giggles in round 1)
  async hugs(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await hold(24); await s.tap("#startBtn"); await hold(30);
    for (let r = 0; r < 3; r++) {
      await until(() => running && !busy && pals.length && pals.every(o => !o.done)); await hold(r === 0 ? 20 : 10);
      const n = await s.page.evaluate(() => pals.length);
      for (let k = 0; k < n; k++) {
        await until(() => running && !busy && !cardOut); await s.tap(".box"); s.mark("mail");
        await until(() => running && !busy && cardOut); await hold(r === 0 ? 22 : 12);
        const ix = await s.page.evaluate(() => ({ ok: pals.indexOf(target), no: pals.findIndex(o => o !== target && !o.done) }));
        if (r === 0 && k === 0 && ix.no >= 0) { await s.tap(`.pal >> nth=${ix.no}`); s.mark("oops"); await hold(32); }
        await s.tap(`.pal >> nth=${ix.ok}`); s.mark("hug"); await hold(r === 0 ? 54 : 44);
      }
      s.mark("party"); await hold(r === 2 ? 40 : 30);
    }
    await until(() => !document.getElementById("over").hidden, 200); await hold(50);
  },
  // Toy Valentine Charm Swap: the card shows a heart charm; tap the toy friend holding the same one (one wrong friend giggles in round 1)
  async charm(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await hold(24); await s.tap("#startBtn"); await hold(30);
    for (let r = 0; r < 3; r++) {
      await until(() => running && !busy && pals.length && pals.every(o => !o.done)); await hold(r === 0 ? 24 : 14);
      const n = await s.page.evaluate(() => pals.length);
      for (let k = 0; k < n; k++) {
        await until(() => running && !busy && target); s.mark("want"); await hold(r === 0 ? 26 : 16);
        const ix = await s.page.evaluate(() => ({ ok: pals.findIndex(o => o.charm === target), no: pals.findIndex(o => o.charm !== target && !o.done) }));
        if (r === 0 && k === 0 && ix.no >= 0) { await s.tap(`.pal >> nth=${ix.no}`); s.mark("oops"); await hold(34); }
        await s.tap(`.pal >> nth=${ix.ok}`); s.mark("swap"); await hold(r === 0 ? 56 : 46);
      }
      s.mark("party"); await hold(r === 2 ? 40 : 30);
    }
    await until(() => !document.getElementById("over").hidden, 200); await hold(50);
  },
  // Toy Tet Market: the basket shows a Tet treat; tap the toy friend's stall that sells it (one wrong stall giggles in round 1)
  async market(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await hold(24); await s.tap("#startBtn"); await hold(30);
    for (let r = 0; r < 3; r++) {
      await until(() => running && !busy && stalls.length && stalls.every(o => !o.done)); await hold(r === 0 ? 24 : 14);
      const n = await s.page.evaluate(() => stalls.length);
      for (let k = 0; k < n; k++) {
        await until(() => running && !busy && target); s.mark("want"); await hold(r === 0 ? 26 : 16);
        const ix = await s.page.evaluate(() => ({ ok: stalls.findIndex(o => o.item === target), no: stalls.findIndex(o => o.item !== target && !o.done) }));
        if (r === 0 && k === 0 && ix.no >= 0) { await s.tap(`.stall >> nth=${ix.no}`); s.mark("oops"); await hold(34); }
        await s.tap(`.stall >> nth=${ix.ok}`); s.mark("buy"); await hold(r === 0 ? 50 : 40);
      }
      s.mark("party"); await hold(r === 2 ? 40 : 30);
    }
    await until(() => !document.getElementById("over").hidden, 200); await hold(50);
  },
  // Toy Treasure Box: tap the heart box, the lid pops up with a friend's sticker, tap that friend (one wrong friend giggles in round 1)
  async treasure(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await hold(24); await s.tap("#startBtn"); await hold(30);
    for (let r = 0; r < 3; r++) {
      await until(() => running && !busy && phase === "box" && pals.length && pals.every(p => !p.done)); await hold(r === 0 ? 18 : 10);
      const n = await s.page.evaluate(() => pals.length);
      for (let k = 0; k < n; k++) {
        await until(() => running && !busy && phase === "box"); await hold(k === 0 ? 6 : 3);
        await s.tap(".chest"); s.mark("open"); await until(() => phase === "pal" && !busy); await hold(r === 0 ? 22 : 14);
        const ix = await s.page.evaluate(() => ({ ok: pals.findIndex(p => p.toy === target), no: pals.findIndex(p => p.toy !== target) }));
        if (r === 0 && k === 0) { await s.tap(`.pal >> nth=${ix.no}`); s.mark("oops"); await hold(30); }
        await s.tap(`.pal >> nth=${ix.ok}`); s.mark("give"); await hold(r === 0 ? 40 : 30);
      }
      s.mark("party"); await hold(r === 2 ? 40 : 30);
    }
    await until(() => !document.getElementById("over").hidden, 200); await hold(50);
  },
  // Toy Valentine Post: tap each heart card; it flies into that toy friend's mailbox, the door opens and the friend dances
  async post(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await hold(24); await s.tap("#startBtn"); await hold(30);
    for (let r = 0; r < 3; r++) {
      await until(() => running && !busy && cards.length && cards.every(c => !c.done)); await hold(r === 0 ? 20 : 12);
      const n = await s.page.evaluate(() => cards.length);
      for (let k = 0; k < n; k++) {
        await until(() => running && !busy); await hold(k === 0 ? 6 : 4);
        await s.tap(".vcard:not(.gone)"); s.mark("send"); await hold(r === 0 ? 40 : 28);
      }
      s.mark("party"); await hold(r === 2 ? 40 : 30);
    }
    await until(() => !document.getElementById("over").hidden, 200); await hold(50);
  },
  // Toy Heart Hunt: tap the toy friends on the shelf; hearts hide behind some (one friend giggles "not here" in rounds 1 and 2)
  async heart(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await hold(24); await s.tap("#startBtn"); await hold(30);
    for (let r = 0; r < 3; r++) {
      await until(() => running && !busy && slots.length && slots.every(o => !o.open)); await hold(r === 0 ? 20 : 14);
      if (r < 2) { const e = await s.page.evaluate(() => slots.findIndex(o => !o.heart)); await s.tap(`#shelf button:nth-of-type(${e + 1})`); s.mark("oops"); await hold(34); }
      const hs = await s.page.evaluate(() => slots.map((o, i) => o.heart ? i : -1).filter(i => i >= 0));
      for (const i of hs) { await s.tap(`#shelf button:nth-of-type(${i + 1})`); s.mark("heart"); await hold(r === 0 ? 30 : 22); }
      s.mark("allfound"); await hold(r === 2 ? 40 : 30);
    }
    await until(() => !document.getElementById("over").hidden, 200); await hold(50);
  },
  // Lucky Envelope Match: drag each red envelope to the toy friend with the same colour seal (gold coins burst out); one wrong try in round 2
  async envelope(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    const idx = () => s.page.evaluate(() => { const h = hats.find(o => !o.el.classList.contains("used")); return { hi: hats.indexOf(h), pi: pals.findIndex(o => o.toy === h.toy), wi: pals.findIndex(o => o.toy !== h.toy && !o.done) }; });
    const box = async (sel, i) => (await s.page.$$(sel))[i].boundingBox();
    await hold(24); await s.tap("#startBtn"); await hold(30);
    for (let r = 0; r < 3; r++) {
      await until(() => running && !locked && document.querySelector(".env:not(.used)"));
      const n = await s.page.evaluate(() => pals.length);
      for (let k = 0; k < n; k++) {
        await until(() => !locked); await hold(k === 0 ? 14 : 8);
        const { hi, pi, wi } = await idx();
        if (r === 1 && k === 0 && wi >= 0) {
          const h = await box(".env", hi); await s.page.mouse.click(h.x + h.width / 2, h.y + h.height / 2); await hold(10);
          const w = await box(".pal", wi); await s.page.mouse.click(w.x + w.width / 2, w.y + w.height / 2); s.mark("oops"); await hold(36);
          await until(() => !locked); await s.page.evaluate(() => { if (sel) select(null); }); await hold(6);
        }
        const a = await box(".env", hi), c = await box(".pal", pi), ax = a.x + a.width / 2, ay = a.y + a.height / 2, cx = c.x + c.width / 2, cy = c.y + c.height * 0.4;
        await s.page.mouse.move(ax, ay); await s.page.mouse.down();
        const steps = r === 0 && k === 0 ? 26 : 14;
        for (let t = 1; t <= steps; t++) { const e = t / steps, q = e * e * (3 - 2 * e); await s.page.mouse.move(ax + (cx - ax) * q, ay + (cy - ay) * q); await fr(); }
        await s.page.mouse.up(); s.mark("give"); await hold(30);
      }
      s.mark("party"); await hold(r === 2 ? 70 : 50);
    }
    await hold(10);
  },
  // Toy Echo Pattern: watch the toys sing in order, then tap them back (round 2 shows one wrong tap, which replays the song)
  async echo(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await hold(24); await s.tap("#startBtn");
    for (let r = 0; r < 4; r++) {
      await until(`running && round === ${r} && document.getElementById("board").classList.contains("off")`);
      s.mark("watch");
      await until(() => !locked); s.mark("turn"); await hold(r === 0 ? 16 : 10);
      if (r === 1) {
        const bad = await s.page.evaluate(() => (song[0] + 1) % pads.length); await s.tap(`.pad:nth-child(${bad + 1})`); s.mark("oops");
        await until(() => locked); await until(() => !locked); await hold(10);
      }
      const seq = await s.page.evaluate(() => song.slice());
      for (let k = 0; k < seq.length; k++) { await s.tap(`.pad:nth-child(${seq[k] + 1})`); if (k === seq.length - 1) s.mark("echo"); await hold(14); }
      await hold(r === 3 ? 70 : 30);
    }
    await hold(10);
  },
  async peek(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await hold(24); await s.tap("#startBtn");
    for (let r = 0; r < 4; r++) {
      await until(() => document.querySelector(".spot.down:not(.up)"));
      s.mark("hide");
      if (r === 2) { await until(() => /Watch|Nhìn/.test(document.getElementById("ask").textContent) || !locked); s.mark("mix"); }
      await until(() => !locked && document.querySelector("#pic img")); await hold(r === 0 ? 30 : 18);
      if (r === 1) { const bad = await s.page.evaluate(() => spots.findIndex(o => o.toy !== target)); await s.tap(`.spot:nth-of-type(${bad + 1})`); s.mark("oops");
        await until(() => !locked); await hold(14); }
      const i = await s.page.evaluate(() => spots.findIndex(o => o.toy === target));
      await s.tap(`.spot:nth-of-type(${i + 1})`); s.mark("found"); await hold(r === 3 ? 80 : 50);
    }
    await hold(10);
  },
  // Toy Ice Skating: draw one swooping line through the snowflakes; the toy skates along it and catches them (3 friends)
  async ice(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    await hold(24); await s.tap("#startBtn"); await hold(20);
    const bb = await (await s.page.$("#field")).boundingBox();
    for (let r = 0; r < 3; r++) {
      for (let i = 0; i < 200 && !(await s.page.evaluate(n => running && round === n && !!sk && flakes.some(f => !f.got), r)); i++) await fr();
      if (r === 0) s.mark("ready");
      await hold(r === 0 ? 20 : 10);
      for (let stroke = 0; stroke < 4; stroke++) {
        const st = await s.page.evaluate(() => ({ fl: flakes.filter(f => !f.got).map(f => [f.x, f.y]), sk: [sk.x, sk.y], round }));
        if (st.round > r || !st.fl.length) break;
        // visit the snowflakes nearest-first, aiming the toy's middle at each one
        let cur = st.sk; const pts = [cur], left = st.fl.slice();
        while (left.length) { left.sort((a, b) => Math.hypot(a[0] - cur[0], a[1] - cur[1]) - Math.hypot(b[0] - cur[0], b[1] - cur[1])); const f = left.shift(); cur = [f[0], f[1] + 22]; pts.push(cur); }
        const dense = []; for (let i = 1; i < pts.length; i++) { const [a, b] = [pts[i - 1], pts[i]], n = Math.max(2, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 24));
          for (let k = 1; k <= n; k++) { const t = k / n, bend = Math.sin(Math.PI * t) * 18 * (i % 2 ? 1 : -1); dense.push([a[0] + (b[0] - a[0]) * t - bend * (b[1] - a[1]) / Math.hypot(b[0] - a[0], b[1] - a[1] || 1), a[1] + (b[1] - a[1]) * t + bend * (b[0] - a[0]) / Math.hypot(b[0] - a[0], b[1] - a[1] || 1)]); } }
        await s.page.mouse.move(bb.x + st.sk[0], bb.y + st.sk[1]); await s.page.mouse.down(); if (r === 0 && stroke === 0) s.mark("draw");
        for (const [x, y] of dense) { await s.page.mouse.move(bb.x + x, bb.y + y); await fr(); }
        await s.page.mouse.up();
        let got = await s.page.evaluate(() => caught);
        for (let i = 0; i < 300; i++) { const c = await s.page.evaluate(() => ({ caught, busy: path.length > 0, round })); if (c.caught > got) { got = c.caught; if (c.round === r) s.mark("catch"); } if (!c.busy || c.round > r) break; await fr(); }
        await hold(6);
      }
      await hold(4); s.mark(r === 2 ? "last" : "done"); await hold(r === 2 ? 50 : 40);
    }
  },
  // Toy Lantern Parade: tap each toy friend to light its lantern (3, 4, then 5 friends); when all glow they march across the night sky
  async lantern(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    await hold(24); await s.tap("#startBtn"); await hold(6);
    for (let r = 0; r < 3; r++) {
      for (let i = 0; i < 300 && !(await s.page.evaluate(n => running && round === n && phase === "light", r)); i++) await fr();
      if (r === 0) s.mark("ready");
      await hold(r === 0 ? 16 : 6);
      const n = await s.page.evaluate(() => line.length);
      for (let i = 0; i < n; i++) {
        const p = await s.page.evaluate(i => { const sz = size(), b = cv.getBoundingClientRect(); return [b.left + line[i].x, b.top + baseY(i) - sz * 0.5]; }, i);
        await s.page.mouse.click(...p); if (r === 0 || i === 0) s.mark("light"); await hold(r === 0 ? 20 : 12);
      }
      s.mark(r === 2 ? "last" : "parade");
      for (let i = 0; i < 400 && (await s.page.evaluate(n => running && round === n, r)); i++) await fr();
    }
    await hold(50);
  },
  // Toy Sled Race: a toy friend waits on a sled at the top of the hill; tap the sled, it bumps over two humps and plops into the snow pile (5 rides)
  async sled(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const until = async (fn, max = 400) => { for (let i = 0; i < max; i++) { if (await s.page.evaluate(fn)) return; await fr(); } };
    await hold(24); await s.tap("#startBtn");
    for (let r = 0; r < 5; r++) {
      await until(`!!sled && sled.state === "wait"`);
      if (r === 0) s.mark("ready");
      await hold(r === 0 ? 26 : 12);
      await s.tap("#push"); s.mark("push");
      await until(`!sled || sled.passed >= 1`); if (r < 2) s.mark("bump");
      await until(`rides > ${r}`);
      s.mark(r === 4 ? "last" : "land"); await hold(r === 4 ? 44 : 22);
    }
  },
  // Toy Snowball Toss: toy friends peek out of snow forts; tap each one a moment after it peeks (one throw at an empty fort in round 2), snowball flies, friend giggles
  async snow(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    await hold(24); await s.tap("#startBtn"); await hold(16);
    let seen = -1, upFor = 0, missed = false, lastRound = 0;
    for (let i = 0; i < 1100; i++) {
      const st = await s.page.evaluate(() => ({ over: !document.getElementById("over").hidden, round, hits, total, up: forts.findIndex(f => f.up && !f.hitNow), empty: forts.findIndex(f => !f.up) }));
      if (st.over || st.round >= 2) break;
      if (st.round !== lastRound) { lastRound = st.round; s.mark("next"); }
      if (st.up >= 0) {
        if (st.up !== seen) { seen = st.up; upFor = 0; if (st.total === 0) s.mark("peek"); }
        upFor++;
        if (st.round === 1 && !missed && st.hits === 1 && st.empty >= 0 && upFor === 4) { missed = true; await s.tap(`.fort:nth-child(${st.empty + 1}) .tap`); s.mark("oops"); await hold(20); continue; }
        if (upFor >= (st.round === 0 ? 16 : 10)) { await s.tap(`.fort:nth-child(${st.up + 1}) .tap`); s.mark("hit"); seen = -1; await hold(st.round === 0 ? 30 : 22); continue; }
      }
      await fr();
    }
    s.mark("done"); await hold(40);
  },
  // Gift Box Surprise: swipe across the lid (first present) or tap it (second), twist by twist, until it pops and a toy friend jumps out onto the shelf
  async gift(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    await hold(24); await s.tap("#startBtn"); await hold(20);
    for (let r = 0; r < 4; r++) {
      const bb = await (await s.page.$("#lid")).boundingBox(), y = bb.y + bb.height / 2, xl = bb.x + bb.width * 0.15, xr = bb.x + bb.width * 0.85;
      s.mark("twist");
      if (r % 2 === 0) {          // swipe back and forth across the lid
        await s.page.mouse.move(xl, y); await s.page.mouse.down();
        for (let k = 0; k < 8 && !(await s.page.evaluate(() => locked)); k++) { const a = k % 2 ? xr : xl, b2 = k % 2 ? xl : xr;
          for (let i = 1; i <= 9; i++) { await s.page.mouse.move(a + (b2 - a) * i / 9, y); await fr(); } }
        await s.page.mouse.up();
      } else {                    // tap, tap, tap
        for (let k = 0; k < 6 && !(await s.page.evaluate(() => locked)); k++) { await s.page.mouse.click(bb.x + bb.width / 2, y); await hold(12); }
      }
      s.mark("pop"); await hold(r === 3 ? 80 : 76);
    }
    await hold(10);
  },
  // Flashlight Friends: the room is dark; the flashlight sweeps around, finds the named friend and taps it (round 2 lights a wrong friend first), the lights come on
  async torch(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const centre = async sel => { const bb = await (await s.page.$(sel)).boundingBox(); return [bb.x + bb.width / 2, bb.y + bb.height / 2]; };
    let cur = null;
    const glide = async (to, k) => { const from = cur || to; for (let i = 1; i <= k; i++) { const t = i / k, e = t * t * (3 - 2 * t); await s.page.mouse.move(from[0] + (to[0] - from[0]) * e, from[1] + (to[1] - from[1]) * e); await fr(); } cur = to; };
    await hold(24); await s.tap("#startBtn"); await hold(20);
    for (let r = 0; r < 4; r++) {
      const room = await s.page.$("#room").then(e => e.boundingBox());
      cur = [room.x + room.width / 2, room.y + room.height / 2]; await s.page.mouse.move(...cur); await hold(8);
      s.mark("search");
      if (r === 0) { await glide([room.x + room.width * 0.2, room.y + room.height * 0.25], 22); await glide([room.x + room.width * 0.8, room.y + room.height * 0.45], 26); }
      if (r === 1) { const bad = await s.page.evaluate(() => [...document.querySelectorAll("#toys .toy")].find(x => x.dataset.slug !== target.slug).dataset.slug);
        const p = await centre(`#toys .toy[data-slug="${bad}"]`); await glide(p, 24); await hold(6); await s.page.mouse.click(...p); s.mark("oops"); await hold(40); }
      const slug = await s.page.evaluate(() => target.slug), p = await centre(`#toys .toy[data-slug="${slug}"]`);
      await glide(p, r === 0 ? 30 : 22); await hold(10); await s.page.mouse.click(...p); s.mark("found"); await hold(r === 3 ? 70 : 58);
    }
    await hold(10);
  },
  // Bubble Pop: the sky names a toy friend; tap the bubble that holds it (round 2 shows one wrong bubble first), it pops and hops
  async bubbles(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    await hold(24); await s.tap("#startBtn"); await hold(44);
    for (let r = 0; r < 4; r++) {
      if (r === 1) { const bad = await s.page.evaluate(() => [...document.querySelectorAll(".bub")].find(x => x.dataset.slug !== target.slug).dataset.slug); await s.tap(`.bub[data-slug="${bad}"]`); s.mark("oops"); await hold(30); }
      await hold(r === 0 ? 40 : 14);
      const slug = await s.page.evaluate(() => target.slug);
      await s.tap(`.bub[data-slug="${slug}"]`); s.mark("pop"); await hold(r === 0 ? 70 : 60);
    }
    await hold(20);
  },
  // Toy Bakery: a toy orders a cake by picture; tap the toppings in its bubble (round 1 slowly, one wrong tap in round 2), oven dings, toy hops
  async bakery(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    await hold(24); await s.tap("#startBtn"); await hold(44);
    for (let r = 0; r < 4; r++) {
      const order = await s.page.evaluate(() => order.slice());
      if (r === 1) { const bad = await s.page.evaluate(() => KINDS.find(k => !order.includes(k))); await s.tap(`#tops button[data-k="${bad}"]`); await hold(26); }
      for (const k of order) { await s.tap(`#tops button[data-k="${k}"]`); s.mark("top"); await hold(r === 0 ? 24 : 16); }
      s.mark("ding"); await hold(r === 0 ? 96 : 82);
    }
    await hold(20);
  },
  // Sort the Toys: drag each toy into the box that shows its friend (or its size); 3 rounds, shown in full for round 1 and quicker after
  async sort(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    await hold(20); await s.tap("#startBtn"); await hold(40);
    for (let r = 0; r < 3; r++) {
      const n = await s.page.evaluate(() => items.length);
      for (let i = 0; i < n; i++) {
        const t = await s.page.evaluate(() => { const it = items.find(x => !x.in); const a = it.el.getBoundingClientRect(), b = boxesEl.children[it.box].getBoundingClientRect(); return [a.x + a.width / 2, a.y + a.height / 2, b.x + b.width / 2, b.y + 30]; });
        await s.page.mouse.move(t[0], t[1]); await s.page.mouse.down(); const steps = r === 0 ? 10 : 6;
        for (let k = 1; k <= steps; k++) { await s.page.mouse.move(t[0] + (t[2] - t[0]) * k / steps, t[1] + (t[3] - t[1]) * k / steps); await fr(); }
        await s.page.mouse.up(); s.mark("sorted"); await hold(r === 0 ? 14 : 8);
      }
      s.mark("round"); await hold(60);
    }
    await hold(40);
  },
  async train(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); }
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    await hold(20); await s.tap("#startBtn"); await hold(40);
    let lastRound = -1;
    for (let guard = 0; guard < 1500; guard++) {   // play by state: drag whatever is waiting, otherwise let the train come and go
      const st = await s.page.evaluate(() => ({ over: !document.getElementById("over").hidden, round, busy, waiting: items.some(x => !x.in) }));
      if (st.over) break;
      if (st.round !== lastRound) { if (lastRound >= 0) s.mark("round"); lastRound = st.round; await hold(30); continue; }
      if (st.busy || !st.waiting) { await fr(); continue; }
      const t = await s.page.evaluate(() => { const it = items.find(x => !x.in), a = it.el.getBoundingClientRect(), b = document.querySelectorAll(".car:not(.engine)")[it.box].getBoundingClientRect(); return [a.x + a.width / 2, a.y + a.height / 2, b.x + b.width / 2, b.y + 30]; });
      await s.page.mouse.move(t[0], t[1]); await s.page.mouse.down(); const steps = st.round === 0 ? 10 : 6;
      for (let k = 1; k <= steps; k++) { await s.page.mouse.move(t[0] + (t[2] - t[0]) * k / steps, t[1] + (t[3] - t[1]) * k / steps); await fr(); }
      await s.page.mouse.up(); s.mark("loaded"); await hold(st.round === 0 ? 14 : 8);
    }
    await hold(60);
  },
  // Jigsaw Friends: drag each piece to its dotted spot (one wrong try first, it springs back); rounds 1 and 2
  async jigsaw(s) {
    const fr = async () => { await s.page.evaluate(dt => { for (const a of document.getAnimations()) { if (a.playState === "finished") continue; a.pause(); const end = a.effect.getComputedTiming().endTime; a.currentTime = Math.min((a.currentTime || 0) + dt, end); if (a.currentTime >= end) a.finish(); } }, DT); await s.frame(); };
    const hold = async k => { for (let i = 0; i < k; i++) await fr(); };
    const drag = async (from, to, steps) => { await s.page.mouse.move(from[0], from[1]); await s.page.mouse.down(); await fr();
      for (let k = 1; k <= steps; k++) { await s.page.mouse.move(from[0] + (to[0] - from[0]) * k / steps, from[1] + (to[1] - from[1]) * k / steps); await fr(); } await s.page.mouse.up(); };
    await hold(20); await s.tap("#startBtn"); await hold(40);
    for (let r = 0; r < 2; r++) {
      const n = await s.page.evaluate(() => pieces.length);
      for (let i = 0; i < n; i++) {
        const t = await s.page.evaluate(wrong => { const o = pieces.find(x => !x.placed), a = o.el.getBoundingClientRect(), st = stage.getBoundingClientRect();
          let sl = o.slot; if (wrong) sl = slots.find(x => x !== o.slot && !x.piece);
          return [a.x + a.width / 2, a.y + a.height / 2, st.left + lay.bx + sl.col * lay.c + lay.c / 2, st.top + lay.by + sl.row * lay.c + lay.c / 2 + 24]; }, r === 0 && i === 0);
        await drag([t[0], t[1]], [t[2], t[3]], r === 0 ? 14 : 9);
        if (r === 0 && i === 0) { await hold(20); const u = await s.page.evaluate(() => { const o = pieces.find(x => !x.placed), a = o.el.getBoundingClientRect(), st = stage.getBoundingClientRect(), sl = o.slot;
            return [a.x + a.width / 2, a.y + a.height / 2, st.left + lay.bx + sl.col * lay.c + lay.c / 2, st.top + lay.by + sl.row * lay.c + lay.c / 2 + 24]; }); await drag([u[0], u[1]], [u[2], u[3]], 14); }
        s.mark("place"); await hold(r === 0 ? 14 : 8);
      }
      s.mark("done"); await hold(r === 0 ? 70 : 50);
    }
  },
  // Spin to Match: tap the arrows (and one drag) to turn the toy to the picture's pose, five rounds
  async spin(s) {
    await s.waitFor(() => window.__game && window.__game.ready());
    await s.hold(20); await s.tap("#startBtn"); await s.hold(30);
    const bb = await (await s.page.$("#view")).boundingBox();
    for (let r = 0; r < 5; r++) {
      for (let i = 0; i < 12; i++) {
        const st = await s.page.evaluate(() => { let a = __game.target() - __game.angle(); a = ((a + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI; return { d: a, busy: __game.busy() }; });
        if (st.busy) break;
        if (r === 2 && i === 0) { const px = st.d / 0.012; await s.page.mouse.move(bb.x + bb.width / 2, bb.y + bb.height * 0.62); await s.page.mouse.down();
          for (let k = 1; k <= 14; k++) { await s.page.mouse.move(bb.x + bb.width / 2 + px * k / 14, bb.y + bb.height * 0.62); await s.frame(); } await s.page.mouse.up(); }
        else { if (r === 0 && i === 0) s.mark("turn"); await s.tap(st.d > 0 ? "#rightBtn" : "#leftBtn"); }
        await s.hold(14);
      }
      await s.hold(6); s.mark("match"); await s.hold(r === 4 ? 70 : 52);
    }
    s.mark("done"); await s.hold(30);
  },
  // Toy Parade: toys march past; tap the drum each time one is on the gold spot (it hops)
  async parade(s) {
    await s.hold(20); await s.tap("#startBtn"); await s.hold(20);
    let hopsSeen = 0;
    for (let i = 0; i < 700; i++) {
      const st = await s.page.evaluate(() => ({ over: !document.getElementById("over").hidden, on: running && line.some(it => !it.ok && Math.abs(it.x - cv.width / 2) < cv.width * 0.05) }));
      if (st.over) break;
      if (st.on) { await s.tap("#drum"); s.mark("hop"); hopsSeen++; await s.frame(); await s.frame(); } else await s.frame();
    }
    s.mark("done"); await s.hold(60);
  },
  // Toy Town: put a different toy friend down with each tap, make two of them hop, then take the picture
  async town(s) {
    const pt = async (fx, fy) => { const bb = await (await s.page.$("#town")).boundingBox(); await s.page.mouse.click(bb.x + fx * bb.width, bb.y + fy * bb.height); };
    await s.hold(20); await s.tap("#startBtn"); await s.hold(30);
    const spots = [[.18, .33], [.78, .3], [.5, .72], [.2, .82], [.82, .62], [.5, .3], [.7, .9]];
    const n = await s.page.evaluate(() => document.querySelectorAll(".pick").length);
    for (let i = 0; i < spots.length; i++) {
      const picks = await s.page.$$(".pick"); await picks[(i * 3) % n].click(); await s.hold(8);
      await pt(...spots[i]); s.mark("place"); await s.hold(26);
      if (i === 5) { await s.hold(40); await s.tap("#againBtn"); await s.hold(14); }
    }
    await s.hold(20); await pt(...spots[0]); s.mark("hop"); await s.hold(30); await pt(...spots[2]); await s.hold(34);
    await s.tap("#snapBtn"); s.mark("snap"); await s.hold(50);
  },
  // Stack the Drop: drop friends when the crane is over the table
  async stack(s) {
    await s.hold(20); await s.tap("#startBtn"); await s.hold(20);
    for (let i = 0; i < 9; i++) { for (let t = 0; t < 60; t++) { const ok = await s.page.evaluate(() => Math.abs(Math.sin(window.__swing ?? 0)) < 0.12); if (ok && t > 18) break; await s.frame(); } await s.tapAt([0, -0.2]); await s.hold(28); }
    await s.hold(30);
  }
};

(async () => {
  fs.mkdirSync(outDir, { recursive: true }); for (const f of fs.readdirSync(outDir)) fs.unlinkSync(path.join(outDir, f));
  const port = 8800 + Math.floor(Math.random() * 100), srv = spawn("python3", ["-m", "http.server", String(port)], { cwd: PUBLIC, stdio: "ignore" });
  await new Promise(r => setTimeout(r, 900));
  const b = await chromium.launch({ args: ["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"] });
  const ctx = await b.newContext({ viewport: { width: 432, height: 768 }, deviceScaleFactor: +(process.env.DPR || 1.25), locale: "en-US", serviceWorkers: "block", hasTouch: false });
  const page = await ctx.newPage(); const errs = []; page.on("pageerror", e => errs.push(e.message));
  await page.route("**/*", r => { const u = r.request().url();
    if (u.startsWith("https://cdn.jsdelivr.net/npm/three@0.160.0/")) return r.fulfill({ path: "/tmp/three-src/" + u.split("three@0.160.0/")[1], contentType: "text/javascript" });
    if (u.includes("cannon-es")) return r.fulfill({ path: "/tmp/cannon/dist/cannon-es.js", contentType: "text/javascript" });
    if (u.includes("matter")) return r.fulfill({ path: "/tmp/matter/build/matter.min.js", contentType: "text/javascript" });
    if (u.startsWith("https://fonts.googleapis.com/")) return r.fulfill({ body: FONT_CSS, contentType: "text/css" });
    if (u.includes("/__fonts/")) return r.fulfill({ path: path.join(FONTS, u.split("/__fonts/")[1]), contentType: "font/ttf" });
    return u.startsWith("http://localhost") ? r.continue() : r.abort(); });
  await page.clock.install();
  // one animation frame per video frame: the page's requestAnimationFrame callbacks run only when the recorder says so
  await page.addInitScript(() => { let q = []; window.requestAnimationFrame = cb => { q.push(cb); return q.length; }; window.cancelAnimationFrame = () => {};
    window.__flushRAF = () => { const run = q; q = []; const t = performance.now(); for (const cb of run) try { cb(t); } catch (e) { console.error(e); } }; });
  await page.goto(`http://localhost:${port}/games/${gid}/`, { waitUntil: "load" });
  let n = 0; const T0 = Date.now();
  const marks = [];
  const s = {
    page, mark(label) { marks.push([n, label]); },
    async frame() { await page.clock.runFor(DT); await page.evaluate(() => window.__flushRAF && window.__flushRAF()); await page.screenshot({ path: path.join(outDir, String(n++).padStart(5, "0") + ".jpg"), type: "jpeg", quality: 92 }); if (n % 30 === 0) console.log("frame", n, ((Date.now() - T0) / n / 1000).toFixed(2) + " s/frame"); },
    async hold(k) { for (let i = 0; i < k; i++) await s.frame(); },
    async waitFor(fn, max = 400) { for (let i = 0; i < max; i++) { if (await page.evaluate(fn).catch(() => false)) return; await page.clock.runFor(DT); await page.evaluate(() => window.__flushRAF && window.__flushRAF()); await page.waitForTimeout(40); } },
    async tap(sel) { const bb = await (await page.$(sel)).boundingBox(); await page.mouse.click(bb.x + bb.width / 2, bb.y + bb.height / 2); },
    async tapAt([x, y], sel = "canvas") { const bb = await (await page.$(sel)).boundingBox(); await page.mouse.click(bb.x + (x + 1) / 2 * bb.width, bb.y + (1 - y) / 2 * bb.height); }
  };
  await DIRECTORS[gid](s);
  fs.writeFileSync(path.join(outDir, "marks.json"), JSON.stringify(marks));
  console.log(gid, "frames", n, "marks", marks.length, "errors", errs);
  await b.close(); srv.kill();
})();
