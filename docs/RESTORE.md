# F-16 Sculta 實驗：封存與還原說明

封存日期：2026-12-18（台北）
主機：MSI posineomike，Ubuntu 26.04
狀態：實驗結束，工具與大型檔案已移除，只留下紀錄。

## 紀錄放在哪裡

| 內容 | 位置 |
| --- | --- |
| 腳本、流程、報告（唯一來源） | GitHub `neomichael/f16-sculta`（私有）；本機 `~/Documents/sculta-lab/projects/f16-sculta`（只留 git 追蹤的檔案） |
| 本 zip | `~/Documents/archive/f16-sculta-archive-20261218.zip` |
| n8n 完整備份 | `~/Documents/archive/n8n-final-20261218/`（4 個 workflow、7 個加密憑證、完整 `n8n_data` volume 含加密金鑰） |
| 計畫文件（線上） | https://claude.ai/artifact/YA4GQiDWCyj5QGwUvcKQ1c |

## zip 內容

- `notes/`：架構與初步計畫、清理文件、iAirForce 三視圖（有版權，只限個人參考，不放進 git）
- `outputs/parts`、`outputs/parts_v4`、`outputs/qwen`：輸出的 glb 和 stl
- `outputs/renders`：渲染圖 png，還有 `.blend` 場景
- `project-meta/`：`package.json`、`package-lock.json`（sculta-3d 的確切版本）、驗證 log、git log 和 HEAD

沒有放進來的：`node_modules`（可重新安裝）、`.mcp-key`（n8n MCP 的密碼，n8n 已移除，所以作廢）、`.blend1`（自動備份檔）。

## 已移除的東西（2026-12-18）

| 項目 | 版本 | 大小 | 移除方式 |
| --- | --- | --- | --- |
| Ollama 模型 `qwen3.5:35b-a3b` | — | 22 GB | `ollama rm` |
| Blender | 5.3.1（snap，classic，rev 8106） | 約 1.3 GB | `snap remove --purge` |
| n8n（Docker：容器 `n8n`、`n8n-old`、image `n8nio/n8n:latest`、volume `n8n_data`） | latest | 1.82 GB | `docker rm/rmi/volume rm` |
| supergateway（npx 快取） | — | 52 MB | 刪除 `~/.npm/_npx/85d60ba1adc82a16` |
| npm 快取 | — | 635 MB | `npm cache clean --force` |
| Blender 設定與快取 | — | 約 9 MB | `~/.config/blender`、`~/.cache/blender` |
| 專案輸出（parts、renders、qwen、node_modules） | — | 約 11 MB | `git clean -fdX`（已收進本 zip） |

保留的東西：Ollama 服務、`qwen3.5:9b`、`qwen3-embedding:8b`（self-exam 在用）；`~/Documents/n8n/`（self-exam 程式，名稱有 n8n 但跟 n8n 無關）；`~/n8n-backup`（11 月的舊備份）。

## 還原步驟

當時的版本：Node v20.19.5、npm 10.8.2、Ollama 0.40.18、sculta-3d 0.4.7、Blender 5.3.1。

```bash
# 1. 專案
cd ~/Documents/sculta-lab/projects/f16-sculta   # 不在的話：git clone https://github.com/neomichael/f16-sculta.git
npm ci                                           # 依 package-lock 裝回 sculta-3d

# 2. 重新產生零件（範例；完整清單見 PROCESS.md）
npx sculta-3d eval --strict --out parts/fuselage.glb scripts/fuselage.sculta

# 3. Blender
sudo snap install blender --classic
blender -b --python scripts/render.py -- parts_v4     # 參數以 render.py 為準

# 4. 舊的輸出：解壓本 zip，把 outputs/* 放回專案資料夾
```

只有要再測 Qwen + n8n 時才需要：

```bash
# 5. 大模型（約 22 GB 下載）
ollama pull qwen3.5:35b-a3b

# 6. n8n：還原整個 volume（包含 workflow、憑證、加密金鑰）
sudo docker volume create n8n_data
sudo tar -xzf ~/Documents/archive/n8n-final-20261218/n8n_data-volume.tgz -C /var/lib/docker/volumes/n8n_data/_data
sudo chown -R 1000:1000 /var/lib/docker/volumes/n8n_data/_data
sudo docker run -d --name n8n --restart unless-stopped -p 127.0.0.1:5678:5678 \
  -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n
# 原本容器的完整設定（環境變數等）：n8n-final-20261218/container-inspect.json

# 7. MCP 轉接（supergateway），從專案資料夾啟動；需要新的 .mcp-key
#    當時是 Streamable HTTP，n8n 連 http://172.17.0.1:8808/mcp，加 API key（見 docs/reports/2026-12-18-report-01.md）
#    stdio 指令：npx -y -p sculta-3d sculta-mcp；supergateway 的參數請查它當時的 README
```

座標約定：1 = 1 公尺，機頭朝 +Y，翼展沿 X，Z 朝上，機尾在 y = 0。
