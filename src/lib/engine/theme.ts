import { settleSquash } from './easing';
/**
 * Design system — "PRIVATE LEDGER": a deep, premium, private-bank look.
 *
 * Where the first film (The K-Shaped Economy) lived on warm ivory paper in
 * slate-teal ink — a morning-briefing lightness — this one lives at NIGHT,
 * in the rooms wealth is actually managed in: deep inked navy walls, aged
 * brass fittings, emerald ledger cloth, ivory type. The viewer should feel
 * they have stepped from a bright analysis desk INTO the bank after hours.
 *
 * Laws of the system:
 *   - The wall is never pure black: a deep navy field with a felt gradient
 *     and a horizon, so every frame reads as a ROOM.
 *   - Light is warm brass from the upper right; every shadow obeys it.
 *   - Data ink is emerald (positive/structural) and burnished copper
 *     (warning/cost); brass is reserved for hero numbers and rules.
 *   - Reading type is ivory on navy — AAA contrast — never grey.
 *   - One texture motif everywhere: the LEDGER — fine ruled lines, wax-red
 *     margin, engraved plates. The film is a private ledger being kept.
 */

// card()/chip()/fitText feed the collision guard when the harness enables it.
import { registerRect, registerFixed, declareHostContact } from './collision';
// The per-family stage world (floor plane, architecture band, desk edge)
// paints inside paintBg so EVERY scene inherits the depth system.
import { drawStageWorld } from './stage';

export interface Palette {
  bgTop: string;
  bgBottom: string;
  bgSoft: string;
  ink: string;
  inkSoft: string;
  inkFaint: string;
  card: string;
  cardBorder: string;
  /** U1 (review B1/B2 — the ivory ledger leaf): the on-card reading ramp. */
  cardInk: string;
  cardInkSoft: string;
  cardInkFaint: string;
  /** the ONE shadow color — deep umber-navy, warm side of the room. */
  shadow: string;
  /** chart grids / dashed hairlines. */
  grid: string;
  /** bar tracks / inactive segments. */
  track: string;
  /** the pie REMAINDER register — a visible deep slate. */
  sage: string;
  /** the chapter-card numeral brass — deepest register of the brass ramp. */
  goldNumeral: string;
  gold: string;
  goldDeep: string;
  /** the DISPLAY brass — hero numbers and large fills. */
  goldDisplay: string;
  /** AA-safe brass for small gold TEXT. */
  goldInk: string;
  goldWash: string;
  up: string;
  upSoft: string;
  down: string;
  downSoft: string;
  /** vivid data-ink ramp — NON-TEXT strokes only. */
  upVivid: string;
  downVivid: string;
  /** display headline ivory — one step brighter than ink for 60px+ lines. */
  inkDeep: string;
  muted: string;
  chipBg: string;
  white: string;
}

export const PALETTE: Palette = {
  // ── THE WALL ── the room's deep field. Midnight navy, never black: the
  // red channel never reaches zero, so the transcode reads "navy wall",
  // not "void". Felt gradient + a warm horizon painted in scenePlate.
  bgTop: '#151E2E',
  bgBottom: '#1C2A3D',
  bgSoft: '#223248',
  // reading ink is IVORY on navy (the ledger's written line)
  ink: '#F3EEE2',
  inkSoft: '#C7CEDB',
  inkFaint: '#8E99AD',
  // U1 (review B1/B2 — THE VALUE PLAN): the card is now PAPER — warm ivory,
  // the ledger leaf itself. The night-bank wall stays navy, but every hero
  // data surface becomes the frame's ONE LARGE LUMINOUS MASS (the 320px
  // feed gate's missing bright plane): dark cards on a dark wall collapsed
  // ~95% of every frame into one dark band with 1.4% bright pixels and
  // failed the project's own feed referee 9/9. On-card text flips to the
  // cardInk ramp below — see the card() notes.
  card: '#F6F1E3',
  cardBorder: '#B4913C',
  /** on-card reading ramp — deep navy ink on the ivory leaf. */
  cardInk: '#26303F',
  cardInkSoft: '#5A6678',
  cardInkFaint: '#8B94A3',
  shadow: '#0B111C',
  grid: '#3A4A61',
  track: '#2E3E54',
  sage: '#5E7490',
  goldNumeral: '#8C6A1F',
  // ── THE BRASS RAMP ── hero numbers, rules, the seal.
  gold: '#C9A227',
  goldDeep: '#8F6E12',
  goldDisplay: '#E9C878',
  goldInk: '#D9B45C',
  goldWash: '#3A3323',
  // ── THE DATA INK ── emerald = structural/positive, copper = cost/warning
  up: '#3FAF8E',
  upSoft: '#16303C',
  down: '#D07043',
  downSoft: '#2E1F2A',
  upVivid: '#52C9A4',
  downVivid: '#DD7840',
  inkDeep: '#FBF7EC',
  muted: '#5A6B82',
  chipBg: '#2A3A52',
  white: '#F7F3E8',
};

/** Minimum type size (design px, 1920×1080 grid). */
export const TYPE_FLOOR = 40;
export const LABEL_FLOOR = 34;

export function typeFloorWarn(site: string, size: number): void {
  if (process.env.NODE_ENV !== 'production' && typeof console !== 'undefined') {
    console.warn(`[theme] TYPE_FLOOR clamp at ${site}: text wanted <${size}px>`);
  }
}

// ── Typography — the private-bank pairing ────────────────────────────────────
// PLAYFAIR DISPLAY (SIL OFL) — the engraved serif of private-bank letterheads:
// high contrast, banking gravitas, premium at display sizes.
// MANROPE (SIL OFL) — a precise geometric sans for labels and data — the
// modern-office counterweight to the serif.
export const FONT_DISPLAY =
  '"Playfair Display", Georgia, "Times New Roman", "Songti SC", serif';
export const FONT_UI =
  '"Manrope", "Segoe UI Variable Text", "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif';
export const FONT_UI_SEMI =
  '"Manrope", "Segoe UI Variable Display", "Segoe UI Semibold", "Segoe UI", Roboto, sans-serif';

export const TONE = (tone?: string): { main: string; soft: string; vivid?: string } => {
  switch (tone) {
    case 'up':
      return { main: PALETTE.up, soft: PALETTE.upSoft, vivid: PALETTE.upVivid };
    case 'down':
      return { main: PALETTE.down, soft: PALETTE.downSoft, vivid: PALETTE.downVivid };
    case 'gold':
      return { main: PALETTE.goldDisplay, soft: PALETTE.goldWash, vivid: PALETTE.goldDisplay };
    case 'muted':
      return { main: PALETTE.sage, soft: rgba(PALETTE.sage, 0.16) };
    default:
      return { main: PALETTE.ink, soft: PALETTE.bgSoft };
  }
};

// ── Layout metrics (1920×1080 design grid; scenes scale from W/H) ─────────────
export const M = {
  marginX: 110,
  marginTop: 96,
  titleY: 150,
  sourceY: 1012,
  captionY: 952,
  chapterLabelY: 74,
};

export const CAPTION_ZONE_TOP = 800;

/** rgba() helper: pass a #rrggbb color and alpha. */
export function rgba(hex: string, a: number): string {
  const h = hex.replace('#', '');
  const r = parseInt(h.slice(0, 2), 16);
  const g = parseInt(h.slice(2, 4), 16);
  const b = parseInt(h.slice(4, 6), 16);
  return `rgba(${r},${g},${b},${a})`;
}

export function hexLerp(a: string, b: string, t: number): string {
  const pa = a.replace('#', '');
  const pb = b.replace('#', '');
  const ch = (i: number) =>
    Math.round(
      lerpH(parseInt(pa.slice(i, i + 2), 16), parseInt(pb.slice(i, i + 2), 16), t)
    );
  return `#${ch(0).toString(16).padStart(2, '0')}${ch(2).toString(16).padStart(2, '0')}${ch(4)
    .toString(16)
    .padStart(2, '0')}`;
}
const lerpH = (a: number, b: number, t: number): number => a + (b - a) * t;

// ── Canvas drawing helpers ───────────────────────────────────────────────────
export function roundRect(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number
): void {
  if (w < 10 || h < 10) {
    ctx.beginPath();
    ctx.rect(x, y, w, h);
    ctx.closePath();
    return;
  }
  const rr = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + rr, y);
  ctx.arcTo(x + w, y, x + w, y + h, rr);
  ctx.arcTo(x + w, y + h, x, y + h, rr);
  ctx.arcTo(x, y + h, x, y, rr);
  ctx.arcTo(x, y, x + w, y, rr);
  ctx.closePath();
}

/**
 * A raised navy plate with a brass edge-light: the film's card.
 * The K film's card was a white sheet with a soft slate shadow (paper on a
 * desk); this one is a BOUND PLATE rising off the navy wall — a deeper
 * drop, a brass keyline on the TOP-LEFT edges (the lit side), and an
 * interior vertical sheen. Same signature everywhere.
 */
export function card(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  opts: { r?: number; alpha?: number; border?: boolean; glow?: string; tint?: string; settle?: { t: number; landT: number } } = {}
): void {
  const { r = 26, alpha = 1, border = true, glow, tint } = opts;
  registerRect(`card@${Math.round(x)},${Math.round(y)}`, x, y, w, h);
  ctx.save();
  ctx.globalAlpha = alpha;
  if (opts.settle) {
    const sq = settleSquash(opts.settle.t - opts.settle.landT);
    if (sq.sy !== 1) {
      ctx.translate(x + w / 2, y + h / 2);
      ctx.scale(sq.sx, sq.sy);
      ctx.translate(-(x + w / 2), -(y + h / 2));
    }
  }
  const sh = tint ?? PALETTE.shadow;
  const a1 = tint ? 0.44 : 0.38;
  const a2 = tint ? 0.28 : 0.22;
  ctx.fillStyle = rgba(sh, a1);
  roundRect(ctx, x - 6, y + 14, w, h, r);
  ctx.fill();
  ctx.fillStyle = rgba(sh, a2);
  roundRect(ctx, x - 4, y + 8, w, h, r);
  ctx.fill();
  if (glow) {
    ctx.fillStyle = glow;
    roundRect(ctx, x - 3, y - 3, w + 6, h + 6, r + 3);
    ctx.fill();
  }
  const plateG = ctx.createLinearGradient(x, y, x, y + h);
  plateG.addColorStop(0, hexLerp(PALETTE.card, '#FFFFFF', 0.05));
  plateG.addColorStop(1, PALETTE.card);
  ctx.fillStyle = plateG;
  roundRect(ctx, x, y, w, h, r);
  ctx.fill();
  if (border) {
    // the BRASS KEYLINE — top-left edges lit (one light, every plate)
    ctx.lineWidth = 2;
    ctx.strokeStyle = rgba(PALETTE.gold, 0.34);
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.lineTo(x + w - r, y);
    ctx.moveTo(x, y + r);
    ctx.lineTo(x, y + h - r);
    ctx.stroke();
    ctx.strokeStyle = rgba(PALETTE.cardBorder, 0.9);
    ctx.beginPath();
    ctx.moveTo(x + r, y + h);
    ctx.lineTo(x + w - r, y + h);
    ctx.moveTo(x + w, y + r);
    ctx.lineTo(x + w, y + h - r);
    ctx.stroke();
    ctx.strokeStyle = rgba(PALETTE.cardBorder, 0.85);
    roundRect(ctx, x, y, w, h, r);
    ctx.stroke();
  }
  ctx.restore();
}

/**
 * U5 (review B3/B4 — THE SPARSE ROOMS): the LEDGER BASE PLATE — one wide
 * ivory leaf that grounds a sparse diagram scene. 17 of 48 hostless beats
 * measured under the engine's own 18% hero-object floor ("title + small
 * diagram + void"); the base plate gives each frame one large luminous
 * mass AND the occupancy the floor demands. Same ivory and drop treatment
 * as card(), plus the ledger's ruled lines and the brass top rule — the
 * film is a private ledger being kept, and now every room has the desk.
 * Registers as content (the occupancy floor counts it).
 */
export function deskPlate(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  opts: { alpha?: number; rules?: number; r?: number } = {}
): void {
  const { alpha = 1, rules = 5, r = 20 } = opts;
  registerRect(`deskplate@${Math.round(x)},${Math.round(y)}`, x, y, w, h);
  ctx.save();
  ctx.globalAlpha = alpha;
  // the paper's drop — same grammar as card()
  ctx.fillStyle = rgba(PALETTE.shadow, 0.38);
  roundRect(ctx, x - 6, y + 14, w, h, r);
  ctx.fill();
  ctx.fillStyle = rgba(PALETTE.shadow, 0.22);
  roundRect(ctx, x - 4, y + 8, w, h, r);
  ctx.fill();
  const plateG = ctx.createLinearGradient(x, y, x, y + h);
  plateG.addColorStop(0, hexLerp(PALETTE.card, '#FFFFFF', 0.05));
  plateG.addColorStop(1, PALETTE.card);
  ctx.fillStyle = plateG;
  roundRect(ctx, x, y, w, h, r);
  ctx.fill();
  // the brass top rule — the ledger's head rule on every leaf
  ctx.strokeStyle = rgba(PALETTE.gold, 0.5);
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(x + r, y + 2.5);
  ctx.lineTo(x + w - r, y + 2.5);
  ctx.stroke();
  // the ruled lines — faint ledger rows across the leaf
  if (rules > 0) {
    ctx.strokeStyle = rgba(PALETTE.cardInkFaint, 0.28);
    ctx.lineWidth = 1.5;
    for (let i = 1; i <= rules; i++) {
      const ry = y + (h * i) / (rules + 1);
      ctx.beginPath();
      ctx.moveTo(x + 26, ry);
      ctx.lineTo(x + w - 26, ry);
      ctx.stroke();
    }
    // the wax margin line — the ledger's red left rule, brand-quiet
    ctx.strokeStyle = rgba(PALETTE.down, 0.32);
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(x + 16, y + 14);
    ctx.lineTo(x + 16, y + h - 14);
    ctx.stroke();
  }
  ctx.restore();
}

export function setFont(
  ctx: CanvasRenderingContext2D,
  size: number,
  weight: 300 | 400 | 600 | 700 = 400,
  family = FONT_UI
): void {
  const s = Math.max(size, 22);
  if (s !== size) typeFloorWarn('setFont', size);
  ctx.font = `${weight} ${s}px ${family}`;
}

/** Text that auto-shrinks to fit maxW. Returns the final size used. */
export function fitText(
  ctx: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
  maxW: number,
  size: number,
  weight: 300 | 400 | 600 | 700 = 400,
  family = FONT_UI,
  fill = PALETTE.ink
): number {
  let s = size;
  setFont(ctx, s, weight, family);
  while (ctx.measureText(text).width > maxW && s > TYPE_FLOOR) {
    s -= 2;
    setFont(ctx, s, weight, family);
  }
  if (ctx.measureText(text).width > maxW && s <= TYPE_FLOOR) {
    typeFloorWarn(`fitText("${text.slice(0, 24)}…")`, s);
  }
  ctx.fillStyle = fill;
  ctx.fillText(text, x, y);
  registerRect(`fitText:${text.slice(0, 18)}`, x, y - s, ctx.measureText(text).width, s * 1.2);
  return s;
}

/**
 * U-1 (report Part 3 Upgrade 1 — THE FRAME-SAFE TEXT LAW). Every text that
 * can approach a frame edge routes through here. Three guarantees:
 *   1. shrinks to maxW (never overflows its column);
 *   2. x clamps into the 1920×1080 SAFE area, so no word is ever cut by the
 *      frame edge regardless of what the caller computed;
 *   3. the drawn rect registers with the collision guard (the guard's
 *      text-vs-frame check catches anything that still escapes).
 * `b` clears the caption band (captionY 952 + pill height); `t` clears the
 * room rail; `l`/`r` are the brass-rule gutters.
 */
export const SAFE = { l: 110, r: 110, t: 96, b: 172 };

export function safeFitText(
  ctx: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
  opts?: {
    size?: number;
    weight?: 300 | 400 | 600 | 700;
    maxW?: number;
    family?: string;
    fill?: string;
    align?: CanvasTextAlign;
    /** the frame width/height when not 1920×1080 (preview scales pass 1280×720) */
    frameW?: number;
    frameH?: number;
  }
): { x: number; size: number; w: number } {
  const {
    size = 34, weight = 600, maxW = 1560, family = FONT_UI,
    fill = PALETTE.ink, align = 'left',
    frameW = 1920, frameH = 1080,
  } = opts ?? {};
  const k = frameW / 1920;
  const safeL = SAFE.l * k, safeR = SAFE.r * k, safeW = maxW * k;
  let s = size;
  setFont(ctx, s, weight, family);
  let w = ctx.measureText(text).width;
  while (w > safeW && s > TYPE_FLOOR) {
    s -= 2;
    setFont(ctx, s, weight, family);
    w = ctx.measureText(text).width;
  }
  // clamp x so the glyphs land fully inside [safeL, frameW - safeR]
  if (align === 'left') x = Math.min(Math.max(x, safeL), frameW - safeR - w);
  else if (align === 'right') x = Math.max(Math.min(x, frameW - safeR), safeL + w);
  else x = Math.min(Math.max(x, safeL + w / 2), frameW - safeR - w / 2);
  ctx.textAlign = align;
  ctx.fillStyle = fill;
  ctx.fillText(text, x, y);
  const rx = align === 'center' ? x - w / 2 : align === 'right' ? x - w : x;
  registerRect(`safe:${text.slice(0, 18)}`, rx, y - s, w, s * 1.2);
  void frameH;
  return { x, size: s, w };
}

/** Draws a small pill chip; returns total width. */
export function chip(
  ctx: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
  opts: {
    size?: number;
    padX?: number;
    padY?: number;
    bg?: string;
    fg?: string;
    border?: string;
    weight?: 300 | 400 | 600 | 700;
    alpha?: number;
    iconDot?: string;
    settle?: { t: number; landT: number };
  } = {}
): number {
  const {
    size = 32,
    padX = 22,
    padY = 13,
    bg = PALETTE.chipBg,
    fg = PALETTE.ink,
    border = PALETTE.cardBorder,
    weight = 600,
    alpha = 1,
    iconDot,
  } = opts;
  ctx.save();
  ctx.globalAlpha = alpha;
  setFont(ctx, size, weight);
  const tw = ctx.measureText(text).width;
  const dotW = iconDot ? size * 0.9 + 10 : 0;
  const w = tw + padX * 2 + dotW;
  const h = size + padY * 2;
  // F08 root cause (report 2.2): chip() inherits whatever ctx.textAlign the
  // caller left behind — after headline() sets 'center', the chip's text
  // rendered CENTERED at (x+padX), spilling its left half outside the pill
  // ("1 accountant" shipped as "ountant"). The chip now always draws LEFT-
  // aligned from its own pad — every chip in the film is immune to caller
  // state.
  ctx.textAlign = 'left';
  ctx.textBaseline = 'alphabetic';
  registerRect(`chip:${text.slice(0, 14)}`, x, y, w, h);
  if (opts.settle) {
    const sq = settleSquash(opts.settle.t - opts.settle.landT);
    if (sq.sy !== 1) {
      ctx.translate(x + w / 2, y + h / 2);
      ctx.scale(sq.sx, sq.sy);
      ctx.translate(-(x + w / 2), -(y + h / 2));
    }
  }
  ctx.fillStyle = rgba(PALETTE.shadow, 0.30);
  roundRect(ctx, x - 4, y + 7, w, h, h / 2);
  ctx.fill();
  ctx.fillStyle = bg;
  roundRect(ctx, x, y, w, h, h / 2);
  ctx.fill();
  ctx.lineWidth = 2;
  ctx.strokeStyle = border;
  roundRect(ctx, x, y, w, h, h / 2);
  ctx.stroke();
  if (iconDot) {
    ctx.fillStyle = iconDot;
    ctx.beginPath();
    ctx.arc(x + padX + size * 0.45, y + h / 2, size * 0.32, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.fillStyle = fg;
  ctx.fillText(text, x + padX + dotW, y + h / 2 + size * 0.36);
  ctx.restore();
  return w;
}

/** Measures a chip's width without drawing. */
export function chipWidth(
  ctx: CanvasRenderingContext2D,
  text: string,
  opts: { size?: number; padX?: number; iconDot?: boolean } = {}
): number {
  const { size = 28, padX = 22, iconDot } = opts;
  setFont(ctx, size, 600);
  return ctx.measureText(text).width + padX * 2 + (iconDot ? size * 0.9 + 10 : 0);
}

// ── THE VALUE-PLANE SYSTEM ───────────────────────────────────────────────────
export type ValuePlane = 'card' | 'room' | 'desk';

export function valuePlaneFor(chapterIdx: number): ValuePlane {
  const rot: ValuePlane[] = ['card', 'room', 'desk'];
  return rot[((chapterIdx % 3) + 3) % 3];
}

/** The ROOM plane's field color. */
export function roomFill(tone: string): string {
  const tn = TONE(tone);
  return tone === 'gold'
    ? mixHex(PALETTE.goldWash, PALETTE.goldDeep, 0.30)
    : mixHex(tn.soft, tn.main, 0.30);
}

/** The ROOM plane slab — full tone field, architecturally sharp, brass rule. */
export function toneRoom(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  tone: string,
  opts: { ruleX?: number; ruleY?: number; ruleW?: number; ruleH?: number; grow?: number; alpha?: number;
          heroMaterial?: boolean } = {}
): void {
  const { ruleX = x + 34, ruleY = y + 26, ruleW = 64, ruleH = 8, grow = 1, alpha = 1,
          heroMaterial = false } = opts;
  registerRect(`toneRoom@${Math.round(x)},${Math.round(y)}`, x, y, w, h);
  ctx.save();
  ctx.globalAlpha = alpha;
  if (heroMaterial) {
    ctx.fillStyle = rgba(PALETTE.shadow, 0.42);
    roundRect(ctx, x - 6, y + 12, w, h, 10);
    ctx.fill();
  }
  ctx.fillStyle = roomFill(tone);
  roundRect(ctx, x, y, w, h, heroMaterial ? 10 : 3);
  ctx.fill();
  if (heroMaterial) {
    ctx.strokeStyle = rgba(PALETTE.gold, 0.5);
    ctx.lineWidth = 2.5;
    roundRect(ctx, x, y, w, h, 10);
    ctx.stroke();
  }
  ctx.fillStyle = PALETTE.goldDisplay;
  if (grow > 0) roundRect(ctx, ruleX, ruleY, Math.max(2, ruleW * grow), ruleH, ruleH / 2);
  ctx.fill();
  ctx.restore();
}

/** The DESK plane rule — one horizontal ivory hairline the value sits on. */
export function deskRule(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  grow = 1,
  alpha = 1
): void {
  if (grow <= 0) return;
  registerRect(`deskRule@${Math.round(x)},${Math.round(y)}`, x, y, Math.max(2, w * grow), 4);
  declareHostContact(`deskRule@${Math.round(x)},${Math.round(y)}`);
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.strokeStyle = roomLookNow() === 'lab' ? rgba('#F2EFE4', 0.5) : rgba(PALETTE.ink, 0.4);
  ctx.lineWidth = LINE_WEIGHTS.rule;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(x, y);
  ctx.lineTo(x + w * grow, y);
  ctx.stroke();
  ctx.restore();
}

/** Soft radial glow blob. */
export function glowBlob(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  r: number,
  color: string,
  alpha: number
): void {
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, rgba(color, alpha));
  g.addColorStop(0.6, rgba(color, alpha * 0.35));
  g.addColorStop(1, rgba(color, 0));
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(x, y, r, 0, Math.PI * 2);
  ctx.fill();
}

/** linear hex lerp. */
export function mixHex(a: string, b: string, t: number): string {
  const pa = parseInt(a.slice(1), 16);
  const pb = parseInt(b.slice(1), 16);
  const ch = (sa: number, sb: number) => Math.round(sa + (sb - sa) * t);
  const r = ch((pa >> 16) & 255, (pb >> 16) & 255);
  const g = ch((pa >> 8) & 255, (pb >> 8) & 255);
  const bl = ch(pa & 255, pb & 255);
  return '#' + ((1 << 24) | (r << 16) | (g << 8) | bl).toString(16).slice(1);
}

// ── THE ROOM LOOKS ───────────────────────────────────────────────────────────
// Two room looks, re-graded for the night bank:
//   'vault' (default) — the navy study: warm brass key light, felt wall.
//   'lab' — the DATA LAB: an even deeper register for dense data beats,
//     where ivory type and the vivid data ramp carry the frame.
export type RoomLook = 'vault' | 'lab';
let roomLook: RoomLook = 'vault';
export function setRoomLook(look: RoomLook): void { roomLook = look; }
export function roomLookNow(): RoomLook { return roomLook; }
export const LAB_PLATE = '#10192A';
export const LAB_PLATE_STRENGTH = 0.55;
export function roomInk(): { ink: string; inkSoft: string; inkFaint: string } {
  if (roomLook !== 'lab') {
    return { ink: PALETTE.ink, inkSoft: PALETTE.inkSoft, inkFaint: PALETTE.inkFaint };
  }
  return { ink: '#F2EFE4', inkSoft: 'rgba(242, 239, 228, 0.82)', inkFaint: 'rgba(242, 239, 228, 0.55)' };
}
// ── THE FILM'S LINE-WEIGHT TABLE ─────────────────────────────────────────────
export const LINE_WEIGHTS = {
  hairline: 1.5,
  rule: 3,
  chart: 8,
  headContour: 4.5,
} as const;

export function scenePlate(
  ctx: CanvasRenderingContext2D,
  W: number,
  H: number,
  tone: 'up' | 'down' | 'gold' | 'neutral' = 'neutral',
  strength = 0.95,
  family: string | null = null,
  opts: { furniture?: boolean } = {}
): void {
  // NAVY-FAMILY soft bases — the tone washes LIGHT the navy wall, they
  // never repaint it (the K film's brown/teal bases turned the room mud).
  const softBase =
    tone === 'up' ? '#16303C'
    : tone === 'down' ? '#2E1F2A'
    : tone === 'gold' ? '#2E2A20'
    : '#1B2A3F';
  let soft = mixHex(
    softBase,
    tone === 'down' ? PALETTE.down
    : tone === 'gold' ? PALETTE.gold
    : PALETTE.up,
    0.17
  );
  {
    const tint: Record<number, [string, number]> = {
      0: [PALETTE.gold, 0.26],
      1: [PALETTE.up, 0],
      4: [PALETTE.down, 0.20],
      5: [PALETTE.down, 0.32],
      6: [PALETTE.gold, 0.24],
      7: [PALETTE.gold, 0.28],
    };
    const t2 = tone === 'up' || tone === 'neutral' ? tint[washChapter] : undefined;
    if (t2 && t2[1] > 0) soft = mixHex(soft, t2[0], t2[1]);
  }
  ctx.save();
  // the tonal room: source-over wash (the navy wall is already deep — the
  // room tone rides ON it, never multiplied into mud)
  ctx.fillStyle = rgba(soft, 0.17 * (strength / 0.95));
  ctx.fillRect(0, 0, W, H);
  // the vivid chapter wash — a whisper of the chapter's accent
  const vividUp = mixHex(PALETTE.upVivid, PALETTE.upSoft, 0.25);
  const mintTint: Record<number, [string, number]> = {
    0: [PALETTE.gold, 0.30],
    1: [PALETTE.up, 0],
    4: [PALETTE.down, 0.22],
    5: [PALETTE.down, 0.32],
    6: [PALETTE.gold, 0.28],
    7: [PALETTE.gold, 0.30],
  };
  const mt = tone === 'up' || tone === 'neutral' ? mintTint[washChapter] : undefined;
  const vividBase = mt && mt[1] > 0 ? mixHex(vividUp, mt[0], mt[1]) : vividUp;
  const vividWash =
    tone === 'down' ? rgba(PALETTE.down, 0.04 * (strength / 0.95))
    : tone === 'gold' ? rgba(PALETTE.gold, 0.03 * (strength / 0.95))
    : rgba(vividBase, 0.045 * (strength / 0.95));
  ctx.fillStyle = vividWash;
  ctx.fillRect(0, 0, W, H);
  // the DATA LAB register for data beats
  if (roomLook === 'lab') {
    ctx.fillStyle = rgba(LAB_PLATE, LAB_PLATE_STRENGTH);
    ctx.fillRect(0, 0, W, H);
  }
  // ── THE HORIZON — the room's light line ──
  // The K film's floor band darkened the lower third. This room instead
  // gains a warm HORIZON: a brass hairline at the wall-floor seam, the
  // floor falling to a deep base — the banker's lamp on the desk edge.
  {
    const bandTop = H * 0.64;
    const pool = ctx.createLinearGradient(0, bandTop, 0, H);
    pool.addColorStop(0, rgba(PALETTE.gold, 0.05));
    pool.addColorStop(0.22, rgba(PALETTE.shadow, 0.0));
    pool.addColorStop(1, rgba(PALETTE.shadow, 0.30));
    ctx.fillStyle = pool;
    ctx.fillRect(0, bandTop, W, H - bandTop);
    ctx.strokeStyle = rgba(PALETTE.gold, 0.20);
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(0, bandTop);
    ctx.lineTo(W, bandTop);
    ctx.stroke();
  }
  // ── THE ROOM FURNITURE (landscape only) ──
  if (H > W) {
    // portrait: architecture-free
  } else if (opts.furniture !== false) {
    ctx.lineCap = 'round';
    if (tone === 'up' || tone === 'down') {
      // THE CASEMENT WINDOW — arched, night-blue panes, brass mullions
      const wx = W * 0.775, wy = H * 0.08, ww = W * 0.085, wh = H * 0.21;
      ctx.save();
      const wg = ctx.createLinearGradient(wx, wy, wx, wy + wh);
      wg.addColorStop(0, rgba('#3E5C7E', 0.42));
      wg.addColorStop(1, rgba('#2A3F58', 0.30));
      ctx.fillStyle = wg;
      roundRect(ctx, wx, wy, ww, wh, ww * 0.5);
      ctx.fill();
      ctx.strokeStyle = rgba(PALETTE.gold, 0.5);
      ctx.lineWidth = 3.5;
      roundRect(ctx, wx, wy, ww, wh, ww * 0.5);
      ctx.stroke();
      ctx.strokeStyle = rgba(PALETTE.gold, 0.38);
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(wx + ww / 2, wy);
      ctx.lineTo(wx + ww / 2, wy + wh);
      ctx.moveTo(wx, wy + wh / 2);
      ctx.lineTo(wx + ww, wy + wh / 2);
      ctx.stroke();
      ctx.fillStyle = rgba(PALETTE.gold, 0.4);
      roundRect(ctx, wx - 10, wy + wh, ww + 20, 9, 4);
      ctx.fill();
      ctx.restore();
      // THE DESK EDGE — the mahogany rail, bottom-right
      const dy2 = H * 0.905;
      ctx.save();
      const deskG = ctx.createLinearGradient(0, dy2 - 10, 0, dy2 + 12);
      deskG.addColorStop(0, rgba('#4A2F22', 0.5));
      deskG.addColorStop(1, rgba('#2C1B14', 0.6));
      ctx.fillStyle = deskG;
      roundRect(ctx, W * 0.60, dy2 - 10, W * 0.37, 22, 6);
      ctx.fill();
      ctx.strokeStyle = rgba(PALETTE.gold, 0.34);
      ctx.lineWidth = 5;
      ctx.beginPath();
      ctx.moveTo(W * 0.60, dy2);
      ctx.lineTo(W * 0.97, dy2);
      ctx.stroke();
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(W * 0.855, dy2);
      ctx.lineTo(W * 0.855, dy2 + H * 0.045);
      ctx.stroke();
      ctx.restore();
    } else if (tone === 'gold') {
      // THE SHELF LINE — brass-edged library shelf with ledger spines
      const sy1 = H * 0.075, sy2 = H * 0.145, sx0 = W * 0.055, sx1 = W * 0.17;
      ctx.save();
      ctx.strokeStyle = rgba(PALETTE.gold, 0.42);
      ctx.lineWidth = 3.5;
      ctx.beginPath();
      ctx.moveTo(sx0, sy1); ctx.lineTo(sx1, sy1);
      ctx.moveTo(sx0, sy2); ctx.lineTo(sx1, sy2);
      ctx.stroke();
      const heights = [34, 26, 30, 22, 28];
      const widths = [10, 8, 11, 8, 9];
      heights.forEach((bh, i) => {
        const bx = sx0 + 14 + i * (sx1 - sx0 - 40) / 5;
        ctx.fillStyle = i % 2 === 0 ? rgba('#E9E2CE', 0.42) : rgba(PALETTE.up, 0.42);
        ctx.fillRect(bx, sy1 - bh, widths[i], bh);
        ctx.fillStyle = rgba(PALETTE.gold, 0.5);
        ctx.fillRect(bx + 1, sy1 - bh + 5, widths[i] - 2, 4);
      });
      ctx.strokeStyle = rgba(PALETTE.gold, 0.34);
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(sx0 + 4, sy1); ctx.lineTo(sx0 + 4, sy1 + 8);
      ctx.moveTo(sx1 - 4, sy1); ctx.lineTo(sx1 - 4, sy1 + 8);
      ctx.stroke();
      ctx.restore();
      glowBlob(ctx, W * 0.105, H * 0.11, W * 0.09, PALETTE.gold, 0.22);
    } else {
      // neutral statement rooms — the lamp glow only (clean stage)
      glowBlob(ctx, W * 0.885, H * 0.155, W * 0.11, PALETTE.gold, 0.14);
    }
  }
  setRoomFamily(family ?? null);
  ctx.restore();
}

/** The chapter room-rail — FIXED furniture in screen space. */
export function drawRoomRail(
  ctx: CanvasRenderingContext2D,
  W: number,
  H: number,
  family: string,
  channelName?: string
): void {
  ctx.save();
  ctx.lineCap = 'round';
  let startX = W * 0.17;
  if (channelName) {
    ctx.font = '600 ' + TYPE_FLOOR + 'px Manrope, sans-serif';
    startX = Math.min(W * 0.62, Math.max(startX, 82 + ctx.measureText(channelName.toUpperCase()).width + 30));
  }
  const span0 = W * 0.94 - W * 0.17;
  const span1 = W - 56 - startX;
  ctx.translate(startX - W * 0.17, 0);
  ctx.scale(span1 / span0, 1);
  const fy = 34;

  if (family === 'ledger') {
    // THE TICKER RAIL — brass tape with live value tags
    ctx.strokeStyle = rgba(PALETTE.gold, 0.30);
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(W * 0.17, fy + 16);
    ctx.lineTo(W * 0.94, fy + 16);
    ctx.stroke();
    const tags: [number, string, string][] = [
      [0.17, '$2.0B', PALETTE.up], [0.36, '$0.9M', PALETTE.down],
      [0.56, '29%', PALETTE.gold], [0.76, '0.6%', PALETTE.up],
    ];
    tags.forEach(([fx, label, col]) => {
      const tx = W * fx;
      ctx.fillStyle = rgba(col, 0.38);
      roundRect(ctx, tx, fy - 10, 92, 34, 8);
      ctx.fill();
      ctx.strokeStyle = rgba(col, 0.85);
      ctx.lineWidth = 2.5;
      roundRect(ctx, tx, fy - 10, 92, 34, 8);
      ctx.stroke();
      ctx.fillStyle = rgba(PALETTE.white, 1);
      setFont(ctx, 26, 700, FONT_UI);
      ctx.textAlign = 'center';
      ctx.fillText(label, tx + 46, fy + 15);
    });
    ctx.fillStyle = rgba(PALETTE.up, 0.55);
    ctx.beginPath();
    ctx.arc(W * 0.905, fy + 16, 6, 0, Math.PI * 2);
    ctx.fill();
  } else if (family === 'charts') {
    // THE DRAFTING RAIL — brass rule + ledger tab + pencil
    ctx.fillStyle = rgba(PALETTE.gold, 0.36);
    for (let i = 0; i < 12; i++) {
      ctx.beginPath();
      ctx.arc(W * 0.175 + i * (W * 0.022), fy + 8, 4.5, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.fillStyle = rgba(PALETTE.gold, 0.30);
    roundRect(ctx, W * 0.180, fy + 14, 150, 26, 5);
    ctx.fill();
    ctx.strokeStyle = rgba(PALETTE.ink, 0.34);
    ctx.lineWidth = 2.5;
    for (let i = 1; i < 6; i++) {
      ctx.beginPath();
      ctx.moveTo(W * 0.180 + i * 24, fy + 14);
      ctx.lineTo(W * 0.180 + i * 24, fy + 22);
      ctx.stroke();
    }
    ctx.fillStyle = rgba(PALETTE.ink, 0.32);
    ctx.beginPath();
    ctx.moveTo(W * 0.360, fy + 16);
    ctx.lineTo(W * 0.360 + 118, fy + 16);
    ctx.lineTo(W * 0.360 + 130, fy + 27);
    ctx.lineTo(W * 0.360 + 118, fy + 38);
    ctx.lineTo(W * 0.360, fy + 38);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = rgba(PALETTE.gold, 0.5);
    ctx.beginPath();
    ctx.moveTo(W * 0.360 + 118, fy + 16);
    ctx.lineTo(W * 0.360 + 130, fy + 27);
    ctx.lineTo(W * 0.360 + 118, fy + 38);
    ctx.closePath();
    ctx.fill();
  } else if (family === 'survey') {
    // THE POLL RAIL — mini allocation bars
    const polls: [number, number, string][] = [
      [0.17, 34, PALETTE.up], [0.28, 22, PALETTE.up],
      [0.39, 30, PALETTE.down], [0.50, 16, PALETTE.ink],
    ];
    polls.forEach(([fx, bh, col]) => {
      const bx = W * fx;
      ctx.fillStyle = rgba(col, 0.32);
      roundRect(ctx, bx, fy + 30 - bh, 26, bh, 5);
      ctx.fill();
      ctx.strokeStyle = rgba(col, 0.5);
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(bx - 6, fy + 30);
      ctx.lineTo(bx + 32, fy + 30);
      ctx.stroke();
    });
  } else if (family === 'machines') {
    // THE PIPE RAIL — brass pipe with valve wheel
    ctx.strokeStyle = rgba(PALETTE.gold, 0.30);
    ctx.lineWidth = 9;
    ctx.beginPath();
    ctx.moveTo(W * 0.175, fy + 16);
    ctx.lineTo(W * 0.90, fy + 16);
    ctx.stroke();
    ctx.strokeStyle = rgba('#FFF6DC', 0.22);
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(W * 0.175, fy + 12);
    ctx.lineTo(W * 0.90, fy + 12);
    ctx.stroke();
    const vx = W * 0.30;
    ctx.strokeStyle = rgba(PALETTE.gold, 0.5);
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.arc(vx, fy - 6, 16, 0, Math.PI * 2);
    ctx.stroke();
    ctx.lineWidth = 3.5;
    for (const a of [0, Math.PI / 3, (2 * Math.PI) / 3]) {
      ctx.beginPath();
      ctx.moveTo(vx - Math.cos(a) * 14, fy - 6 - Math.sin(a) * 14);
      ctx.lineTo(vx + Math.cos(a) * 14, fy - 6 + Math.sin(a) * 14);
      ctx.stroke();
    }
    ctx.fillStyle = rgba(PALETTE.ink, 0.34);
    roundRect(ctx, W * 0.895, fy + 6, 14, 20, 4);
    ctx.fill();
  } else if (family === 'data') {
    // THE VAULT RAIL — vault-door cells with status LEDs
    for (let i = 0; i < 6; i++) {
      const rx = W * 0.175 + i * (W * 0.046);
      ctx.fillStyle = rgba(PALETTE.ink, 0.24);
      roundRect(ctx, rx, fy - 6, 40, 46, 5);
      ctx.fill();
      ctx.fillStyle = rgba(PALETTE.up, 0.55);
      ctx.beginPath();
      ctx.arc(rx + 10, fy + 4, 3.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = rgba(PALETTE.gold, 0.55);
      ctx.beginPath();
      ctx.arc(rx + 22, fy + 12, 3.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = rgba(PALETTE.ink, 0.28);
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(rx + 6, fy + 24);
      ctx.lineTo(rx + 34, fy + 24);
      ctx.moveTo(rx + 6, fy + 32);
      ctx.lineTo(rx + 34, fy + 32);
      ctx.stroke();
    }
  } else if (family === 'vault') {
    // THE VAULT DOOR — the governance room's own architecture: a brass
    // dial wheel + bolt tabs (what governance IS: the lock on the door)
    const cxv = W * 0.30;
    ctx.strokeStyle = rgba(PALETTE.gold, 0.42);
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.arc(cxv, fy + 12, 22, 0, Math.PI * 2);
    ctx.stroke();
    ctx.lineWidth = 4;
    for (let i = 0; i < 4; i++) {
      const a = (i * Math.PI) / 2 + 0.4;
      ctx.beginPath();
      ctx.moveTo(cxv + Math.cos(a) * 20, fy + 12 + Math.sin(a) * 20);
      ctx.lineTo(cxv + Math.cos(a) * 30, fy + 12 + Math.sin(a) * 30);
      ctx.stroke();
    }
    ctx.fillStyle = rgba(PALETTE.gold, 0.4);
    for (let i = 0; i < 5; i++) {
      roundRect(ctx, W * 0.42 + i * 84, fy - 4, 46, 32, 6);
      ctx.fill();
    }
  } else if (family === 'debt') {
    // U7 (review B11 — THE MISSING ROOM): the co-investing chapter is the
    // one room family drawRoomRail had NO branch for — the whole chapter
    // silently drew no room rail and lost its architecture identity. THE
    // DEAL RAIL joins the set: two brass counterparty nodes, the deal line
    // between them, and the shared-carry diamond at the centre — co-
    // investing, on the same fixed band every other chapter carries.
    const ax = W * 0.18;
    const bx = W * 0.86;
    ctx.strokeStyle = rgba(PALETTE.gold, 0.30);
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(ax, fy + 16);
    ctx.lineTo(bx, fy + 16);
    ctx.stroke();
    // the handshake diamond on the line
    ctx.save();
    ctx.translate((ax + bx) / 2, fy + 16);
    ctx.rotate(Math.PI / 4);
    ctx.fillStyle = rgba(PALETTE.gold, 0.5);
    ctx.fillRect(-11, -11, 22, 22);
    ctx.strokeStyle = rgba(PALETTE.gold, 0.8);
    ctx.lineWidth = 2.5;
    ctx.strokeRect(-11, -11, 22, 22);
    ctx.restore();
    // the counterparties
    [ax, bx].forEach((nx, side) => {
      ctx.strokeStyle = rgba(PALETTE.gold, 0.55);
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(nx, fy + 16, 13, 0, Math.PI * 2);
      ctx.stroke();
      ctx.fillStyle = rgba(side === 0 ? PALETTE.up : PALETTE.ink, 0.55);
      ctx.beginPath();
      ctx.arc(nx, fy + 16, 6, 0, Math.PI * 2);
      ctx.fill();
    });
    // the carry marks — the shared position ticks along the deal line
    ctx.strokeStyle = rgba(PALETTE.ink, 0.34);
    ctx.lineWidth = 2.5;
    for (let i = 1; i < 7; i++) {
      const tx = ax + ((bx - ax) * i) / 7;
      ctx.beginPath();
      ctx.moveTo(tx, fy + 4);
      ctx.lineTo(tx, fy + 10);
      ctx.stroke();
    }
  } else if (family === 'odds') {
    // THE ALLOCATION BOARD — tier chips
    const chips: [number, string, string][] = [
      [0.17, 'TIER 1', PALETTE.up], [0.34, 'TIER 2', PALETTE.up],
      [0.52, 'TIER 3', PALETTE.ink], [0.68, 'TIER 4', PALETTE.gold],
    ];
    chips.forEach(([fx, label, col]) => {
      const tx = W * fx;
      ctx.fillStyle = rgba(col, 0.26);
      roundRect(ctx, tx, fy - 10, 118, 36, 9);
      ctx.fill();
      ctx.strokeStyle = rgba(col, 0.55);
      ctx.lineWidth = 2.5;
      roundRect(ctx, tx, fy - 10, 118, 36, 9);
      ctx.stroke();
      ctx.fillStyle = rgba(PALETTE.ink, 0.8);
      setFont(ctx, 22, 700, FONT_UI);
      ctx.textAlign = 'center';
      ctx.fillText(label, tx + 59, fy + 15);
    });
  }

  registerFixed('roomrail', Math.round(startX), 12, Math.max(120, Math.round(W * 0.94) - Math.round(startX)), 46);
  ctx.restore();
}

/** The family the CURRENT frame's scenePlate drew with. */
let roomFamily: string | null = null;
export function setRoomFamily(f: string | null): void { roomFamily = f; }
export function getRoomFamily(): string | null { return roomFamily; }

let washChapter = -1;
export function setWashChapter(i: number): void { washChapter = i; }

/** The chapter index -> its room-architecture family. */
export function chapterFamily(chapterIdx: number): string | null {
  return ([
    'ledger',   // ch1 — the two numbers (the cold open)
    'charts',   // ch2 — it's a company (SEC rule)
    'survey',   // ch3 — the cost math
    'machines', // ch4 — Bessemer / the MFO
    'data',     // ch5 — the VFO
    'debt',     // ch6 — co-investing
    'odds',     // ch7 — private markets
    'vault',    // ch8 — governance
    null,       // the close
    null,       // the end screen
  ] as (string | null)[])[chapterIdx] ?? null;
}

/**
 * Paints the standard scene background: the deep navy wall with a felt
 * gradient, a breathing brass wash, the ledger texture, and the stage
 * world. THE WALL IS NEVER BLACK — the wall is a room.
 */
export function paintBg(
  ctx: CanvasRenderingContext2D,
  W: number,
  H: number,
  t = 0,
  chapterTone: 'up' | 'down' | 'gold' | 'neutral' = 'neutral'
): void {
  const wallG = ctx.createLinearGradient(0, -96, 0, H + 96);
  wallG.addColorStop(0, PALETTE.bgTop);
  wallG.addColorStop(0.72, PALETTE.bgBottom);
  wallG.addColorStop(1, mixHex(PALETTE.bgBottom, PALETTE.shadow, 0.5));
  ctx.fillStyle = wallG;
  ctx.fillRect(-96, -96, W + 192, H + 192);
  const pulse = 0.5 + 0.5 * Math.sin(t / 6000);
  let wash =
    chapterTone === 'up' ? PALETTE.up
    : chapterTone === 'down' ? PALETTE.down
    : chapterTone === 'gold' ? PALETTE.gold
    : PALETTE.up;
  {
    const tint: Record<number, [string, number]> = {
      0: [PALETTE.gold, 0.36],
      1: [PALETTE.up, 0],
      4: [PALETTE.down, 0.28],
      5: [PALETTE.down, 0.42],
      6: [PALETTE.gold, 0.32],
      7: [PALETTE.gold, 0.36],
    };
    const t2 = tint[washChapter];
    if (t2 && t2[1] > 0) wash = mixHex(wash, t2[0], t2[1]);
  }
  // THE NIGHT BREATH — subtle warm pools on the navy wall; the chapter
  // hue rides the furniture and data ink, never the wall itself.
  const strength =
    chapterTone === 'neutral' ? 0.045
    : chapterTone === 'gold' ? 0.055
    : chapterTone === 'down' ? 0.04
    : 0.05;
  glowBlob(ctx, W * 0.82, H * 0.16 + driftY(t), W * 0.5, wash, strength + 0.008 * pulse);
  glowBlob(ctx, W * 0.1, H * 0.9, W * 0.42, wash, strength * 0.73 + 0.006 * (1 - pulse));
  // the KEY LIGHT — warm brass from the upper-left, fading by mid-frame
  {
    const key = ctx.createLinearGradient(0, 0, W * 0.55, H * 0.8);
    key.addColorStop(0, rgba(PALETTE.gold, 0.055));
    key.addColorStop(1, rgba(PALETTE.gold, 0));
    ctx.fillStyle = key;
    ctx.fillRect(-96, -96, W + 192, H + 192);
  }
  drawLedgerTexture(ctx, W, H);
  drawStageWorld(ctx, W, H, t);
}

/** The ruled ledger texture — horizontal ivory hairlines every 64px with a
 *  doubled brass rule every 4th line, and a wax-red margin rule at the
 *  left. Static, scrub-safe, background plane. */
export function drawLedgerTexture(ctx: CanvasRenderingContext2D, W: number, H: number): void {
  ctx.save();
  ctx.strokeStyle = rgba(PALETTE.ink, 0.075);
  ctx.lineWidth = 1;
  for (let y = 88; y < H; y += 64) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(W, y);
    ctx.stroke();
    if ((Math.round(y / 64) % 4) === 0) {
      ctx.strokeStyle = rgba(PALETTE.gold, 0.08);
      ctx.beginPath();
      ctx.moveTo(0, y + 2);
      ctx.lineTo(W, y + 2);
      ctx.stroke();
      ctx.strokeStyle = rgba(PALETTE.ink, 0.075);
    }
  }
  ctx.strokeStyle = rgba(PALETTE.down, 0.16);
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(64, 0);
  ctx.lineTo(64, H);
  ctx.stroke();
  ctx.restore();
}

const driftY = (t: number): number => Math.sin(t / 5200) * 26;

/** Rounded line helper for strokes. */
export function inkStroke(
  ctx: CanvasRenderingContext2D,
  color: string,
  width: number
): void {
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
}

/**
 * The per-family room furniture in screen space: desk surface + horizon
 * prop. Re-graded for the night bank.
 */
export function drawChapterRoom(
  ctx: CanvasRenderingContext2D,
  W: number,
  H: number,
  family: string
): void {
  const ivory = rgba('#F7EFD8', 0.22);
  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  // ── the desk surface ──
  {
    const hy = H * 0.640;
    const fy = H * 0.785;
    const g = ctx.createLinearGradient(0, hy, 0, fy);
    g.addColorStop(0, rgba(PALETTE.shadow, 0.12));
    g.addColorStop(1, rgba('#0B141F', 0.34));
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.moveTo(W * 0.03, fy);
    ctx.lineTo(W * 0.115, hy);
    ctx.lineTo(W * 0.885, hy);
    ctx.lineTo(W * 0.97, fy);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = rgba(PALETTE.ink, 0.10);
    ctx.lineWidth = 2;
    for (const u of [0.28, 0.58, 0.84]) {
      const y0 = hy + (fy - hy) * u;
      const half = W * (0.425 - 0.085 * u);
      ctx.beginPath();
      ctx.moveTo(W * 0.5 - half, y0);
      ctx.lineTo(W * 0.5 + half, y0);
      ctx.stroke();
    }
    ctx.strokeStyle = rgba(PALETTE.gold, 0.22);
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(W * 0.03, fy);
    ctx.lineTo(W * 0.97, fy);
    ctx.stroke();
  }
  // ── the horizon prop — the console + one silhouette, left floor ──
  {
    const py = H * 0.655, px0 = W * 0.055, pw = W * 0.075;
    ctx.strokeStyle = rgba(PALETTE.gold, 0.24);
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(px0, py);
    ctx.lineTo(px0 + pw, py);
    ctx.stroke();
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(px0 + pw * 0.14, py);
    ctx.lineTo(px0 + pw * 0.14, py + H * 0.045);
    ctx.moveTo(px0 + pw * 0.86, py);
    ctx.lineTo(px0 + pw * 0.86, py + H * 0.045);
    ctx.stroke();
    ctx.fillStyle = rgba(PALETTE.shadow, 0.36);
    if (family === 'machines') {
      ctx.beginPath();
      ctx.roundRect(px0 + pw * 0.28, py - H * 0.052, pw * 0.30, H * 0.052, 4);
      ctx.fill();
      ctx.beginPath();
      ctx.roundRect(px0 + pw * 0.56, py - H * 0.070, pw * 0.16, H * 0.022, 3);
      ctx.fill();
    } else if (family === 'data') {
      ctx.beginPath();
      ctx.roundRect(px0 + pw * 0.26, py - H * 0.050, pw * 0.34, H * 0.024, 3);
      ctx.fill();
      ctx.beginPath();
      ctx.roundRect(px0 + pw * 0.26, py - H * 0.024, pw * 0.34, H * 0.024, 3);
      ctx.fill();
    } else {
      ctx.beginPath();
      ctx.roundRect(px0 + pw * 0.24, py - H * 0.044, pw * 0.36, H * 0.044, 4);
      ctx.fill();
      ctx.strokeStyle = ivory;
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.arc(px0 + pw * 0.42, py - H * 0.022, H * 0.013, 0, Math.PI * 2);
      ctx.stroke();
    }
  }
  ctx.restore();
}
