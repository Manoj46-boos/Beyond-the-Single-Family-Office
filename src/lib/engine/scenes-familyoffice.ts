/**
 * FAMILY OFFICE SCENES — the film's bespoke scene drawers.
 *
 * Every scene type named in script-data.ts that has no equivalent in the
 * generic library lives here. All of them ride the PRIVATE LEDGER design
 * system: navy rooms, brass rules, emerald/copper data ink, ivory type,
 * Playfair headlines, the Seal and the Ladder brand marks.
 */

import { clamp01, easeOutCubic, springTo } from './easing';
import { PALETTE, TONE, card, chip, rgba, roundRect, setFont, paintBg, scenePlate, chapterFamily, CAPTION_ZONE_TOP, TYPE_FLOOR, FONT_DISPLAY, FONT_UI, glowBlob, toneRoom, deskRule, valuePlaneFor, setRoomLook, roomInk, LINE_WEIGHTS, deskPlate } from './theme';
import { kMotifs, lightRays, sparkles, impactRing, microShake, drawSeal3D, drawLadder3D } from './effects';
import { SceneCtx } from './scene-context';
import { Stickman, POSES, blendPose, accentPulse, take, walkIn, walkSmear } from './stickman';
import { drawStickmanV2, talkAt } from './stickman-v2';
// U2 (review B5/B6 — the presenter in the room): hostSmall is the shared
// side-host staging (gesture cycles, contact verbs, sentence-keyed poses).
import { hostSmall } from './scenes-data';
import { registerRect, registerText } from './collision';


// ── the shared room helper ───────────────────────────────────────────────────
function bg(g: SceneCtx, plate?: 'up' | 'down' | 'gold' | 'neutral', furniture = true): void {
  setRoomLook('vault');
  paintBg(g.ctx, g.W, g.H, g.t, g.chapterTone);
  scenePlate(g.ctx, g.W, g.H, plate ?? g.chapterTone ?? 'neutral', 0.95, chapterFamily(g.chapterIdx), { furniture });
}

/** headline in the display serif — the film's title voice. */
function headline(g: SceneCtx, text: string, x: number, y: number, size = 58, maxW?: number, ink?: string): void {
  const { ctx } = g;
  setFont(ctx, size, 700, FONT_DISPLAY);
  let s = size;
  const cap = maxW ?? g.W - 260;
  while (ctx.measureText(text).width > cap && s > 34) {
    s -= 2;
    setFont(ctx, s, 700, FONT_DISPLAY);
  }
  ctx.fillStyle = ink ?? PALETTE.inkDeep; // U5: on-plate callers pass the paper ink
  ctx.textAlign = 'center';
  ctx.fillText(text, x, y);
  registerText(`headline:${text.slice(0, 18)}`, x - ctx.measureText(text).width / 2, y - s, ctx.measureText(text).width, s * 1.15);
}

/** source tag bottom-left — the brass-rule footer treatment: a short
 *  brass rule, then the citation at FULL opacity (sourcing is a
 *  credibility feature for this audience, never buried). */
function sourceTag(g: SceneCtx, text: string): void {
  const { ctx, W, H } = g;
  const fy = H - 44;
  ctx.strokeStyle = rgba(PALETTE.gold, 0.75);
  ctx.lineWidth = 3;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(120, fy - 12);
  ctx.lineTo(168, fy - 12);
  ctx.stroke();
  setFont(ctx, 27, 600, FONT_UI);
  ctx.fillStyle = rgba(PALETTE.inkSoft, 1);
  ctx.textAlign = 'left';
  ctx.fillText(text, 184, fy);
  registerText('source-tag', 120, fy - 34, ctx.measureText(text).width + 80, 40);
}

/** entrance ease helper. */
const arrive = (t: number, at: number, dur = 520): number => clamp01((t - at) / dur);

// ═════════════════════════════════════════════════════════════════════════════
// F05/U-03 (report 2.1 + Upgrade 3 — THE CONTACT-VERB PASS): the shared
// staging for a presenter beside his data. Every previously hostless
// exhibit calls hostAt() with (1) a floor gutter INSIDE the frame, clear of
// cards and the caption band, and (2) the beat's KEY NUMBER rect — the
// near hand points AT it via hostSmall's contact IK (pointAt solves the
// arm to the rect edge with a clearance band, never into it). The film's
// stick-man promise is kept on every beat; the host never occludes data.
// ═════════════════════════════════════════════════════════════════════════════

/**
 * Stage the presenter at `x` on the scene floor, pointing at the key-number
 * rect (tx, ty). `at` = arrival ms (fade-in, never a pop — U-4c). `dir` =
 * which way he faces (toward the data). Draw AFTER the scene content so the
 * figure plates nothing (hostSmall's hostBody rect registers him for the
 * guard; the contact rect is declared exempt).
 */
function hostAt(
  g: SceneCtx,
  x: number,
  tx: number, ty: number,
  at: number,
  dir: 'left' | 'right',
  scale = 1.55,
  hand: 'fist' | 'palm' = 'palm'
): void {
  const a = clamp01((g.t - at) / 360);
  if (a <= 0.01) return;
  g.ctx.save();
  g.ctx.globalAlpha = a;
  hostSmall(
    g, x, 'present', Math.round(x) % 97, g.H * 0.80, scale,
    0, 'aha', 1.4, 1, false, 0.4,
    undefined, undefined,
    { x: tx, y: ty, hand, bend: 1, easeAt: at + 260 },
    dir, true
  );
  g.ctx.restore();
}

// ═════════════════════════════════════════════════════════════════════════════
// THE COLD OPEN
// ═════════════════════════════════════════════════════════════════════════════

/**
 * ARCHEGOS FALL — the cold open. A tower of $20B in gold blocks; over the
 * first seconds it COLLAPSES (blocks drop past the frame floor, dust
 * motes), leaving the counter. The copper tone carries the loss; the
 * brass rule lands at the payoff.
 */
export function archegosFallScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'down');
  // U5 (review B1/B3 — the cold open's feed frame): the ruin lands on THE
  // LOSS LEDGER — a wide ivory base plate under the fallen tower (the
  // frame's one bright mass at the phone gate; the collapse frame read as
  // a dark void with 1% bright pixels). The counter, rule and label stay
  // on the wall above; the correction chip pins onto the desk.
  deskPlate(ctx, 340, 640, 1240, 150, { rules: 2 });
  const cx = W * 0.5;
  const big = String(g.s.big ?? '$20,000,000,000');
  const label = String(g.s.label ?? 'gone in 48 hours');
  // the collapse timeline: 0-0.8s the tower stands, 0.8-2.2s it falls
  const fallP = clamp01((t - 800) / 1400);
  // F33 ROOT CAUSE (report 2.2 — the number never landed): the spring's
  // time input was CLAMPED to 1 (clamp01((t-2200)/600)) — springTo(…, 1ms)
  // returns ~0.00008 forever, so counterA stayed ≈0 and the $20B figure
  // never drew at all. The spring now receives the RAW elapsed ms (gated
  // to start at 2200): the counter springs in over ~600ms and settles.
  const settle = t > 2200 ? springTo(0, 1, t - 2200, 170, 20) : 0;
  // THE TOWER — 5 gold blocks. THE PREMIUM COLLAPSE: blocks fall with
  // stagger + rotation, decelerating INTO the floor band (a demolition
  // that reads as physics), tipping over and settling at the horizon —
  // the ruin STAYS on stage (never a vanish-to-empty frame).
  const blocks = 5;
  const bw = 300, bh = 58;
  const towerTop = H * 0.30;
  const floorY = H * 0.66;
  for (let i = blocks - 1; i >= 0; i--) {
    const ap = arrive(t, i * 90);
    if (ap <= 0) continue;
    const delay = i * 110;
    const fp = clamp01((t - 800 - delay) / 1300);
    const e = fp * fp; // ease-in: gravity
    // the block: falls to the floor band, rotates with the fall, settles
    const y0 = towerTop + i * (bh + 10);
    const fallDist = floorY + (i - blocks + 1) * 14 - y0;
    const y = y0 + e * fallDist;
    // rotation: tips as it falls, settles level (a demolition tumble)
    const rot = Math.sin(fp * Math.PI) * (i % 2 === 0 ? 0.22 : -0.16) * e;
    // alpha: stays VISIBLE after landing (the ruin remains)
    const landed = fp >= 1 ? 1 : 1;
    ctx.save();
    ctx.globalAlpha = ap * landed;
    ctx.translate(cx + (i - 2) * e * 26, y);
    ctx.rotate(rot);
    const bl = ctx.createLinearGradient(-bw / 2, 0, bw / 2, 0);
    bl.addColorStop(0, PALETTE.goldDeep);
    bl.addColorStop(0.5, PALETTE.gold);
    bl.addColorStop(1, PALETTE.goldDeep);
    ctx.fillStyle = bl;
    roundRect(ctx, -bw / 2, -bh / 2, bw, bh, 8);
    ctx.fill();
    ctx.strokeStyle = rgba(PALETTE.ink, 0.4);
    ctx.lineWidth = 2;
    roundRect(ctx, -bw / 2, -bh / 2, bw, bh, 8);
    ctx.stroke();
    ctx.restore();
  }
  // impact ring + shake at the first landing
  if (t > 900) impactRing(ctx, cx, floorY, t, 2100, 220, 1, PALETTE.goldDisplay);
  {
    const sh = microShake(t, 2100, 5);
    if (sh.dx || sh.dy) ctx.translate(sh.dx, sh.dy);
  }
  // THE AFTERMATH — embers + debris that stay ALIVE from the collapse
  // through the whole scene (the stage never goes bare).
  for (let i = 0; i < 18; i++) {
    const seedT = 1000 + i * 60;
    if (t < seedT) continue;
    const life = ((t - seedT) / 4200 + i * 0.13) % 1;
    const dx = cx + Math.sin(i * 2.4) * (80 + i * 22) + life * (i % 2 ? 46 : -46);
    const dy = floorY - 20 - life * (120 + i * 9);
    const a = (1 - life) * 0.5;
    // the ember — a warm mote drifting up
    ctx.fillStyle = rgba(PALETTE.goldDisplay, a * 0.5);
    ctx.beginPath();
    ctx.arc(dx, dy, 2.2 + (i % 3), 0, Math.PI * 2);
    ctx.fill();
  }
  // the debris line — settled blocks' dust skirt at the floor
  const skirt = clamp01((t - 2400) / 800);
  if (skirt > 0) {
    const sg = ctx.createLinearGradient(0, floorY - 26, 0, floorY + 10);
    sg.addColorStop(0, rgba(PALETTE.gold, 0));
    sg.addColorStop(1, rgba(PALETTE.gold, 0.10 * skirt));
    ctx.fillStyle = sg;
    ctx.fillRect(cx - 500, floorY - 26, 1000, 36);
  }
  // THE COUNTER — the $20B numeral, landing after the fall
  const counterA = clamp01((t - 2000) / 500) * settle;
  if (counterA > 0.01) {
    impactRing(ctx, cx, H * 0.40, t, 2000, 260, 1, PALETTE.downVivid);
    // F33 (report 2.2 — the number lands with IMPACT): a punch-scale pop on
    // the settle frame (2200ms) + a 5px shake — the camera answers the hit.
    // crisper pop: 160ms single up-down (was 260ms — read as double-edge
    // ghosting at the phone gate's bitrate)
    const punchK = 1 + 0.045 * Math.max(0, Math.sin(clamp01((t - 2200) / 160) * Math.PI));
    const shk = microShake(t, 2200, 5);
    ctx.save();
    ctx.globalAlpha = counterA;
    if (shk.dx || shk.dy) ctx.translate(shk.dx, shk.dy);
    const k = (1 + (1 - settle) * 0.12) * punchK;
    ctx.translate(cx, H * 0.40);
    ctx.scale(k, k);
    ctx.translate(-cx, -H * 0.40);
    setFont(ctx, 118, 700, FONT_DISPLAY);
    ctx.textAlign = 'center';
    ctx.fillStyle = PALETTE.downVivid;
    ctx.fillText(big, cx, H * 0.40);
    registerText('archegos-big', cx - 700, H * 0.40 - 110, 1400, 130);
    // the brass rule
    const rw = 420 * settle;
    ctx.strokeStyle = rgba(PALETTE.gold, 0.85);
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(cx - rw / 2, H * 0.44);
    ctx.lineTo(cx + rw / 2, H * 0.44);
    ctx.stroke();
    // the label
    setFont(ctx, 40, 600, FONT_UI);
    ctx.fillStyle = PALETTE.ink;
    ctx.fillText(label, cx, H * 0.49);
    ctx.restore();
  }
  // the correction chip — "It wasn't a hedge fund."
  const chipA = arrive(t, 3200, 500);
  if (chipA > 0.01) {
    ctx.save();
    ctx.globalAlpha = chipA;
    const cw = 620;
    const cy = H * 0.56;
    ctx.fillStyle = rgba('#3A2820', 0.95);
    roundRect(ctx, cx - cw / 2, cy, cw, 92, 14);
    ctx.fill();
    ctx.strokeStyle = rgba(PALETTE.down, 0.9);
    ctx.lineWidth = 2.5;
    roundRect(ctx, cx - cw / 2, cy, cw, 92, 14);
    ctx.stroke();
    setFont(ctx, 38, 700, FONT_UI);
    ctx.fillStyle = PALETTE.ink;
    ctx.textAlign = 'center';
    ctx.fillText('IT WAS A FAMILY OFFICE.', cx, cy + 60);
    registerRect('archegos-chip', cx - cw / 2, cy, cw, 92);
    ctx.restore();
  }
  // the host enters late, watching the ruin
  if (t > 3600) {
    // F33/U-4c (report Upgrade 4c — ENTRANCES FADE-AND-STEP, NEVER POP):
    // the cold-open host now WALKS in on the film's own walkIn() cycle —
    // stride phase, squash on the foot strike — with a 300ms fade riding
    // the same clock. The locked-A-pose slide is retired.
    const arrivePose = Stickman.poseAt(t, { gesture: 'pointR', speaking: g.speaking, seed: 5 });
    // walkIn's clock is relative to the walk's own start (t-3600), not the
    // scene t — passing t directly completed the walk on frame one (the
    // pop-in the motion review caught).
    const r = walkIn(t - 3600, W * 0.16 - 420, W * 0.16 + 60, 1000, arrivePose, 1.35, 5.2);
    drawStickmanV2(ctx, r.x, H * 0.72, 1.35, t, {
      pose: r.walking ? r.pose : arrivePose,
      alpha: clamp01((t - 3600) / 300),
      look: 1,
      walkPhase: r.walking ? r.phase : undefined,
      squash: r.walking ? walkSmear(r.phase) : 0,
    }, 5);
    // (the scale-law registry is a harness assertion — not needed here)
  }
  if (g.s.source) sourceTag(g, String(g.s.source));
}

// ═════════════════════════════════════════════════════════════════════════════
// CHAPTER 1 — IT'S A COMPANY
// ═════════════════════════════════════════════════════════════════════════════

/** COMPANY REFRAME — the big statement card. */
export function companyReframeScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'neutral', false);
  // U5 (review B3 — the sparse room): the answer statement sits on the LEDGER LEAF
  deskPlate(ctx, 280, H * 0.44, 1360, H * 0.28, { rules: 2 });
  const a = clamp01(t / 500);
  ctx.save();
  ctx.globalAlpha = a;
  // crossed-out wrong answers
  const wrongs = ['AN INVESTMENT STRATEGY', 'A FUND'];
  wrongs.forEach((wtxt, i) => {
    const wy = H * 0.30 + i * 86;
    setFont(ctx, 46, 600, FONT_UI);
    ctx.textAlign = 'center';
    ctx.fillStyle = rgba(PALETTE.inkFaint, 0.8);
    ctx.fillText(wtxt, W * 0.36, wy);
    const wtw = ctx.measureText(wtxt).width;
    // the strike
    ctx.strokeStyle = rgba(PALETTE.down, 0.9);
    ctx.lineWidth = 5;
    const sp = clamp01((t - 400 - i * 260) / 300);
    ctx.beginPath();
    ctx.moveTo(W * 0.36 - wtw / 2 - 16, wy - 16);
    ctx.lineTo(W * 0.36 - wtw / 2 - 16 + (wtw + 32) * sp, wy - 14);
    ctx.stroke();
  });
  // the answer — the serif hero line
  const ansA = arrive(t, 1000);
  if (ansA > 0.01) {
    const sp = springTo(0, 1, clamp01((t - 1000) / 650), 170, 20);
    ctx.save();
    ctx.globalAlpha = ansA;
    ctx.translate(W * 0.5, H * 0.52);
    ctx.scale(0.92 + sp * 0.08, 0.92 + sp * 0.08);
    ctx.translate(-W * 0.5, -H * 0.52);
    headline(g, String(g.s.big), W * 0.5, H * 0.52, 84, undefined, PALETTE.cardInk); // U5: on the ledger leaf
    // the brass rule
    ctx.strokeStyle = rgba(PALETTE.gold, 0.9);
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(W * 0.34, H * 0.57);
    ctx.lineTo(W * 0.66, H * 0.57);
    ctx.stroke();
    setFont(ctx, 38, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInkSoft; // U5: on the ledger leaf
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.sub), W * 0.5, H * 0.63);
    ctx.restore();
  }
  ctx.restore();
}

/** ORG CHART — the four corporate functions as a 2x2 of brass-edged plates. */
export function orgChartScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'up');
  headline(g, String(g.s.title), W * 0.5, H * 0.16, 52);
  const boxes = g.s.boxes as string[];
  const bw = 560, bh = 150, gap = 60;
  const x0 = W / 2 - bw - gap / 2;
  const y0 = H * 0.30;
  boxes.forEach((b, i) => {
    const row = Math.floor(i / 2), col = i % 2;
    const bx = x0 + col * (bw + gap);
    const by = y0 + row * (bh + gap);
    const ap = arrive(t, 500 + i * 240);
    if (ap <= 0) return;
    const sp = springTo(0, 1, clamp01((t - 500 - i * 240) / 550), 170, 20);
    ctx.save();
    ctx.globalAlpha = ap;
    ctx.translate(bx + bw / 2, by + bh / 2);
    ctx.scale(0.9 + sp * 0.1, 0.9 + sp * 0.1);
    ctx.translate(-(bx + bw / 2), -(by + bh / 2));
    card(ctx, bx, by, bw, bh, { r: 16 });
    // the number tab
    ctx.fillStyle = rgba(PALETTE.goldDeep, 0.9);
    roundRect(ctx, bx, by, 8, bh, 4);
    ctx.fill();
    setFont(ctx, 44, 700, FONT_UI);
    ctx.fillStyle = PALETTE.cardInk;
    ctx.textAlign = 'center';
    ctx.fillText(b.toUpperCase(), bx + bw / 2, by + bh / 2 + 16);
    registerRect(`org-${b}`, bx, by, bw, bh);
    ctx.restore();
  });
  const kA = arrive(t, 1700);
  if (kA > 0.01 && g.s.kicker) {
    ctx.save();
    ctx.globalAlpha = kA;
    chip(ctx, String(g.s.kicker), W / 2 - 340, 726, { size: 34, bg: rgba(PALETTE.goldWash, 0.9), fg: PALETTE.goldDisplay, border: rgba(PALETTE.gold, 0.5) });
    ctx.restore();
  }  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 250, 1360, 585, 1400, 'right');

}

/** SEC CHECKLIST — three conditions, stamped on a legal ledger card. */
export function secChecklistScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'gold');
  headline(g, 'THE LEGAL DEFINITION', W * 0.5, H * 0.15, 52);
  const items = g.s.items as { n: string; text: string }[];
  const cw = 1220, ih = 108, gap = 34;
  const y0 = H * 0.26;
  // the legal plate
  card(ctx, W / 2 - cw / 2, y0 - 30, cw, items.length * (ih + gap) + 60, { r: 20 });
  items.forEach((it, i) => {
    const ap = arrive(t, 600 + i * 700);
    if (ap <= 0) return;
    const iy = y0 + i * (ih + gap);
    ctx.save();
    ctx.globalAlpha = ap;
    // the check seal — a mini seal with a check
    const scx = W / 2 - cw / 2 + 90, scy = iy + ih / 2;
    ctx.strokeStyle = PALETTE.upVivid;
    ctx.lineWidth = 3.5;
    ctx.beginPath();
    ctx.arc(scx, scy, 30, 0, Math.PI * 2);
    ctx.stroke();
    // the check mark
    ctx.strokeStyle = PALETTE.upVivid;
    ctx.lineWidth = 5;
    ctx.lineCap = 'round';
    const cp = clamp01((t - 600 - i * 700 - 200) / 260);
    ctx.beginPath();
    ctx.moveTo(scx - 11, scy + 1);
    ctx.lineTo(scx - 11 + 10 * Math.min(1, cp * 2), scy + 12 * Math.min(1, cp * 2));
    if (cp > 0.5) {
      ctx.lineTo(scx + 13 * ((cp - 0.5) * 2), scy - 13 * ((cp - 0.5) * 2));
    }
    ctx.stroke();
    // the text
    setFont(ctx, 38, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInk;
    ctx.textAlign = 'left';
    ctx.fillText(it.text, scx + 70, iy + ih / 2 + 13);
    registerRect(`sec-${it.n}`, scx + 60, iy, cw - 190, ih);
    ctx.restore();
  });
  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 1665, 760, 500, 1200, 'left');
  sourceTag(g, String(g.s.source));
}

/** BOUNDARY LINE — the SFO/MFO legal boundary. */
export function boundaryLineScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'neutral');
  // the two camps
  const camps = [
    { x: W * 0.28, label: String(g.s.leftLabel), sub: String(g.s.leftSub), tone: 'up' as const },
    { x: W * 0.72, label: String(g.s.rightLabel), sub: String(g.s.rightSub), tone: 'down' as const },
  ];
  camps.forEach((c, i) => {
    const ap = arrive(t, 300 + i * 300);
    if (ap <= 0) return;
    ctx.save();
    ctx.globalAlpha = ap;
    const tn = TONE(c.tone);
    // the camp plate
    const cw = 460, ch = 240;
    card(ctx, c.x - cw / 2, H * 0.34, cw, ch, { r: 18, tint: rgba(tn.main, 0.10) });
    setFont(ctx, 64, 700, FONT_DISPLAY);
    ctx.fillStyle = tn.main;
    ctx.textAlign = 'center';
    ctx.fillText(c.label, c.x, H * 0.34 + 110);
    setFont(ctx, 32, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInkSoft;
    ctx.fillText(c.sub, c.x, H * 0.34 + 160);
    registerRect(`camp-${c.label}`, c.x - cw / 2, H * 0.34, cw, ch);
    ctx.restore();
  });
  // THE BOUNDARY — a vertical brass rule with a seal at its centre, drawn
  // top-to-bottom like a court order
  const bp = clamp01((t - 900) / 700);
  if (bp > 0) {
    const bx = W * 0.5;
    ctx.save();
    ctx.strokeStyle = rgba(PALETTE.goldDeep, 0.9);
    ctx.lineWidth = 6;
    ctx.setLineDash([26, 18]);
    ctx.beginPath();
    ctx.moveTo(bx, H * 0.26);
    ctx.lineTo(bx, H * 0.26 + (H * 0.42) * bp);
    ctx.stroke();
    ctx.setLineDash([]);
    // the seal at the boundary's foot
    if (bp > 0.9) {
      drawSeal3D(ctx, bx, H * 0.70, 44, 1, t, false);
    }
    ctx.restore();
  }
  // the caption
  const cpA = arrive(t, 1600);
  if (cpA > 0.01) {
    ctx.save();
    ctx.globalAlpha = cpA;
    setFont(ctx, 36, 600, FONT_UI);
    ctx.fillStyle = PALETTE.ink; // U1 audit: WALL caption — flip reverted
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.caption), W / 2, 726);
    ctx.restore();
  }
}

/** FOUR JOBS — the office's four jobs as an ascending stack. */
export function fourJobsScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'up');
  const jobs = g.s.jobs as { n: string; title: string; sub: string; tone: string }[];
  const cw = 860, jh = 118, gap = 22;
  const y0 = H * 0.16;
  jobs.forEach((j, i) => {
    const ap = arrive(t, 400 + i * 620);
    if (ap <= 0) return;
    const jy = y0 + i * (jh + gap);
    const sp = springTo(0, 1, clamp01((t - 400 - i * 620) / 560), 170, 20);
    const tn = TONE(j.tone);
    ctx.save();
    ctx.globalAlpha = ap;
    ctx.translate(W * 0.5, jy + jh / 2);
    ctx.scale(0.94 + sp * 0.06, 0.94 + sp * 0.06);
    ctx.translate(-W * 0.5, -(jy + jh / 2));
    card(ctx, W * 0.5 - cw / 2, jy, cw, jh, { r: 14 });
    // the tone tab
    ctx.fillStyle = rgba(tn.main, 0.9);
    roundRect(ctx, W * 0.5 - cw / 2, jy, 10, jh, 5);
    ctx.fill();
    // the number
    setFont(ctx, 54, 700, FONT_DISPLAY);
    ctx.fillStyle = rgba(tn.main, 0.95);
    ctx.textAlign = 'left';
    ctx.fillText(j.n, W * 0.5 - cw / 2 + 50, jy + 74);
    // the title + sub
    setFont(ctx, 42, 700, FONT_UI);
    ctx.fillStyle = PALETTE.cardInk;
    ctx.textAlign = 'left';
    ctx.fillText(j.title, W * 0.5 - cw / 2 + 160, jy + 52);
    setFont(ctx, 30, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInkSoft;
    ctx.fillText(j.sub, W * 0.5 - cw / 2 + 160, jy + 94);
    registerRect(`job-${j.n}`, W * 0.5 - cw / 2, jy, cw, jh);
    ctx.restore();
  });
}

/** VALUE GAP — wealth manager vs family office. */
export function valueGapScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'neutral');
  const cols = [
    { x: W * 0.30, title: String(g.s.leftTitle), items: g.s.leftItems as string[], tone: 'down' as const },
    { x: W * 0.70, title: String(g.s.rightTitle), items: g.s.rightItems as string[], tone: 'up' as const },
  ];
  cols.forEach((c, ci) => {
    const ap = arrive(t, 300 + ci * 400);
    if (ap <= 0) return;
    ctx.save();
    ctx.globalAlpha = ap;
    const tn = TONE(c.tone);
    const cw = 520, ch = 300;
    card(ctx, c.x - cw / 2, H * 0.28, cw, ch, { r: 18 });
    setFont(ctx, 34, 700, FONT_UI);
    ctx.fillStyle = tn.main;
    ctx.textAlign = 'center';
    ctx.fillText(c.title.toUpperCase(), c.x, H * 0.28 + 64);
    c.items.forEach((it, i) => {
      const ip = arrive(t, 700 + ci * 400 + i * 380);
      if (ip <= 0) return;
      ctx.globalAlpha = ap * ip;
      setFont(ctx, 32, 600, FONT_UI);
      ctx.fillStyle = PALETTE.cardInk;
      ctx.fillText(it, c.x, H * 0.28 + 140 + i * 60);
    });
    registerRect(`vgap-${ci}`, c.x - cw / 2, H * 0.28, cw, ch);
    ctx.restore();
  });
  const kA = arrive(t, 1900);
  if (kA > 0.01) {
    ctx.save();
    ctx.globalAlpha = kA;
    const kw = 900;
    ctx.fillStyle = rgba(PALETTE.goldWash, 0.95);
    roundRect(ctx, W / 2 - kw / 2, H * 0.72, kw, 84, 14);
    ctx.fill();
    ctx.strokeStyle = rgba(PALETTE.gold, 0.6); // U1 audit: dark goldWash banner — bright brass border restored
    ctx.lineWidth = 2.5;
    roundRect(ctx, W / 2 - kw / 2, H * 0.72, kw, 84, 14);
    ctx.stroke();
    setFont(ctx, 36, 700, FONT_UI);
    ctx.fillStyle = PALETTE.goldDisplay; // U1 audit: dark banner keeps its display gold
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.kicker), W / 2, H * 0.72 + 54);
    registerRect('vgap-kicker', W / 2 - kw / 2, H * 0.72, kw, 84);
    ctx.restore();
  }
}

// ═════════════════════════════════════════════════════════════════════════════
// CHAPTER 2 — THE COST MATH
// ═════════════════════════════════════════════════════════════════════════════

/**
 * COST TABLE — the J.P. Morgan table, built row by row. THE SCREENSHOT
 * MOMENT: a full-width engraved table plate, rows landing with the VO,
 * the first row highlighted copper.
 */
export function costTableScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'down', false);
  headline(g, String(g.s.title), W * 0.5, H * 0.13, 50);
  const rows = g.s.rows as { aum: string; cost: string; note?: string; tone: string }[];
  // U2 (review B5/B6): THE READER — the presenter in the room with the
  // table, palm planted on the plate's right edge (contact verb), the
  // sentence-keyed gesture cycle carrying him through the read.
  {
    const hA = arrive(t, 1600);
    if (hA > 0.01) {
      ctx.save();
      ctx.globalAlpha = hA;
      hostSmall(g, 1740, 'present', 21, H * 0.66, 1.8, 0, 'aha', 1.4, 1, true, 0.4,
        undefined, undefined, { x: 1612, y: 480, hand: 'palm' }, 'left', true);
      ctx.restore();
    }
  }
  const cw = 1280;
  const hh = 92;
  const rh = 104;
  const y0 = H * 0.22;
  // the engraved plate
  card(ctx, W / 2 - cw / 2, y0, cw, hh + rows.length * rh + 40, { r: 20 });
  // the header row
  ctx.save();
  ctx.fillStyle = rgba(PALETTE.goldDeep, 0.14);
  roundRect(ctx, W / 2 - cw / 2 + 20, y0 + 20, cw - 40, hh, 10);
  ctx.fill();
  setFont(ctx, 34, 700, FONT_UI);
  ctx.fillStyle = PALETTE.goldDeep;
  ctx.textAlign = 'left';
  ctx.fillText('OFFICE AUM', W / 2 - cw / 2 + 60, y0 + 20 + hh / 2 + 12);
  ctx.textAlign = 'right';
  ctx.fillText('AVG ANNUAL OPERATING COST', W / 2 + cw / 2 - 60, y0 + 20 + hh / 2 + 12);
  ctx.restore();
  // the rows
  rows.forEach((r, i) => {
    const ap = arrive(t, 700 + i * 900);
    if (ap <= 0) return;
    const ry = y0 + 20 + hh + 18 + i * rh;
    ctx.save();
    ctx.globalAlpha = ap;
    // the row baseline
    ctx.strokeStyle = rgba(PALETTE.grid, 0.5);
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(W / 2 - cw / 2 + 40, ry + rh - 14);
    ctx.lineTo(W / 2 + cw / 2 - 40, ry + rh - 14);
    ctx.stroke();
    // first-row highlight — the copper wash
    if (i === 0) {
      ctx.fillStyle = rgba(PALETTE.down, 0.12);
      roundRect(ctx, W / 2 - cw / 2 + 20, ry - 6, cw - 40, rh - 12, 10);
      ctx.fill();
    }
    setFont(ctx, 42, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInk;
    ctx.textAlign = 'left';
    ctx.fillText(r.aum, W / 2 - cw / 2 + 60, ry + rh / 2 + 6);
    // the cost — copper for the low rows (cost hurts), emerald above $1B
    setFont(ctx, 48, 700, FONT_DISPLAY);
    ctx.fillStyle = i === rows.length - 1 ? PALETTE.upVivid : PALETTE.downVivid;
    ctx.textAlign = 'right';
    ctx.fillText(r.cost, W / 2 + cw / 2 - 60, ry + rh / 2 + 8);
    registerRect(`costrow-${i}`, W / 2 - cw / 2 + 20, ry - 6, cw - 40, rh - 12);
    ctx.restore();
  });
  // the hold chip — "the screenshot moment"
  const holdA = arrive(t, 4400);
  if (holdA > 0.01 && g.s.hold) {
    ctx.save();
    ctx.globalAlpha = holdA * 0.95;
    // SAFE MARGIN: the chip parks right-of-center ABOVE the source footer,
    // never colliding with the bottom band
    const label = 'save this table';
    setFont(ctx, 30, 700, FONT_UI);
    const chw = ctx.measureText(label).width + 110;
    chip(ctx, label, W - chw - 120, H - 178, { size: 30, iconDot: PALETTE.gold });
    ctx.restore();
  }
  sourceTag(g, String(g.s.source));
}

/**
 * COST CURVE — cost as % of AUM, falling as assets rise, with the
 * efficiency zone band. The film's core chart.
 */
export function costCurveScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'down');
  // U5 (review B3 — the sparse room): the cost curve draws on the CHART DESK
  deskPlate(ctx, 260, H * 0.18, 1420, H * 0.60, { rules: 4 });
  headline(g, String(g.s.title), W * 0.5, H * 0.13, 50);
  const pts = g.s.points as [number, number][];
  // U2 (review B5/B6): THE ANALYST — at the chart desk's right end, palm on
  // the curve's landing zone (contact verb), reading the cost bend.
  {
    const hA = arrive(t, 1800);
    if (hA > 0.01) {
      ctx.save();
      ctx.globalAlpha = hA;
      hostSmall(g, 1780, 'present', 22, H * 0.74, 1.8, 0, 'aha', 1.4, 1, true, 0.4,
        undefined, undefined, { x: 1702, y: 520, hand: 'palm' }, 'left', true);
      ctx.restore();
    }
  }
  const marks = (g.s.marks ?? []) as { at: number; label: string; tone: string }[];
  const band = g.s.band as { from: number; to: number; label: string };
  // plot geometry
  const px0 = W * 0.16, px1 = W * 0.92;
  const py0 = H * 0.22, py1 = H * 0.74;
  const xs = pts.map((p) => Math.log10(p[0]));
  const xMin = Math.min(...xs), xMax = Math.max(...xs);
  const yMax = 20;
  const X = (v: number): number => px0 + ((Math.log10(v) - xMin) / (xMax - xMin)) * (px1 - px0);
  const Y = (v: number): number => py1 - (v / yMax) * (py1 - py0);
  // gridlines — log decades
  ctx.save();
  ctx.strokeStyle = rgba(PALETTE.grid, 0.5);
  ctx.lineWidth = 1.5;
  setFont(ctx, 28, 600, FONT_UI);
  ctx.fillStyle = PALETTE.inkFaint;
  ctx.textAlign = 'center';
  for (const dec of [5, 10, 20, 50, 100, 250, 500, 1000]) {
    if (X(dec) < px0 - 2 || X(dec) > px1 + 2) continue;
    ctx.beginPath();
    ctx.moveTo(X(dec), py0);
    ctx.lineTo(X(dec), py1);
    ctx.stroke();
    ctx.fillText(`$${dec}M`, X(dec), py1 + 40);
  }
  ctx.textAlign = 'right';
  for (const yv of [5, 10, 15, 20]) {
    ctx.beginPath();
    ctx.moveTo(px0, Y(yv));
    ctx.lineTo(px1, Y(yv));
    ctx.stroke();
    ctx.fillText(`${yv}%`, px0 - 16, Y(yv) + 10);
  }
  ctx.restore();
  // THE EFFICIENCY ZONE — the horizontal emerald band
  const bandA = arrive(t, 1500);
  if (bandA > 0.01) {
    ctx.save();
    ctx.globalAlpha = bandA;
    ctx.fillStyle = rgba(PALETTE.up, 0.14);
    ctx.fillRect(px0, Y(band.to), px1 - px0, Y(band.from) - Y(band.to));
    ctx.strokeStyle = rgba(PALETTE.upVivid, 0.5);
    ctx.lineWidth = 2;
    ctx.setLineDash([14, 10]);
    ctx.beginPath();
    ctx.moveTo(px0, Y(band.from));
    ctx.lineTo(px1, Y(band.from));
    ctx.moveTo(px0, Y(band.to));
    ctx.lineTo(px1, Y(band.to));
    ctx.stroke();
    ctx.setLineDash([]);
    setFont(ctx, 30, 700, FONT_UI);
    ctx.fillStyle = PALETTE.upVivid;
    ctx.textAlign = 'left';
    ctx.fillText(band.label.toUpperCase(), px0 + 20, Y(band.to) - 14);
    ctx.restore();
  }
  // THE CURVE — copper, drawing on left to right
  const drawP = clamp01((t - 500) / 2600);
  const nDraw = Math.max(2, Math.ceil(drawP * pts.length));
  ctx.save();
  ctx.strokeStyle = PALETTE.downVivid;
  ctx.lineWidth = LINE_WEIGHTS.chart;
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.beginPath();
  for (let i = 0; i < nDraw; i++) {
    const [xv, yv] = pts[i];
    if (i === 0) ctx.moveTo(X(xv), Y(yv));
    else ctx.lineTo(X(xv), Y(yv));
  }
  ctx.stroke();
  // the glow under the curve head
  if (drawP < 1) {
    const [xv, yv] = pts[nDraw - 1];
    glowBlob(ctx, X(xv), Y(yv), 60, PALETTE.downVivid, 0.4);
  }
  // the points
  pts.forEach((p, i) => {
    if (i >= nDraw) return;
    ctx.fillStyle = PALETTE.goldDisplay;
    ctx.beginPath();
    ctx.arc(X(p[0]), Y(p[1]), 7, 0, Math.PI * 2);
    ctx.fill();
  });
  ctx.restore();
  // the marks
  marks.forEach((m, i) => {
    const ap = arrive(t, 3100 + i * 500);
    if (ap <= 0) return;
    const pt = pts.find((p) => p[0] === m.at);
    if (!pt) return;
    const mx = X(pt[0]), my = Y(pt[1]);
    // F12: chips alternate above/below their point so neighbors never collide
    ctx.save();
    ctx.globalAlpha = ap;
    const tn = TONE(m.tone);
    // the callout line
    ctx.strokeStyle = rgba(tn.main, 0.8);
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(mx, my - 12);
    ctx.lineTo(mx, my - 58);
    ctx.stroke();
    // the pill
    const pw = 240;
    const up = i % 2 === 0;
    const py = up ? my - 118 : my + 62;
    ctx.fillStyle = rgba(PALETTE.chipBg, 0.95);
    roundRect(ctx, Math.min(Math.max(mx - pw / 2, 300), 1560 - pw), py, pw, 56, 10);
    ctx.fill();
    ctx.strokeStyle = rgba(tn.main, 0.8);
    ctx.lineWidth = 2;
    roundRect(ctx, mx - pw / 2, my - 118, pw, 56, 10);
    ctx.stroke();
    setFont(ctx, 28, 700, FONT_UI);
    ctx.fillStyle = PALETTE.ink;
    ctx.textAlign = 'center';
    ctx.fillText(m.label, mx, my - 80);
    registerRect(`curvemark-${i}`, mx - pw / 2, my - 118, pw, 56);
    ctx.restore();
  });
  sourceTag(g, String(g.s.source));
}

/** PERSONNEL BAR — the 60-70% personnel donut-bar. */
export function personnelBarScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'down');
  // U5 (review B3 — the sparse room): the personnel bars stand on the LEDGER DESK
  deskPlate(ctx, 240, H * 0.28, 1440, H * 0.46, { rules: 3 });
  headline(g, String(g.s.title), W * 0.5, H * 0.15, 50);
  const pct = Number(g.s.pct ?? 65);
  // the great bar — a single horizontal bar, copper fill for personnel
  // F13: the bar sits clear of the plate's top rule; the big label
  // draws ABOVE the bar, inside the plate, clear of the headline.
  const bx = W * 0.14, bw = W * 0.72, by = H * 0.40, bh = 110;
  // the track
  ctx.fillStyle = rgba(PALETTE.track, 0.8);
  roundRect(ctx, bx, by, bw, bh, 16);
  ctx.fill();
  // the personnel fill
  const fp = clamp01((t - 600) / 1600);
  const fw = bw * (pct / 100) * fp;
  const fg = ctx.createLinearGradient(bx, by, bx + fw, by + bh);
  fg.addColorStop(0, PALETTE.down);
  fg.addColorStop(1, PALETTE.downVivid);
  ctx.fillStyle = fg;
  roundRect(ctx, bx, by, Math.max(30, fw), bh, 16);
  ctx.fill();
  // the labels
  setFont(ctx, 56, 700, FONT_DISPLAY);
  ctx.fillStyle = PALETTE.inkDeep;
  ctx.textAlign = 'left';
  ctx.fillText(String(g.s.pctLabel), bx, by - 30);
  setFont(ctx, 30, 600, FONT_UI);
  ctx.fillStyle = PALETTE.inkFaint;
  ctx.textAlign = 'right';
  ctx.fillText('everything else', bx + bw, by + bh + 44);
  // the role chips inside the fill
  const items = g.s.items as string[];
  items.forEach((it, i) => {
    const ap = arrive(t, 1400 + i * 320);
    if (ap <= 0 || fw < bw * 0.5) return;
    ctx.save();
    ctx.globalAlpha = ap;
    chip(ctx, it, bx + 40 + i * 210, by + bh / 2 - 26, { size: 28, bg: rgba('#0B111C', 0.5), fg: PALETTE.ink });
    ctx.restore();
  });
  // the kicker
  const kA = arrive(t, 2600);
  if (kA > 0.01) {
    ctx.save();
    ctx.globalAlpha = kA;
    setFont(ctx, 38, 700, FONT_UI);
    ctx.fillStyle = PALETTE.goldDisplay;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.kicker), W / 2, H * 0.68);
    // the fixed-cost anvil — a solid copper block that does NOT shrink
    ctx.fillStyle = rgba(PALETTE.down, 0.2);
    roundRect(ctx, W * 0.2, H * 0.74, W * 0.6, 10, 5);
    ctx.fill();
    ctx.restore();
  }
  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 150, 560, 395, 1500, 'right', 1.2);
  sourceTag(g, String(g.s.source));
}

/** THRESHOLD ZONES — three zones of efficiency. */
export function thresholdZonesScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'gold');
  headline(g, String(g.s.title), W * 0.5, H * 0.15, 52);
  const zones = g.s.zones as { label: string; range: string; note: string; tone: string }[];
  const zw = 420, zh = 300, gap = 70;
  const x0 = W / 2 - (zones.length * zw + (zones.length - 1) * gap) / 2;
  zones.forEach((z, i) => {
    const ap = arrive(t, 500 + i * 650);
    if (ap <= 0) return;
    // F09: every zone card draws its RANGE as the hero figure (the ENTRY
    // card shipped blank — its threshold never rendered).
    const zx = x0 + i * (zw + gap);
    const sp = springTo(0, 1, clamp01((t - 500 - i * 650) / 600), 170, 20);
    const tn = TONE(z.tone);
    ctx.save();
    ctx.globalAlpha = ap;
    ctx.translate(zx + zw / 2, H * 0.50);
    ctx.scale(0.92 + sp * 0.08, 0.92 + sp * 0.08);
    ctx.translate(-(zx + zw / 2), -H * 0.50);
    // the zone plate
    ctx.fillStyle = rgba(tn.soft, 0.85);
    roundRect(ctx, zx, H * 0.32, zw, zh, 18);
    ctx.fill();
    ctx.strokeStyle = rgba(tn.main, 0.7);
    ctx.lineWidth = 2.5;
    roundRect(ctx, zx, H * 0.32, zw, zh, 18);
    ctx.stroke();
    // the label
    setFont(ctx, 30, 700, FONT_UI);
    ctx.fillStyle = tn.main;
    ctx.textAlign = 'center';
    ctx.fillText(z.label.toUpperCase(), zx + zw / 2, H * 0.32 + 62);
    // the range — serif hero
    setFont(ctx, 56, 700, FONT_DISPLAY);
    ctx.fillStyle = PALETTE.inkDeep;
    ctx.fillText(z.range, zx + zw / 2, H * 0.32 + 148);
    // the note
    setFont(ctx, 30, 600, FONT_UI);
    ctx.fillStyle = PALETTE.inkSoft;
    ctx.fillText(z.note, zx + zw / 2, H * 0.32 + 210);
    registerRect(`zone-${i}`, zx, H * 0.32, zw, zh);
    ctx.restore();
  });
  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 1764, 1010, 620, 1500, 'left');
  sourceTag(g, String(g.s.source));
}

/** FRAGMENTATION TAX — scattered nodes, no center. */
export function fragmentationTaxScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'down');
  // U5 (review B3 — the sparse room): the fragmentation web rides the LEDGER DESK
  deskPlate(ctx, 320, H * 0.18, 1280, H * 0.42, { rules: 4 });
  headline(g, String(g.s.title), W * 0.5, H * 0.14, 52);
  const nodes = g.s.nodes as string[];
  // the scattered nodes — placed deliberately apart, thin dashed links
  const spots: [number, number][] = [
    [W * 0.24, H * 0.30], [W * 0.5, H * 0.24], [W * 0.76, H * 0.30],
    [W * 0.32, H * 0.46], [W * 0.68, H * 0.46],
  ];
  nodes.forEach((n, i) => {
    const ap = arrive(t, 400 + i * 300);
    if (ap <= 0) return;
    const [nx, ny] = spots[i % spots.length];
    ctx.save();
    ctx.globalAlpha = ap;
    // the node — a navy chip drifting slightly (unanchored)
    const drift = Math.sin(t / 900 + i * 2.1) * 7;
    // F08 (report 2.2): the chip is MEASURED, centered on its node, and
    // CLAMPED inside the plate (320..1600) — no label can leave the card.
    setFont(ctx, 32, 600, FONT_UI);
    // F08: chip(x,y) takes the LEFT EDGE. Measure with chip()'s own padding
    // (2×22 padX), center the chip on the node x, then clamp the LEFT EDGE
    // so the whole chip stays inside the plate (340..1580).
    const nw = ctx.measureText(n).width + 44;
    let cx0 = nx - nw / 2 + drift;
    cx0 = Math.min(Math.max(cx0, 344), 1576 - nw);
    chip(ctx, n, cx0, ny - 28, { size: 32, bg: PALETTE.chipBg, fg: PALETTE.ink });
    registerRect(`frag-node-${i}`, cx0, ny - 28, nw, 64);
    ctx.restore();
  });
  // the dashed tangle links — nobody talks to anybody
  ctx.save();
  ctx.strokeStyle = rgba(PALETTE.down, 0.5);
  ctx.lineWidth = 2.5;
  ctx.setLineDash([10, 12]);
  const lp = clamp01((t - 900) / 1200);
  const pairs: [number, number][] = [[0, 1], [1, 2], [0, 3], [2, 4], [3, 4]];
  pairs.forEach(([a, b], pi) => {
    if (lp < (pi + 1) / pairs.length) return;
    const [ax, ay] = spots[a % spots.length];
    const [bx2, by2] = spots[b % spots.length];
    ctx.beginPath();
    ctx.moveTo(ax, ay + 8);
    ctx.quadraticCurveTo((ax + bx2) / 2 + 40, (ay + by2) / 2 + 50, bx2, by2 + 8);
    ctx.stroke();
  });
  ctx.setLineDash([]);
  ctx.restore();
  // the center void — crossed out
  const vA = arrive(t, 2000);
  if (vA > 0.01) {
    ctx.save();
    ctx.globalAlpha = vA;
    const vx = W / 2, vy = H * 0.40;
    setFont(ctx, 34, 700, FONT_UI);
    ctx.fillStyle = rgba(PALETTE.inkFaint, 0.9);
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.center), vx, vy + 10);
    const tw2 = ctx.measureText(String(g.s.center)).width;
    ctx.strokeStyle = rgba(PALETTE.down, 0.9);
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(vx - tw2 / 2 - 20, vy - 24);
    ctx.lineTo(vx + tw2 / 2 + 20, vy - 6);
    ctx.stroke();
    ctx.restore();
  }
  // the drag figure
  const dA = arrive(t, 2600);
  if (dA > 0.01) {
    ctx.save();
    ctx.globalAlpha = dA;
    const sp = springTo(0, 1, clamp01((t - 2600) / 500), 170, 20);
    setFont(ctx, 84, 700, FONT_DISPLAY);
    ctx.fillStyle = PALETTE.downVivid;
    ctx.textAlign = 'center';
    ctx.save();
    ctx.translate(W / 2, H * 0.64);
    ctx.scale(0.9 + sp * 0.1, 0.9 + sp * 0.1);
    ctx.fillText(String(g.s.drag), 0, 0);
    ctx.restore();
    registerText('frag-drag', W / 2 - 300, H * 0.64 - 90, 600, 110);
    ctx.restore();
  }
  const kA = arrive(t, 3200);
  if (kA > 0.01) {
    ctx.save();
    ctx.globalAlpha = kA;
    setFont(ctx, 30, 600, FONT_UI);
    ctx.fillStyle = PALETTE.inkFaint;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.kicker), W / 2, H * 0.72);
    ctx.restore();
  }  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 250, 960, 500, 1200, 'right');

}

/** SCALE BALANCE — office cost vs fragmentation tax. */
export function scaleBalanceScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'neutral');
  // U5 (review B3 — the sparse room): the balance beam stands on the LEDGER DESK
  deskPlate(ctx, 460, H * 0.50, 1000, H * 0.24, { rules: 2 });
  // the beam balance
  const cx = W / 2, cy = H * 0.34;
  // the pillar
  ctx.save();
  ctx.strokeStyle = rgba(PALETTE.gold, 0.8);
  ctx.lineWidth = 8;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(cx, cy + 30);
  ctx.lineTo(cx, H * 0.56);
  ctx.stroke();
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.moveTo(cx - 70, H * 0.56);
  ctx.lineTo(cx + 70, H * 0.56);
  ctx.stroke();
  // the beam — tilts toward the office cost (heavier at $50M)
  const tilt = Math.sin(t / 1400) * 0.10 + 0.06;
  ctx.translate(cx, cy);
  ctx.rotate(tilt);
  ctx.lineWidth = 7;
  ctx.beginPath();
  ctx.moveTo(-320, 0);
  ctx.lineTo(320, 0);
  ctx.stroke();
  ctx.restore();
  // the pans
  const pans = [
    { x: cx - 320, label: String(g.s.leftLabel), value: String(g.s.leftValue), tone: 'down' as const, dy: tilt * 320 },
    { x: cx + 320, label: String(g.s.rightLabel), value: String(g.s.rightValue), tone: 'up' as const, dy: -tilt * 320 },
  ];
  pans.forEach((p, i) => {
    const ap = arrive(t, 500 + i * 300);
    if (ap <= 0) return;
    ctx.save();
    ctx.globalAlpha = ap;
    const tn = TONE(p.tone);
    const py = cy + p.dy;
    // the strings
    ctx.strokeStyle = rgba(PALETTE.gold, 0.6);
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(p.x - 60, py);
    ctx.lineTo(p.x - 80, py + 90);
    ctx.moveTo(p.x + 60, py);
    ctx.lineTo(p.x + 80, py + 90);
    ctx.stroke();
    // the pan
    ctx.fillStyle = rgba(PALETTE.chipBg, 0.95);
    roundRect(ctx, p.x - 130, py + 88, 260, 108, 14);
    ctx.fill();
    ctx.strokeStyle = rgba(tn.main, 0.8);
    ctx.lineWidth = 2.5;
    roundRect(ctx, p.x - 130, py + 88, 260, 108, 14);
    ctx.stroke();
    setFont(ctx, 30, 600, FONT_UI);
    ctx.fillStyle = PALETTE.inkSoft;
    ctx.textAlign = 'center';
    ctx.fillText(p.label.toUpperCase(), p.x, py + 122);
    setFont(ctx, 44, 700, FONT_DISPLAY);
    ctx.fillStyle = tn.main;
    ctx.fillText(p.value, p.x, py + 172);
    registerRect(`pan-${i}`, p.x - 130, py + 88, 260, 108);
    ctx.restore();
  });
  // the verdicts
  const verdicts = [String(g.s.verdict50), String(g.s.verdict500)];
  verdicts.forEach((v, i) => {
    const ap = arrive(t, 2400 + i * 600);
    if (ap <= 0) return;
    ctx.save();
    ctx.globalAlpha = ap;
    chip(ctx, v, W / 2 - 260 + i * 540, H * 0.72, {
      size: 32,
      bg: i === 0 ? rgba(PALETTE.downSoft, 0.9) : rgba(PALETTE.upSoft, 0.9),
      fg: i === 0 ? PALETTE.downVivid : PALETTE.upVivid,
    });
    ctx.restore();
  });  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 1764, 1180, 430, 1500, 'left');

}

// ═════════════════════════════════════════════════════════════════════════════
// CHAPTER 3 — BESSEMER / THE MFO
// ═════════════════════════════════════════════════════════════════════════════

/**
 * BESSEMER TIMELINE — 1907 → 1974 → today. A horizontal brass timeline
 * on the navy wall; the focus year's node expands.
 */
export function bessemerTimelineScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'gold');
  // U5 (review B3 — the sparse room): the timeline rides the LEDGER LEAF
  deskPlate(ctx, 200, H * 0.34, 1520, H * 0.40, { rules: 3 });
  const focus = Number(g.s.focus ?? 1907);
  // U2 (review B5/B6): THE HISTORIAN — at the timeline's right end, palm on
  // the leaf's edge beside the last node (contact verb).
  {
    const hA = arrive(t, 1800);
    if (hA > 0.01) {
      ctx.save();
      ctx.globalAlpha = hA;
      hostSmall(g, 1760, 'present', 26, H * 0.72, 1.8, 0, 'aha', 1.4, 1, true, 0.4,
        undefined, undefined, { x: 1692, y: 540, hand: 'palm' }, 'left', true);
      ctx.restore();
    }
  }
  const years = [
    { y: 1907, label: 'SFO founded', sub: 'Henry Phipps Jr.\nCarnegie Steel money', tone: 'gold' },
    { y: 1974, label: 'opened to other families', sub: 'the multi-family office\nwhich it remains today', tone: 'up' },
    { y: 2026, label: 'today · private MFO', sub: 'one of the original\nAmerican family offices', tone: 'up' },
  ];
  // the timeline spine
  const ty = H * 0.50;
  const sp = clamp01((t - 300) / 1000);
  ctx.save();
  ctx.strokeStyle = rgba(PALETTE.gold, 0.8);
  ctx.lineWidth = 5;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(W * 0.12, ty);
  ctx.lineTo(W * 0.12 + (W * 0.76) * sp, ty);
  ctx.stroke();
  ctx.restore();
  // the nodes
  years.forEach((yr, i) => {
    const nx = W * 0.12 + (i / (years.length - 1)) * W * 0.76;
    const isFocus = yr.y === focus;
    const ap = arrive(t, 500 + i * 700);
    if (ap <= 0) return;
    ctx.save();
    ctx.globalAlpha = ap;
    // the node
    const nr = isFocus ? 20 : 13;
    if (isFocus) {
      glowBlob(ctx, nx, ty, 70, PALETTE.gold, 0.35);
      impactRing(ctx, nx, ty, t, 500 + i * 700, 90, 1, PALETTE.goldDisplay);
    }
    ctx.fillStyle = isFocus ? PALETTE.goldDisplay : rgba(PALETTE.gold, 0.7);
    ctx.beginPath();
    ctx.arc(nx, ty, nr, 0, Math.PI * 2);
    ctx.fill();
    // the year — serif, above/below alternating
    const above = i % 2 === 0;
    const yy = above ? ty - 120 : ty + 60;
    setFont(ctx, isFocus ? 84 : 62, 700, FONT_DISPLAY);
    ctx.fillStyle = isFocus ? PALETTE.goldDeep : PALETTE.cardInk; // U5: on-plate ramps
    ctx.textAlign = 'center';
    ctx.fillText(String(yr.y), nx, yy + (isFocus ? 0 : 40));
    // the label + sub
    setFont(ctx, 32, 700, FONT_UI);
    ctx.fillStyle = isFocus ? PALETTE.cardInk : PALETTE.cardInkSoft; // U5
    ctx.fillText(yr.label, nx, above ? yy - 76 : yy + 100);
    if (isFocus) {
      setFont(ctx, 28, 600, FONT_UI);
      ctx.fillStyle = PALETTE.cardInkSoft; // U5
      const lines = yr.sub.split('\n');
      lines.forEach((ln, li) => ctx.fillText(ln, nx, above ? yy + 46 + li * 40 : yy + 150 + li * 40));
    }
    registerText(`tl-${yr.y}`, nx - 160, yy - 90, 320, 220);
    ctx.restore();
  });
  // the caption for the focused year
  const capA = arrive(t, 2200);
  if (capA > 0.01) {
    ctx.save();
    ctx.globalAlpha = capA;
    const fi = years.findIndex((y) => y.y === focus);
    const nx = W * 0.12 + (fi / (years.length - 1)) * W * 0.76;
    setFont(ctx, 30, 600, FONT_UI);
    ctx.fillStyle = PALETTE.goldInk;
    ctx.textAlign = 'center';
    ctx.fillText(fi === 1 ? 'even the original didn\u2019t stay single' : 'one of the original American SFOs', nx, 726);
    ctx.restore();
  }
}

/** MFO MODEL — the pooled model card. */
export function mfoModelScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'up');
  headline(g, String(g.s.title), W * 0.5, H * 0.14, 54);
  const stats = g.s.stats as { big: string; label: string; tone: string }[];
  const gets = g.s.gets as string[];
  // the two stat plates
  stats.forEach((st, i) => {
    const ap = arrive(t, 500 + i * 500);
    if (ap <= 0) return;
    const sx = W * 0.30 + i * W * 0.40;
    const sp = springTo(0, 1, clamp01((t - 500 - i * 500) / 560), 170, 20);
    const tn = TONE(st.tone);
    ctx.save();
    ctx.globalAlpha = ap;
    ctx.translate(sx, H * 0.34);
    ctx.scale(0.92 + sp * 0.08, 0.92 + sp * 0.08);
    ctx.translate(-sx, -H * 0.34);
    card(ctx, sx - 220, H * 0.26, 440, 190, { r: 18, tint: rgba(tn.main, 0.08) });
    setFont(ctx, 84, 700, FONT_DISPLAY);
    ctx.fillStyle = tn.main;
    ctx.textAlign = 'center';
    ctx.fillText(st.big, sx, H * 0.345);
    setFont(ctx, 28, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInkSoft;
    ctx.fillText(st.label, sx, H * 0.395);
    registerRect(`mfo-stat-${i}`, sx - 220, H * 0.26, 440, 190);
    ctx.restore();
  });
  // what you get — the checklist row
  gets.forEach((gt, i) => {
    const ap = arrive(t, 1600 + i * 420);
    if (ap <= 0) return;
    ctx.save();
    ctx.globalAlpha = ap;
    const gx = W * 0.5 - 460 + (i % 3) * 470;
    const gy = H * 0.55 + Math.floor(i / 3) * 90;
    // the check
    ctx.strokeStyle = PALETTE.upVivid;
    ctx.lineWidth = 4;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(gx, gy + 16);
    ctx.lineTo(gx + 12, gy + 30);
    ctx.lineTo(gx + 34, gy + 2);
    ctx.stroke();
    setFont(ctx, 32, 600, FONT_UI);
    ctx.fillStyle = PALETTE.ink; // U1 audit: WALL text — the codemod's cardInk flip reverted (no plate under these rows)
    ctx.textAlign = 'left';
    ctx.fillText(gt, gx + 56, gy + 26);
    registerText(`mfo-get-${i}`, gx, gy, 420, 44);
    ctx.restore();
  });
  const kA = arrive(t, 3100);
  if (kA > 0.01) {
    ctx.save();
    ctx.globalAlpha = kA;
    setFont(ctx, 36, 700, FONT_UI);
    ctx.fillStyle = PALETTE.goldDisplay; // U1 audit: WALL kicker — display gold restored
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.kicker), W / 2, 726);
    ctx.restore();
  }  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 250, 1180, 420, 1300, 'right');

}

/** TRADEOFF LIST — the MFO trade-offs. */
export function tradeoffListScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'neutral');
  headline(g, String(g.s.title), W * 0.5, H * 0.14, 52);
  // U5 (review B3 — the sparse room): the rows land on the LEDGER LEAF —
  // one large ivory mass that carries the frame at the phone gate (the
  // scene measured 13.3% content area against the 18% floor).
  const items = g.s.items as { n: string; text: string; tone: string; bold?: boolean }[];
  const leafH = Math.max(H * 0.34, 110 + items.length * 130);
  deskPlate(ctx, 340, H * 0.22, 1240, leafH, { rules: items.length });
  items.forEach((it, i) => {
    const ap = arrive(t, 500 + i * 800);
    if (ap <= 0) return;
    const iy = H * 0.26 + i * 130;
    const sp = springTo(0, 1, clamp01((t - 500 - i * 800) / 560), 170, 20);
    ctx.save();
    ctx.globalAlpha = ap;
    ctx.translate(W * 0.5, iy + 50);
    ctx.scale(0.95 + sp * 0.05, 0.95 + sp * 0.05);
    ctx.translate(-W * 0.5, -(iy + 50));
    // the number disc
    ctx.strokeStyle = rgba(PALETTE.down, 0.8);
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.arc(W * 0.24, iy + 40, 30, 0, Math.PI * 2);
    ctx.stroke();
    setFont(ctx, 36, 700, FONT_DISPLAY);
    ctx.fillStyle = PALETTE.down;
    ctx.textAlign = 'center';
    ctx.fillText(it.n, W * 0.24, iy + 52);
    // the text
    setFont(ctx, it.bold ? 38 : 34, it.bold ? 700 : 600, FONT_UI);
    ctx.fillStyle = it.bold ? PALETTE.cardInk : PALETTE.cardInkSoft;
    ctx.textAlign = 'left';
    ctx.fillText(it.text, W * 0.24 + 70, iy + 52);
    const tw2 = ctx.measureText(it.text).width;
    registerText(`tradeoff-${i}`, W * 0.24 + 70, iy + 20, tw2, 46);
    ctx.restore();
  });
  // the diligence question — the gold banner
  const kA = arrive(t, 3200);
  if (kA > 0.01) {
    ctx.save();
    ctx.globalAlpha = kA;
    // F06: the quote box clears the caption zone (top 800).
    const kw = 1240;
    const ky = 700;
    ctx.fillStyle = rgba(PALETTE.goldWash, 0.95);
    roundRect(ctx, W / 2 - kw / 2, ky, kw, 104, 16);
    ctx.fill();
    ctx.strokeStyle = rgba(PALETTE.gold, 0.7);
    ctx.lineWidth = 3;
    roundRect(ctx, W / 2 - kw / 2, ky, kw, 104, 16);
    ctx.stroke();
    // the seal at the banner's left
    drawSeal3D(ctx, W / 2 - kw / 2 + 70, ky + 52, 30, 1, t, false);
    setFont(ctx, 36, 700, FONT_UI);
    ctx.fillStyle = PALETTE.goldDisplay;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.kicker), W / 2 + 30, ky + 64);
    registerRect('tradeoff-kicker', W / 2 - kw / 2, ky, kw, 104);
    ctx.restore();
  }  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 172, 560, 580, 1500, 'right', 1.2);

}

// ═════════════════════════════════════════════════════════════════════════════
// CHAPTER 4 — THE VFO
// ═════════════════════════════════════════════════════════════════════════════

/** VFO ASSEMBLY — the deconstruct/reconstruct statement. */
export function vfoAssemblyScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'neutral', false);
  // U5 (review B3 — the sparse room): the assembly happens on the LEDGER DESK
  deskPlate(ctx, 280, H * 0.24, 1360, H * 0.42, { rules: 4 });
  // phase 1: the SFO blocks (0-1.6s) — solid, staffed
  // phase 2: they dissolve into functions (1.6-2.6s)
  // phase 3: reassemble as the network (2.6s+)
  const disP = clamp01((t - 1600) / 1000);
  const asmP = clamp01((t - 2600) / 900);
  // the staffed blocks (dissolving)
  const staff = ['CIO', 'controller', 'administrator'];
  staff.forEach((s, i) => {
    const ap = clamp01(t / 400);
    const sx = W * 0.28 + i * 180;
    const sy = H * 0.30;
    // F16 (report 2.2): the staff cards leave by SHRINKING AWAY (scale +
    // alpha together) — no naked card rect ever sits on the plate, and the
    // labels ride the same clock as their cards.
    const outK = 1 - disP;
    ctx.save();
    ctx.globalAlpha = ap * outK;
    ctx.translate(sx, sy + 45);
    const sk = 0.55 + 0.45 * outK;
    ctx.scale(sk, sk);
    ctx.translate(-sx, -(sy + 45));
    card(ctx, sx - 80, sy, 160, 90, { r: 10 });
    setFont(ctx, 28, 700, FONT_UI);
    ctx.fillStyle = PALETTE.cardInk;
    ctx.textAlign = 'center';
    ctx.fillText(s.toUpperCase(), sx, sy + 56);
    ctx.restore();
  });
  // the payroll strike-through
  if (t > 800) {
    ctx.save();
    ctx.globalAlpha = clamp01((t - 800) / 400) * (1 - disP * 0.5);
    ctx.strokeStyle = rgba(PALETTE.down, 0.9);
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.moveTo(W * 0.20, H * 0.50);
    ctx.lineTo(W * 0.20 + W * 0.24 * clamp01((t - 800) / 500), H * 0.50);
    ctx.stroke();
    setFont(ctx, 32, 700, FONT_UI);
    ctx.fillStyle = PALETTE.downVivid;
    ctx.textAlign = 'center';
    ctx.fillText('THE PAYROLL', W * 0.32, H * 0.55);
    ctx.restore();
  }
  // the reassembled functions
  const fns = ['functions', 'software', 'the quarterback'];
  fns.forEach((f, i) => {
    if (asmP <= 0) return;
    // F16: the trio stays INSIDE the plate (280..1640) — 'the quarterback'
    // no longer clips the card's right edge; labels STAGGER (alternate y)
    // so wide neighbors never collide at 26px.
    const fx = W * 0.54 + i * 200;
    const fy = H * 0.30 + (i % 2 === 1 ? -52 : 0) + Math.sin(t / 700 + i) * 4;
    ctx.save();
    ctx.globalAlpha = asmP;
    // the network nodes
    ctx.strokeStyle = rgba(PALETTE.upVivid, 0.7);
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.arc(fx, fy + 45, 34, 0, Math.PI * 2);
    ctx.stroke();
    setFont(ctx, 26, 700, FONT_UI);
    ctx.fillStyle = PALETTE.upVivid;
    ctx.textAlign = 'center';
    ctx.fillText(f.toUpperCase(), fx, fy + 92);
    ctx.restore();
  });
  // the links
  if (asmP > 0.4) {
    ctx.save();
    ctx.globalAlpha = (asmP - 0.4) / 0.6;
    ctx.strokeStyle = rgba(PALETTE.upVivid, 0.5);
    ctx.lineWidth = 2;
    ctx.setLineDash([8, 8]);
    for (let i = 0; i < 3; i++) {
      for (let j = i + 1; j < 3; j++) {
        ctx.beginPath();
        ctx.moveTo(W * 0.62 + i * 210, H * 0.345);
        ctx.lineTo(W * 0.62 + j * 210, H * 0.345);
        ctx.stroke();
      }
    }
    ctx.setLineDash([]);
    ctx.restore();
  }
  // the title + sub
  const tA = clamp01(t / 500);
  ctx.save();
  ctx.globalAlpha = tA;
  headline(g, String(g.s.title), W * 0.5, H * 0.16, 56);
  setFont(ctx, 34, 600, FONT_UI);
  ctx.fillStyle = PALETTE.inkSoft; // U1 audit: WALL sub — flip reverted
  ctx.textAlign = 'center';
  if (g.s.sub) ctx.fillText(String(g.s.sub), W * 0.5, 626);
  ctx.restore();  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 250, 1237, 470, 1300, 'right');

}

/** VFO NETWORK — specialists + quarterback + software. */
export function vfoNetworkScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'up');
  headline(g, String(g.s.title), W * 0.5, H * 0.13, 52);
  const specialists = g.s.specialists as string[];
  const software = g.s.software as string[];
  // the quarterback at centre — the host figure himself
  const qx = W / 2, qy = H * 0.52;
  const qA = arrive(t, 1400);
  // the specialist nodes on the left
  specialists.forEach((s, i) => {
    const ap = arrive(t, 400 + i * 380);
    if (ap <= 0) return;
    const sx = W * 0.22 + (i % 2) * 40;
    const sy = H * 0.26 + i * 120;
    ctx.save();
    ctx.globalAlpha = ap;
    chip(ctx, s, sx - 130, sy, { size: 30, bg: PALETTE.chipBg, fg: PALETTE.ink, border: rgba(PALETTE.up, 0.5) });
    ctx.restore();
    // the link to the quarterback
    if (qA > 0.3) {
      ctx.save();
      ctx.globalAlpha = Math.min(ap, qA) * 0.8;
      ctx.strokeStyle = rgba(PALETTE.upVivid, 0.45);
      ctx.lineWidth = 2.5;
      ctx.setLineDash([9, 9]);
      ctx.beginPath();
      ctx.moveTo(sx + 190, sy + 26);
      ctx.quadraticCurveTo((sx + qx) / 2, sy - 30, qx - 90, qy - 60);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.restore();
    }
  });
  // the software nodes on the right
  software.forEach((s, i) => {
    const ap = arrive(t, 2200 + i * 380);
    if (ap <= 0) return;
    const sx = W * 0.74 + (i % 2) * 40;
    const sy = H * 0.28 + i * 110;
    ctx.save();
    ctx.globalAlpha = ap;
    chip(ctx, s, sx - 80, sy, { size: 30, bg: rgba(PALETTE.goldWash, 0.9), fg: PALETTE.goldDisplay, border: rgba(PALETTE.gold, 0.6) });
    ctx.restore();
    if (qA > 0.3) {
      ctx.save();
      ctx.globalAlpha = Math.min(ap, qA) * 0.8;
      ctx.strokeStyle = rgba(PALETTE.gold, 0.4);
      ctx.lineWidth = 2.5;
      ctx.setLineDash([9, 9]);
      ctx.beginPath();
      ctx.moveTo(sx - 20, sy + 26);
      ctx.quadraticCurveTo((sx + qx) / 2, sy - 30, qx + 90, qy - 60);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.restore();
    }
  });
  // the quarterback — the host + the label
  if (qA > 0.01) {
    ctx.save();
    ctx.globalAlpha = qA;
    // the platform disc under him
    glowBlob(ctx, qx, qy + 130, 150, PALETTE.gold, 0.18);
    drawStickmanV2(ctx, qx, qy + 120, 1.30, t, {
      pose: Stickman.poseAt(t, { gesture: 'present', speaking: g.speaking, seed: 7 }),
      alpha: qA,
      look: 0,
    }, 7);

    // the label plate
    const lw = 380;
    ctx.fillStyle = rgba(PALETTE.goldWash, 0.95);
    roundRect(ctx, qx - lw / 2, qy - 60, lw, 96, 14);
    ctx.fill();
    ctx.strokeStyle = rgba(PALETTE.gold, 0.7);
    ctx.lineWidth = 2.5;
    roundRect(ctx, qx - lw / 2, qy - 60, lw, 96, 14);
    ctx.stroke();
    setFont(ctx, 34, 700, FONT_UI);
    ctx.fillStyle = PALETTE.goldDisplay;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.quarterback), qx, qy - 22);
    setFont(ctx, 26, 600, FONT_UI);
    ctx.fillStyle = PALETTE.inkSoft;
    ctx.fillText(String(g.s.qbSub), qx, qy + 16);
    registerRect('vfo-qb', qx - lw / 2, qy - 60, lw, 96);
    ctx.restore();
  }
  // the software label
  const slA = arrive(t, 3400);
  if (slA > 0.01) {
    ctx.save();
    ctx.globalAlpha = slA;
    setFont(ctx, 30, 600, FONT_UI);
    ctx.fillStyle = PALETTE.goldInk;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.softwareLabel), W * 0.78, H * 0.62);
    ctx.restore();
  }
}

/** ADOPTION JUMP — 46% → 69% two-bar leap. */
export function adoptionJumpScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'up');
  // U5 (review B3 — the sparse room): the adoption bars leap off the LEDGER DESK
  deskPlate(ctx, 380, H * 0.30, 1160, H * 0.44, { rules: 3 });
  headline(g, String(g.s.title), W * 0.5, H * 0.14, 50);
  const from = g.s.from as { label: string; pct: number };
  const to = g.s.to as { label: string; pct: number };
  const bars = [
    { ...from, tone: 'muted' as const },
    { ...to, tone: 'up' as const },
  ];
  const maxPct = 100;
  const bh0 = H * 0.44;
  bars.forEach((b, i) => {
    const ap = arrive(t, 500 + i * 800);
    if (ap <= 0) return;
    const bx = W * 0.32 + i * W * 0.28;
    const growP = clamp01((t - 500 - i * 800) / 900);
    const tn = TONE(b.tone);
    const bh = bh0 * (b.pct / maxPct) * growP;
    const bw = 220;
    const byBase = H * 0.68;
    ctx.save();
    ctx.globalAlpha = ap;
    // the track
    ctx.fillStyle = rgba(PALETTE.track, 0.55);
    roundRect(ctx, bx - bw / 2, byBase - bh0, bw, bh0, 14);
    ctx.fill();
    // the bar
    const barG = ctx.createLinearGradient(0, byBase - bh, 0, byBase);
    barG.addColorStop(0, i === 1 ? PALETTE.upVivid : PALETTE.sage);
    barG.addColorStop(1, i === 1 ? PALETTE.up : rgba(PALETTE.sage, 0.7));
    ctx.fillStyle = barG;
    roundRect(ctx, bx - bw / 2, byBase - Math.max(bh, 24), bw, Math.max(bh, 24), 14);
    ctx.fill();
    // the value
    setFont(ctx, 88, 700, FONT_DISPLAY);
    ctx.fillStyle = i === 1 ? PALETTE.upVivid : PALETTE.inkSoft;
    ctx.textAlign = 'center';
    ctx.fillText(`${b.pct}%`, bx, byBase - Math.max(bh, 24) - 24);
    // the year
    setFont(ctx, 40, 700, FONT_UI);
    ctx.fillStyle = PALETTE.ink;
    ctx.fillText(b.label, bx, byBase + 56);
    registerRect(`adopt-${i}`, bx - bw / 2, byBase - bh0, bw, bh0 + 60);
    ctx.restore();
  });
  // the arc arrow between the two bars
  const arcA = arrive(t, 2100);
  if (arcA > 0.01) {
    ctx.save();
    ctx.globalAlpha = arcA;
    ctx.strokeStyle = rgba(PALETTE.gold, 0.9);
    ctx.lineWidth = 5;
    ctx.lineCap = 'round';
    const ax0 = W * 0.32 + 130;
    const ax1 = W * 0.60 - 130;
    const ay = H * 0.40;
    const ap2 = clamp01((t - 2100) / 600);
    ctx.beginPath();
    ctx.moveTo(ax0, ay + 60);
    ctx.quadraticCurveTo((ax0 + ax1) / 2, ay - 70, ax0 + (ax1 - ax0) * ap2, ay + 30 - 50 * ap2);
    ctx.stroke();
    if (ap2 > 0.9) {
      // the arrowhead
      ctx.beginPath();
      ctx.moveTo(ax1, ay - 20);
      ctx.lineTo(ax1 - 26, ay - 34);
      ctx.lineTo(ax1 - 18, ay - 2);
      ctx.closePath();
      ctx.fillStyle = PALETTE.goldDisplay;
      ctx.fill();
    }
    ctx.restore();
  }
  const kA = arrive(t, 2900);
  if (kA > 0.01) {
    ctx.save();
    ctx.globalAlpha = kA;
    setFont(ctx, 34, 700, FONT_UI);
    ctx.fillStyle = PALETTE.goldDisplay;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.kicker), W / 2, 726);
    ctx.restore();
  }
  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 250, 700, 460, 1500, 'right');
  sourceTag(g, String(g.s.source));
}

/**
 * DECISION LADDER — THE FOUR TIERS. The film's structural scene: the
 * extruded ladder, tiers lighting up one at a time as the VO walks them,
 * the focused tier expanding to a full detail card.
 */
export function decisionLadderScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'up', false);
  const focus = Number(g.s.focus ?? 0);
  // U2 (review B5/B6): THE GUIDE — beside the 3D ladder at the frame's
  // left, palm on the bottom tier card's left edge (contact verb), the
  // tiers rising beside him.
  {
    const hA = arrive(t, 1800);
    if (hA > 0.01) {
      ctx.save();
      ctx.globalAlpha = hA;
      hostSmall(g, 260, 'present', 23, H * 0.72, 1.8, 0, 'aha', 1.4, 1, true, 0.4,
        undefined, undefined, { x: 858, y: 700, hand: 'palm' }, 'right', true);
      ctx.restore();
    }
  }
  const tiers = [
    { n: '1', range: '$5M–$15M', name: 'the coordinated advisor network', time: '5–10 hrs/mo · you are the quarterback', cost: '0.5% – 0.8%', tone: 'up' },
    { n: '2', range: '$15M–$50M', name: 'the professionally coordinated VFO', time: '2–5 hrs/mo · hire the quarterback', cost: '0.6% – 1.25%', tone: 'up' },
    { n: '3', range: '$50M–$100M', name: 'the lean single-family office', time: 'fractional chief of staff + outsourced functions', cost: '0.75% – 1.5%', tone: 'gold' },
    { n: '4', range: '$100M–$250M+', name: 'the real SFO conversation', time: 'control & complexity — not survival', cost: 'the JPM math works for you', tone: 'gold' },
  ];
  // THE LADDER — left side, extruded
  const lx = W * 0.26, ly = H * 0.56, ls = H * 0.30;
  const growAll = clamp01(t / 900);
  drawLadder3D(ctx, lx, ly, ls, growAll, t, 'emerald');
  // the tier cards — right side, stacked bottom-up. THE SAFE MARGIN:
  // the stack's BOTTOM must clear the caption zone (CAPTION_ZONE_TOP
  // 800): 4 cards × 136 = 544 tall, so yBase (card-1 bottom) parks at
  // 780 and the stack tops out at 236 — clear of the title band too.
  const cw = 900, chh = 118, gap = 18;
  const yBase = CAPTION_ZONE_TOP - 150;
  tiers.forEach((tier, i) => {
    const ap = arrive(t, 500 + i * 500);
    if (ap <= 0) return;
    // the tiers draw bottom-up on screen (tier 1 at the bottom)
    const cy = yBase - i * (chh + gap);
    const isFocus = focus === i + 1;
    const tn = TONE(tier.tone);
    ctx.save();
    ctx.globalAlpha = ap * (isFocus ? 1 : 0.82);
    const sp = springTo(0, 1, clamp01((t - 500 - i * 500) / 520), 170, 20);
    // the focused card is wider and glows
    const cwF = isFocus ? cw + 60 : cw;
    const cx0 = W * 0.44 + (isFocus ? -30 : 0);
    ctx.translate(cx0 + cwF / 2, cy + chh / 2);
    const sc = (0.94 + sp * 0.06) * (isFocus ? 1.02 : 1);
    ctx.scale(sc, sc);
    ctx.translate(-(cx0 + cwF / 2), -(cy + chh / 2));
    if (isFocus) {
      glowBlob(ctx, cx0 + cwF / 2, cy + chh / 2, 320, tn.main, 0.14);
    }
    card(ctx, cx0, cy, cwF, chh, { r: 14, tint: isFocus ? rgba(tn.main, 0.10) : undefined });
    // the tier number
    setFont(ctx, 50, 700, FONT_DISPLAY);
    ctx.fillStyle = isFocus ? tn.main : rgba(PALETTE.cardInkFaint, 0.9);
    ctx.textAlign = 'left';
    ctx.fillText(tier.n, cx0 + 34, cy + 74);
    // the range
    setFont(ctx, 40, 700, FONT_UI);
    ctx.fillStyle = isFocus ? PALETTE.cardInk : PALETTE.cardInk;
    ctx.fillText(tier.range, cx0 + 96, cy + 50);
    // the name
    setFont(ctx, isFocus ? 34 : 28, 600, FONT_UI);
    ctx.fillStyle = isFocus ? PALETTE.goldDeep : PALETTE.cardInkSoft;
    ctx.fillText(tier.name, cx0 + 96, cy + 92);
    // the cost tab (focused only) — right rail, clear of the name
    if (isFocus) {
      const cost = tier.cost;
      setFont(ctx, 34, 700, FONT_DISPLAY);
      ctx.fillStyle = tn.main;
      ctx.textAlign = 'right';
      ctx.fillText(cost, cx0 + cwF - 36, cy + 52);
    }
    registerRect(`tier-${tier.n}`, cx0, cy, cwF, chh);
    ctx.restore();
  });
  // THE FOCUS BAND — the focused tier's detail rides UNDER THE LADDER
  // (left column, its own band), never stacked on the card column.
  if (focus > 0) {
    const fA = arrive(t, 1200);
    if (fA > 0.01) {
      const ftier = tiers[focus - 1];
      ctx.save();
      ctx.globalAlpha = fA;
      const dw = 560;
      const dy = H * 0.30;
      ctx.fillStyle = rgba(PALETTE.chipBg, 0.85);
      roundRect(ctx, W * 0.52, dy, dw, 96, 12);
      ctx.fill();
      ctx.strokeStyle = rgba(TONE(ftier.tone).main, 0.55);
      ctx.lineWidth = 2;
      roundRect(ctx, W * 0.06, dy, dw, 96, 12);
      ctx.stroke();
      setFont(ctx, 27, 600, FONT_UI);
      ctx.fillStyle = PALETTE.ink; // U1 audit: chipBg DARK band — ivory text restored
      ctx.textAlign = 'center';
      // wrap the time line to fit the 560 band
      const words = String(ftier.time).split(' ');
      let ln = '';
      const lines: string[] = [];
      for (const wd of words) {
        if (ctx.measureText(ln + wd).width > dw - 60) { lines.push(ln); ln = wd + ' '; }
        else ln += wd + ' ';
      }
      lines.push(ln);
      lines.forEach((l2, li) => ctx.fillText(l2, W * 0.06 + dw / 2, dy + 40 + li * 36));
      registerRect('tier-detail', W * 0.06, dy, dw, 96);
      ctx.restore();
    }
  }
  // the save chip — under the focus band, still clear of the caption zone
  const saveA = arrive(t, 3000);
  if (saveA > 0.01) {
    ctx.save();
    ctx.globalAlpha = saveA * 0.95;
    const label = 'the framework — save this video';
    setFont(ctx, 30, 700, FONT_UI);
    const chw = ctx.measureText(label).width + 110;
    chip(ctx, label, W * 0.06 + (560 - chw) / 2, H * 0.56 + 116, { size: 30, iconDot: PALETTE.gold });
    ctx.restore();
  }
}

/** COMPLEXITY VS — founder A vs family B. */
export function complexityVsScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'neutral');
  const cols = [
    { x: W * 0.28, title: String(g.s.leftTitle), items: g.s.leftItems as string[], tone: 'up' as const },
    { x: W * 0.72, title: String(g.s.rightTitle), items: g.s.rightItems as string[], tone: 'down' as const },
  ];
  cols.forEach((c, ci) => {
    const ap = arrive(t, 300 + ci * 500);
    if (ap <= 0) return;
    ctx.save();
    ctx.globalAlpha = ap;
    const tn = TONE(c.tone);
    const cw = 520, ch = 120 + c.items.length * 62;
    card(ctx, c.x - cw / 2, H * 0.24, cw, ch, { r: 18 });
    setFont(ctx, 38, 700, FONT_UI);
    ctx.fillStyle = tn.main;
    ctx.textAlign = 'center';
    ctx.fillText(c.title, c.x, H * 0.24 + 66);
    c.items.forEach((it, i) => {
      const ip = arrive(t, 800 + ci * 500 + i * 340);
      if (ip <= 0) return;
      ctx.globalAlpha = ap * ip;
      setFont(ctx, 32, 600, FONT_UI);
      ctx.fillStyle = PALETTE.cardInk;
      ctx.fillText(it, c.x, H * 0.24 + 136 + i * 62);
    });
    registerRect(`cx-${ci}`, c.x - cw / 2, H * 0.24, cw, ch);
    ctx.restore();
  });
  // the vs seal
  const vA = arrive(t, 1400);
  if (vA > 0.01) {
    ctx.save();
    ctx.globalAlpha = vA;
    drawSeal3D(ctx, W / 2, H * 0.40, 46, 1, t, false);
    setFont(ctx, 34, 700, FONT_DISPLAY);
    ctx.fillStyle = PALETTE.goldDisplay; // U1 audit: WALL seal mark — display gold restored
    ctx.textAlign = 'center';
    ctx.fillText('VS', W / 2, H * 0.40 + 14);
    ctx.restore();
  }
  const kA = arrive(t, 2200);
  if (kA > 0.01) {
    ctx.save();
    ctx.globalAlpha = kA;
    setFont(ctx, 36, 700, FONT_UI);
    ctx.fillStyle = PALETTE.goldDisplay; // U1 audit: WALL kicker — display gold restored
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.kicker), W / 2, 726);
    ctx.restore();
  }  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 1668, 1250, 470, 1500, 'left');

}

// ═════════════════════════════════════════════════════════════════════════════
// CHAPTER 5 — CO-INVESTING
// ═════════════════════════════════════════════════════════════════════════════

/** CO-INVEST DEF — fund vs co-investment fee comparison. */
export function coinvestDefScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'neutral');
  const cols = [
    { x: W * 0.28, title: String(g.s.leftTitle), items: g.s.leftItems as string[], tone: 'down' as const },
    { x: W * 0.72, title: String(g.s.rightTitle), items: g.s.rightItems as string[], tone: 'up' as const },
  ];
  cols.forEach((c, ci) => {
    const ap = arrive(t, 300 + ci * 700);
    if (ap <= 0) return;
    ctx.save();
    ctx.globalAlpha = ap;
    const tn = TONE(c.tone);
    const cw = 560, ch = 150 + c.items.length * 64;
    card(ctx, c.x - cw / 2, H * 0.20, cw, ch, { r: 18, tint: rgba(tn.main, 0.07) });
    setFont(ctx, 40, 700, FONT_UI);
    ctx.fillStyle = tn.main;
    ctx.textAlign = 'center';
    ctx.fillText(c.title, c.x, H * 0.20 + 70);
    c.items.forEach((it, i) => {
      const ip = arrive(t, 900 + ci * 700 + i * 420);
      if (ip <= 0) return;
      ctx.globalAlpha = ap * ip;
      setFont(ctx, 34, 600, FONT_UI);
      ctx.fillStyle = PALETTE.cardInk;
      ctx.fillText(it, c.x, H * 0.20 + 150 + i * 64);
    });
    registerRect(`cidef-${ci}`, c.x - cw / 2, H * 0.20, cw, ch);
    ctx.restore();
  });
  // the arrow — the escape hatch from fund to co-invest
  const aA = arrive(t, 2600);
  if (aA > 0.01) {
    ctx.save();
    ctx.globalAlpha = aA;
    const ax0 = W * 0.42, ax1 = W * 0.58;
    const ay = H * 0.42;
    const ap2 = clamp01((t - 2600) / 500);
    ctx.strokeStyle = rgba(PALETTE.gold, 0.9); // U1 audit: WALL arrow — bright brass restored
    ctx.lineWidth = 6;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(ax0, ay);
    ctx.lineTo(ax0 + (ax1 - ax0) * ap2, ay);
    ctx.stroke();
    if (ap2 > 0.95) {
      ctx.beginPath();
      ctx.moveTo(ax1 + 14, ay);
      ctx.lineTo(ax1 - 16, ay - 16);
      ctx.lineTo(ax1 - 16, ay + 16);
      ctx.closePath();
      ctx.fillStyle = PALETTE.gold; // U1 audit: WALL arrowhead — bright brass restored
      ctx.fill();
    }
    ctx.restore();
  }  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 250, 740, 430, 1300, 'right');

}

/** DIRECT SHIFT — 45% vs 36% bars + the 70% stat. */
export function directShiftScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'up');
  headline(g, String(g.s.title), W * 0.5, H * 0.13, 50);
  const bars = g.s.bars as { label: string; pct: number; tone: string }[];
  const stat = g.s.stat as { big: string; label: string; tone: string };
  const maxPct = 50;
  const bh0 = H * 0.36;
  const byBase = H * 0.62;
  bars.forEach((b, i) => {
    const ap = arrive(t, 500 + i * 700);
    if (ap <= 0) return;
    const growP = clamp01((t - 500 - i * 700) / 900);
    const tn = TONE(b.tone);
    const bx = W * 0.30 + i * W * 0.24;
    const bh = bh0 * (b.pct / maxPct) * growP;
    const bw = 240;
    ctx.save();
    ctx.globalAlpha = ap;
    ctx.fillStyle = rgba(PALETTE.track, 0.55);
    roundRect(ctx, bx - bw / 2, byBase - bh0, bw, bh0, 14);
    ctx.fill();
    const barG = ctx.createLinearGradient(0, byBase - bh, 0, byBase);
    barG.addColorStop(0, tn.vivid ?? tn.main);
    barG.addColorStop(1, tn.main);
    ctx.fillStyle = barG;
    roundRect(ctx, bx - bw / 2, byBase - Math.max(bh, 24), bw, Math.max(bh, 24), 14);
    ctx.fill();
    setFont(ctx, 80, 700, FONT_DISPLAY);
    ctx.fillStyle = tn.vivid ?? tn.main;
    ctx.textAlign = 'center';
    ctx.fillText(`${b.pct}%`, bx, byBase - Math.max(bh, 24) - 22);
    setFont(ctx, 32, 600, FONT_UI);
    ctx.fillStyle = PALETTE.ink;
    ctx.fillText(b.label, bx, byBase + 54);
    registerRect(`dshift-${i}`, bx - bw / 2, byBase - bh0, bw, bh0 + 60);
    ctx.restore();
  });
  // the 70% stat — right column
  const sA = arrive(t, 2100);
  if (sA > 0.01) {
    ctx.save();
    ctx.globalAlpha = sA;
    const sx = W * 0.76;
    const tn = TONE(stat.tone);
    const sp = springTo(0, 1, clamp01((t - 2100) / 560), 170, 20);
    ctx.translate(sx, H * 0.40);
    ctx.scale(0.9 + sp * 0.1, 0.9 + sp * 0.1);
    ctx.translate(-sx, -H * 0.40);
    card(ctx, sx - 220, H * 0.26, 440, 210, { r: 18, tint: rgba(tn.main, 0.08) });
    setFont(ctx, 110, 700, FONT_DISPLAY);
    ctx.fillStyle = tn.main;
    ctx.textAlign = 'center';
    ctx.fillText(stat.big, sx, H * 0.375);
    setFont(ctx, 26, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInkSoft;
    ctx.fillText(stat.label, sx, H * 0.435);
    registerRect('dshift-stat', sx - 220, H * 0.26, 440, 210);
    ctx.restore();
  }
  const kA = arrive(t, 3000);
  if (kA > 0.01) {
    ctx.save();
    ctx.globalAlpha = kA;
    setFont(ctx, 36, 700, FONT_UI);
    ctx.fillStyle = PALETTE.goldDisplay; // U1 audit: WALL kicker — display gold restored
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.kicker), W / 2, 726);
    ctx.restore();
  }
  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 250, 640, 460, 1400, 'right');
  sourceTag(g, String(g.s.source));
}

/**
 * SPV RINGFENCE — the deal inside a protective box; losses contained.
 * The film's clearest "one object" scene.
 */
export function spvRingfenceScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'gold', false);
  headline(g, String(g.s.title), W * 0.5, H * 0.13, 50);
  const cx = W * 0.42, cy = H * 0.50;
  // U5 (review B3/B4 — the sparse room): the ringfence stands on a LEDGER
  // LEAF — the ivory base plate that grounds the diagram and carries the
  // frame's bright mass at the phone gate (the scene measured 7.0%
  // content area against the 18% floor). The vault outside the fence
  // stays on the wall — outside means outside.
  deskPlate(ctx, 470, H * 0.30, 660, H * 0.435, { rules: 4 });
  // THE RINGFENCE — a dashed brass box with corner posts
  const fw = 520, fh = 340;
  const fp = clamp01((t - 700) / 900);
  if (fp > 0) {
    ctx.save();
    ctx.strokeStyle = rgba(PALETTE.gold, 0.9);
    ctx.lineWidth = 5;
    ctx.setLineDash([28, 20]);
    // the box draws clockwise from top-left
    const per = 2 * (fw + fh);
    const drawn = per * fp;
    ctx.beginPath();
    ctx.moveTo(cx - fw / 2, cy - fh / 2);
    if (drawn < fw) {
      ctx.lineTo(cx - fw / 2 + drawn, cy - fh / 2);
    } else {
      ctx.lineTo(cx + fw / 2, cy - fh / 2);
      if (drawn < fw + fh) {
        ctx.lineTo(cx + fw / 2, cy - fh / 2 + (drawn - fw));
      } else {
        ctx.lineTo(cx + fw / 2, cy + fh / 2);
        if (drawn < 2 * fw + fh) {
          ctx.lineTo(cx + fw / 2 - (drawn - fw - fh), cy + fh / 2);
        } else {
          ctx.lineTo(cx - fw / 2, cy + fh / 2);
          ctx.lineTo(cx - fw / 2, cy - fh / 2 + (drawn - 2 * fw - fh));
        }
      }
    }
    ctx.stroke();
    ctx.setLineDash([]);
    // the corner posts
    for (const [px, py] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as [number, number][]) {
      ctx.fillStyle = PALETTE.goldDisplay;
      ctx.beginPath();
      ctx.arc(cx + px * fw / 2, cy + py * fh / 2, 9, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }
  // THE DEAL inside — a company block that CRACKS but stays contained
  const dealA = arrive(t, 300);
  if (dealA > 0.01) {
    ctx.save();
    ctx.globalAlpha = dealA;
    card(ctx, cx - 140, cy - 80, 280, 160, { r: 14 });
    setFont(ctx, 40, 700, FONT_UI);
    ctx.fillStyle = PALETTE.cardInk;
    ctx.textAlign = 'center';
    ctx.fillText('THE DEAL', cx, cy - 20);
    setFont(ctx, 30, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInkSoft;
    ctx.fillText('the company', cx, cy + 28);
    registerRect('spv-deal', cx - 140, cy - 80, 280, 160);
    ctx.restore();
  }
  // the crack — after the fence completes, the deal FAILS (falls to
  // pieces inside) but the pieces stay in the box
  const failP = clamp01((t - 2400) / 800);
  if (failP > 0) {
    ctx.save();
    // the crack lines
    ctx.strokeStyle = rgba(PALETTE.down, 0.85 * failP);
    ctx.lineWidth = 3.5;
    ctx.beginPath();
    ctx.moveTo(cx - 40, cy - 80);
    ctx.lineTo(cx - 10, cy - 20);
    ctx.lineTo(cx - 46, cy + 34);
    ctx.lineTo(cx - 4, cy + 80);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx + 70, cy - 80);
    ctx.lineTo(cx + 30, cy - 8);
    ctx.lineTo(cx + 74, cy + 46);
    ctx.stroke();
    ctx.restore();
  }
  // the outside label — your other assets, untouched
  const outA = arrive(t, 3200);
  if (outA > 0.01) {
    ctx.save();
    ctx.globalAlpha = outA;
    // the safe vault outside the fence
    const sx = W * 0.78, sy = cy;
    ctx.strokeStyle = rgba(PALETTE.upVivid, 0.8);
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.arc(sx, sy, 70, 0, Math.PI * 2);
    ctx.stroke();
    // the vault handle
    ctx.lineWidth = 3;
    for (let i = 0; i < 3; i++) {
      const a = (i * Math.PI) / 3 + t / 3000;
      ctx.beginPath();
      ctx.moveTo(sx - Math.cos(a) * 20, sy - Math.sin(a) * 20);
      ctx.lineTo(sx + Math.cos(a) * 20, sy + Math.sin(a) * 20);
      ctx.stroke();
    }
    setFont(ctx, 28, 700, FONT_UI);
    ctx.fillStyle = PALETTE.upVivid;
    ctx.textAlign = 'center';
    ctx.fillText('YOUR OTHER ASSETS', sx, sy + 108);
    setFont(ctx, 26, 600, FONT_UI);
    ctx.fillStyle = PALETTE.inkSoft; // U1 audit: WALL sub-label — flip reverted
    ctx.fillText(String(g.s.outside), sx, sy + 148);
    ctx.restore();
  }
  // the inside label
  const inA = arrive(t, 3400);
  if (inA > 0.01) {
    ctx.save();
    ctx.globalAlpha = inA;
    setFont(ctx, 28, 600, FONT_UI);
    ctx.fillStyle = PALETTE.goldDeep;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.inside), cx, cy + fh / 2 + 54);
    ctx.restore();
  }
  // the costs line
  const cA = arrive(t, 4100);
  if (cA > 0.01) {
    ctx.save();
    ctx.globalAlpha = cA;
    setFont(ctx, 30, 600, FONT_UI);
    ctx.fillStyle = PALETTE.downVivid;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.costs), W / 2, 726);
    setFont(ctx, 28, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInkFaint;
    ctx.fillText(String(g.s.kicker), W / 2, 748);
    ctx.restore();
  }  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 250, 760, 470, 1400, 'right');

}

/** THREE WAYS — single-deal SPV / club deal / sidecar. */
export function threeWaysScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  // U2 (review B5/B6): THE COUNSEL — right of the three columns, palm on
  // the third column's plate edge (contact verb), facing the set.
  {
    const hA = arrive(t, 1600);
    if (hA > 0.01) {
      ctx.save();
      ctx.globalAlpha = hA;
      hostSmall(g, 1770, 'present', 24, H * 0.66, 1.8, 0, 'aha', 1.4, 1, true, 0.4,
        undefined, undefined, { x: 1666, y: 430, hand: 'palm' }, 'left', true);
      ctx.restore();
    }
  }
  bg(g, 'up');
  const focus = Number(g.s.focus ?? 0);
  const ways = [
    {
      n: '01', name: 'SINGLE-DEAL SPVs', tag: 'maximum control',
      rows: [['control', 'maximum'], ['terms', 'deal-by-deal'], ['the cost', 'administrative sprawl — dozens of entities']],
      tone: 'up',
    },
    {
      n: '02', name: 'CLUB DEALS', tag: 'split the diligence',
      rows: [['access', 'bigger deals'], ['the risk you inherit', 'partner risk'], ['the rule', 'agree IN WRITING, before wiring']],
      tone: 'gold',
    },
    {
      n: '03', name: 'SIDECARS', tag: 'pre-committed capital',
      rows: [['fees', '0.5–1% · 10–15% carry'], ['deployment', 'across multiple deals'], ['the risk', 'allocation risk on deal flow']],
      tone: 'up',
    },
  ];
  headline(g, 'THREE WAYS TO PLAY', W * 0.5, H * 0.13, 52);
  ways.forEach((w, i) => {
    const ap = arrive(t, 400 + i * 600);
    if (ap <= 0) return;
    const isFocus = focus === i + 1;
    const wx = W * 0.24 + i * (W * 0.26);
    const tn = TONE(w.tone);
    ctx.save();
    ctx.globalAlpha = ap * (isFocus ? 1 : 0.6);
    // the column plate
    const cwid = 400, chg = isFocus ? 420 : 380;
    const wy = H * 0.24;
    card(ctx, wx - cwid / 2, wy, cwid, chg, { r: 18, tint: isFocus ? rgba(tn.main, 0.10) : undefined });
    // the number
    setFont(ctx, 44, 700, FONT_DISPLAY);
    ctx.fillStyle = isFocus ? tn.main : rgba(PALETTE.cardInkFaint, 0.8);
    ctx.textAlign = 'center';
    ctx.fillText(w.n, wx, wy + 64);
    // the name
    setFont(ctx, 34, 700, FONT_UI);
    ctx.fillStyle = isFocus ? PALETTE.cardInk : PALETTE.cardInkSoft;
    ctx.fillText(w.name, wx, wy + 116);
    // the tag
    setFont(ctx, 26, 600, FONT_UI);
    ctx.fillStyle = isFocus ? PALETTE.goldDeep : PALETTE.cardInkFaint;
    ctx.fillText(w.tag, wx, wy + 156);
    // the rows (focused only)
    if (isFocus) {
      w.rows.forEach((r, ri) => {
        const rp = arrive(t, 900 + ri * 420);
        if (rp <= 0) return;
        ctx.globalAlpha = ap * rp;
        const ry = wy + 210 + ri * 66;
        setFont(ctx, 24, 600, FONT_UI);
        ctx.fillStyle = PALETTE.cardInkFaint;
        ctx.textAlign = 'left';
        ctx.fillText(r[0].toUpperCase(), wx - cwid / 2 + 36, ry);
        setFont(ctx, 27, 700, FONT_UI);
        ctx.fillStyle = PALETTE.cardInk;
        ctx.textAlign = 'left';
        ctx.fillText(r[1], wx - cwid / 2 + 36, ry + 32);
      });
    }
    registerRect(`way-${w.n}`, wx - cwid / 2, wy, cwid, chg);
    ctx.restore();
  });  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 1662, 1300, 470, 1400, 'left');

}

/** TRAPDOOR LIST — the four risks. */
export function trapdoorListScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'down');
  const focus = Number(g.s.focus ?? 0);
  const traps = [
    { n: '01', name: 'CONCENTRATION', line: 'a fund position fails at the margin. a co-investment fails at the center.', sub: 'zero fees on a zero is still zero', tone: 'down' },
    { n: '02', name: 'ADVERSE SELECTION', line: 'ask why you\u2019re being shown the deal.', sub: 'sometimes the sponsor needs to fill an equity gap — you will not always be told', tone: 'down' },
    { n: '03', name: 'COMPRESSED DILIGENCE', line: 'months to evaluate a manager. weeks to evaluate a company.', sub: 'a fundamentally different skill', tone: 'down' },
    { n: '04', name: 'FOLLOW-ON OBLIGATIONS', line: 'deals need rescue capital.', sub: 'no second check → your first check gets diluted — or worse', tone: 'down' },
  ];
  headline(g, 'THE TRAPDOOR', W * 0.5, H * 0.12, 52);
  // U2 (review B5/B6): THE WARNER — beside the trapdoors, palm on the right
  // column's top card (contact verb), facing the four ways down.
  {
    const hA = arrive(t, 1800);
    if (hA > 0.01) {
      ctx.save();
      ctx.globalAlpha = hA;
      hostSmall(g, 1700, 'present', 25, H * 0.66, 1.8, 0, 'aha', 1.4, 1, true, 0.4,
        undefined, undefined, { x: 1438, y: 400, hand: 'palm' }, 'left', true);
      ctx.restore();
    }
  }
  traps.forEach((tr, i) => {
    const row = Math.floor(i / 2), col = i % 2;
    const ap = arrive(t, 500 + i * 500);
    if (ap <= 0) return;
    const isFocus = focus === i + 1 || focus === 3 && i === 2; // focus 3 shows both 3&4
    const tx = W * 0.28 + col * (W * 0.24 + 130);
    const ty = H * 0.24 + row * 240;
    const tn = TONE(tr.tone);
    ctx.save();
    ctx.globalAlpha = ap * (isFocus ? 1 : 0.7);
    // the plate
    const cwid = 430, chg = 200;
    card(ctx, tx - cwid / 2, ty, cwid, chg, { r: 16, tint: rgba(tn.main, isFocus ? 0.12 : 0.05) });
    // the trapdoor numeral
    setFont(ctx, 46, 700, FONT_DISPLAY);
    ctx.fillStyle = isFocus ? tn.vivid ?? tn.main : rgba(PALETTE.cardInkFaint, 0.85);
    ctx.textAlign = 'left';
    ctx.fillText(tr.n, tx - cwid / 2 + 30, ty + 60);
    // the name
    setFont(ctx, 32, 700, FONT_UI);
    ctx.fillStyle = isFocus ? PALETTE.cardInk : PALETTE.cardInk;
    ctx.fillText(tr.name, tx - cwid / 2 + 100, ty + 58);
    // the line
    setFont(ctx, 27, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInkSoft;
    const words = tr.line.split(' ');
    let ln = '';
    let lny = ty + 106;
    for (const wd of words) {
      if (ctx.measureText(ln + wd).width > cwid - 70) {
        ctx.fillText(ln, tx - cwid / 2 + 34, lny);
        ln = wd + ' ';
        lny += 34;
      } else ln += wd + ' ';
    }
    ctx.fillText(ln, tx - cwid / 2 + 34, lny);
    // the sub
    setFont(ctx, 24, 600, FONT_UI);
    ctx.fillStyle = isFocus ? tn.vivid ?? tn.main : PALETTE.cardInkFaint;
    ctx.fillText(tr.sub, tx - cwid / 2 + 34, ty + chg - 22);
    registerRect(`trap-${tr.n}`, tx - cwid / 2, ty, cwid, chg);
    ctx.restore();
  });  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 248, 660, 450, 1400, 'right');

}

// ═════════════════════════════════════════════════════════════════════════════
// CHAPTER 6 — PRIVATE MARKETS
// ═════════════════════════════════════════════════════════════════════════════

/** VINTAGE CHART — 2015-17 vs newer vintages. */
export function vintageChartScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'down');
  // U5 (review B3 — the sparse room): the vintage bars draw on the LEDGER LEAF
  deskPlate(ctx, 420, H * 0.26, 1080, H * 0.46, { rules: 3 });
  headline(g, String(g.s.title), W * 0.5, H * 0.14, 50);
  const bars = g.s.bars as { label: string; value: number; tag?: string; tone: string }[];
  // U2 (review B5/B6): THE STRATEGIST — left of the vintages, palm on the
  // first bar's edge (contact verb), reading the vintage sweep.
  {
    const hA = arrive(t, 1600);
    if (hA > 0.01) {
      ctx.save();
      ctx.globalAlpha = hA;
      hostSmall(g, 330, 'present', 27, H * 0.70, 1.8, 0, 'aha', 1.4, 1, true, 0.4,
        undefined, undefined, { x: 642, y: 560, hand: 'palm' }, 'right', true);
      ctx.restore();
    }
  }
  const maxV = 20;
  const bh0 = H * 0.40;
  const byBase = H * 0.66;
  bars.forEach((b, i) => {
    const ap = arrive(t, 500 + i * 800);
    if (ap <= 0) return;
    const growP = clamp01((t - 500 - i * 800) / 900);
    const tn = TONE(b.tone);
    const bx = W * 0.34 + i * W * 0.26;
    const bh = bh0 * (b.value / maxV) * growP;
    const bw = 260;
    ctx.save();
    ctx.globalAlpha = ap;
    ctx.fillStyle = rgba(PALETTE.track, 0.55);
    roundRect(ctx, bx - bw / 2, byBase - bh0, bw, bh0, 14);
    ctx.fill();
    const barG = ctx.createLinearGradient(0, byBase - bh, 0, byBase);
    barG.addColorStop(0, tn.vivid ?? tn.main);
    barG.addColorStop(1, tn.main);
    ctx.fillStyle = barG;
    roundRect(ctx, bx - bw / 2, byBase - Math.max(bh, 20), bw, Math.max(bh, 20), 14);
    ctx.fill();
    setFont(ctx, 84, 700, FONT_DISPLAY);
    ctx.fillStyle = tn.vivid ?? tn.main;
    ctx.textAlign = 'center';
    ctx.fillText(`${b.value}%`, bx, byBase - Math.max(bh, 20) - 22);
    setFont(ctx, 32, 600, FONT_UI);
    ctx.fillStyle = PALETTE.ink;
    ctx.fillText(b.label, bx, byBase + 54);
    if (b.tag) {
      ctx.font = '700 26px ' + FONT_UI.replace(/"/g, '');
      ctx.fillStyle = PALETTE.goldInk;
      ctx.fillText(b.tag, bx, byBase + 92);
    }
    registerRect(`vint-${i}`, bx - bw / 2, byBase - bh0, bw, bh0 + 100);
    ctx.restore();
  });
  if (g.s.footnote) {
    const fA = arrive(t, 2600);
    if (fA > 0.01) {
      ctx.save();
      ctx.globalAlpha = fA;
      setFont(ctx, 32, 700, FONT_UI);
      ctx.fillStyle = PALETTE.goldDisplay;
      ctx.textAlign = 'center';
      ctx.fillText(String(g.s.footnote).toUpperCase(), W / 2, 726);
      ctx.restore();
    }
  }
  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 250, 690, 440, 1500, 'right');
  sourceTag(g, String(g.s.source));
}

/**
 * LOCKUP VISUAL — 16,000 companies locked behind a vault door; the
 * calendar bars grow past 4 years.
 */
export function lockupVisualScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'down', false);
  // U5 (review B3 — the sparse room): the lockup year-band rides the LEDGER LEAF
  deskPlate(ctx, 240, H * 0.16, 1440, H * 0.60, { rules: 5 });
  headline(g, String(g.s.title), W * 0.5, H * 0.12, 52);
  // THE VAULT WALL — rows of small company blocks, 52% of them turning
  // copper (held >4 yrs)
  const colsN = 32, rowsN = 9;
  const bw = 34, bh = 22, gap = 8;
  const wallW = colsN * (bw + gap) - gap;
  const x0 = W / 2 - wallW / 2;
  const y0 = H * 0.22;
  const litP = clamp01((t - 900) / 1400);
  for (let r = 0; r < rowsN; r++) {
    for (let c = 0; c < colsN; c++) {
      const idx = r * colsN + c;
      const ap = arrive(t, idx * 6);
      if (ap <= 0) continue;
      const bx = x0 + c * (bw + gap);
      const by = y0 + r * (bh + gap);
      // 52% of blocks are locked (deterministic pattern)
      const isLocked = (idx * 7 + Math.floor(idx / colsN) * 3) % 100 < 52;
      const lockedNow = isLocked && idx / (rowsN * colsN) < litP;
      ctx.fillStyle = lockedNow
        ? rgba(PALETTE.down, 0.75)
        : rgba(PALETTE.up, 0.30);
      ctx.fillRect(bx, by, bw, bh);
      if (lockedNow) {
        ctx.strokeStyle = rgba(PALETTE.downVivid, 0.5);
        ctx.lineWidth = 1;
        ctx.strokeRect(bx, by, bw, bh);
      }
    }
  }
  // the legend
  const lgA = arrive(t, 2400);
  if (lgA > 0.01) {
    ctx.save();
    ctx.globalAlpha = lgA;
    const lx = W / 2, ly = y0 + rowsN * (bh + gap) + 26;
    ctx.fillStyle = rgba(PALETTE.down, 0.75);
    ctx.fillRect(lx - 320, ly - 14, 26, 18);
    setFont(ctx, 26, 600, FONT_UI);
    ctx.fillStyle = PALETTE.inkSoft;
    ctx.textAlign = 'left';
    ctx.fillText('held >4 years', lx - 284, ly);
    ctx.fillStyle = rgba(PALETTE.up, 0.30);
    ctx.fillRect(lx + 60, ly - 14, 26, 18);
    ctx.fillStyle = PALETTE.inkSoft;
    ctx.fillText('held ≤4 years', lx + 96, ly);
    ctx.restore();
  }
  // the two stat plates — right rail
  const stat = g.s.stat as { big: string; label: string; tone: string };
  const stat2 = g.s.stat2 as { big: string; label: string; tone: string };
  [stat, stat2].forEach((st, i) => {
    const ap = arrive(t, 1200 + i * 900);
    if (ap <= 0) return;
    const tn = TONE(st.tone);
    ctx.save();
    ctx.globalAlpha = ap;
    const sp = springTo(0, 1, clamp01((t - 1200 - i * 900) / 560), 170, 20);
    const sx = W * 0.16 + i * W * 0.68;
    const sy = H * 0.66;
    ctx.translate(sx, sy);
    ctx.scale(0.92 + sp * 0.08, 0.92 + sp * 0.08);
    ctx.translate(-sx, -sy);
    setFont(ctx, 92, 700, FONT_DISPLAY);
    ctx.fillStyle = tn.vivid ?? tn.main;
    ctx.textAlign = 'center';
    ctx.fillText(st.big, sx, sy);
    setFont(ctx, 28, 600, FONT_UI);
    ctx.fillStyle = PALETTE.inkSoft;
    ctx.fillText(st.label, sx, sy + 48);
    registerText(`lock-stat-${i}`, sx - 240, sy - 90, 480, 150);
    ctx.restore();
  });
  // the McKinsey quote
  const qA = arrive(t, 3200);
  if (qA > 0.01) {
    ctx.save();
    ctx.globalAlpha = qA;
    setFont(ctx, 34, 600, FONT_DISPLAY);
    ctx.fillStyle = PALETTE.goldInk;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.quote), W / 2, 758);
    ctx.restore();
  }  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 250, 740, 430, 1300, 'right');

}

/** RECOVERY STATS — the 2025 recovery trio. */
export function recoveryStatsScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'up');
  headline(g, String(g.s.title), W * 0.5, H * 0.14, 52);
  const stats = g.s.stats as { big: string; label: string; tone: string }[];
  stats.forEach((st, i) => {
    const ap = arrive(t, 500 + i * 650);
    if (ap <= 0) return;
    const sp = springTo(0, 1, clamp01((t - 500 - i * 650) / 600), 170, 20);
    const tn = TONE(st.tone);
    const sx = W * 0.26 + i * W * 0.24;
    const sy = H * 0.40;
    ctx.save();
    ctx.globalAlpha = ap;
    ctx.translate(sx, sy);
    ctx.scale(0.9 + sp * 0.1, 0.9 + sp * 0.1);
    ctx.translate(-sx, -sy);
    card(ctx, sx - 200, sy - 90, 400, 240, { r: 18, tint: rgba(tn.main, 0.08) });
    setFont(ctx, 96, 700, FONT_DISPLAY);
    ctx.fillStyle = tn.vivid ?? tn.main;
    ctx.textAlign = 'center';
    ctx.fillText(st.big, sx, sy + 10);
    setFont(ctx, 28, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInkSoft;
    ctx.fillText(st.label, sx, sy + 66);
    registerRect(`recov-${i}`, sx - 200, sy - 90, 400, 240);
    ctx.restore();
  });
  const kA = arrive(t, 2800);
  if (kA > 0.01) {
    ctx.save();
    ctx.globalAlpha = kA;
    setFont(ctx, 34, 700, FONT_UI);
    ctx.fillStyle = PALETTE.goldDisplay; // U1 audit: WALL kicker — display gold restored
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.kicker), W / 2, H * 0.78);
    ctx.restore();
  }
  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 1668, 1240, 470, 1400, 'left');
  sourceTag(g, String(g.s.source));
}

/** BALANCED SCALE — the two-sided close of ch6. */
export function balancedScaleScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'neutral');
  const cols = [
    { x: W * 0.28, title: String(g.s.leftTitle), items: g.s.leftItems as string[], tone: 'up' as const },
    { x: W * 0.72, title: String(g.s.rightTitle), items: g.s.rightItems as string[], tone: 'down' as const },
  ];
  cols.forEach((c, ci) => {
    const ap = arrive(t, 400 + ci * 600);
    if (ap <= 0) return;
    ctx.save();
    ctx.globalAlpha = ap;
    const tn = TONE(c.tone);
    const cw = 560, ch = 120 + c.items.length * 72;
    card(ctx, c.x - cw / 2, H * 0.24, cw, ch, { r: 18, tint: rgba(tn.main, 0.06) });
    setFont(ctx, 34, 700, FONT_UI);
    ctx.fillStyle = tn.main;
    ctx.textAlign = 'center';
    ctx.fillText(c.title, c.x, H * 0.24 + 70);
    c.items.forEach((it, i) => {
      const ip = arrive(t, 1000 + ci * 600 + i * 380);
      if (ip <= 0) return;
      ctx.globalAlpha = ap * ip;
      setFont(ctx, 36, 600, FONT_UI);
      ctx.fillStyle = PALETTE.cardInk;
      ctx.fillText(it, c.x, H * 0.24 + 150 + i * 72);
    });
    registerRect(`bscale-${ci}`, c.x - cw / 2, H * 0.24, cw, ch);
    ctx.restore();
  });
  // the balance seal between
  const bA = arrive(t, 2400);
  if (bA > 0.01) {
    ctx.save();
    ctx.globalAlpha = bA;
    drawSeal3D(ctx, W / 2, H * 0.42, 60, 1, t, false);
    setFont(ctx, 30, 700, FONT_UI);
    ctx.fillStyle = PALETTE.goldDisplay; // U1 audit: WALL seal line — display gold restored
    ctx.textAlign = 'center';
    ctx.fillText('THE BALANCED READ', W / 2, H * 0.58);
    setFont(ctx, 28, 600, FONT_UI);
    ctx.fillStyle = PALETTE.inkSoft; // U1 audit: WALL sub — flip reverted
    ctx.fillText('a legitimate pillar — held to a higher bar', W / 2, H * 0.63);
    ctx.restore();
  }  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 1668, 1260, 470, 1400, 'left');

}

// ═════════════════════════════════════════════════════════════════════════════
// CHAPTER 7 — GOVERNANCE
// ═════════════════════════════════════════════════════════════════════════════

/** GOVERNANCE POST-MORTEM — the Archegos failure audit. */
export function governancePostmortemScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'down');
  headline(g, String(g.s.title), W * 0.5, H * 0.13, 52);
  const failures = g.s.failures as { n: string; text: string }[];
  // U4 (review B7 — the ghost push): the exhibit plate narrows (1160 -> 1000)
  // and the EXAMINER enters on the right — the reaction window at the beat's
  // 0.7 now pushes toward a host who is actually in frame, reading the
  // failures. He arrives at t=2000, settled before the push, facing the
  // exhibit (look left), riding the beat's own talk envelope.
  const cw = 1000, ch = 130 + failures.length * 86;
  card(ctx, W / 2 - cw / 2, H * 0.22, cw, ch, { r: 18 });
  // THE EXAMINER — the host in the room with the post-mortem
  if (t > 2000) {
    const ep = clamp01((t - 2000) / 620);
    drawStickmanV2(ctx, W * 0.868 - (1 - easeOutCubic(ep)) * 60, H * 0.72, 1.7, t, {
      pose: Stickman.poseAt(t, { gesture: 'present', speaking: g.speaking, seed: 11 }),
      alpha: ep,
      look: -0.8,
    }, 11);
  }
  // the exhibit stamp
  const stA = arrive(t, 200);
  if (stA > 0.01) {
    ctx.save();
    ctx.globalAlpha = stA;
    ctx.translate(W / 2 + cw / 2 - 130, H * 0.22 + 80);
    ctx.rotate(-0.12);
    ctx.strokeStyle = rgba(PALETTE.down, 0.85);
    ctx.lineWidth = 3;
    ctx.strokeRect(-110, -34, 220, 68);
    setFont(ctx, 34, 700, FONT_UI);
    ctx.fillStyle = rgba(PALETTE.downVivid, 0.95);
    ctx.textAlign = 'center';
    ctx.fillText('EXHIBIT A', 0, 12);
    ctx.restore();
  }
  failures.forEach((f, i) => {
    const ap = arrive(t, 700 + i * 640);
    if (ap <= 0) return;
    const fy = H * 0.22 + 110 + i * 86;
    ctx.save();
    ctx.globalAlpha = ap;
    // the X mark — copper cross
    const mx = W / 2 - cw / 2 + 90;
    ctx.strokeStyle = PALETTE.downVivid;
    ctx.lineWidth = 6;
    ctx.lineCap = 'round';
    const xp = clamp01((t - 700 - i * 640 - 160) / 240);
    if (xp > 0) {
      ctx.beginPath();
      ctx.moveTo(mx - 14, fy - 16);
      ctx.lineTo(mx - 14 + 28 * Math.min(1, xp * 2), fy - 16 + 32 * Math.min(1, xp * 2));
      ctx.stroke();
      if (xp > 0.5) {
        ctx.beginPath();
        ctx.moveTo(mx + 14, fy - 16);
        ctx.lineTo(mx + 14 - 28 * ((xp - 0.5) * 2), fy - 16 + 32 * ((xp - 0.5) * 2));
        ctx.stroke();
      }
    }
    // the failure text
    setFont(ctx, 38, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInk;
    ctx.textAlign = 'left';
    ctx.fillText(f.text, mx + 60, fy + 10);
    registerText(`pm-${f.n}`, mx + 50, fy - 26, cw - 220, 52);
    ctx.restore();
  });
  // the verdict strip
  const vA = arrive(t, 2800);
  if (vA > 0.01) {
    ctx.save();
    ctx.globalAlpha = vA;
    const vw = 1100;
    ctx.fillStyle = rgba(PALETTE.downSoft, 0.9);
    roundRect(ctx, W / 2 - vw / 2, H * 0.66, vw, 78, 12);
    ctx.fill();
    ctx.strokeStyle = rgba(PALETTE.down, 0.7);
    ctx.lineWidth = 2.5;
    roundRect(ctx, W / 2 - vw / 2, H * 0.66, vw, 78, 12);
    ctx.stroke();
    setFont(ctx, 34, 700, FONT_UI);
    ctx.fillStyle = PALETTE.downVivid;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.verdict), W / 2, H * 0.66 + 50);
    registerRect('pm-verdict', W / 2 - vw / 2, H * 0.66, vw, 78);
    ctx.restore();
  }
  const kA = arrive(t, 3400);
  if (kA > 0.01) {
    ctx.save();
    ctx.globalAlpha = kA;
    setFont(ctx, 30, 600, FONT_UI);
    ctx.fillStyle = PALETTE.inkFaint; // U1 audit: WALL kicker — flip reverted
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.kicker), W / 2, 726);
    ctx.restore();
  }  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 1665, 1330, 480, 1300, 'left');

}

/** SUCCESSION GAP — the two survey stats. */
export function successionGapScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'gold');
  headline(g, String(g.s.title), W * 0.5, H * 0.14, 52);
  const stats = g.s.stats as { big: string; label: string; tone: string }[];
  stats.forEach((st, i) => {
    const ap = arrive(t, 500 + i * 800);
    if (ap <= 0) return;
    const sp = springTo(0, 1, clamp01((t - 500 - i * 800) / 600), 170, 20);
    const tn = TONE(st.tone);
    const sx = W * 0.30 + i * W * 0.40;
    const sy = H * 0.40;
    ctx.save();
    ctx.globalAlpha = ap;
    ctx.translate(sx, sy);
    ctx.scale(0.9 + sp * 0.1, 0.9 + sp * 0.1);
    ctx.translate(-sx, -sy);
    card(ctx, sx - 230, sy - 110, 460, 260, { r: 18, tint: rgba(tn.main, 0.08) });
    setFont(ctx, 110, 700, FONT_DISPLAY);
    ctx.fillStyle = tn.vivid ?? tn.main;
    ctx.textAlign = 'center';
    ctx.fillText(st.big, sx, sy);
    setFont(ctx, 28, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInkSoft;
    const words = st.label.split(' ');
    let ln = '';
    let lny = sy + 56;
    for (const wd of words) {
      if (ctx.measureText(ln + wd).width > 420) {
        ctx.fillText(ln, sx, lny);
        ln = wd + ' ';
        lny += 36;
      } else ln += wd + ' ';
    }
    ctx.fillText(ln, sx, lny);
    registerRect(`succ-${i}`, sx - 230, sy - 110, 460, 260);
    ctx.restore();
  });
  const kA = arrive(t, 2400);
  if (kA > 0.01) {
    ctx.save();
    ctx.globalAlpha = kA;
    setFont(ctx, 36, 700, FONT_UI);
    ctx.fillStyle = PALETTE.goldDisplay; // U1 audit: WALL kicker — display gold restored
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.kicker), W / 2, H * 0.74);
    ctx.restore();
  }
  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 250, 730, 440, 1300, 'right');
  sourceTag(g, String(g.s.source));
}

/**
 * MYTH STRIKE — the 70%/90% statistic, literally struck through and
 * cross-examined. One of the film's two "myth" moments.
 */
export function mythStrikeScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'neutral', false);
  // THE MYTH — huge serif, struck through in copper
  const mythA = clamp01(t / 500);
  const strikeP = clamp01((t - 1100) / 500);
  ctx.save();
  ctx.globalAlpha = mythA;
  setFont(ctx, 96, 700, FONT_DISPLAY);
  ctx.textAlign = 'center';
  ctx.fillStyle = rgba(PALETTE.inkFaint, 0.9);
  ctx.fillText('\u201c' + String(g.s.myth) + '\u201d', W / 2, H * 0.24);
  const mw = ctx.measureText('\u201c' + String(g.s.myth) + '\u201d').width;
  registerText('myth-line', W / 2 - mw / 2, H * 0.24 - 80, mw, 110);
  // the strike
  if (strikeP > 0) {
    ctx.strokeStyle = PALETTE.downVivid;
    ctx.lineWidth = 12;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(W / 2 - mw / 2 - 30, H * 0.24 - 60);
    ctx.lineTo(W / 2 - mw / 2 - 30 + (mw + 60) * strikeP, H * 0.24 - 52);
    ctx.stroke();
  }
  ctx.restore();
  // the origin
  const oA = arrive(t, 400);
  if (oA > 0.01) {
    ctx.save();
    ctx.globalAlpha = oA;
    setFont(ctx, 30, 600, FONT_UI);
    ctx.fillStyle = PALETTE.inkFaint;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.origin), W / 2, H * 0.31);
    ctx.restore();
  }
  // THE CROSS-EXAMINATION — the strikes land as evidence rows
  const strikes = g.s.strikes as string[];
  const cw = 1150;
  card(ctx, W / 2 - cw / 2, H * 0.38, cw, 70 + strikes.length * 76, { r: 18 });
  setFont(ctx, 30, 700, FONT_UI);
  ctx.fillStyle = PALETTE.goldDeep;
  ctx.textAlign = 'center';
  ctx.fillText('THE CROSS-EXAMINATION', W / 2, H * 0.38 + 52);
  strikes.forEach((s, i) => {
    const ap = arrive(t, 1700 + i * 700);
    if (ap <= 0) return;
    const sy = H * 0.38 + 110 + i * 76;
    ctx.save();
    ctx.globalAlpha = ap;
    // the bullet — a small brass seal
    ctx.strokeStyle = rgba(PALETTE.goldDeep, 0.9);
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.arc(W / 2 - cw / 2 + 80, sy, 12, 0, Math.PI * 2);
    ctx.stroke();
    setFont(ctx, 34, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInk;
    ctx.textAlign = 'left';
    ctx.fillText(s, W / 2 - cw / 2 + 120, sy + 12);
    registerText(`strike-${i}`, W / 2 - cw / 2 + 110, sy - 24, cw - 200, 50);
    ctx.restore();
  });
  // the verdict
  const vA = arrive(t, 4100);
  if (vA > 0.01) {
    ctx.save();
    ctx.globalAlpha = vA;
    setFont(ctx, 40, 700, FONT_UI);
    ctx.fillStyle = PALETTE.downVivid;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.verdict).toUpperCase(), W / 2, 738);
    ctx.restore();
  }
}

/** PILLAR TRIO — People / Authority / Process. */
export function pillarTrioScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'gold');
  const focus = Number(g.s.focus ?? 0);
  const pillars = [
    { n: '01', name: 'PEOPLE', inst: 'an investment committee', body: 'you + your spouse + one independent advisor — decisions as a body, not a mood', tone: 'up' },
    { n: '02', name: 'AUTHORITY', inst: 'a written charter', body: 'one page. what the committee approves alone · what needs family consent · what\u2019s off-limits', tone: 'gold' },
    { n: '03', name: 'PROCESS', inst: 'a fixed cadence', body: 'quarterly meetings · written minutes · every decision documented with its rationale', tone: 'up' },
  ];
  headline(g, 'THE THREE PILLARS — THEY SCALE DOWN', W * 0.5, H * 0.13, 46);
  pillars.forEach((p, i) => {
    const ap = arrive(t, 400 + i * 500);
    if (ap <= 0) return;
    const isFocus = focus === i + 1;
    const tn = TONE(p.tone);
    const px = W * 0.22 + i * (W * 0.28);
    const pw = isFocus ? 460 : 380;
    const ph = isFocus ? 400 : 330;
    const py = H * 0.24;
    ctx.save();
    ctx.globalAlpha = ap * (isFocus ? 1 : 0.72);
    const sp = springTo(0, 1, clamp01((t - 400 - i * 500) / 560), 170, 20);
    ctx.translate(px, py + ph / 2);
    ctx.scale(0.92 + sp * 0.08, 0.92 + sp * 0.08);
    ctx.translate(-px, -(py + ph / 2));
    if (isFocus) glowBlob(ctx, px, py + ph / 2, 300, tn.main, 0.13);
    // THE PILLAR — a true column: capital, shaft, base
    // the capital
    ctx.fillStyle = rgba(tn.main, isFocus ? 0.85 : 0.4);
    roundRect(ctx, px - pw / 2, py, pw, 26, 8);
    ctx.fill();
    // the shaft — the plate
    card(ctx, px - pw / 2 + 14, py + 26, pw - 28, ph - 66, { r: 10, tint: isFocus ? rgba(tn.main, 0.08) : undefined });
    // the base
    ctx.fillStyle = rgba(tn.main, isFocus ? 0.85 : 0.4);
    roundRect(ctx, px - pw / 2, py + ph - 40, pw, 26, 8);
    ctx.fill();
    // the number
    setFont(ctx, 42, 700, FONT_DISPLAY);
    ctx.fillStyle = isFocus ? tn.main : rgba(PALETTE.cardInkFaint, 0.85);
    ctx.textAlign = 'center';
    ctx.fillText(p.n, px, py + 84);
    // the name
    setFont(ctx, isFocus ? 44 : 36, 700, FONT_UI);
    ctx.fillStyle = isFocus ? PALETTE.cardInk : PALETTE.cardInkSoft;
    ctx.fillText(p.name, px, py + 136);
    // the instrument
    setFont(ctx, isFocus ? 32 : 26, 600, FONT_UI);
    ctx.fillStyle = isFocus ? PALETTE.goldDeep : PALETTE.cardInkFaint;
    ctx.fillText(p.inst, px, py + 178);
    // the body (focused only)
    if (isFocus) {
      setFont(ctx, 28, 600, FONT_UI);
      ctx.fillStyle = PALETTE.cardInkSoft;
      const words = p.body.split(' ');
      let ln = '';
      let lny = py + 232;
      for (const wd of words) {
        if (ctx.measureText(ln + wd).width > pw - 80) {
          ctx.fillText(ln, px, lny);
          ln = wd + ' ';
          lny += 38;
        } else ln += wd + ' ';
      }
      ctx.fillText(ln, px, lny);
    }
    registerRect(`pillar-${p.n}`, px - pw / 2, py, pw, ph);
    ctx.restore();
  });
  // the charter note for pillar 2
  if (focus === 2) {
    const cA = arrive(t, 1500);
    if (cA > 0.01) {
      ctx.save();
      ctx.globalAlpha = cA;
      setFont(ctx, 30, 700, FONT_UI);
      ctx.fillStyle = PALETTE.downVivid;
      ctx.textAlign = 'center';
      ctx.fillText('your charter is the document that can stop you', W / 2, 726);
      ctx.restore();
    }
  }  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 250, 740, 460, 1300, 'right');

}

/** GOVERNANCE CARD — "that's it" — the compressed summary. */
export function governanceCardScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'gold', false);
  // U5 (review B3 — the sparse room): the charter items land on the LEDGER LEAF
  deskPlate(ctx, 360, H * 0.30, 1200, H * 0.44, { rules: 4 });
  headline(g, String(g.s.title), W * 0.5, H * 0.20, 84);
  const items = g.s.items as string[];
  items.forEach((it, i) => {
    const ap = arrive(t, 500 + i * 500);
    if (ap <= 0) return;
    ctx.save();
    ctx.globalAlpha = ap;
    // the one-line item — centered, with a brass check-seal
    const iy = H * 0.36 + i * 96;
    ctx.strokeStyle = rgba(PALETTE.gold, 0.9);
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.arc(W / 2 - 380, iy, 22, 0, Math.PI * 2);
    ctx.stroke();
    ctx.strokeStyle = PALETTE.upVivid;
    ctx.lineWidth = 4;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(W / 2 - 390, iy + 2);
    ctx.lineTo(W / 2 - 382, iy + 11);
    ctx.lineTo(W / 2 - 366, iy - 10);
    ctx.stroke();
    setFont(ctx, 42, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInk; // U5: ink-on-paper on the ledger leaf
    ctx.textAlign = 'center';
    ctx.fillText(it, W / 2 + 40, iy + 14);
    registerText(`govcard-${i}`, W / 2 - 350, iy - 30, 750, 56);
    ctx.restore();
  });
  const kA = arrive(t, 2300);
  if (kA > 0.01) {
    ctx.save();
    ctx.globalAlpha = kA;
    setFont(ctx, 34, 700, FONT_UI);
    ctx.fillStyle = PALETTE.goldDisplay;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.kicker), W / 2, H * 0.78);
    ctx.restore();
  }  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 1665, 1300, 470, 1400, 'left');

}

// ═════════════════════════════════════════════════════════════════════════════
// THE CLOSE
// ═════════════════════════════════════════════════════════════════════════════

/** ENOUGH ANSWER — the threshold verdict rows. */
export function enoughAnswerScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'gold');
  headline(g, 'WHAT IS \u201cENOUGH\u201d?', W * 0.5, H * 0.13, 56);
  const rows = g.s.rows as { range: string; verdict: string; tone: string }[];
  const cw = 1180, rh = 96;
  const y0 = H * 0.22;
  card(ctx, W / 2 - cw / 2, y0, cw, rows.length * rh + 40, { r: 20 });
  rows.forEach((r, i) => {
    const ap = arrive(t, 500 + i * 700);
    if (ap <= 0) return;
    const ry = y0 + 26 + i * rh;
    const tn = TONE(r.tone);
    ctx.save();
    ctx.globalAlpha = ap;
    if (i < rows.length - 1) {
      ctx.strokeStyle = rgba(PALETTE.grid, 0.5);
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(W / 2 - cw / 2 + 40, ry + rh - 12);
      ctx.lineTo(W / 2 + cw / 2 - 40, ry + rh - 12);
      ctx.stroke();
    }
    setFont(ctx, 44, 700, FONT_DISPLAY);
    ctx.fillStyle = PALETTE.cardInk;
    ctx.textAlign = 'left';
    ctx.fillText(r.range, W / 2 - cw / 2 + 60, ry + rh / 2 + 8);
    setFont(ctx, 34, 600, FONT_UI);
    ctx.fillStyle = tn.vivid ?? tn.main;
    ctx.textAlign = 'right';
    ctx.fillText(r.verdict, W / 2 + cw / 2 - 60, ry + rh / 2 + 8);
    registerRect(`enough-${i}`, W / 2 - cw / 2 + 20, ry, cw - 40, rh - 10);
    ctx.restore();
  });
  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 250, 720, 450, 1300, 'right');
  sourceTag(g, String(g.s.source));
}

/** COMPLEXITY REFRAME — the reframe statement. */
export function complexityReframeScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'neutral', false);
  // U5 (review B3 — the sparse room): the exhibit row rides the LEDGER DESK
  deskPlate(ctx, 300, H * 0.56, 1320, H * 0.30, { rules: 2 });
  // NET WORTH — struck through
  const nwA = clamp01(t / 400);
  ctx.save();
  ctx.globalAlpha = nwA * 0.85;
  setFont(ctx, 60, 600, FONT_UI);
  ctx.fillStyle = rgba(PALETTE.inkFaint, 0.85);
  ctx.textAlign = 'center';
  ctx.fillText(String(g.s.vs).toUpperCase(), W / 2, H * 0.26);
  const nwW = ctx.measureText(String(g.s.vs).toUpperCase()).width;
  ctx.strokeStyle = rgba(PALETTE.down, 0.8);
  ctx.lineWidth = 6;
  const sp = clamp01((t - 900) / 400);
  ctx.beginPath();
  ctx.moveTo(W / 2 - nwW / 2 - 20, H * 0.26 - 20);
  ctx.lineTo(W / 2 - nwW / 2 - 20 + (nwW + 40) * sp, H * 0.26 - 16);
  ctx.stroke();
  ctx.restore();
  // COMPLEXITY — the serif hero
  const cA = arrive(t, 1300);
  if (cA > 0.01) {
    const spc = springTo(0, 1, clamp01((t - 1300) / 700), 170, 20);
    ctx.save();
    ctx.globalAlpha = cA;
    ctx.translate(W / 2, H * 0.44);
    ctx.scale(0.9 + spc * 0.1, 0.9 + spc * 0.1);
    ctx.translate(-W / 2, -H * 0.44);
    setFont(ctx, 110, 700, FONT_DISPLAY);
    ctx.fillStyle = PALETTE.goldDisplay;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.big), W / 2, H * 0.44);
    registerText('cx-big', W / 2 - 500, H * 0.44 - 100, 1000, 120);
    setFont(ctx, 32, 600, FONT_UI);
    ctx.fillStyle = PALETTE.inkSoft;
    ctx.fillText(String(g.s.sub), W / 2, H * 0.50);
    ctx.restore();
  }
  // the example
  const eA = arrive(t, 2400);
  if (eA > 0.01) {
    ctx.save();
    ctx.globalAlpha = eA;
    const ew = 1180;
    ctx.fillStyle = rgba(PALETTE.chipBg, 0.85);
    roundRect(ctx, W / 2 - ew / 2, H * 0.60, ew, 84, 14);
    ctx.fill();
    ctx.strokeStyle = rgba(PALETTE.gold, 0.5);
    ctx.lineWidth = 2;
    roundRect(ctx, W / 2 - ew / 2, H * 0.60, ew, 84, 14);
    ctx.stroke();
    setFont(ctx, 32, 600, FONT_UI);
    ctx.fillStyle = PALETTE.ink;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.example), W / 2, H * 0.60 + 52);
    registerRect('cx-example', W / 2 - ew / 2, H * 0.60, ew, 84);
    ctx.restore();
  }  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 1665, 1290, 460, 1300, 'left');

}

/**
 * PLAYBOOK LADDER — the close's compressed playbook: the four-tier ladder
 * on the left + the charter/committee/cadence line. THE SECOND SCREENSHOT
 * MOMENT (holds).
 */
export function playbookLadderScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'gold', false);
  headline(g, 'THE PLAYBOOK, COMPRESSED', W * 0.5, H * 0.12, 54);
  // the ladder (left)
  drawLadder3D(ctx, W * 0.22, H * 0.50, H * 0.26, clamp01(t / 800), t, 'emerald');
  // the four rows (right)
  const rows = [
    { range: 'below $15M', text: 'coordinate your advisors yourself · pay for consolidation', tone: 'up' },
    { range: '$15M–$50M', text: 'hire the quarterback — the virtual family office', tone: 'up' },
    { range: '$50M–$100M', text: 'the lean office — priced against a multi-family office', tone: 'gold' },
    { range: 'above $100M', text: 'the real single-family conversation', tone: 'gold' },
  ];
  const cw = 1020, rh = 88;
  const x0 = W * 0.40;
  // SAFE MARGIN: 4 rows × 88 = 352 from 0.22H (238) ends at 590 — clear.
  const y0 = H * 0.22;
  rows.forEach((r, i) => {
    const ap = arrive(t, 500 + i * 550);
    if (ap <= 0) return;
    const tn = TONE(r.tone);
    const ry = y0 + i * rh;
    ctx.save();
    ctx.globalAlpha = ap;
    // the rung connector from the ladder
    ctx.strokeStyle = rgba(PALETTE.gold, 0.4);
    ctx.lineWidth = 2;
    ctx.setLineDash([6, 8]);
    ctx.beginPath();
    ctx.moveTo(W * 0.30, ry + rh / 2);
    ctx.lineTo(x0, ry + rh / 2);
    ctx.stroke();
    ctx.setLineDash([]);
    // the row
    ctx.fillStyle = rgba(PALETTE.chipBg, 0.75);
    roundRect(ctx, x0, ry, cw, rh - 12, 12);
    ctx.fill();
    ctx.strokeStyle = rgba(tn.main, 0.55);
    ctx.lineWidth = 2;
    roundRect(ctx, x0, ry, cw, rh - 12, 12);
    ctx.stroke();
    setFont(ctx, 34, 700, FONT_UI);
    ctx.fillStyle = PALETTE.inkDeep;
    ctx.textAlign = 'left';
    ctx.fillText(r.range, x0 + 30, ry + rh / 2 + 4);
    // measure the range's real width, then start the text 40px past it
    const rangeW = ctx.measureText(r.range).width;
    setFont(ctx, 27, 600, FONT_UI);
    ctx.fillStyle = PALETTE.inkSoft;
    ctx.textAlign = 'left';
    const textX = x0 + 30 + rangeW + 44;
    ctx.fillText(r.text, textX, ry + rh / 2 + 4);
    // shrink-to-fit: if the pair overflows the row, compress the text size
    if (textX + ctx.measureText(r.text).width > x0 + cw - 24) {
      let fs = 27;
      while (textX + ctx.measureText(r.text).width > x0 + cw - 24 && fs > 20) {
        fs -= 1;
        setFont(ctx, fs, 600, FONT_UI);
      }
      ctx.fillText(r.text, textX, ry + rh / 2 + 4);
    }
    registerRect(`pb-${i}`, x0, ry, cw, rh - 12);
    ctx.restore();
  });
  // the charter line — at EVERY tier
  const cA = arrive(t, 3000);
  if (cA > 0.01) {
    ctx.save();
    ctx.globalAlpha = cA;
    const lw2 = 1240;
    const ly = Math.min(H * 0.66, CAPTION_ZONE_TOP - 132);
    ctx.fillStyle = rgba(PALETTE.goldWash, 0.95);
    roundRect(ctx, W / 2 - lw2 / 2, ly, lw2, 92, 14);
    ctx.fill();
    ctx.strokeStyle = rgba(PALETTE.gold, 0.7);
    ctx.lineWidth = 3;
    roundRect(ctx, W / 2 - lw2 / 2, ly, lw2, 92, 14);
    ctx.stroke();
    setFont(ctx, 36, 700, FONT_UI);
    ctx.fillStyle = PALETTE.goldDisplay;
    ctx.textAlign = 'center';
    ctx.fillText('AT EVERY TIER: CHARTER · COMMITTEE · CADENCE', W / 2, ly + 42);
    setFont(ctx, 28, 600, FONT_UI);
    ctx.fillStyle = PALETTE.inkSoft;
    ctx.fillText('the structure preserves the wealth — the governance preserves the family', W / 2, ly + 76);
    registerRect('pb-charter', W / 2 - lw2 / 2, ly, lw2, 92);
    ctx.restore();
  }
}

/** BOOKEND LINE — Bessemer 1974 vs Archegos 2021. */
export function bookendLineScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'neutral', false);
  // U5 (review B3 — the sparse room): the bookend years sit on the LEDGER LEAF
  deskPlate(ctx, 300, H * 0.30, 1320, H * 0.42, { rules: 3 });
  const left = g.s.left as { year: string; text: string; tone: string };
  const right = g.s.right as { year: string; text: string; tone: string };
  const sides = [
    { d: left, x: W * 0.28 },
    { d: right, x: W * 0.72 },
  ];
  sides.forEach((s, i) => {
    const ap = arrive(t, 300 + i * 800);
    if (ap <= 0) return;
    const tn = TONE(s.d.tone);
    const sp = springTo(0, 1, clamp01((t - 300 - i * 800) / 640), 170, 20);
    ctx.save();
    ctx.globalAlpha = ap;
    ctx.translate(s.x, H * 0.42);
    ctx.scale(0.92 + sp * 0.08, 0.92 + sp * 0.08);
    ctx.translate(-s.x, -H * 0.42);
    setFont(ctx, 120, 700, FONT_DISPLAY);
    ctx.fillStyle = tn.vivid ?? tn.main;
    ctx.textAlign = 'center';
    ctx.fillText(s.d.year, s.x, H * 0.42);
    setFont(ctx, 32, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInk; // U5: ink-on-paper on the ledger leaf
    ctx.fillText(s.d.text, s.x, H * 0.49);
    registerText(`bookend-${i}`, s.x - 260, H * 0.42 - 120, 520, 200);
    ctx.restore();
  });
  // the center line — "the data in between is just the arithmetic"
  const cA = arrive(t, 2000);
  if (cA > 0.01) {
    ctx.save();
    ctx.globalAlpha = cA;
    // the divider
    ctx.strokeStyle = rgba(PALETTE.gold, 0.7);
    ctx.lineWidth = 4;
    ctx.setLineDash([20, 14]);
    ctx.beginPath();
    ctx.moveTo(W / 2, H * 0.28);
    ctx.lineTo(W / 2, H * 0.56);
    ctx.stroke();
    ctx.setLineDash([]);
    drawSeal3D(ctx, W / 2, H * 0.62, 52, 1, t, false);
    setFont(ctx, 34, 600, FONT_DISPLAY);
    ctx.fillStyle = PALETTE.goldInk;
    ctx.textAlign = 'center';
    ctx.fillText('the data in between is just the arithmetic', W / 2, H * 0.74);
    ctx.restore();
  }  // F05/U-03 (report Upgrade 3 — the contact-verb pass): the presenter
  // joins the exhibit, pointing at the beat's key number from a floor
  // gutter. Fade-in arrival (U-4c); hostBody registered for the guard.
  hostAt(g, 250, 760, 450, 1400, 'right');

}

/** AGENDA STACK — the open's three-item agenda. */
export function agendaStackScene(g: SceneCtx): void {
  const { ctx, W, H, t } = g;
  bg(g, 'neutral');
  // U5 (review B3 — the sparse room): the agenda rows land on the LEDGER LEAF
  deskPlate(ctx, 340, H * 0.20, 1240, H * 0.52, { rules: 5 });
  headline(g, String(g.s.title), W * 0.5, H * 0.14, 56);
  const items = g.s.items as { n: string; text: string; tone: string }[];
  items.forEach((it, i) => {
    const ap = arrive(t, 500 + i * 700);
    if (ap <= 0) return;
    const tn = TONE(it.tone);
    const iy = H * 0.26 + i * 140;
    const sp = springTo(0, 1, clamp01((t - 500 - i * 700) / 600), 170, 20);
    ctx.save();
    ctx.globalAlpha = ap;
    ctx.translate(W * 0.5, iy + 52);
    ctx.scale(0.94 + sp * 0.06, 0.94 + sp * 0.06);
    ctx.translate(-W * 0.5, -(iy + 52));
    // the numeral
    setFont(ctx, 76, 700, FONT_DISPLAY);
    ctx.fillStyle = rgba(tn.main, 0.9);
    ctx.textAlign = 'left';
    ctx.fillText(it.n, W * 0.26, iy + 66);
    // the text
    setFont(ctx, 42, 600, FONT_UI);
    ctx.fillStyle = PALETTE.cardInk; // U5: ink-on-paper on the ledger leaf
    ctx.textAlign = 'left';
    ctx.fillText(it.text, W * 0.26 + 150, iy + 60);
    const tw2 = ctx.measureText(it.text).width;
    registerText(`agenda-${it.n}`, W * 0.26 + 140, iy + 24, tw2 + 30, 56);
    // the rule
    ctx.strokeStyle = rgba(tn.main, 0.5);
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(W * 0.26 + 150, iy + 84);
    ctx.lineTo(W * 0.26 + 150 + tw2 * clamp01((t - 800 - i * 700) / 500), iy + 84);
    ctx.stroke();
    ctx.restore();
  });
  const kA = arrive(t, 2900);
  if (kA > 0.01) {
    ctx.save();
    ctx.globalAlpha = kA;
    setFont(ctx, 32, 700, FONT_UI);
    ctx.fillStyle = PALETTE.goldDisplay;
    ctx.textAlign = 'center';
    ctx.fillText(String(g.s.kicker), W / 2, 726);
    ctx.restore();
  }
}
