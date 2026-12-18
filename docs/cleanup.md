# F-16 3D 模型實驗：清理與每週檢查

建立時間：2026-12-18 09:09（台北）
主機：MSI 伺服器（posineomike，Ubuntu 26.04，系統碟 nvme2n1 `/`）
計畫文件：https://claude.ai/artifact/YA4GQiDWCyj5QGwUvcKQ1c

這是**短期實驗**，不是像 self-exam 那樣長期維運的專案。
每週檢查一次：這週沒在用，就照下面步驟釋放空間。

---

## 1. 每週檢查（2 分鐘）

```bash
date
df -h /
ollama list
ollama ps
du -sh ~/Documents/sculta-lab/projects/f16-sculta 2>/dev/null
du -sh ~/blender* ~/Applications/blender* 2>/dev/null
```

判斷：

- 這週有在做 F-16 → 保留，下週再看。
- 超過一週沒碰 → 先做「2. 輕度清理」。
- 實驗結束 → 做「3. 完全清理」，並刪除每週提醒的排程任務。

---

## 2. 輕度清理（保留工具，只刪最大的東西）

最大的是實驗用的大模型（約 22 GB）。日常的 qwen3.5:9b 和 qwen3-embedding:8b **不要刪**，self-exam 等服務在用。

```bash
# 刪除實驗用的大模型（擇一，看你實際下載的是哪個）
ollama rm qwen3.5:35b-a3b
ollama rm qwen3.6:35b-a3b

# 刪除 Blender 算圖暫存與舊渲染圖（路徑依實際情況調整）
du -sh ~/Documents/sculta-lab/projects/f16-sculta/renders 2>/dev/null
rm -rf ~/Documents/sculta-lab/projects/f16-sculta/renders

ollama list
df -h /
```

需要時再 `ollama pull` 一次即可，約 22 GB 下載。

---

## 3. 完全清理（實驗結束）

先把想留的成果（STL、渲染圖、Sculta-Pipe 程式）備份到 `Adam` 或 NAS，再執行：

```bash
# 3-1 大模型
ollama rm qwen3.5:35b-a3b 2>/dev/null
ollama rm qwen3.6:35b-a3b 2>/dev/null

# 3-2 Sculta（套件名稱以 README 為準，安裝時記下來）
npm ls -g --depth=0
npm uninstall -g <sculta 套件名稱>

# 3-3 Rust（只有當初為 Sculta 安裝時才刪；其他專案如 local-ai-assistant 若要轉 Rust 就保留）
rustup self uninstall

# 3-4 Blender（依安裝方式擇一）
rm -rf ~/blender*            # 官方 tar 解壓版
sudo snap remove blender     # snap 版
sudo apt remove blender      # apt 版

# 3-5 專案資料夾
rm -rf ~/Documents/sculta-lab/projects/f16-sculta

# 3-6 n8n：在網頁介面手動刪除 F-16 workflow 與 Sculta MCP 憑證

# 3-7 確認
ollama list
df -h /
```

最後到 Claude 的排程任務裡，刪除「F-16 實驗每週空間檢查」。

---

## 安裝時請記錄（之後清理用）

| 項目 | 安裝位置／名稱 | 大小 |
| --- | --- | --- |
| Qwen 大模型 tag | qwen3.5:35b-a3b（2026-12-18 已刪除） | 22 GB |
| Sculta 套件名稱 | sculta-3d 0.4.7，裝在專案內（非全域） | 2 MB |
| 是否裝了 Rust | 否 | — |
| Blender 安裝方式與路徑 | snap 5.3.1 classic（2026-12-18 已刪除） | 約 1.3 GB |
| 專案資料夾 | ~/Documents/sculta-lab/projects/f16-sculta（只留 git 檔案） | 約 2 MB |
| n8n | Docker `n8n`，volume `n8n_data`（2026-12-18 已刪除，有備份） | 1.82 GB image |

**2026-12-18 已完成完全清理。** 還原步驟見 [RESTORE.md](RESTORE.md)。
