set pagination off
set architecture arm
target remote 127.0.0.1:3333
break *0x021375d8
continue
printf "입력함수 리턴: r0=0x%08x r1=0x%08x r2=0x%08x r3=0x%08x\n", $r0, $r1, $r2, $r3
printf "KEYINPUT 실제="
x/1hx 0x04000130
continue
printf "리턴2: r0=0x%08x\n", $r0
detach
quit
