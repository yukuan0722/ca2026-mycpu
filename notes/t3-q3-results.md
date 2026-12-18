# T3.Q3 — Measurement results

Student ID: Q36141210

Prediction commit: d2d2f4b, pushed before measurement.

## Configuration

Programs countdiv and countdivlate, RV32IM_Zicsr.
DIV_LATENCY=34, TICK_DIVISOR=1, normal model.

## Measured window

| Counter | countdiv | countdivlate |
| --- | ---: | ---: |
| mcycle | 346 | 347 |
| minstret | 74 | 75 |
| Event 1 | 272 | 272 |
| Event 2 | 9 | 9 |
| Events 3 through 8 | 0 each | 0 each |

All counter predictions match.

Event 2 consists of one call, seven taken loop branches and one return.
The eighth loop branch is not taken.

Eight divisions cause 8*34 = 272 waiting cycles.
The baseline has 74 retired instructions, so mcycle is 74+272 = 346.

The release instruction is excluded because the old inhibit bits are set.
The freeze instruction is included because the old inhibit bits are clear.
Adding NOP before the freeze adds one cycle and one retired instruction,
without adding a transfer, trap or waiting event.

The partition identities are exact:
346 - 74 = 272, and 347 - 75 = 272.

## Arithmetic correction

The original prediction incorrectly stated a result of 611.
The correct quotient sum is:

14 + 28 + 42 + 57 + 71 + 85 + 100 + 114 = 511 = 0x000001ff.

The expected.txt files generated before measurement already contain
000001ff, and both measured outputs match them.
The original prediction is preserved; its arithmetic error is documented here.

## Whole-run validation

countdiv: 12647 cycles, 11083 retired instructions.
countdivlate: 12648 cycles, 11084 retired instructions.

Both complete traces agree with the golden model and exit with zero.
The added NOP also increases both whole-run counts by one.

The first replay command used relative paths that the forked runner
could not resolve. Replaying the existing files with absolute paths
succeeded; no new simulation was needed.

## Recorded evidence: t3-q3-countdiv.log

```text
make: Entering directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
/home/lin/ca2026/ca2026-mycpu/build/t3/Vsim +elf=../build/t3-q3/sw/mycpu/rv32im_zicsr/countdiv.elf +max-cycles=500000000 +stamp='id=Q36141210 email=linmusic2017@gmail.com head=d2d2f4bc8552+ nonce=856f9f8296db' +retire-log=../build/t3-q3-countdiv-retire.log
work: 000001ff
perf: mcycle 346
perf: minstret 74
perf: event 1 (divider busy) 272
perf: event 2 (taken branch or jump) 9
perf: event 3 (trap taken) 0
perf: event 4 (load-use stall) 0
perf: event 5 (flush bubble) 0
perf: event 6 (I-side wait) 0
perf: event 7 (D-side wait) 0
perf: event 8 (other) 0
partition: mcycle - minstret equals the sum of events 1, 4, 5, 6, 7, 8
traps in the loop: 0
taken branches counted: yes
cycles=12647 instret=11083
make: Leaving directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
```

## Recorded evidence: t3-q3-countdivlate.log

```text
make: Entering directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
/home/lin/ca2026/ca2026-mycpu/build/t3/Vsim +elf=../build/t3-q3/sw/mycpu/rv32im_zicsr/countdivlate.elf +max-cycles=500000000 +stamp='id=Q36141210 email=linmusic2017@gmail.com head=d2d2f4bc8552+ nonce=8513ff1e758b' +retire-log=../build/t3-q3-countdivlate-retire.log
work: 000001ff
perf: mcycle 347
perf: minstret 75
perf: event 1 (divider busy) 272
perf: event 2 (taken branch or jump) 9
perf: event 3 (trap taken) 0
perf: event 4 (load-use stall) 0
perf: event 5 (flush bubble) 0
perf: event 6 (I-side wait) 0
perf: event 7 (D-side wait) 0
perf: event 8 (other) 0
partition: mcycle - minstret equals the sum of events 1, 4, 5, 6, 7, 8
traps in the loop: 0
taken branches counted: yes
cycles=12648 instret=11084
make: Leaving directory '/home/lin/ca2026/ca2026-mycpu/3-csr-trap'
```

## Recorded evidence: t3-q3-cosim-fixed.log

```text
[info] welcome to sbt 1.13.1 (Ubuntu Java 17.0.21.1)
[info] loading settings for project ca2026-mycpu-build from plugins.sbt...
[info] loading project definition from /home/lin/ca2026/ca2026-mycpu/project
[info] loading settings for project root from build.sbt...
[info] set current project to ca2026-mycpu (in build file:/home/lin/ca2026/ca2026-mycpu/)
[info] running (fork) mycpu.csrtrap.RetireLogCheck --tick=1 --stalls /home/lin/ca2026/ca2026-mycpu/build/t3-q3/sw/mycpu/rv32im_zicsr/countdiv.elf /home/lin/ca2026/ca2026-mycpu/build/t3-q3-countdiv-retire.log /home/lin/ca2026/ca2026-mycpu/build/t3-q3/sw/mycpu/rv32im_zicsr/countdivlate.elf /home/lin/ca2026/ca2026-mycpu/build/t3-q3-countdivlate-retire.log
[info] PASS countdiv: 11083 records in 12647 cycles (1564 without a record) agree with the golden model, exit 0
[info] PASS countdivlate: 11084 records in 12648 cycles (1564 without a record) agree with the golden model, exit 0
[success] Total time: 3 s, completed Dec 18, 2026, 5:16:04 PM
```

## Recorded evidence: t3-q3-disassembly.log

```text

countdiv
80000044 <work>:
80000044:	80002637          	lui	a2,0x80002
80000048:	04060613          	addi	a2,a2,64 # 80002040 <data>
8000004c:	00000793          	li	a5,0
80000050:	00000513          	li	a0,0
80000054:	80002837          	lui	a6,0x80002
80000058:	00800593          	li	a1,8
8000005c:	00279713          	slli	a4,a5,0x2
80000060:	00e60733          	add	a4,a2,a4
80000064:	00072703          	lw	a4,0(a4)
80000068:	06082683          	lw	a3,96(a6) # 80002060 <divisor>
8000006c:	00178793          	addi	a5,a5,1
80000070:	02d75733          	divu	a4,a4,a3
80000074:	00e50533          	add	a0,a0,a4
80000078:	feb792e3          	bne	a5,a1,8000005c <work+0x18>
8000007c:	00008067          	ret

21-80000034:	00000593          	li	a1,0
22-80000038:	048000ef          	jal	80000080 <main>
23-8000003c:	4e8000ef          	jal	80000524 <exit>
24-80000040:	0000006f          	j	80000040 <_start+0x40>
25-
26:80000044 <work>:
27-80000044:	80002637          	lui	a2,0x80002
28-80000048:	04060613          	addi	a2,a2,64 # 80002040 <data>
29-8000004c:	00000793          	li	a5,0
30-80000050:	00000513          	li	a0,0
31-80000054:	80002837          	lui	a6,0x80002
--
35-80000064:	00072703          	lw	a4,0(a4)
36-80000068:	06082683          	lw	a3,96(a6) # 80002060 <divisor>
37-8000006c:	00178793          	addi	a5,a5,1
38-80000070:	02d75733          	divu	a4,a4,a3
39-80000074:	00e50533          	add	a0,a0,a4
40:80000078:	feb792e3          	bne	a5,a1,8000005c <work+0x18>
41-8000007c:	00008067          	ret
42-
43-80000080 <main>:
44-80000080:	f8010113          	addi	sp,sp,-128
45-80000084:	06812c23          	sw	s0,120(sp)
--
54-800000a8:	05812c23          	sw	s8,88(sp)
55-800000ac:	05912a23          	sw	s9,84(sp)
56-800000b0:	05a12823          	sw	s10,80(sp)
57-800000b4:	05b12623          	sw	s11,76(sp)
58-800000b8:	7fd00413          	li	s0,2045
59:800000bc:	32041073          	csrw	mcountinhibit,s0
60-800000c0:	00100993          	li	s3,1
61-800000c4:	32399073          	csrw	mhpmevent3,s3
62-800000c8:	00200793          	li	a5,2
63-800000cc:	32479073          	csrw	mhpmevent4,a5
64-800000d0:	00300793          	li	a5,3
--
82-80000118:	b0679073          	csrw	mhpmcounter6,a5
83-8000011c:	b0779073          	csrw	mhpmcounter7,a5
84-80000120:	b0879073          	csrw	mhpmcounter8,a5
85-80000124:	b0979073          	csrw	mhpmcounter9,a5
86-80000128:	b0a79073          	csrw	mhpmcounter10,a5
87:8000012c:	32079073          	csrw	mcountinhibit,a5
88:80000130:	f15ff0ef          	jal	80000044 <work>
89-80000134:	00050593          	mv	a1,a0
90:80000138:	32041073          	csrw	mcountinhibit,s0
91-8000013c:	b00027f3          	csrr	a5,mcycle
92-80000140:	00f12223          	sw	a5,4(sp)
93-80000144:	b02027f3          	csrr	a5,minstret
94-80000148:	00f12423          	sw	a5,8(sp)
95-8000014c:	b0302473          	csrr	s0,mhpmcounter3
--
158-80000248:	ca058593          	addi	a1,a1,-864 # 80001ca0 <__platform_end+0x128>
159-8000024c:	80002537          	lui	a0,0x80002
160-80000250:	d5050513          	addi	a0,a0,-688 # 80001d50 <__platform_end+0x1d8>
161-80000254:	771000ef          	jal	800011c4 <printf>
162-80000258:	00000793          	li	a5,0
163:8000025c:	32079073          	csrw	mcountinhibit,a5
164-80000260:	408989b3          	sub	s3,s3,s0
165-80000264:	07c12083          	lw	ra,124(sp)
166-80000268:	07812403          	lw	s0,120(sp)
167-8000026c:	07412483          	lw	s1,116(sp)
168-80000270:	07012903          	lw	s2,112(sp)
--
1647-80001914:	0e00006f          	j	800019f4 <hpm_start>
1648-	...
1649-
1650-80001948 <bench_mark_stop>:
1651-80001948:	7fd00793          	li	a5,2045
1652:8000194c:	32079073          	csrw	mcountinhibit,a5
1653-80001950:	100017b7          	lui	a5,0x10001
1654-80001954:	00200713          	li	a4,2
1655-80001958:	00e7ac23          	sw	a4,24(a5) # 10001018 <_start-0x6fffefe8>
1656-8000195c:	1980006f          	j	80001af4 <hpm_report>
1657-	...
--
1678-800019ec:	03f00513          	li	a0,63
1679-800019f0:	ed9ff06f          	j	800018c8 <platform_exit>
1680-
1681-800019f4 <hpm_start>:
1682-800019f4:	7fd00793          	li	a5,2045
1683:800019f8:	32079073          	csrw	mcountinhibit,a5
1684-800019fc:	3230d073          	csrwi	mhpmevent3,1
1685-80001a00:	32415073          	csrwi	mhpmevent4,2
1686-80001a04:	3251d073          	csrwi	mhpmevent5,3
1687-80001a08:	32625073          	csrwi	mhpmevent6,4
1688-80001a0c:	3272d073          	csrwi	mhpmevent7,5
--
1707-80001a58:	b8801073          	csrw	mhpmcounter8h,zero
1708-80001a5c:	b0901073          	csrw	mhpmcounter9,zero
1709-80001a60:	b8901073          	csrw	mhpmcounter9h,zero
1710-80001a64:	b0a01073          	csrw	mhpmcounter10,zero
1711-80001a68:	b8a01073          	csrw	mhpmcounter10h,zero
1712:80001a6c:	32001073          	csrw	mcountinhibit,zero
1713-80001a70:	00008067          	ret
1714-80001a74:	6570                	.insn	2, 0x6570
1715-80001a76:	6672                	.insn	2, 0x6672
1716-80001a78:	203a                	.insn	2, 0x203a
1717-80001a7a:	7068                	.insn	2, 0x7068

countdivlate
80000044 <work>:
80000044:	80002637          	lui	a2,0x80002
80000048:	04460613          	addi	a2,a2,68 # 80002044 <data>
8000004c:	00000793          	li	a5,0
80000050:	00000513          	li	a0,0
80000054:	80002837          	lui	a6,0x80002
80000058:	00800593          	li	a1,8
8000005c:	00279713          	slli	a4,a5,0x2
80000060:	00e60733          	add	a4,a2,a4
80000064:	00072703          	lw	a4,0(a4)
80000068:	06482683          	lw	a3,100(a6) # 80002064 <divisor>
8000006c:	00178793          	addi	a5,a5,1
80000070:	02d75733          	divu	a4,a4,a3
80000074:	00e50533          	add	a0,a0,a4
80000078:	feb792e3          	bne	a5,a1,8000005c <work+0x18>
8000007c:	00008067          	ret

21-80000034:	00000593          	li	a1,0
22-80000038:	048000ef          	jal	80000080 <main>
23-8000003c:	4ec000ef          	jal	80000528 <exit>
24-80000040:	0000006f          	j	80000040 <_start+0x40>
25-
26:80000044 <work>:
27-80000044:	80002637          	lui	a2,0x80002
28-80000048:	04460613          	addi	a2,a2,68 # 80002044 <data>
29-8000004c:	00000793          	li	a5,0
30-80000050:	00000513          	li	a0,0
31-80000054:	80002837          	lui	a6,0x80002
--
35-80000064:	00072703          	lw	a4,0(a4)
36-80000068:	06482683          	lw	a3,100(a6) # 80002064 <divisor>
37-8000006c:	00178793          	addi	a5,a5,1
38-80000070:	02d75733          	divu	a4,a4,a3
39-80000074:	00e50533          	add	a0,a0,a4
40:80000078:	feb792e3          	bne	a5,a1,8000005c <work+0x18>
41-8000007c:	00008067          	ret
42-
43-80000080 <main>:
44-80000080:	f8010113          	addi	sp,sp,-128
45-80000084:	06812c23          	sw	s0,120(sp)
--
54-800000a8:	05812c23          	sw	s8,88(sp)
55-800000ac:	05912a23          	sw	s9,84(sp)
56-800000b0:	05a12823          	sw	s10,80(sp)
57-800000b4:	05b12623          	sw	s11,76(sp)
58-800000b8:	7fd00413          	li	s0,2045
59:800000bc:	32041073          	csrw	mcountinhibit,s0
60-800000c0:	00100993          	li	s3,1
61-800000c4:	32399073          	csrw	mhpmevent3,s3
62-800000c8:	00200793          	li	a5,2
63-800000cc:	32479073          	csrw	mhpmevent4,a5
64-800000d0:	00300793          	li	a5,3
--
82-80000118:	b0679073          	csrw	mhpmcounter6,a5
83-8000011c:	b0779073          	csrw	mhpmcounter7,a5
84-80000120:	b0879073          	csrw	mhpmcounter8,a5
85-80000124:	b0979073          	csrw	mhpmcounter9,a5
86-80000128:	b0a79073          	csrw	mhpmcounter10,a5
87:8000012c:	32079073          	csrw	mcountinhibit,a5
88:80000130:	f15ff0ef          	jal	80000044 <work>
89-80000134:	00050593          	mv	a1,a0
90-80000138:	00000013          	nop
91:8000013c:	32041073          	csrw	mcountinhibit,s0
92-80000140:	b00027f3          	csrr	a5,mcycle
93-80000144:	00f12223          	sw	a5,4(sp)
94-80000148:	b02027f3          	csrr	a5,minstret
95-8000014c:	00f12423          	sw	a5,8(sp)
96-80000150:	b0302473          	csrr	s0,mhpmcounter3
--
159-8000024c:	ca458593          	addi	a1,a1,-860 # 80001ca4 <__platform_end+0x128>
160-80000250:	80002537          	lui	a0,0x80002
161-80000254:	d5450513          	addi	a0,a0,-684 # 80001d54 <__platform_end+0x1d8>
162-80000258:	771000ef          	jal	800011c8 <printf>
163-8000025c:	00000793          	li	a5,0
164:80000260:	32079073          	csrw	mcountinhibit,a5
165-80000264:	408989b3          	sub	s3,s3,s0
166-80000268:	07c12083          	lw	ra,124(sp)
167-8000026c:	07812403          	lw	s0,120(sp)
168-80000270:	07412483          	lw	s1,116(sp)
169-80000274:	07012903          	lw	s2,112(sp)
--
1648-80001918:	0e00006f          	j	800019f8 <hpm_start>
1649-	...
1650-
1651-8000194c <bench_mark_stop>:
1652-8000194c:	7fd00793          	li	a5,2045
1653:80001950:	32079073          	csrw	mcountinhibit,a5
1654-80001954:	100017b7          	lui	a5,0x10001
1655-80001958:	00200713          	li	a4,2
1656-8000195c:	00e7ac23          	sw	a4,24(a5) # 10001018 <_start-0x6fffefe8>
1657-80001960:	1980006f          	j	80001af8 <hpm_report>
1658-	...
--
1679-800019f0:	03f00513          	li	a0,63
1680-800019f4:	ed9ff06f          	j	800018cc <platform_exit>
1681-
1682-800019f8 <hpm_start>:
1683-800019f8:	7fd00793          	li	a5,2045
1684:800019fc:	32079073          	csrw	mcountinhibit,a5
1685-80001a00:	3230d073          	csrwi	mhpmevent3,1
1686-80001a04:	32415073          	csrwi	mhpmevent4,2
1687-80001a08:	3251d073          	csrwi	mhpmevent5,3
1688-80001a0c:	32625073          	csrwi	mhpmevent6,4
1689-80001a10:	3272d073          	csrwi	mhpmevent7,5
--
1708-80001a5c:	b8801073          	csrw	mhpmcounter8h,zero
1709-80001a60:	b0901073          	csrw	mhpmcounter9,zero
1710-80001a64:	b8901073          	csrw	mhpmcounter9h,zero
1711-80001a68:	b0a01073          	csrw	mhpmcounter10,zero
1712-80001a6c:	b8a01073          	csrw	mhpmcounter10h,zero
1713:80001a70:	32001073          	csrw	mcountinhibit,zero
1714-80001a74:	00008067          	ret
1715-80001a78:	6570                	.insn	2, 0x6570
1716-80001a7a:	6672                	.insn	2, 0x6672
1717-80001a7c:	203a                	.insn	2, 0x203a
1718-80001a7e:	7068                	.insn	2, 0x7068
```
