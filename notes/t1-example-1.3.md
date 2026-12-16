# T1 練習 1.3：JAL／JALR 返回位址寫回驗證

## 一、原始錯誤與修正

原始 InstructionDecode.scala 的 rd_source 選擇只將 JAL
判定為 Link，遺漏了 JALR。

因此，JALR 會選到 ALU 結果，而非返回位址 PC + 4。
先前 T1DecodeSpec 已顯示 JALR 的 rd_source 實際為 Alu，
預期則為 Link。

修正邏輯為：

```scala
d.rd_source := Mux(
  d.load,
  RdSource.Load,
  Mux(d.jal || d.jalr, RdSource.Link, RdSource.Alu)
)
```

JAL 和 JALR 都必須選擇 Link。ALU 計算的跳躍目標，
與寫回 rd 的返回位址具有不同用途。

以下紀錄驗證的是修正後的行為。

## 二、驗證方式

使用自己實作的正常 T1 模型執行 jit：

```bash
make -C 1-single-cycle sim RAM_BYTES=4194304 UART_DIVIDER=16 MUTANT= \
  ELF=../build/sw/mycpu/rv32i/jit.elf \
  SIM_ARGS=+retire-log=../build/t1-example-jump.log
```

結果為：

```text
jit: generated code returned 42
cycles=932 instret=932
```

程式刻意回傳 42，因此 make 顯示 Error 42 是預期結果。

以下 cycle0 採用從 0 開始的週期編號。

## 三、JAL 的逐週期證據

```text
cycle0=32 pc=80000038 inst=00c000ef next=80000044 rd=1 val=8000003c mem=- csr=- trap=- halt=0 mip=-
cycle0=33 pc=80000044 inst=fe010113 next=80000048 rd=2 val=803fffe0 mem=- csr=- trap=- halt=0 mip=-
```

cycle 32：

- 目前 PC 為 0x80000038。
- JAL 的返回位址為 PC + 4 = 0x8000003c。
- rd=1 表示寫入 x1，也就是 ra。
- val=0x8000003c，符合返回位址。
- next=0x80000044，表示跳躍目標。

cycle 33：

- 實際 PC 已變成 0x80000044。
- 證明下一週期確實從跳躍目標執行。

## 四、JALR 的逐週期證據

```text
cycle0=46 pc=80000078 inst=000780e7 next=8000204c rd=1 val=8000007c mem=- csr=- trap=- halt=0 mip=-
cycle0=47 pc=8000204c inst=02800513 next=80002050 rd=10 val=00000028 mem=- csr=- trap=- halt=0 mip=-
```

cycle 46：

- 目前 PC 為 0x80000078。
- JALR 的返回位址為 PC + 4 = 0x8000007c。
- rd=1、val=0x8000007c，表示 ra 正確收到返回位址。
- 跳躍目標則是另一個位址 0x8000204c。

cycle 47：

- 實際 PC 為 0x8000204c，與前一筆 next 相同。
- 目標指令將 a0 設為 40，紀錄顯示 rd=10、val=0x28。

這個案例清楚區分了：

- 跳躍目標：0x8000204c
- 返回位址：0x8000007c

依原始錯誤邏輯，JALR 會選擇 ALU 目標作為寫回來源。
修正後的實測紀錄則顯示，寫回值正確選用了 PC + 4。

## 五、訊號與紀錄的對應

RTL 的資料路徑為：

1. InstructionDecode 將 JAL／JALR 的 rd_source 設為 Link。
2. WriteBack 選擇 pc_plus4 作為寫回資料。
3. 指令 commit 時，寫入目的暫存器。
4. retire-log 的 rd、val 記錄實際寫回結果。

retire-log 直接觀察到的是 rd 與 val。
內部 rd_source 的說明則來自 RTL 資料路徑分析。

## 六、證據檔案

- 執行輸出：build/t1-example-jump-run.log
- 完整指令紀錄：build/t1-example-jump.log
- 跳躍紀錄摘錄：build/t1-example-jump-excerpt.log
