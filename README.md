# Citation Audit

离线审核多轮调研报告的引用。除了核对来源编号和逐字引文，还要检查**成稿当时是否已经检索到该来源**。使用 Python 标准库，无需模型、API 密钥或联网。

## 一条看起来完全正确的错引

[反例](examples/counterexample.json)包含两份验收记录。第一轮只拿到“系统未通过验收”，第二轮才拿到“修复后已通过验收”。如果第一轮报告提前引用了第二份材料，拿最终资料表做字符串匹配就会遗漏这个错误。

| 轮次和结论 | 核对结果 | 原因 |
| --- | --- | --- |
| 第 1 轮第 1 条 | `future_source` | 2 号来源到下一轮才可用 |
| 第 1 轮第 2 条 | 字面匹配 | “通过验收”确实出现在“未通过验收”中，结论仍需人工复核 |
| 第 2 轮第 1 条 | `quote_mismatch` | 同一结论的第 2 段引文没有依据 |

## 运行

```bash
python citation_audit.py examples/trace.json
python citation_audit.py examples/counterexample.json
python -m unittest discover -s tests -v
```

第一个文件的两轮草稿共 5 条结论，5 条都通过字面核对。第二个文件故意包含问题，预期退出码为 1。输出给出轮次、结论序号、引文序号和错误类型，不回显引文正文。

退出码 0 表示所有结论都有字面匹配的引用。1 表示存在异常引用或没有任何结论。2 表示文件不可读、字段类型不符或来源总数矛盾。

## 输入约定

- `sources` 是按首次出现顺序排列的来源数组，每项包含 `snippet`。
- `history` 按时间排序。每轮的 `added` 是新增来源数量，累计数决定该轮可用的最大编号。
- 每轮的 `draft.findings` 包含结论，每条结论的 `evidence` 是由 `source` 和 `quote` 组成的数组。编号从 1 开始。全部引文通过才计入 `attributed`。

[实现](citation_audit.py)只检查已保存的轨迹。它依赖来源顺序和轮次记录可信，无法判断推理是否成立，也不会获取网页全文。

[示例报告](examples/trace.json)来自 [DeepResearch Agent 的虚构客服工单案例](https://github.com/ranxiao0218-afk/DeepResearch-Agent/blob/36ae642e3ecaaef50bde0f42f4922a2e4ebe7447/examples/trace.json)，保留了原项目的 [MIT 许可](LICENSE)。本项目独立实现了对历史版本的回放、异常定位与命令行检查。
