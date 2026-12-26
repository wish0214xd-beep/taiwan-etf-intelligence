import { useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import {
  Activity,
  ArrowUpRight,
  BarChart3,
  Bell,
  BookOpen,
  BrainCircuit,
  Calculator,
  CheckCircle2,
  ChevronRight,
  CircleHelp,
  Database,
  Globe2,
  LayoutDashboard,
  Menu,
  Moon,
  RefreshCw,
  Search,
  ShieldCheck,
  Sun,
  TrendingUp,
  X,
} from "lucide-react";
import { fetchApiHealth, fetchEtfQuotes, fetchInstruments } from "./lib/api";
import type { EtfQuotesResponse, Instrument } from "./lib/api";

type ThemeMode = "light" | "dark";
type ApiState = "checking" | "online" | "offline";

const navItems = [
  { label: "市場總覽", href: "#overview", icon: LayoutDashboard },
  { label: "ETF 探索", href: "#etf-explorer", icon: Search },
  { label: "AI 研究中心", href: "#ai-lab", icon: BrainCircuit },
  { label: "金融計算", href: "#calculators", icon: Calculator },
  { label: "市場關聯", href: "#market-links", icon: Globe2 },
];

const plannedModules = [
  {
    title: "0050 原型研究標的",
    description: "第一個端到端 ETF 原型；行情與持股資料尚未接入",
    icon: BarChart3,
    phase: "Phase 2",
  },
  {
    title: "ETF 深度分析",
    description: "成分股、配息、追蹤品質與風險評估",
    icon: BarChart3,
    phase: "Phase 5",
  },
  {
    title: "金融計算中心",
    description: "成本、股利、報酬率及自訂公式",
    icon: Calculator,
    phase: "Phase 4",
  },
  {
    title: "自研 AI 預測",
    description: "六種研究週期、多模型比較與歷史驗證",
    icon: BrainCircuit,
    phase: "Phase 6",
  },
];

function getInitialTheme(): ThemeMode {
  const saved = window.localStorage.getItem("tei-theme");
  if (saved === "light" || saved === "dark") return saved;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function App() {
  const [theme, setTheme] = useState<ThemeMode>(getInitialTheme);
  const [apiState, setApiState] = useState<ApiState>("checking");
  const [apiMessage, setApiMessage] = useState("正在檢查 API 連線");
  const [menuOpen, setMenuOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [quoteState, setQuoteState] = useState<ApiState>("checking");
  const [quotes, setQuotes] = useState<EtfQuotesResponse | null>(null);
  const [quoteError, setQuoteError] = useState("");
  const [instruments, setInstruments] = useState<Instrument[]>([]);
  const [instrumentState, setInstrumentState] = useState<ApiState>("checking");
  const [instrumentError, setInstrumentError] = useState("");

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    window.localStorage.setItem("tei-theme", theme);
  }, [theme]);

  const checkApi = async () => {
    setApiState("checking");
    setApiMessage("正在檢查 API 連線");
    try {
      const result = await fetchApiHealth();
      setApiState("online");
      setApiMessage(`API 正常 · v${result.version}`);
    } catch {
      setApiState("offline");
      setApiMessage("尚未連線，請確認後端已啟動");
    }
  };

  useEffect(() => {
    const controller = new AbortController();
    fetchApiHealth(controller.signal)
      .then((result) => {
        setApiState("online");
        setApiMessage(`API 正常 · v${result.version}`);
      })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name === "AbortError") return;
        setApiState("offline");
        setApiMessage("尚未連線，請確認後端已啟動");
      });
    return () => controller.abort();
  }, []);

  const filteredModules = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) return plannedModules;
    return plannedModules.filter((module) =>
      `${module.title} ${module.description} ${module.phase}`.toLowerCase().includes(normalized),
    );
  }, [query]);

  const loadQuotes = async (signal?: AbortSignal) => {
    setQuoteState("checking");
    setQuoteError("");
    try {
      const result = await fetchEtfQuotes("0050", 10, signal);
      setQuotes(result);
      setQuoteState("online");
    } catch (error: unknown) {
      if (error instanceof Error && error.name === "AbortError") return;
      setQuotes(null);
      setQuoteState("offline");
      setQuoteError(error instanceof Error ? error.message : "行情資料讀取失敗");
    }
  };

  useEffect(() => {
    const controller = new AbortController();
    void loadQuotes(controller.signal);
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setInstrumentState("checking");
    setInstrumentError("");

    fetchInstruments(query, 20, controller.signal)
      .then((result) => {
        setInstruments(result.data);
        setInstrumentState("online");
      })
      .catch((error: unknown) => {
        if (error instanceof Error && error.name === "AbortError") return;
        setInstruments([]);
        setInstrumentState("offline");
        setInstrumentError(
          error instanceof Error ? error.message : "ETF 商品目錄讀取失敗",
        );
      });

    return () => controller.abort();
  }, [query]);

  const closeMenu = () => setMenuOpen(false);

  return (
    <div className="app-shell">
      <aside className={`sidebar ${menuOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark"><Activity size={21} /></div>
          <div>
            <div className="brand-name">Taiwan ETF</div>
            <div className="brand-subtitle">INTELLIGENCE</div>
          </div>
          <button className="icon-button sidebar-close" onClick={closeMenu} aria-label="關閉選單">
            <X size={18} />
          </button>
        </div>

        <div className="sidebar-label">WORKSPACE</div>
        <nav className="main-nav" aria-label="主要導覽">
          {navItems.map((item, index) => {
            const Icon = item.icon;
            return (
              <a
                className={`nav-link ${index === 0 ? "nav-link-active" : ""}`}
                href={item.href}
                key={item.href}
                onClick={closeMenu}
              >
                <Icon size={18} strokeWidth={1.8} />
                <span>{item.label}</span>
                {index === 0 && <span className="nav-indicator" />}
              </a>
            );
          })}
        </nav>

        <div className="sidebar-label sidebar-label-spaced">RESEARCH</div>
        <a className="nav-link" href="#data-status" onClick={closeMenu}>
          <Database size={18} strokeWidth={1.8} />
          <span>資料來源</span>
        </a>
        <a className="nav-link" href="#roadmap" onClick={closeMenu}>
          <BookOpen size={18} strokeWidth={1.8} />
          <span>開發路線圖</span>
        </a>

        <div className="sidebar-bottom">
          <div className="sidebar-note">
            <ShieldCheck size={17} />
            <span>資料來源與更新狀態透明</span>
          </div>
          <div className="version-label">FOUNDATION BUILD · v0.1.0</div>
        </div>
      </aside>

      {menuOpen && <button className="sidebar-backdrop" onClick={closeMenu} aria-label="關閉導覽選單" />}

      <main className="main-area" id="overview">
        <header className="topbar">
          <div className="topbar-left">
            <button className="icon-button mobile-menu" onClick={() => setMenuOpen(true)} aria-label="開啟選單">
              <Menu size={20} />
            </button>
            <div className="breadcrumb">工作台 <ChevronRight size={14} /> <strong>市場總覽</strong></div>
          </div>
          <div className="topbar-actions">
            <span className={`api-status api-${apiState}`}>
              <span className="status-dot" />
              <span>{apiState === "online" ? "API 已連線" : apiState === "offline" ? "API 未連線" : "連線檢查中"}</span>
            </span>
            <button className="icon-button" onClick={checkApi} aria-label="重新檢查 API" title="重新檢查 API">
              <RefreshCw size={17} />
            </button>
            <button
              className="icon-button"
              onClick={() => setTheme((current) => current === "light" ? "dark" : "light")}
              aria-label={theme === "light" ? "切換深色模式" : "切換淺色模式"}
              title={theme === "light" ? "切換深色模式" : "切換淺色模式"}
            >
              {theme === "light" ? <Moon size={18} /> : <Sun size={18} />}
            </button>
            <button className="icon-button notification-button" aria-label="通知（尚未啟用）" title="通知功能尚未啟用">
              <Bell size={18} />
            </button>
          </div>
        </header>

        <div className="content-wrap">
          <section className="page-heading">
            <div>
              <div className="eyebrow"><span className="eyebrow-line" /> MARKET INTELLIGENCE</div>
              <h1>台灣市場總覽</h1>
              <p className="page-description">市場資料、ETF 研究與自研 AI 的整合工作台。</p>
            </div>
            <div className="market-status-pill"><span className="status-dot status-dot-muted" /> 行情來源尚未接入</div>
          </section>

          <section className="notice-banner">
            <div className="notice-icon"><CircleHelp size={18} /></div>
            <div>
              <strong>工程初始化中</strong>
              <p>目前尚未連接正式行情來源，因此不顯示虛構價格、指數或 AI 預測。資料接入後會標示來源與更新時間。</p>
            </div>
          </section>

          <section className="metric-grid" aria-label="市場指數摘要">
            <MetricCard label="加權指數" value="—" note="等待授權資料來源" icon={<TrendingUp size={18} />} />
            <MetricCard label="櫃買指數" value="—" note="等待公開行情資料" icon={<BarChart3 size={18} />} />
            <MetricCard label="掛牌 ETF" value="待同步" note="將建立上市與上櫃目錄" icon={<Database size={18} />} />
            <MetricCard label="AI 模型狀態" value="尚未訓練" note="通過驗證後才提供正式預測" icon={<BrainCircuit size={18} />} />
          </section>

          <section className="section-block" id="etf-explorer">
            <div className="section-heading">
              <div>
                <div className="section-kicker">ETF EXPLORER</div>
                <h2>ETF 研究入口</h2>
                <p>先以 0050 完成端到端原型，再擴展至全部台灣掛牌 ETF。</p>
              </div>
              <span className="section-count">原型標的 01</span>
            </div>
            <article className="market-data-card" aria-label="0050 行情資料">
              <div className="market-data-header">
                <div>
                  <div className="market-data-kicker">MARKET DATA · 0050</div>
                  <h3>元大台灣 50 行情</h3>
                  <p>僅顯示通過公開授權及資料品質檢查的報價。</p>
                </div>
                <button
                  className="market-refresh-button"
                  onClick={() => void loadQuotes()}
                  disabled={quoteState === "checking"}
                  aria-label="重新載入 0050 行情"
                >
                  <RefreshCw size={15} />
                  重新載入
                </button>
              </div>
              <div className="market-data-status">
                <span className={`market-data-indicator ${quoteState === "online" ? "indicator-online" : quoteState === "offline" ? "indicator-offline" : ""}`} />
                {quoteState === "checking"
                  ? "正在查詢資料庫"
                  : quoteState === "offline"
                    ? "行情 API 無法連線"
                    : quotes?.count
                      ? `已取得 ${quotes.count} 筆有效報價`
                      : "資料庫連線正常 · 尚無可公開行情"}
                <span className="market-data-limit">最多顯示最新 10 筆</span>
              </div>
              {quoteState === "checking" ? (
                <div className="market-data-empty">正在讀取 0050 行情資料……</div>
              ) : quoteState === "offline" ? (
                <div className="market-data-empty">
                  <strong>暫時無法取得行情資料</strong>
                  <p>{quoteError}</p>
                </div>
              ) : quotes?.data.length ? (
                <div className="market-table-wrap">
                  <table className="market-table">
                    <thead>
                      <tr>
                        <th>交易日</th>
                        <th>開盤</th>
                        <th>最高</th>
                        <th>最低</th>
                        <th>收盤</th>
                        <th>成交量</th>
                      </tr>
                    </thead>
                    <tbody>
                      {quotes.data.slice(0, 10).map((quote) => (
                        <tr key={`${quote.trade_date}-${quote.source_code}`}>
                          <td>{quote.trade_date.replaceAll("-", "/")}</td>
                          <td>{formatMarketNumber(quote.open_price)}</td>
                          <td>{formatMarketNumber(quote.high_price)}</td>
                          <td>{formatMarketNumber(quote.low_price)}</td>
                          <td className="market-close-price">{formatMarketNumber(quote.close_price)}</td>
                          <td>{formatMarketNumber(quote.volume, 0)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="market-data-empty">
                  <strong>目前沒有符合公開授權及資料品質條件的行情資料。</strong>
                  <p>{quotes?.message ?? "尚無可用報價。"}</p>
                  <span>資料來源保持停用；取得書面授權並通過品質檢查後才會顯示市場報價。</span>
                </div>
              )}
            </article>
            <div className="search-box">
              <Search size={18} />
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="搜尋 ETF 代號或名稱（例如：0050、元大）"
                aria-label="搜尋 ETF 代號或名稱"
              />
              {query && <button className="clear-search" onClick={() => setQuery("")}>清除</button>}
            </div>
            {query.trim() && (
              <p className="search-hint">ETF 商品目錄直接查詢 PostgreSQL；下方研究模組也會依關鍵字篩選。</p>
            )}
            <div className="instrument-directory">
              <div className="instrument-directory-heading">
                <strong>資料庫 ETF 商品目錄</strong>
                <span>{instrumentState === "online" ? `${instruments.length} 筆結果` : "查詢狀態"}</span>
              </div>
              {instrumentState === "checking" ? (
                <div className="instrument-empty">正在查詢商品目錄……</div>
              ) : instrumentState === "offline" ? (
                <div className="instrument-empty">
                  <strong>商品目錄暫時無法讀取</strong>
                  <p>{instrumentError}</p>
                </div>
              ) : instruments.length ? (
                <div className="instrument-list">
                  {instruments.map((instrument) => (
                    <article className="instrument-row" key={instrument.symbol}>
                      <div className="instrument-symbol">{instrument.symbol}</div>
                      <div className="instrument-description">
                        <strong>{instrument.name_zh}</strong>
                        {instrument.name_en && <span>{instrument.name_en}</span>}
                      </div>
                      <div className="instrument-meta">
                        <span>{instrument.instrument_type}</span>
                        <span>{instrument.exchange_code}</span>
                      </div>
                    </article>
                  ))}
                </div>
              ) : (
                <div className="instrument-empty">
                  目前資料庫沒有符合條件的啟用商品。
                </div>
              )}
            </div>
            <div className="module-grid">
              {filteredModules.length ? filteredModules.map((module) => {
                const Icon = module.icon;
                return (
                  <article className="module-card" key={module.title}>
                    <div className="module-card-top">
                      <div className="module-icon"><Icon size={20} /></div>
                      <span className="phase-tag">{module.phase}</span>
                    </div>
                    <h3>{module.title}</h3>
                    <p>{module.description}</p>
                    <div className="module-card-footer">
                      <span>規劃中</span>
                      <ArrowUpRight size={16} />
                    </div>
                  </article>
                );
              }) : (
                <div className="empty-state">沒有符合的模組，請嘗試其他關鍵字。</div>
              )}
            </div>
          </section>

          <section className="section-block two-column-section" id="data-status">
            <article className="panel-card">
              <div className="panel-heading">
                <div className="panel-icon"><Database size={18} /></div>
                <div><h2>資料服務狀態</h2><p>工程環境連線檢查</p></div>
              </div>
              <div className="service-row">
                <span>前端介面</span><span className="service-ok"><CheckCircle2 size={15} /> 已啟動</span>
              </div>
              <div className="service-row">
                <span>後端 API</span>
                <span className={apiState === "online" ? "service-ok" : "service-pending"}>
                  {apiState === "online" ? <CheckCircle2 size={15} /> : <Activity size={15} />}
                  {apiMessage}
                </span>
              </div>
              <div className="service-row">
                <span>PostgreSQL</span>
                <span className={quoteState === "online" ? "service-ok" : "service-pending"}>
                  {quoteState === "online" ? <CheckCircle2 size={15} /> : <Activity size={15} />}
                  {quoteState === "online" ? "資料庫查詢正常" : quoteState === "offline" ? "資料庫查詢失敗" : "連線檢查中"}
                </span>
              </div>
              <div className="service-row">
                <span>市場行情</span>
                <span className="service-pending">
                  {quoteState === "checking"
                    ? "讀取中"
                    : quoteState === "offline"
                      ? "查詢失敗"
                      : quotes?.count
                        ? `取得 ${quotes.count} 筆有效報價`
                        : "尚無符合授權條件的公開行情"}
                </span>
              </div>
            </article>

            <article className="panel-card" id="ai-lab">
              <div className="panel-heading">
                <div className="panel-icon panel-icon-purple"><BrainCircuit size={18} /></div>
                <div><h2>AI 研究中心</h2><p>自研模型開發狀態</p></div>
              </div>
              <div className="ai-status-box">
                <div className="ai-status-mark"><BrainCircuit size={22} /></div>
                <div><strong>模型尚未建立</strong><p>目前階段先完成資料與工程基礎。</p></div>
              </div>
              <div className="forecast-periods">
                {["1日", "1週", "1個月", "3個月", "6個月", "1年"].map((period) => (
                  <span key={period}>{period}</span>
                ))}
              </div>
              <p className="panel-footnote">預測功能會在模型完成歷史驗證後啟用。</p>
            </article>
          </section>

          <section className="section-block two-column-section" id="calculators">
            <article className="panel-card">
              <div className="panel-heading">
                <div className="panel-icon"><Calculator size={18} /></div>
                <div><h2>金融計算中心</h2><p>標準公式、自訂參數與自訂公式</p></div>
              </div>
              <p className="panel-footnote">交易成本、股利、含息報酬、折溢價、追蹤誤差及風險指標將於 Phase 4 建置。</p>
            </article>
            <article className="panel-card" id="market-links">
              <div className="panel-heading">
                <div className="panel-icon"><Globe2 size={18} /></div>
                <div><h2>市場關聯研究</h2><p>指數、匯率、利率及產業關聯</p></div>
              </div>
              <p className="panel-footnote">相關矩陣、滾動相關性、Beta、多因子及關聯網絡將於後續研究階段建置。</p>
            </article>
          </section>

          <section className="section-block">
            <div className="section-heading">
              <div>
                <div className="section-kicker">ENGINEERING ROADMAP</div>
                <h2>第一階段工程進度</h2>
                <p>先完成前端、API 與資料庫基礎，再接入真實市場資料。</p>
              </div>
            </div>
            <div className="roadmap-card" id="roadmap">
              <div className="roadmap-line">
                <div className="roadmap-step roadmap-step-active"><span>01</span></div>
                <div className="roadmap-copy"><strong>工程基礎</strong><p>網站骨架、API、資料庫設定及 CI 測試</p></div>
                <span className="roadmap-state">進行中</span>
              </div>
              <div className="roadmap-line">
                <div className="roadmap-step"><span>02</span></div>
                <div className="roadmap-copy"><strong>市場資料引擎</strong><p>ETF 目錄、來源管理及歷史行情</p></div>
                <span className="roadmap-state muted">待開始</span>
              </div>
              <div className="roadmap-line">
                <div className="roadmap-step"><span>03</span></div>
                <div className="roadmap-copy"><strong>圖表與分析</strong><p>紅綠 K 線、技術指標及 ETF 研究頁</p></div>
                <span className="roadmap-state muted">待開始</span>
              </div>
            </div>
          </section>

          <footer className="page-footer">
            <div className="footer-brand">Taiwan ETF Intelligence <span>·</span> v0.1.0</div>
            <p>研究用途。所有行情、資料來源及模型狀態均以實際接入與驗證結果為準。</p>
          </footer>
        </div>
      </main>
    </div>
  );
}

function formatMarketNumber(value: number | null, maximumFractionDigits = 2): string {
  if (value === null || !Number.isFinite(value)) return "—";
  return new Intl.NumberFormat("zh-TW", { maximumFractionDigits }).format(value);
}

function MetricCard({ label, value, note, icon }: {
  label: string;
  value: string;
  note: string;
  icon: ReactNode;
}) {
  return (
    <article className="metric-card">
      <div className="metric-top"><span>{label}</span><div className="metric-icon">{icon}</div></div>
      <div className="metric-value">{value}</div>
      <div className="metric-note">{note}</div>
    </article>
  );
}

export default App;
