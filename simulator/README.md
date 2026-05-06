# Simulator — 水質感測器模擬器

> 待 T1.5 / T4.1 實作後完整填入。

---

## 用途

可獨立執行的 Python CLI，定時透過 HTTP POST 將模擬水質資料推送至後端 `/api/v1/ponds/{id}/readings`。模擬器與真實硬體共用同一份 API contract（架構書 §2、§3.3）。

---

## 情境（Profiles）

- `normal` — 正常水質（T1.5）
- `hypoxia` — 缺氧情境（T4.1）
- `disease_wssv` — WSSV 病害情境（T4.1）
- `disease_ehp` — EHP 病害情境（T4.1）

詳見 `profiles.py`。

---

## 用法（待實作）

```bash
# (TODO: T1.5 後填入)
```
