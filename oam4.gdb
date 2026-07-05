set pagination off
set architecture arm
target remote 127.0.0.1:3333
dump binary memory E:/tmp/oam_m.bin 0x07000000 0x07000400
dump binary memory E:/tmp/oam_s.bin 0x07000400 0x07000800
x/1i $pc
detach
quit
