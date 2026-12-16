# T1 Q1：UART 作為主控台的實驗結果

- 學號：Q36141210
- 指定參數：UART_DIVIDER=43
- 第二次實驗參數：UART_DIVIDER=1
- divider＝43 的事前預測 commit：a933f2c
- divider＝1 的事前預測 commit：f1ba002

## 一、實驗目的

比較 strings 使用 SimCtrl 與 UART 輸出時的執行成本，分析：

1. CPU 是否因 UART 請求而停住等待。
2. cycles 與 instret 是否相等。
3. 額外指令來自哪些工作。
4. 改變 UART_DIVIDER 後，測量結果是否符合事前預測。

## 二、實驗指令

以下指令皆從專案根目錄執行。

先將 strings 建置成 UART 主控台版本，使用獨立的建置目錄：

```bash
make -C software strings CONSOLE_UART=1 BUILD=../build/uart
```

建置並執行 divider＝43 的模型：

```bash
make -C 1-single-cycle verilator UART_DIVIDER=43 MUTANT=

make -C 1-single-cycle sim UART_DIVIDER=43 MUTANT= \
  ELF=../build/uart/sw/mycpu/rv32i/strings.elf
```

第二次實驗沿用相同的 UART 版程式，只改變硬體參數：

```bash
make -C 1-single-cycle verilator UART_DIVIDER=1 MUTANT=

make -C 1-single-cycle sim UART_DIVIDER=1 MUTANT= \
  ELF=../build/uart/sw/mycpu/rv32i/strings.elf
```

SimCtrl 基準值來自先前 test-programs 中的 strings 執行結果。

## 三、測量結果

三種設定的 strings 輸出均正確。

| 主控台設定 | cycles | instret | cycles − instret |
|---|---:|---:|---:|
| SimCtrl | 33624 | 33624 | 0 |
| UART，divider＝43 | 110699 | 110699 | 0 |
| UART，divider＝1 | 36408 | 36408 | 0 |

divider＝43 比 SimCtrl 多執行：

110699 − 33624 = 77075 條指令

同時也多花費 77075 個週期。

因此，這些增加量來自額外執行的指令，而非 CPU 停住、沒有指令完成的硬體等待。

## 四、為什麼 cycles 仍等於 instret？

software/runtime/uart.c 的 uart_putc 會先檢查傳送佇列是否有空間：

```c
void uart_putc(uint8_t c)
{
    while (!(uart_status() & UART_STATUS_TX_READY))
        ;
    mmio_write32(UART_BASE + UART_TXDATA, c);
}
```

當 TX_READY 為 0，程式會反覆讀取 STATUS；只有確認有空間後，
才會寫入 TXDATA。

UART 硬體讀取 STATUS 時會當拍回應。當前 T1 程式也沒有其他
傳送者會在檢查後占用該空間，因此寫入 TXDATA 時可以被接受。

輪詢期間，CPU 仍持續完成讀取、位元運算、寫入 overrun 與分支
指令，cycles 和 instret 都會增加。

兩次 UART 實驗皆測得 cycles＝instret，符合事前預測：
UART 造成的 CPU 硬體等待為 0 個週期。

## 五、額外指令的來源

### 1. 每個字元的固定成本

依反組譯結果：

| 輸出路徑 | 每個字元的固定指令數 |
|---|---:|
| SimCtrl 的 platform_putchar | 4 |
| UART 的 platform_putchar | 2 |
| uart_putc：初始化、一次成功檢查、寫入及返回 | 14 |

因此，UART 路徑每個字元的固定成本是：

2 + 14 = 16 條指令

相較於 SimCtrl，每個字元固定增加：

16 − 4 = 12 條指令

strings 共輸出 232 bytes，包含換行，因此固定增加：

232 × 12 = 2784 條指令

若沒有額外失敗輪詢，預期總指令數為：

33624 + 2784 = 36408

### 2. 額外失敗輪詢的成本

uart_putc 的輪詢迴圈位於 0x8000133c～0x80001354，
每輪包含 7 條指令：

```text
lw
andi
or
or
andi
sw
beqz
```

其中 sw 是保存 RAM 中的 overrun，真正寫入 UART TXDATA 的
指令位於迴圈外。

divider＝43 的實測值扣除固定成本後：

110699 − 36408 = 74291 條指令

因此，額外失敗輪詢次數為：

74291 ÷ 7 = 10613 次

第一次實驗可完整拆解為：

110699 = 33624 + 232 × 12 + 10613 × 7

## 六、第二次預測與實測比較

第二個參數選擇 UART_DIVIDER=1。

UART 每個字元包含起始位、8 個資料位與停止位，共 10 個 bits。
divider＝1 時，這些位元的傳輸需要 10 個週期。

軟體每個字元的固定輸出路徑已有 16 條指令，另外還有呼叫者
的工作，因此預測 UART 能在下一次字元寫入前處理前一個字元，
不會產生額外失敗輪詢。

事前預測為：

- cycles = 36408
- instret = 36408

實際測量為：

- cycles = 36408
- instret = 36408

兩個計數均與事前預測完全一致。

## 七、若不讀 STATUS，直接寫 TXDATA

若程式直接寫入 TXDATA，當傳送佇列已滿時，正確的 UART 硬體
會扣住寫入請求，直到有空間才接受並回應。

因此：

1. 移除狀態檢查與輪詢，可減少軟體執行的指令數。
2. 若寫入時佇列已滿，CPU 會停住等待，此時 cycles 增加，
   instret 暫時不增加。
3. 總 cycles 如何改變，仍取決於傳送速度與佇列等待情況，
   不能只從減少的指令數直接決定。
4. CPU 必須保持請求，直到 UART 接受，才能確保字元不遺失、
   也不重複送出。

與此行為直接相關的 T1 練習包括：

| 練習 | 作用 |
|---|---|
| 1.6 MemoryAccess | 等待回應，不能提前完成存取 |
| 1.7 DataBus | 正確傳回被選中裝置的回應 |
| 1.1 InstructionFetch | 只有 commit 時更新 PC，等待期間保留目前指令 |

## 八、實驗紀錄

- SimCtrl 基準測試：build/t1-programs.log
- UART 版程式建置：build/t1-q1-build.log
- divider＝43 測量：build/t1-q1-uart43.log
- divider＝1 測量：build/t1-q1-uart1.log
- 事前預測：notes/t1-q1.md