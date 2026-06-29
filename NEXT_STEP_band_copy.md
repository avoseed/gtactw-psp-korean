# NEXT STEP — trace the 4bpp-tile → dialogue-band copy/scale loop

> Brief for the Claude Code session. Goal: find and patch the routine that drops
> source columns **{5,6,7}** when copying glyph tiles to the on-screen dialogue band.
> This is the readability bottleneck (auto horizontal compression). See `FINDINGS.md`,
> `HANDOFF.md` for everything already proven.

## What is already known (don't re-derive)
- Glyph blitter family in ARM9 main (**ARM mode**, base `0x02000000`), ~`0x02000C80–0x020015F4`.
  - 8-row dialogue blitter inner load `ldrb r1,[fp],#1` @ **0x02000D64** (logged PC 0x02000D6C).
  - It packs columns 1:1 into 8 row-registers r2..r9 and writes **8x8 4bpp tiles (32B)** with
    `stmeq ip!,{r2-r9}`, advancing `ip`. **No column is dropped here** — read/pack is column-1:1.
- Therefore the `{5,6,7}` drop happens **downstream**: a copy/scale routine that reads those
  4bpp tiles (the blitter's output buffer at runtime `ip`) and writes the dialogue band.
  That routine is **not yet located**.
- Horizontal map already measured (RULER probe): src cols `{0,1,2,3,4,8,9}` survive,
  `{5,6,7}` dropped; +5 = blank, +6 = src8, +7 = src9. Vertical is 1:1.

## Goal
1. Locate the downstream copy/scale routine.
2. Identify the exact x-step / stride / column-select instruction(s) causing the drop.
3. Propose an in-place byte patch making the copy 1:1 (10-wide), per the safe build method
   in `HANDOFF.md` (glyph-pixel-bytes-only patch is the only stable build path).

## Method A — static (capstone)
Start from the blitter and walk OUTWARD, not inward:
- `py disasm.py dump arm9 0 0x02000C80 200` — read the whole blitter family.
- Find where the blitter **returns** (its `bx lr` / `ldmia ...,{..pc}`), then find the **caller**.
  The caller sets up `ip` (the tile output buffer) and almost certainly calls the band-copy
  next, or passes the buffer to it. Disasm the caller; follow the buffer pointer to its consumer.
- In the consumer, look for the `{5,6,7}` signature: a loop whose x-index skips 3 of every ~8,
  e.g. `add rX,rX,#5` after emitting 5, or a column table, or `cmp #5`/`cmp #8` gating.
  `disasm.py scan` already flags `cmp #5/#7/#8` idiom clusters — re-run and inspect new clusters.

## Method B — dynamic (DeSmuME Lua, recommended per HANDOFF)
Static is hampered by base-relative addressing, so trap it live. Two phases:

**Phase 1 — discover the band write address.** Reuse the proven read-trap idea in reverse.
Drop `ctw_band_trap.lua` (provided alongside this file) in, open the ROM, load the script.
It auto-mashes A to the intro dialogue (same as `ctw_trap_auto.lua`) and watches WRITES over
the candidate dialogue-band region, logging the writing PCs in the **same format** that
`analyze_log.py` already parses.

**Phase 2 — resolve.** `py analyze_log.py ctw_band_pc.log` → top writing PCs → function + disasm.
The dominant writer during a dialogue line is the copy/scale loop. Cross-check it is NOT inside
0x02000C80–0x020015F4 (that's the blitter, expected). The new PC is the target.

## Verify
Once the column-drop instruction is found, apply the in-place patch, boot in DeSmuME, and
compare the intro line "親父が死んだ... クーロンで暗殺された。" — cols 5-7 should now render.
Record the patched address + before/after bytes in `FINDINGS.md`.
