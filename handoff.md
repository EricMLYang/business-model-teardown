# 交接

收工時更新，只留最新的一份。規則在 [`AGENTS.md`](AGENTS.md)，這裡只寫做到哪、下一步做什麼。

## 2026-12-30 收工

**做到哪**

- 沒有疑慮的公司有 31 家，放在 [`companies/`](companies/README.md)。下載後用瀏覽器打開 `index.html` 看總覽，打開 `search.html` 查數字。
- 最後一批核對完的 13 家：亞馬遜、沃爾瑪、新思科技、Autodesk、CoreWeave、Databricks、UL、大立光、訊芯、統一超、全家、興富發、信義。
- 台積電、輝達、博通、超微先從 `main` 拿下來改寫，因為股價和倍數引自數據網站，跟現在的規則不合。改完會放回來；舊版還在 `scorecards` 分支。
- `method/` 和 `judgments/` 共 9 頁還沒進版控：作者還沒讀過，commit 檢查會擋。所以 `README.md` 裡這兩個連結在 GitHub 上打不開。

**下一步，照順序**

1. 把還在核對出處的那一批做完，一次一家，照 `AGENTS.md`「有沒有疑慮」的流程。
2. 改寫台積電、輝達、博通、超微，清掉疑慮再放回 `companies/`。
3. 全部跑一次 `python scripts/build.py`，再停下來給作者看。

**已經知道、還沒處理的**

- 研華、91APP、群聯的「買進別家股票」含「預付投資款」這個科目。統一超同一個科目裝的其實是買土地的錢，這三家還沒逐一翻附註確認。
- 研華、Bentley 只有財報表；Arent、達梭、日立、西門子只有名字和簡介，內容還沒寫。
- 已評分的四家算 ROIC 時扣掉全部現金，其他公司留兩個月營收的現金，兩種不能直接比。要不要統一，等作者決定。

**換一台電腦接著做**

1. 下載 repo 之後，先跑 `git config core.hooksPath .githooks`。
2. 有疑慮的公司、原始資料和每一家的核對紀錄都不進版控，只在原本那台電腦：`companies/_local/`、`.internal/`、`drafts/`。要接著做，先把這三個資料夾帶過去；少了 `.internal/`，commit 檢查會直接擋下來。財報原檔 `drafts/sweep/_raw/` 可以不帶，要用再抓。
3. 帶過去之後，從 `drafts/sweep/_todo.md` 看每一家做到哪。同一家不要在兩台電腦上各改各的。
