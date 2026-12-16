# T1 Q2：128 KiB RAM 實驗結果

- 學號：Q36141210
- 指定參數：RAM_BYTES=131072，即 128 KiB
- 事前預測 commit：bfc74a3

## 一、修正前的結果

使用原本以 4 MiB RAM 配置連結的 quicksort.elf，
在 128 KiB RAM 模型上執行，得到：

```text
sim: halted: cause=5 (bad-address) pc=0x80000194 cycles=820 instret=819
```

模擬器結束碼為 69，符合事前預測。

## 二、出錯位址的推導

原本的連結腳本設定：

```text
__stack_top = 0x80400000
```

啟動程式將 sp 初始化為這個值。進入 main 後：

```assembly
80000190: addi sp,sp,-32
80000194: sw   s1,20(sp)
```

因此：

```text
sp = 0x80400000 - 32 = 0x803fffe0

store 位址：
0x803fffe0 + 20 = 0x803ffff4
```

128 KiB RAM 的範圍為：

```text
0x80000000 ～ 0x8001ffff
```

0x803ffff4 雖然符合 word 對齊要求，卻位於 RAM 範圍外，
所以停止原因是 BadAddress，而非 Misaligned。

BSS 位於 0x8000222c～0x80002550，仍在 RAM 範圍內，
因此啟動時清除 BSS 不會先因位址越界而停止。

## 三、retire-log 證據與錯誤處理路徑

最後兩筆指令記錄為：

```text
pc=80000190 inst=fe010113 next=80000194 rd=2 val=803fffe0 mem=- csr=- trap=- halt=0 mip=-
pc=80000194 inst=00912a23 next=80000194 rd=0 val=00000000 mem=- csr=- trap=- halt=5 mip=-
```

第一筆確認 sp 已更新為 0x803fffe0。

第二筆是出錯的 store。halt=5 表示 BadAddress；
next 與 pc 相同，表示 PC 沒有前進；mem=- 表示沒有完成
有效的記憶體寫入。

錯誤處理路徑為：

1. DataBus 判定 0x803ffff4 不屬於任何映射區域，回傳 error。
2. MemoryAccess 將回應錯誤轉成 fault。
3. CPU 將停止原因判定為 BadAddress，取消正常 commit 並停止。
4. 模擬器將原因編號 5 換算為結束碼 64 + 5 = 69。

紀錄結尾為：

```text
idle 1
end cycles=820 instret=819 halt=5
```

最後的空週期對應到 CPU 停止狀態在下一週期被模擬器觀察到。

## 四、RTL 以外的修正

問題來自軟體仍以 4 MiB RAM 配置堆疊。

最小的配置修正是將連結腳本的 RAM LENGTH 從 4M 改成 128K。
本實驗使用腳本副本與獨立建置目錄：

```bash
sed 's/LENGTH = 4M/LENGTH = 128K/' software/runtime/link.ld > build/t1-q2-link.ld

make -C software quicksort BUILD=../build/q2-smallram \
  LDFLAGS="-march=rv32i -mabi=ilp32 -nostdlib -static -T ../build/t1-q2-link.ld -Wl,--no-warn-rwx-segments"
```

新的 map 檔確認：

```text
__stack_top = 0x80020000
__heap_end  = 0x80010000
```

依相同的 main 指令計算，第一條 store 的位址變成：

```text
0x80020000 - 32 + 20 = 0x8001fff4
```

此位址位於 128 KiB RAM 範圍內。

## 五、修正後的執行結果

在相同 RAM_BYTES=131072 的硬體模型上執行新 ELF：

```bash
make -C 1-single-cycle sim RAM_BYTES=131072 MUTANT= \
  ELF=../build/q2-smallram/sw/mycpu/rv32i/quicksort.elf \
  SIM_ARGS=+retire-log=../build/t1-q2-fixed-retire.log
```

結果為：

```text
n=200 min=-8376441 max=8366059
sorted=1 checksum=0xbbb77bac
cycles=31237 instret=31237
```

程式正常結束，結束碼為 0。

| 項目 | 修正前 | 修正後 |
|---|---|---|
| 硬體 RAM | 128 KiB | 128 KiB |
| 連結腳本 RAM 配置 | 4 MiB | 128 KiB |
| 堆疊頂端 | 0x80400000 | 0x80020000 |
| 執行結果 | BadAddress，結束碼 69 | 排序成功，結束碼 0 |

## 六、實驗紀錄

- 修正前執行：build/t1-q2-run.log
- 修正前指令紀錄：build/t1-q2-retire.log
- 連結腳本副本：build/t1-q2-link.ld
- 修正後 map：build/q2-smallram/sw/mycpu/rv32i/quicksort.map
- 修正後執行：build/t1-q2-fixed-run.log
- 修正後指令紀錄：build/t1-q2-fixed-retire.log