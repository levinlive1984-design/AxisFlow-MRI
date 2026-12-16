# AxisFlow — Market Risk Index (MRI)

**v1.0.0-rc.1**｜獨立候選版。原始基準 AxisFlow v1.0.0-rc.41 (f75dae3a72d62c39b5c1014bd24ec0578926b2c1)。原專案不需覆蓋，也不修改原 Worker、R2 或設定。

## 使用方式
1. 解壓整包；將根層檔案上傳至新的 GitHub 倉庫，設定 GitHub Pages 從主分支根目錄發布。保留 vendor/。不用 GitHub Actions 排程。
2. 開啟 index.html（建議透過 GitHub Pages 或本機靜態伺服器），點右下角「設定」。沒有已配置來源時顯示等待畫面，絕不以合成行情代替。
3. 資料來源三選一：
   - **Twelve Data 個人 API Key**：最快試用方式。輸入自己帳戶的 Key；不寫入 LocalStorage，也不放進專案。瀏覽器直接請求供應商，Key 對本人瀏覽器可見，僅適合私人試用。供應商方案需支援六檔 ETF 和 CORS，未實測。
   - **Cloudflare Worker**：正式整合建議。部署本包 cloudflare/ 內獨立 Worker；再將網址填進設定。
   - **歷史 CSV**：輸入自己取得且有使用權的拆股調整後收盤價。欄位 `date,XLK,XLC,XLY,XLP,XLU,XLV`，至少 21 個共同交易日，建議 300+ 日。日期 YYYY-MM-DD，美東交易日。無行情內建，範本僅欄名。
4. 成功後日線、週線、MA3、BB、1M/3M/6M/1Y/ALL 可用。圖表支援原生十字線、平移、滾輪縮放。每 30 分鐘在可見頁面嘗試更新，手動更新亦可。最新資料日期、來源、錯誤與快取皆有標記。快取並非即時報價。個人直連模式重開頁面必須重新輸入 Key。

## Cloudflare Worker（獨立部署）
不使用、不覆寫既有 AxisFlow Worker。可用 Cloudflare 控制台建立 `axisflow-mri` Worker，使用 `cloudflare/worker.mjs` 內容，或用 Wrangler：
```
cd cloudflare
# 先編輯 wrangler.toml 的 ALLOWED_ORIGIN 為你的 GitHub Pages origin，如 https://yourname.github.io（不含路徑）
npx wrangler secret put TWELVE_DATA_API_KEY
npx wrangler deploy
```
將部署結果的 HTTPS origin 輸入 MRI 設定。固定代理 `/api/mri/history`，六檔日線一次批量請求、最多 1500 筆/檔、15 分鐘 Worker 快取（依 Cloudflare cache 可用性）。沒有 Cron、KV、R2 或其他排程。可用逗號分隔多個允許 origin；CORS 限制不是身分驗證，公開 Worker 仍需視使用情況設定 Cloudflare 存取控制及速率限制，避免配額被濫用。不可將 API Key 寫進 GitHub。資料公開展示或再散布前須確認 Twelve Data 授權及適用方案。未部署 Worker、未取得金鑰，故不能保證供應商真實回傳或免費方案六檔可用。

## 指數定義
- 進攻組：XLK、XLC、XLY；防禦組：XLP、XLU、XLV。每組每日等權重重新平衡，每檔 1/3。
- 每日報酬 = 當日收盤 / 前一交易日收盤 − 1；每組日報酬為三檔平均。20 個交易日報酬以每日報酬連乘，轉為百分比。各成分側欄為各自 20 日價格報酬，與每日再平衡組合報酬不必等於三者簡單平均。
- MRI = 50 + 50 × tanh((進攻組報酬% − 防禦組報酬%)/10)。10 百分點是初版映射尺度，非統計校準結果；50 為相對強弱分界，不是多空或勝率。價格報酬不含股息；供應商要求拆股調整。
- 共同日期區間內缺任何一檔則拒絕計算；頭尾不同取共同交集並標示尾端差異。若所有六檔一起缺日期，未核對正式交易日曆，無法偵測。美東 18:00 前排除當日日值，避免盤中資料；不保證供應商最終修正。
- 週線取每週最後可用日線 MRI 值，當週可能未完成。週線 MA3/BB20 使用週樣本；非改以 20 週報酬重算。
- `mri-core.js` 提供 UMD / CommonJS API：`AxisFlowMRI.calculate(raw)`, `weekly(points)`, `indicators(points)`, `parseCSV(text)`。`raw` 是六檔 symbol → `{date,close}[]`。可日後串入 AxisFlow，不與交易資料共用 LocalStorage。`mri-data.js` 管理資料來源；`mri-app.js` 管理頁面。原始 `style.css`、品牌資源、vendor/engine.js 與授權直接沿用；`mri.css` 僅 MRI 排版調整。

## 驗收
見 TEST_REPORT.md 與 evidence/。執行 `node --test tests/*.test.cjs`，及 `python tests/browser.py`（Python Playwright、Chromium）。瀏覽器測試為合成測資，不是行情；本環境禁導覽，採注入實際本地 HTML/CSS/JS 和替代 storage 測試。正式網址與真實 API 未驗證。
