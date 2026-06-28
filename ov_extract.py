#!/usr/bin/env python3
"""Extract ARM9 overlays from gtactw_jp.nds, decompress (BLZ) if needed."""
import struct, os, sys

ROM = 'gtactw_jp.nds'

def u32(b, o): return struct.unpack_from('<I', b, o)[0]

def header_info(raw):
    fat_off  = u32(raw, 0x48)
    fat_size = u32(raw, 0x4C)
    ovt9_off = u32(raw, 0x50)
    ovt9_sz  = u32(raw, 0x54)
    arm9_rom = u32(raw, 0x20)
    arm9_ram = u32(raw, 0x28)
    arm9_sz  = u32(raw, 0x2C)
    return dict(fat_off=fat_off, fat_size=fat_size, ovt9_off=ovt9_off,
                ovt9_sz=ovt9_sz, arm9_rom=arm9_rom, arm9_ram=arm9_ram, arm9_sz=arm9_sz)

def fat_entry(raw, fat_off, fid):
    o = fat_off + fid*8
    start = u32(raw, o); end = u32(raw, o+4)
    return start, end

def parse_ovt(raw, h):
    ents = []
    n = h['ovt9_sz'] // 32
    for i in range(n):
        o = h['ovt9_off'] + i*32
        (oid, ram, ramsz, bss, sis, sie, fid, comp) = struct.unpack_from('<8I', raw, o)
        comp_size = comp & 0xFFFFFF
        flag = (comp >> 24) & 0xFF
        ents.append(dict(idx=i, id=oid, ram=ram, ramsz=ramsz, bss=bss,
                         sis=sis, sie=sie, fid=fid, comp_size=comp_size, flag=flag))
    return ents

# ---- BLZ (backwards LZ) decompression used by NDS ARM9/overlays ----
def blz_decompress(data):
    data = bytearray(data)
    if len(data) < 8:
        return bytes(data)
    # footer: last 8 bytes
    enc_len_delta = struct.unpack_from('<I', data, len(data)-4)[0]
    # the 8-byte footer: u24 header_len (bytes from end that are valid encoded),
    # u8 ... actually format: [optional extra] then 8-byte footer:
    # bytes[-8:-5] = ? ; standard BLZ footer (Nintendo) is:
    #   u32 (bufferTopAndBottom)  -> at -8
    #   u32 (originalBottom = enc_len_delta) -> at -4
    buftop = struct.unpack_from('<I', data, len(data)-8)[0]
    # parse per CUE's blz:
    # the last 4 bytes = increase length of decompressed over compressed (delta)
    # bytes[-8] region: enc data length & header length
    delta = struct.unpack_from('<I', data, len(data)-4)[0]
    pak_len = len(data)
    # header length stored in top byte of buftop? Use CUE algorithm:
    # Actually:
    #   compressed_length (in lower 24 of the u32 at -8?) ...
    # Use well-known implementation:
    return _blz(data)

def _blz(data):
    # Based on CUE's BLZ decoder (GBA/NDS).
    inlength = len(data)
    crc = struct.unpack_from('<I', data, inlength-4)[0]
    # last 4 bytes: addition to length
    # bytes at [inlength-8 .. inlength-5]: combined header_len(8 bits) + enc_len(24)
    hdr = struct.unpack_from('<I', data, inlength-8)[0]
    enc_len = hdr & 0xFFFFFF
    hdr_len = (hdr >> 24) & 0xFF
    dec_len = inlength + crc
    # the not-encoded part is data[0:inlength-enc_len]
    # encoded part is data[inlength-enc_len : inlength-hdr_len], processed backwards.
    out = bytearray(dec_len)
    # copy raw (non-encoded) prefix
    raw_part = inlength - enc_len
    out[0:raw_part] = data[0:raw_part]
    # set up backward pointers
    inp = inlength - hdr_len     # read position (from end, moving down)
    outp = dec_len               # write position (from end)
    inend = inlength - enc_len   # stop reading here
    while outp > raw_part:
        inp -= 1
        flags = data[inp]
        for bit in range(8):
            if outp <= raw_part:
                break
            if (flags & 0x80) == 0:
                inp -= 1
                out[outp-1] = data[inp]
                outp -= 1
            else:
                inp -= 2
                info = (data[inp] << 8) | data[inp+1]
                length = (info >> 12) + 3
                disp = (info & 0xFFF) + 3
                for _ in range(length):
                    out[outp-1] = out[outp-1+disp]
                    outp -= 1
                    if outp <= raw_part:
                        break
            flags = (flags << 1) & 0xFF
    return bytes(out)

def main():
    raw = open(ROM, 'rb').read()
    h = header_info(raw)
    print("HEADER:")
    for k, v in h.items():
        print(f"  {k}=0x{v:x} ({v})")
    ents = parse_ovt(raw, h)
    print(f"\n{len(ents)} overlays")
    outdir = 'ov'
    os.makedirs(outdir, exist_ok=True)
    comp_count = 0
    rows = []
    for e in ents:
        start, end = fat_entry(raw, h['fat_off'], e['fid'])
        fdata = raw[start:end]
        is_comp = (e['flag'] & 0x01) == 1 and e['comp_size'] != 0 and e['comp_size'] <= len(fdata)
        dec = fdata
        status = 'raw'
        if is_comp:
            try:
                dec = _blz(fdata)
                status = 'blz'
                comp_count += 1
            except Exception as ex:
                status = f'blzfail:{ex}'
                dec = fdata
        open(f'{outdir}/ov{e["idx"]:03d}.bin', 'wb').write(dec)
        rows.append((e['idx'], e['ram'], len(fdata), len(dec), status, e['fid'], start, end))
    print(f"\ncompressed: {comp_count}")
    print(f"{'idx':>3} {'ram':>10} {'filesz':>8} {'decsz':>8} {'stat':>8} {'fid':>4} {'romstart':>10}")
    for r in rows[:20]:
        print(f"{r[0]:>3} 0x{r[1]:08x} {r[2]:>8} {r[3]:>8} {r[4]:>8} {r[5]:>4} 0x{r[6]:08x}")
    print("...")
    # ram address histogram
    from collections import Counter
    cnt = Counter(r[1] for r in rows)
    print("\nRAM base distribution (addr: count):")
    for addr, c in sorted(cnt.items()):
        print(f"  0x{addr:08x}: {c}")

if __name__ == '__main__':
    main()
