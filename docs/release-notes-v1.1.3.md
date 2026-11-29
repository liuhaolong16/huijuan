# 绘卷 v1.1.3 · 文档指针修正（零功能改动）

**本版不新增能力、不改判据。** 41 道判据、18 个模板、CLI 契约、退出码与 ¥9 买断条款与 v1.1.2 逐字等价。

## 修了什么

- `CHANGELOG.md` 开头原写「criteria_digest 恒见 `tools/digest.py`」——**该文件不存在**。真实实现是 `huijuan/core/digest.py` 的 `criteria_digest()`，由 `huijuan report` 与产物页输出。改为指向真实实现，不再给读者一条走不通的命令。
- 上架材料版本引用同步到 1.1.3（`huijuan.plugin.json`、`01-listing.md`、`05-review-checklist.md`、`06-publish-sop.md`、`README.md`）。

## 怎么验（同机实跑）

```bash
python tools/verify_all.py     # 17 项：PASS 17 / FAIL 0（含打包、解压验货、上架包干净环境验货）
python tools/doc_drift.py      # 门 41 / 模板 18 / 负控 10 / 样例 4 / 版本 1.1.3 一致
python tools/check_store.py    # 上架材料 42 项全 PASS
python tools/sync_version.py --check   # VERSION / pyproject / package.json / SKILL.md 一致
```

## 资产

| 文件 | 用途 |
|---|---|
| `huijuan-skill-1.1.3.zip` | 开发者包（技能 + CLI + gates + references） |
| `huijuan-1.1.3-py3-none-any.whl` | pip 安装包 |
| `huijuan-market-1.1.3.zip` | WorkBuddy 开放平台上架包 |
| `SHA256SUMS` | 上述文件的校验和 |

下载后先 `sha256sum -c SHA256SUMS`（Windows：`Get-FileHash` 比对）。

## 后续（已由 1.1.4 关闭）

本文件是 1.1.3 的历史归档，不回溯改写正文；下列两项未决已由 1.1.4 处理，当前版说明见 `docs/store/04-release-notes.md`。

- 商业许可正文原以「绘卷 1.1.2 技能包」为标的：1.1.4 把标的与版本号解耦为「以平台上架的当前版本为准」，不再随补丁版本改动法律文本。
- `docs/store/04-release-notes.md` 原为 1.1.2 存档：该文件随市场包交付，1.1.4 起更新为当前版本，旧版发行说明归入历史段落。
