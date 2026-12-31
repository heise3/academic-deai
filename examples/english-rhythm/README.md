# 同一个比较，三种写法

[改写前](source.md) · [改写后](revised.md)

这是一个虚构的写作示例。研究、数字与引文编号均为演示材料。我们要比较的是同一批人在同一时期内，按两种来源计算的至少一次爽约者比例。

| 片段 | 原句词数 | 改写后各句词数 | 为什么在这里断句 |
|---|---|---|---|
| 摘要 | 52 | 18、10、19 | 先交代同一批患者和时间窗。调查估计单独成句，下一句把预约记录的估计、差值和置信区间放在一起。 |
| 引言 | 57 | 16、14、19 | 先说明调查的用途，再指出以往比较的时间窗不同。最后提出把人和时间对齐后仍值得问的问题。 |
| 讨论 | 47 | 23、15、16 | 首句保留两种来源和相同的观察条件。下一句并列两种解释，末句说明为何无法辨别各自的贡献。 |

摘要中 9% 和 14% 指患者比例，差值是 5 个百分点。没有把记录当作金标准，也没有改写成漏报了 5% 的就诊次数。讨论里两种解释各保留一个 *may*，所以内容检查会提示多出一个情态词。两种解释仍然都是推测。

在项目根目录可复测这组片段。原稿会触发严格检查，修订稿符合项目的句长目标。这个例子只演示这一处改写。

```sh
python3 scripts/sentence_rhythm.py examples/english-rhythm/source.md --strict
python3 scripts/sentence_rhythm.py examples/english-rhythm/revised.md --strict
python3 scripts/content_lock.py examples/english-rhythm/source.md examples/english-rhythm/revised.md --strict
```
