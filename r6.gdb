set pagination off
set architecture arm
target remote 127.0.0.1:3333
break *0x020064fc
continue
printf "=== layout entry ===\n"
printf "r0(char ptr)=0x%08x r1=0x%08x r2=0x%08x r3(x)=0x%08x\n", $r0, $r1, $r2, $r3
printf "stack args [sp+0x20]=r6? [sp+0x24]=r7 [sp+0x28]=height:\n"
x/4xw $sp+0x20
break *0x0200653a
continue
printf "=== 1st render: r5(x)=%d r6=%d r7=0x%08x ===\n", $r5, $r6, $r7
break *0x02006546
continue
printf "=== 2nd render: r5(x)=%d r6=%d -> x2=r5+r6=%d ===\n", $r5, $r6, $r5+$r6
detach
quit
