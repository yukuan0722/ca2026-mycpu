# T1 Q3：Dhrystone 迴圈成本與計數器分析

- 學號：Q36141210
- 迴圈次數：500、1700
- 事前預測 commit：4de9faa
- 模型：正常 T1，RAM 4 MiB，UART_DIVIDER=16
- 主控台：SimCtrl
- 指令集：RV32I
- Dhrystone 主要編譯選項：-O2 -fno-inline -fno-builtin

## 一、實驗指令

從專案根目錄分別建置兩個版本：

```bash
make -C software dhrystone LOOPS=500 CONSOLE_UART=0 BUILD=../build/loops500

make -C software dhrystone LOOPS=1700 CONSOLE_UART=0 BUILD=../build/loops1700
```

使用預設容量的模型：

```bash
make -C 1-single-cycle verilator RAM_BYTES=4194304 UART_DIVIDER=16 MUTANT=
```

執行 500 次版本，保存指令紀錄：

```bash
make -C 1-single-cycle sim RAM_BYTES=4194304 UART_DIVIDER=16 MUTANT= \
  ELF=../build/loops500/sw/mycpu/rv32i/dhrystone.elf \
  SIM_ARGS=+retire-log=../build/t1-q3-500-retire.log
```

執行 1700 次版本：

```bash
make -C 1-single-cycle sim RAM_BYTES=4194304 UART_DIVIDER=16 MUTANT= \
  ELF=../build/loops1700/sw/mycpu/rv32i/dhrystone.elf
```

## 二、測量結果

兩個版本均顯示 check: PASS。

| 項目 | LOOPS=500 | LOOPS=1700 |
|---|---:|---:|
| perf: cycles | 244583 | 831383 |
| perf: instret | 244582 | 831382 |
| perf: cycles/loop | 489 | 489 |
| 整段 cycles | 276699 | 864123 |
| 整段 instret | 276699 | 864123 |

以下使用 perf: cycles 分析計時區間。

## 三、每次迴圈與固定成本

設計時區間的週期數為：

C(N) = a × N + b

由兩次測量得到：

a = (831383 - 244583) / (1700 - 500)
  = 586800 / 1200
  = 489 cycles/loop

固定成本為：

b = 244583 - 489 × 500
  = 83 cycles

因此，這兩個測量點符合：

perf cycles = 489 × N + 83

相同方式計算 instret，得到：

perf instret = 489 × N + 82

## 四、與程式輸出的 cycles/loop 比較

程式直接將計時區間的 cycles 除以 LOOPS，採用整數除法。

500 次：

244583 / 500 = 489.166
整數結果為 489。

1700 次：

831383 / 1700 ≈ 489.0488
整數結果也為 489。

兩者均與由兩次測量差值算出的每迴圈成本 489 一致。

## 五、從 retire-log 解釋計數器差 1

這次所有計數器高 32 bits 的讀取值均為 0，
因此可以直接對照低 32 bits 的讀取值。

| 讀取項目 | MMIO 位址 | cycle0 | record1 | 讀取值（十進位） |
|---|---|---:|---:|---:|
| 開始的 CYCLE | 0x10001008 | 11051 | 11052 | 11051 |
| 開始的 INSTRET | 0x10001010 | 11091 | 11092 | 11091 |
| 結束的 CYCLE | 0x10001008 | 255634 | 255635 | 255634 |
| 結束的 INSTRET | 0x10001010 | 255673 | 255674 | 255673 |

cycle0 從 0 開始編號，record1 從 1 開始編號。

由實際讀取值計算：

perf cycles = 255634 - 11051 = 244583

perf instret = 255673 - 11091 = 244582

開始時，兩次低位讀取的指令記錄序號相距：

11092 - 11052 = 40

若不包含兩端的讀取指令，中間有 39 筆指令記錄。

結束時，兩次低位讀取的指令記錄序號相距：

255674 - 255635 = 39

若不包含兩端的讀取指令，中間有 38 筆指令記錄。

因此，CYCLE 的測量區間比 INSTRET 早開始 40 個週期，
但只早結束 39 個週期，區間長度便多出：

40 - 39 = 1 個週期

這正好解釋：

244583 - 244582 = 1

## 六、與事前預測比較

兩次測量符合迴圈次數與計時區間成本的線性模型。
由差值求得每次迴圈成本為 489 cycles，固定週期成本為 83。

兩次 perf: cycles 都比 perf: instret 多 1，
差值沒有隨 LOOPS 改變。

整段執行的 cycles 與 instret 則完全相等。
retire-log 顯示，perf 的差值來自兩種計數器讀取區間的差異，
而非 CPU 硬體停等。

## 七、實驗紀錄

- 500 次輸出：build/t1-q3-500.log
- 1700 次輸出：build/t1-q3-1700.log
- 500 次指令紀錄：build/t1-q3-500-retire.log
- 計數器讀取摘錄：build/t1-q3-counter-reads.log
- 事前預測：notes/t1-q3.md