set pagination off
set architecture arm
target remote 127.0.0.1:3333
break *0x02006638
continue
printf "orchestrator caller LR=0x%08x  args r0=0x%08x r1=0x%08x r2=0x%08x r3=0x%08x\n", $lr, $r0, $r1, $r2, $r3
detach
quit
