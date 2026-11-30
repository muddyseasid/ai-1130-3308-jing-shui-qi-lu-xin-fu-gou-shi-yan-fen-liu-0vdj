# 净水器滤芯复购实验分流 · 业务规格

售后增长负责人提交滤芯订阅实验访问事件。家庭设备级稳定分桶，按活跃保修筛选流量，去除多端重复曝光并检测分流失配。

最终输出为样本比例失配时冻结的推广配额。决策状态以 `result.decision` 为准，`stages` 按计算顺序保留输入与结果摘要。

## 决策阶段

### `home_segment`

按时点选保修资格，后到或相同生效时点的冲突记录不覆盖有效权益。

输入字段 `households`（rows）、`as_of`（int）。

可复算核对项 `inactive_homes`、`active_homes.0`。

### `filter_bucket`

以实验版本和家庭键做 BLAKE2b 分桶，每个家庭只有一个展示组。

输入字段 `active_homes`（words）、`revision`（str）、`allocation`（num）、`enabled`（flag）。

可复算核对项 `household_assignment.A16`、`bucket_threshold`。

### `surface_exposures`

只计符合保修范围且已知的首次家庭到访，并单独统计未分配到访。

输入字段 `arrivals`（rows）、`household_assignment`（obj）、`as_of`（int）。

可复算核对项 `repeat_count`、`deduped_exposures.0.entry`。

### `allocation_balance`

按家庭曝光计算 Pearson χ²，低期望频次采用双侧精确二项检验，对样本量不足与失配使用不同状态。

输入字段 `deduped_exposures`（rows）、`allocation`（num）、`minimum_sample`（int）、`srm_cutoff`（num）。

可复算核对项 `allocation_health.status`、`allocation_health.size`。

### `rollout_quota`

以分流健康和活动开关签发当期配额，记录实际采用的实验版本。

输入字段 `allocation_health`（obj）、`experiment_revision`（str）、`enabled`（flag）、`quota`（int）、`unknown_homes`（words）。

可复算核对项 `decision`、`outbound_quota`。

## 单据与核对

`rows` 是由对象组成的数组，`obj` 是键值对象，`words` 是字符串数组，`ints` 是整数数组。数值须有限。快照中的后续字段由前序模块派生。

单据时点使用业务输入约定的分钟或日序，具体单位见阶段规则。运行指纹以按键排序的 UTF-8 JSON 计算 SHA-256。相同单据与策略重跑生成同一指纹。

下游动作由 `result.handoff` 记录。业务状态与请求错误分别处理。字段缺失或无效返回 422。有效单据依据模块输出给出签发、冻结、转派或保留证据的结论。
