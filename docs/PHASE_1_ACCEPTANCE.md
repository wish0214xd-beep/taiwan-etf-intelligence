# Phase 1 工程基礎驗收清單

## 交付範圍

- React + TypeScript + Vite 前端骨架。
- FastAPI 後端與健康檢查端點。
- PostgreSQL 本機 Docker Compose 設定。
- 初始研究資料表。
- 前端／後端 CI 檢查。
- 環境變數與機密管理說明。
- 響應式初始儀表板。

## 驗收條件

### 前端
- [ ] `npm install` 成功。
- [ ] `npm run check` 成功。
- [ ] `npm run build` 成功。
- [ ] 淺色／深色模式能切換並記住選擇。
- [ ] 手機寬度下導覽選單可操作。
- [ ] 未連接行情時不顯示虛構價格或預測。

### 後端
- [ ] 安裝 `backend/requirements.txt` 成功。
- [ ] `pytest` 通過。
- [ ] `GET /api/v1/health` 回傳服務版本與健康狀態。
- [ ] CORS 僅允許明確設定的來源。
- [ ] 健康檢查不宣稱資料庫或行情已連線。

### 資料庫
- [ ] `docker compose config` 成功。
- [ ] PostgreSQL 容器健康檢查通過。
- [ ] GitHub Actions PostgreSQL job 成功啟動 PostgreSQL 17。
- [ ] 初始 migration 可建立資料表。
- [ ] 初始 migration 重複執行仍成功（idempotency）。
- [ ] 資料來源預設未啟用，授權審查欄位存在。
- [ ] 歷史行情與 ETF 持股可保留來源及時間版本。

### 安全與文件
- [ ] `.env` 不會被 Git 追蹤。
- [ ] Repository 不含真實 API 金鑰或密碼。
- [ ] README 的本機啟動方式可依步驟執行。
- [ ] GitHub Actions 前後端 CI 成功。

## 不屬於 Phase 1 驗收

- 真正即時或延遲行情供應。
- 完整 ETF 目錄同步。
- 正式 K 線資料圖表。
- AI 預測正確率或任何獲利承諾。
- 生產環境資料庫備援。
