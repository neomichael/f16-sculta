# F-16 Sculta 實驗：工作流程

目前版本：**v5 結案**（2026-12-18 18:05 台北）。還原步驟：[docs/RESTORE.md](docs/RESTORE.md)

## 原則

1. **先改流程，再動手。** 流程需要變更時，先更新本檔（版本、原因、對策、影響），commit 之後才開始執行。
2. **每個版本都留紀錄。** 新版本加在「版本紀錄」最上方，舊版本不刪除。
3. **腳本是唯一來源。** `scripts/*.sculta` 進 git；`parts/`、`renders/` 可由腳本重新產生，不進 git。
4. **密碼不進 git。** `.mcp-key` 已列在 `.gitignore`，每次 commit 前先看 `git status`。

## 現行流程（v3）

### 分工

| 角色 | 負責 |
| --- | --- |
| Claude（聊天） | 新零件的第一版腳本、更新 Qwen 提示詞、判讀結果 |
| Michael | 提出修改要求、執行指令、Blender 檢視、git commit / push |
| Sculta CLI | `eval --strict` 建模與匯出 |
| Blender | 檢視、組裝、上色、算圖、匯出 STL |
| Qwen + n8n | 依修改要求改參考腳本並執行，輸出到 `qwen/` |

### 新零件的步驟（Claude 寫第一版）

1. Claude 寫 `scripts/<零件>.sculta`。
2. 執行：
   `npx sculta-3d eval --strict [--scene] --out parts/<零件>.glb scripts/<零件>.sculta`
3. 檢查輸出：`WT=ok NM=0 B=0`，bbox 的尺寸與方向正確。
4. Blender 匯入檢視並截圖。
5. 需要修改 → 回到步驟 1。
6. 通過 → commit：
   `git add scripts/<零件>.sculta && git commit -m "part: <零件> vN" && git push`

### 修改既有零件的步驟（Qwen）

1. 在 n8n 聊天提出修改要求（一次一個零件，寫清楚數字）。
2. Qwen 改程式 → eval → export `qwen/<零件>.glb`。
3. 驗證：`blender -b --python scripts/bbox.py -- parts/<零件>.glb qwen/<零件>.glb`
4. Blender 檢視。
5. 通過 → 把 Qwen 回報的程式寫進 `scripts/<零件>.sculta`，用 CLI 重新產生 `parts/`，**同步更新** `prompts/qwen-system.md` 的參考腳本，然後 commit。
6. 同一個零件連續 2 次失敗 → 由 Claude 接手。

### 目錄結構

```
~/Documents/sculta-lab/            總資料夾（不做 git）
├── notes/                         個人筆記（原 blender&sculta）
└── projects/
    └── f16-sculta/                git repo → GitHub neomichael/f16-sculta（私有）
        ├── PROCESS.md  README.md  .gitignore
        ├── docs/reports/          報告
        ├── scripts/               Sculta-Pipe 腳本（進 git）
        ├── parts/  renders/       輸出（不進 git）
        └── node_modules/  .mcp-key（不進 git）
```

### 座標約定

1 = 1 公尺。機頭朝 +Y，翼展沿 X，Z 朝上。機尾在 y = 0。

## 版本紀錄

### v5 — 結案 — 2026-12-18 18:05

- **變更：** 實驗結束，釋放磁碟空間，只留下紀錄。
  - 移除：Ollama `qwen3.5:35b-a3b`（22 GB）、Blender 5.3.1 snap、n8n（Docker 容器 `n8n`／`n8n-old`、image、volume `n8n_data`）、supergateway npx 快取、npm 快取、Blender 設定與快取。
  - 專案資料夾只留 git 追蹤的檔案（`git clean -fdX`）；`.mcp-key` 作廢並刪除。
  - 每週空間檢查的排程提醒刪除。
- **保留：** Ollama 服務、`qwen3.5:9b`、`qwen3-embedding:8b`（self-exam 在用）。
- **封存：**
  - `~/Documents/archive/f16-sculta-archive-20261218.zip`：筆記、參考圖、parts、渲染圖、`.blend`、package-lock、log
  - `~/Documents/archive/n8n-final-20261218/`：4 個 workflow、7 個加密憑證、完整 volume 含加密金鑰
- **還原：** 見 [docs/RESTORE.md](docs/RESTORE.md)。

### v4.4 — 2026-12-18 13:26

- **變更：**
  - 面板線和鉚釘改用凹凸貼圖：`tools/make_detail_textures.py` 從公有領域三視圖產生 `docs/reference/textures/plan_detail.png`、`side_detail.png`，`render.py` 從上方和側面投影到機體。
  - `render.py` 加上 `close` 參數，可以近拍座艙附近。
  - Qwen 的 System Message 改成「只執行使用者提供的完整程式」，移除內建的參考腳本。
- **原因：**
  - Qwen 加鉚釘時用了 System Message 裡過時的 v1 機身；5 mm 的鉚釘做成幾何形狀，在 15 m 的機身上根本看不到，而且尺寸算錯（高 5.6 m）。
  - v3 第 5 步「同步更新參考腳本」被漏掉，造成 Qwen 拿舊版本修改。
- **對策：**
  - 細節（面板線、鉚釘）一律用貼圖，不做成幾何形狀。
  - Qwen 只執行 Claude 給的完整程式，不再保存參考腳本，避免過時。
- **判定：** 近拍可以看到面板線與鉚釘排；全機看起來是細分格線。

### v4.3 — 2026-12-18 13:05

- **變更：**
  - v4.2 零件：水滴形座艙罩、較鈍的雷達罩加皮托管、細翼尖掛架。
  - 新增 `tools/photo_palette.py`：把照片逐張交給 Ollama 看圖模型（qwen3.5:9b），估計塗裝顏色，彙整成 `palette.json`。
  - `render.py` 讀取 `palette.json`，做出雙色灰迷彩（依表面朝向漸變）和深色雷達罩。
- **原因：** 單一淺灰色看起來不真實；使用者希望顏色以真實照片為依據。
- **對策：**
  - 照片只用合法來源（af.mil、DVIDS 等公有領域照片），存在 `sculta-lab/notes/photos/`，不進 git，**不繞過任何網站的存取限制**。
  - 模型估計的顏色是近似值，`palette.json` 可以手動修正；每張照片的判讀紀錄存在 `palette_log.jsonl`。
  - Claude 先用相同版本的 Blender（5.3.1）在自己的環境測試 render.py，通過才交付。
- **判定：** 渲染圖的上下表面色差、雷達罩顏色接近照片。

### v4.1 — 2026-12-18 12:45

- **變更：** 新增第二張參考圖（iAirForce 的 F-16 三視圖，有標示尺寸和外掛），依照它加上：外掛（每側 370 加侖油箱、GBU-12 炸彈、AIM-9、翼尖 AIM-120，含掛架）、開口尾噴口、水平尾翼 10 度下反角、塗裝顏色。
- **原因：** v4 的形狀已經接近，但看起來仍然不像參考圖；差距主要來自外掛、噴口、尾翼角度和顏色。
- **對策：**
  - 參考圖有版權：原圖只存在 `sculta-lab/notes/`，不進 git；repo 只記錄出處和量測數字。
  - 參考尺寸：翼展 10.0 m（含翼尖飛彈）、全長 15.03 m、高 5.09 m。
  - 外掛尺寸採用公開資料的近似值，寫在 `gen_stores.py` 裡。
  - Claude 先在自己的環境用 Sculta 驗證（`WT=ok`）和預覽，通過才交付。
- **判定：** 前視、俯視與參考圖的外掛配置和輪廓一致。

### v4 — 2026-12-18 12:15

- **變更：** 外型改用「三視圖重建」。
  - 機身用單一 loft（12～15 個截面），把機身、邊條翼、進氣口整流罩、座艙底座融合成一體。
  - 機翼和尾翼改用翼型截面（中間厚、前後緣薄），不再用平板。
  - 新腳本放在 `scripts/v4/`，輸出到 `parts_v4/`；v1 的腳本和輸出保留，用來比較。
  - Blender 加上平滑著色和細分曲面。
  - 3D 列印暫停（`export_stl.py` 保留，之後需要再用）。
- **原因：** v1 是用基本形狀拼接，沒有曲面，尺寸靠目測，看起來像學生作品，不像真的戰機。
- **對策：**
  - 使用者提供 F-16 三視圖 → Claude 從圖上量測截面座標，記錄在 `docs/reference/f16-sections.md` → 寫成 loft。
  - 驗證方式：在 Blender 裡用三視圖當背景參考圖，疊圖比對。
  - 微調數字仍然交給 Qwen（沿用 v3 的「修改既有零件的步驟」）。
- **判定：** 俯視和側視輪廓與三視圖大致吻合，就採用。

### v3 正式 — 2026-12-18 12:05

- **變更：** v3 由試行改為正式採用。
- **原因：** 試行測試 2 個都通過——修改 canopy（尺寸完全正確）、修改主翼翼展（左右對稱，完整跑完）。
- **對策：** 新增「修改既有零件的步驟」；採用 Qwen 的修改時，要同步更新 `prompts/qwen-system.md` 的參考腳本。
- **限制：** Qwen 看不到照片，無法自己判斷像不像 F-16；修改要求由使用者提出。

### v3（試行）— 2026-12-18 11:40

- **變更：** n8n + Qwen 重新加入，角色是「依照參考腳本修改指定零件」，不從零開始寫。Claude 的腳本是參考答案與比較基準。
- **原因：** v2 已經產出 8 個驗證過的零件腳本，可以當範例；v1 失敗的主因是 Qwen 要從零規劃多個步驟。
- **對策：**
  - System Message 內嵌全部參考腳本，存在 `prompts/qwen-system.md`，納入版本控制。
  - 一次只改一個零件；AI Agent 的 Max Iterations 設為 25。
  - Qwen 的輸出放在 `qwen/`，不覆蓋 `parts/`。
  - supergateway 從專案資料夾啟動。
- **判定：** 同一個零件 2 次內成功（`WT=ok NM=0 B=0`，Blender 檢視合理）→ 採用；連續 2 次失敗 → 該零件回到 v2.1。
- **影響：** 測試期間 supergateway 要常駐；Qwen 載入後佔用 GPU 約 11 GB，渲染前要先 `ollama stop`。

### v2.1 — 2026-12-18 11:28

- **變更：** 每個指令區塊一律以 `cd ~/Documents/sculta-lab/projects/f16-sculta` 開頭；Blender 用 `scripts/view_all.py` 開啟。
- **原因：** 在家目錄執行，造成 Blender 找不到 `parts/`、git 顯示 `not a git repository`，共發生 2 次。
- **對策：** Claude 提供的指令一律先 cd；Blender 檢視工具改用絕對路徑。
- **已知行為：** `mirror(x)` 會產生左右對稱的雙側複本，不是翻到另一邊；左右零件改用負 X 座標直接畫。

### v2 — 2026-12-18 10:50

- **變更：** 建模主力由 Qwen（n8n AI Agent）改為「Claude 寫腳本 + Sculta CLI 執行」。
- **原因：**
  - 方塊測試：Qwen 前 4 次 MCP 呼叫失敗（把 `//` 當註解），第 5 次才成功，耗時 1 分 8 秒。
  - 機身測試：AI Agent 達到 Max iterations（10），6 分 48 秒仍未完成，多次 MCP 錯誤。
  - 同一份機身腳本用 CLI 執行，約 20 ms 成功（`WT=ok NM=0 B=0`，長 14.78 m，機頭朝 +Y）。
  - 結論：問題在 Qwen 的工具呼叫與多步驟規劃，不在 Sculta 或語法。
- **對策：**
  - Claude 寫腳本，使用者用 CLI 執行，每個零件通過後 git commit。
  - n8n workflow「F-16 Sculta」保留不刪；之後以 Max Iterations 25、「給完整程式只負責執行」做選用測試。
  - 流程有任何變更，一律先更新本檔。
  - 目錄改為 `~/Documents/sculta-lab/projects/f16-sculta`，此資料夾為獨立 git repo（GitHub `f16-sculta`）；`sculta-lab` 只當總資料夾。
- **影響：**
  - 不需額外付費（使用現有 Claude 對話，不用 API）。
  - supergateway 轉接不必常駐，只在測試 Qwen 時啟動。

### v1 — 2026-12-17

- **流程：** n8n 聊天 → Qwen 35b-a3b 寫 Sculta-Pipe → MCP（supergateway）→ Sculta → Blender。
- **結果：** 管線打通（`cube.stl` 成功），但複雜零件 Qwen 無法穩定完成 → 改為 v2。
