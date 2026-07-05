set pagination off
set architecture arm
target remote 127.0.0.1:3333
break *0x020064fc
continue
printf "layout caller LR=0x%08x\n", $lr
x/12i $lr-24
detach
quit
