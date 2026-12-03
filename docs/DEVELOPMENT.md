# Bigder 鍵盤模擬 — 開發文檔

給之後維護、修改這個程式的人（包括未來的自己）看。

## 1. 開發環境

| 項目 | 需求 |
|---|---|
| 系統 | Windows 10 / 11（用到 Windows API 和 ViGEmBus，Linux / macOS 跑不起來） |
| Python | 3.9 以上 |
| 套件 | `vgamepad`、`keyboard`、`pyinstaller`（打包用） |
| 驅動 | ViGEmBus（安裝 vgamepad 時會跳出安裝程式） |

```bat
python -m pip install vgamepad keyboard pyinstaller
python bigder_kb.pyw
```

開發時建議用 `python` 而不是 `pythonw` 執行，錯誤訊息才會印在命令列上。

## 2. 檔案結構

```
BigderKB/
├─ bigder_kb.pyw     主程式（介面＋引擎，約 2500 行）
├─ pad_art.py        手把立體底圖（PNG，2 倍解析度，base64 字串）
├─ run_gui.bat       檢查套件後用 pythonw 啟動
├─ build_exe.bat     安裝套件＋PyInstaller 打包成 BigderKB.exe
├─ README.md         給使用者的說明
├─ LICENSE
└─ docs/
   └─ DEVELOPMENT.md 本文件
```

`pad_art.py` 是選用的：`import` 失敗時，`PadCanvas` 會改畫簡單的多邊形手把外形。

## 3. 程式架構

```
                 ┌──────────── 主執行緒（tkinter）────────────┐
 使用者操作 ──→  │ App：介面、設定檔、巨集編輯、浮水印        │
                 │  tick() 每 80ms：重畫手把圖、同步設定、     │
                 │                  處理按鍵擷取結果           │
                 └──────────┬──────────────────▲──────────────┘
                   new_cfg / play_now     live_set / live / status
                 ┌──────────▼──────────────────┴──────────────┐
 鍵盤 / 滑鼠 ──→ │ Engine._loop（背景執行緒，預設 250Hz）     │ ──→ XboxPad / DS4Pad ──→ ViGEmBus ──→ 遊戲
                 └────────────────────────────────────────────┘
```

### 3.1 主要類別與函式（依程式碼順序）

| 名稱 | 位置（約） | 職責 |
|---|---|---|
| 常數與配色 `C_*` | 開頭 | 拉絲槍灰金屬風介面配色 |
| `apply_theme()` | 55 | 設定 ttk 深色主題 |
| `LEFT_ACTIONS` / `RIGHT_ACTIONS` | 148 | 所有手把「動作代碼」與中文名稱 |
| `DEFAULT_CONFIG` | 198 | 預設設定（按鍵、滑鼠、範例巨集） |
| `MouseStick` | 290 | 把滑鼠位置轉成搖桿值（position / delta 兩種模式）；position 模式有死區遲滯、角度平滑、拉繩中心（`leash`） |
| `XboxPad` / `DS4Pad` | 342 / 374 | 包裝 vgamepad，把動作集合送成手把狀態 |
| `Engine` | 428 | 背景執行緒：讀輸入 → 算搖桿 → 處理巨集 → 送出手把 |
| `PadCanvas` | 702 | 畫手把示意圖、標籤連線、亮燈 |
| `OverlayWindow` | 1016 | 透明浮水印視窗（可拖曳、鎖定後滑鼠穿透） |
| `App` | 1094 | 整個介面：三個頁籤、設定檔管理、按鍵擷取 |

### 3.2 動作代碼（Action code）

整個程式用統一的動作代碼描述手把，Xbox 和 PS4 共用，切換手把時只換顯示名稱：

- 搖桿方向：`LS_UP/DOWN/LEFT/RIGHT`、`RS_UP/DOWN/LEFT/RIGHT`
- 十字鍵：`DPAD_UP/DOWN/LEFT/RIGHT`
- 按鈕：`A B X Y LB RB BACK START LS RS GUIDE TOUCHPAD`
- 扳機：`LT RT`

`AXES` 集合裡的動作是「類比」的（搖桿、扳機），其餘是一般按鈕。

### 3.3 引擎每一輪做的事（`Engine._run`）

巨集時間表（`schedule`）：第 i 步在 `start_i` 按下、`start_i + hold_i` 放開；`start_{i+1} = start_i + gap_i`。整套長度＝最晚放開的時間。

1. 檢查暫停鍵（F8），切換 `enabled`
2. 處理「測試播放」的巨集（`play_now`）
3. 檢查巨集觸發：主鍵「剛按下」且修飾鍵都按著 → 開始播放；同主鍵多個巨集時修飾鍵多的優先
4. 讀所有對應的鍵盤鍵、滑鼠鍵 → 得到 `pressed`（類比）和 `want`（按鈕）
5. 正在播放的巨集，把目前這一步的動作疊加進去
6. 算左右搖桿（斜向乘 0.7071；慢走鍵時左搖桿 ×0.5）
7. 滑鼠搖桿：只在鍵盤沒推該搖桿時才用滑鼠的值
8. `pad.send()` 送出，並更新 `live_set`（介面亮綠燈用）
9. `sleep(1/poll_hz)`

執行中修改設定：`App.sync_live_cfg()` 每 0.4 秒比對設定，有變就放進 `engine.new_cfg`，引擎跳出 `_run` 重新套用；換手把類型時會拔掉舊手把再插新的。

### 3.4 執行緒注意事項

- tkinter 只能在主執行緒操作。背景執行緒（引擎、按鍵擷取）**不能直接改介面**，而是把結果放在屬性上（`pending_key`、`live_set`、`status`），由 `tick()` 讀取。
- `timeBeginPeriod(1)` 把 Windows 計時精準度拉到 1ms，讓 250Hz 輪詢和巨集時間比較準。

### 3.5 PS4 的差異

- Y 軸方向相反（`-ly`、`-ry`）
- 十字鍵是「方向」而不是四個按鈕 → 用 `(dx, dy)` 查表
- PS 鍵、觸控板是 special button
- 扳機除了類比值，還要額外按下 `TRIGGER_LEFT/RIGHT` 按鈕

## 4. 設定檔格式

存在 `設定檔/<名稱>.json`，讀取時會用 `merge_default()` 補上缺少的欄位，所以舊設定檔不會壞。

```jsonc
{
  "pad_type": "xbox",            // "xbox" 或 "ds4"
  "toggle_key": "f8",            // 暫停 / 恢復
  "quit_key": "f10",             // 目前介面版沒用到（保留給命令列版）
  "half_stick_key": "left ctrl", // 慢走鍵
  "poll_hz": 250,                // 引擎輪詢頻率，最低 60
  "mapping": { "w": "LS_UP", "j": "A" },   // 鍵盤鍵 → 動作（keyboard 套件的鍵名）
  "mouse": {
    "enabled": true,
    "stick": "RS",               // 滑鼠控制哪支搖桿
    "mode": "position",          // position＝方向、delta＝移動量
    "center": "window",          // window＝前景視窗中心、screen＝螢幕中心
    "deadzone_px": 30, "full_px": 200, "always_full": true,
    "sensitivity": 1.0, "smoothing": 0.5,
    "hold_key": "middle",        // 按住才啟動，"" ＝一直啟用
    "buttons": { "left": "RT", "right": "LT", "x1": "LB", "x2": "RB" }
  },
  "macros": [
    {
      "name": "↓↘→ + X",
      "trigger": "alt + 1",      // 用 " + " 分隔，最後一個是主鍵；滑鼠鍵寫 mouse_x1 等
      "enabled": true,
      "timing": "press",         // v1.3 起：gap_ms 從「按下」開始算；沒有這欄的舊巨集載入時自動轉換（gap＝hold＋舊gap）
      "steps": [
        { "actions": ["LB"], "hold_ms": 300, "gap_ms": 150 },  // LB 按下 150ms 後按 X，LB 300ms 才放開（重疊）
        { "actions": ["X"], "hold_ms": 100, "gap_ms": 150 }
      ]
    }
  ]
}
```

其他檔案：

| 檔案 | 內容 |
|---|---|
| `上次使用的設定檔.json` | `{"profile": "名稱"}` |
| `圖像提示設定.json` | 浮水印的開關鍵、大小、透明度、位置（全域，不跟設定檔走） |
| `config.json`、`profiles/`、`last_profile.json` | 舊版（KB2Xbox）格式，啟動時自動搬到新位置 |

匯出的檔案會多一個 `"kb2xbox": "profile"` 或 `"kb2xbox": "macros"` 欄位標示類型。

## 5. 常見修改

### 新增一個手把動作
1. 加到 `LEFT_ACTIONS` 或 `RIGHT_ACTIONS`
2. 類比的話加進 `AXES`
3. `XboxPad.map` / `DS4Pad.map` 對應到 vgamepad 的按鈕
4. 顯示名稱：`XBOX_LABELS`、`PS_LABELS`、`XBOX_SHORT`、`PS_SHORT`
5. 要出現在手把圖上：在 `PadCanvas.draw()` 畫出來並設定 `self.anchor[動作]`

### 改預設按鍵
改 `DEFAULT_CONFIG["mapping"]`。只影響新建立或「恢復預設值」的設定檔。

### 改版本號
改檔案開頭的 `APP_VERSION` 和 `APP_DATE`，標題列和製作聲明會自動更新。

### 更換手把底圖
`pad_art.py` 裡的 `XBOX`、`DS4` 是 PNG 轉成 base64 的字串（2 倍解析度，寬約 680px）。用新圖片產生方式：

```python
import base64
data = base64.b64encode(open("xbox.png", "rb").read()).decode()
lines = [data[i:i+100] for i in range(0, len(data), 100)]
print("XBOX = (\n" + "\n".join('    "%s"' % l for l in lines) + "\n)")
```

## 6. 打包與發佈

### 方法 A：GitHub 自動打包（推薦）

`.github/workflows/build.yml` 會在 GitHub 的 Windows 電腦上打包：

1. 修改 `APP_VERSION`、`APP_DATE` 並推上 GitHub
2. 到 repo 的 **Actions → Build BigderKB.exe → Run workflow**（或推送 `v1.1` 這類 tag）
3. 雲端會先在 Linux 跑 `tests/test_all.py`（70 項），**全部通過才會開始打包**；有任何一項失敗，Actions 頁面會顯示紅色叉叉，不會產生 exe
4. 約 3～5 分鐘後，exe 會出現在 **Releases** 的**草稿**（Draft，只有自己看得到），Release 名稱＝`APP_VERSION`
5. 下載測試，沒問題後在草稿頁按 **Publish release** 公開
6. 同一版本再跑一次會覆蓋草稿裡的 exe

### 方法 B：在自己的 Windows 電腦打包

1. 修改 `APP_VERSION`、`APP_DATE`
2. 在 Windows 執行 `build_exe.bat`，產生 `BigderKB.exe`
   - `--onefile`：單一 exe
   - `--windowed`：不開黑色命令列視窗
   - `--collect-all vgamepad`：把 vgamepad 內建的 ViGEmClient DLL 一起打包
3. 在**另一台乾淨的電腦**（或只裝 ViGEmBus、沒裝 Python）測試 exe
4. GitHub → Releases → Draft a new release
   - Tag：`v1.0`（跟 `APP_VERSION` 一致）
   - 上傳 `BigderKB.exe`
   - 說明寫這版改了什麼
5. **exe 不要 commit 進 repo**（已寫在 `.gitignore`），只放在 Releases

## 7. 測試

`tests/test_all.py` 用假的 keyboard、vgamepad 和 Windows user32，在 Linux 的虛擬螢幕（Xvfb）上跑完整程式，不需要 Windows：

```bash
sudo apt install python3-tk xvfb
xvfb-run -a python3 -u tests/test_all.py .
```

涵蓋：設定檔驗證（含惡意匯入檔）、舊巨集換算、按鍵→手把（Xbox / PS4）、F8 暫停、慢走、巨集重疊時間、滑鼠瞄準、執行中切換手把、介面（分頁、巨集編輯、存檔、匯入匯出、開始／停止、浮水印）、壞設定檔開啟。
實際送出手把訊號（ViGEmBus）和真的鍵盤滑鼠仍需在 Windows 上手動確認。
GitHub 雲端打包時也會自動跑這套測試（`.github/workflows/build.yml` 的 `test` 工作），沒通過就不會打包。

## 8. 資安

- 設定檔可能是別人分享的，**所有欄位都經過 `merge_default()` / `normalize_macros()` 檢查**；新增設定欄位時也要在這裡加檢查
- 掃描報告（`CLAUDE-SECURITY-*` 資料夾）只留在本機，已列入 `.gitignore`

## 9. 已知問題 / 待辦

- [ ] `quit_key`（F10）在介面版沒有作用
- [ ] 遊戲以系統管理員身分執行時，`keyboard` 套件讀不到按鍵，需要本程式也以系統管理員執行
- [ ] 扳機只有全按 / 全放兩種狀態，沒有半按
- [ ] ViGEmBus 已停止更新，未來 Windows 版本若不相容需要找替代方案
- [ ] 部分防毒會誤判 PyInstaller 打包的 exe（可考慮程式碼簽章）

## 10. 修改紀錄

| 版本 | 日期 | 內容 |
|---|---|---|
| v1.5 | 2026-12-02 | 資安強化（Claude Security 掃描 F1，LOW）：設定檔／匯入檔的每個欄位都檢查型別與範圍（按鍵名稱、輪詢 60～1000Hz、滑鼠數值、按鍵對應只收合法動作、巨集最多 20 步），不認得的鍵名當作沒按；設定檔讀取失敗時改用預設值開啟，不會整個打不開。新增 tests/test_all.py 全功能測試（70 項） |
| v1.4 | 2026-11-30 | 滑鼠搖桿（方向模式）改善卡頓：死區遲滯、按住瞄準時游標回中心維持方向、角度平滑（約 6ms）、拉繩中心（反向瞄準只需往回約 65px，原本 235px）、Python 執行緒切換改為 1ms（`sys.setswitchinterval`），避免介面重畫時引擎延遲 |
| v1.3 | 2026-11-30 | 巨集的間隔改成「按下後隔多久按下一步」（從按下開始算），間隔比按住短時兩個鍵會重疊。舊巨集自動換算（新間隔＝按住＋舊間隔），時間不變。移除 v1.1/v1.2 的「按住到結束」「持續按到」 |
| v1.2 | 2026-11-30 | 「按住到結束」改成每一步的「持續按到第 N 步」：只延續到指定步驟就放開，後面的步驟不受影響。v1.1 的 keep 設定會自動轉成「持續到最後一步」 |
| v1.1 | 2026-11-30 | 巨集每一步可以把按鈕設成「按住到結束」（步驟的 `keep` 欄位）：從那一步開始一直按著，到最後一步放開時一起放開。例：按住 LB 0.3 秒後按 B |
| v1.0 | 2026-11-30 | 第一個公開版本；原名 KB2Xbox，改名為 Bigder 鍵盤模擬。修正 .bat 中 `>/dev/null` 在 Windows 失效的問題（改為 `>nul`） |
