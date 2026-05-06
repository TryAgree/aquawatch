# ADR-0001: Record architecture decisions

- **狀態**：Accepted
- **日期**：2026-05-06
- **決策者**：阿恩

---

## 背景（Context）

AquaWatch 是阿恩的作品集專案，從一份完整的 `ARCHITECTURE.md` 出發，預計跨 6 個 Phase、多週開發。專案進行中會出現許多技術選型、範圍取捨、流程規範的決策。若僅以提交歷史或聊天紀錄保存，未來回顧時難以追溯「為什麼當初這樣決定」，也難以向公司或合作者說明設計意圖。

---

## 決策（Decision）

採用 [Architecture Decision Records (ADR)](https://adr.github.io/) 機制，將所有架構層級的決策以 Markdown 檔案存於 `docs/decisions/`，命名規則 `NNNN-kebab-case-title.md`。

每份 ADR 至少包含：

1. 標題與編號
2. 狀態（Proposed / Accepted / Deprecated / Superseded by ADR-XXXX）
3. 日期與決策者
4. 背景（Context）
5. 決策（Decision）
6. 後果（Consequences，含正反兩面）

`README.md` 與 `ARCHITECTURE.md` 在引用設計決策時，連結至對應 ADR。

---

## 後果（Consequences）

**正面**：

- 設計決策可追溯，未來回顧或交接時能快速理解動機
- 對外作品集展示時可呈現「軟體工程紀律」的訊號
- 強迫在做重大決策時把備選方案與後果寫清楚，減少倉促決定

**負面**：

- 增加文件維護成本（每個重大決策都要寫一份 ADR）
- 需要養成「先寫 ADR 再實作」的習慣
- ADR 過時時若未更新狀態，可能誤導後續閱讀者
