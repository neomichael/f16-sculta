# f16-sculta

用 Sculta（AI 3D 建模引擎）+ Blender 做一架簡化版 F-16 的短期實驗。

> **狀態：已結案（2026-12-18）。** 工具、模型、n8n 都已移除，只留紀錄。
> 要重新開始，請照 **[docs/RESTORE.md](docs/RESTORE.md)** 還原。

- 工作流程與版本紀錄：[PROCESS.md](PROCESS.md)
- 報告：[docs/reports/](docs/reports/)
- 清理步驟：[docs/cleanup.md](docs/cleanup.md)
- **還原步驟：[docs/RESTORE.md](docs/RESTORE.md)**

## 快速開始

```bash
npm install            # 安裝 sculta-3d
npx sculta-3d eval --strict --out parts/fuselage.glb scripts/fuselage.sculta
```

座標：1 = 1 公尺，機頭朝 +Y，翼展沿 X，Z 朝上。
