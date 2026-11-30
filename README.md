> 本地环境准备见 [RUNNING.md](RUNNING.md)。当前执行环境不提供 Docker，不要先尝试 `docker compose`。

# 净水器滤芯复购实验分流

售后增长负责人用它处理滤芯订阅实验访问事件，取得样本比例失配时冻结的推广配额。家庭设备级稳定分桶，按活跃保修筛选流量，去除多端重复曝光并检测分流失配。

## 启动与演示

```bash
docker compose up -d --build --wait
docker compose exec -T app python -m repair_split.cli allocate-refills --summary
docker compose exec -T app python -m repair_split.cli allocate-refills --case exception --summary
docker compose exec -T app python -m repair_split.cli inspect home_segment
docker compose exec -T app pytest -q
```

- 接口文档 `http://127.0.0.1:18267/docs`


调用 `/api/scenarios/regular` 或 `/api/scenarios/exception` 取业务单据，将其中的 `values` 原样 POST 到 `/api/run`。单独执行阶段时，可在接口文档里查看阶段契约。

CLI 的 `--input` 支持 JSON 文件与标准输入 `-`。`--stop-at` 可以在任一阶段停算。可将完整输出保存到文件，再执行 `verify <决策单路径> --input <原单据路径>` 核对。

[业务规格](docs/SPEC.md)
