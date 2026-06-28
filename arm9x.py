import struct, collections
raw = open("gtactw_jp.nds", "rb").read()
u = lambda o: struct.unpack_from("<I", raw, o)[0]
a9off, a9ram, a9sz = u(0x20), u(0x28), u(0x2C)
print("arm9 rom 0x%x ram 0x%x size 0x%x" % (a9off, a9ram, a9sz))
data = raw[a9off:a9off + a9sz]
open("arm9_main.bin", "wb").write(data)
print("first16:", data[:16].hex())
print("last16 :", data[-16:].hex())
i = data.find(bytes.fromhex("2106c0de"))
print("nitro autoload marker (DEC00621) at:", i)
# distinct-byte ratio of a middle slice (compressed -> high)
mid = data[0x40000:0x40400]
print("distinct/1024 mid:", len(set(mid)))
