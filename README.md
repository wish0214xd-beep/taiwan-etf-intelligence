# Taiwan ETF Intelligence

台股 ETF 智慧市場研究平台。以台灣上市、上櫃 ETF 為核心，逐步整合市場行情、ETF 深度分析、金融計算、自研 AI 與歷史驗證。

> **目前狀態：Phase 1 工程基礎建置中。** 目前尚未接入正式行情資料，也不會顯示虛構的即時價格或 AI 預測。

## 專案目標

- 收錄台灣掛牌 ETF，並以 0050 作為第一個完整工程原型。
- 提供行情、K 線、成交量、技術指標及 ETF 基本資料。
- 建立成本、股利、報酬率、折溢價及追蹤品質等可追溯計算。
- 以開源工具建立自研機器學習流程，支援 1 日、1 週、1 個月、3 個月、6 個月及 1 年研究週期。
- 保存預測紀錄，使用時間序列回測及樣本外驗證評估模型。
- 清楚標示資料來源、更新時間、授權狀態、延遲及完整度。

## 技術架構

| 層次 | 技術 |
|---|---|
| 前端 | React、TypeScript、Vite |
| API | Python、FastAPI |
| 資料庫 | PostgreSQL |
| 歷史／研究資料 | Parquet（後續階段導入） |
| 圖表 | Lightweight Charts（後續階段導入） |
| AI | Scikit-learn 起步，經驗證後再評估其他模型 |
| CI | GitHub Actions |

## 本機開發

### 需求

- Node.js 22.12 或更新的 22.x／相容 LTS 版本
- Python 3.12+
- Docker Desktop（如要使用 PostgreSQL）
- Git

### 1. 取得專案

```bash
git clone https://github.com/wish0214xd-beep/taiwan-etf-intelligence.git
cd taiwan-etf-intelligence
```

### 2. 設定本機環境

複製 `.env.example` 為 `.env`，並將資料庫密碼改成只供本機使用的強密碼。不要把 `.env` 提交到 Git。

PowerShell：

```powershell
Copy-Item .env.example .env
```

### 3. 啟動 PostgreSQL

```bash
docker compose up -d db
```

### 4. 啟動後端 API

```bash
cd backend
python -m venv .venv
```

Windows PowerShell：

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS／Linux：

```bash
source .venv/bin/activate
```

安裝並啟動：

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API 健康檢查： http://127.0.0.1:8000/api/v1/health  
互動式 API 文件： http://127.0.0.1:8000/docs

### 5. 啟動前端

在專案根目錄另開一個終端機：

```bash
npm install
npm run dev
```

開啟 Vite 顯示的本機網址，預設為 http://localhost:5173。

## 常用指令

```bash
npm run dev
npm run check
npm run build
```

後端（在 `backend/` 目錄）：

```bash
pytest
uvicorn app.main:app --reload
```

## 重要資料原則

1. 畫面刷新頻率不等於交易所行情發布頻率。沒有新行情時，不得重複標示為新成交。
2. 公開可查閱不代表可任意大量擷取、再發布或商業使用。每個資料來源須先記錄授權及使用條件。
3. 所有行情資料都應保存來源、事件時間、發布時間、取得時間及品質狀態。
4. AI 不得使用預測時點之後才公開的資訊；訓練、驗證及測試必須依時間切分。
5. 預測是研究輸出，不是保證，也不是個人化投資建議。未通過驗證的模型不得顯示為正式預測。

## 專案文件

- [產品需求與範圍](docs/PRD.md)
- [系統架構](docs/ARCHITECTURE.md)
- [資料治理與行情政策](docs/DATA_GOVERNANCE.md)
- [Phase 1 驗收清單](docs/PHASE_1_ACCEPTANCE.md)

## 授權

本專案沿用 Repository 既有的 Unlicense。第三方套件、字型、資料來源及行情內容仍各自受其授權條款約束。
