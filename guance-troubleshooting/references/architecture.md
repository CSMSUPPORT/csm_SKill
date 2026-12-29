# 按服务定位排查范围

2026-12-29 根据通用架构图和部分 Kodo、DataFlux Func 源码整理。示例采用 GuanceDB 指标存储、GuanceDB 3.0 日志存储和 Func2 默认调度。实际版本、后端、队列与服务名须在目标环境核实。

## 先选一条链路

| 请求或数据 | 路径 | 下一步证据 |
| --- | --- | --- |
| 外部采集 | DataKit → DataWay → kodo-nginx → kodo → NSQ → kodo-x → 存储写入 | 匹配同一条数据或同一批次的入口响应、投递、消费、写入结果 |
| 用户查数 | front-webclient → Studio 业务 API → kodo-inner → 查询后端 | 从实际请求找 trace_id、query_id、分项响应及耗时。集成方可经 open-api 进入 |
| 规则与调度 | Studio 后端保存规则、向 Func server / server-inner 注册任务 → Func 调度 → 业务 worker | 分开核对规则版本、注册、派发、执行记录 |
| 任务查询与回写 | 业务 worker → kodo-inner → 查询后端，结果返回 worker。生成的指标或事件经 internal-dataway → kodo → NSQ → kodo-x → 对应存储 | 按轮次对齐查询结果、生成对象、回写、可查时间 |
| 通知 | 形成事件 → 策略、静默、重复间隔判断 → 外部通道 | 分别验证事件记录与通知。逻辑分支不保证物理并行或事务独立 |

## 同名组件与存储

- kodo 接入处理，kodo-x 消费写入，kodo-inner 查询聚合。按实际服务和角色找日志，图中的节点名不能直接当作可检索的 `service` 值。
- NSQ 采集队列中的 nsqd 承载消息，nsqlookupd 做发现，nsqadmin 展示管理信息。按数据类型找 topic，再确认实际 channel，区分主消费与备份、扫描等额外消费者。
- 日志 `df_logging` 与指标 `df_metric` 在图示方案中各自使用 guance-insert / guance-select。日志侧区分对象存储数据文件和 PostgreSQL 元数据，指标侧查 guance-storage。用租户、索引、端点或集群区分同名组件。
- 事件 `df_event` 单独核对。Kodo 按工作空间的事件存储配置路由，已核对版本可见 ES、ScopeDB、Doris 路径。总图仅展开日志与指标，两者都不能替代事件存储核查。
- Studio MySQL 中的规则、权限、仪表板与 Func 的任务配置和执行记录分开核对。Func 关系库按部署可为 MySQL 或 PostgreSQL。Redis 要按用途区分 Kodo 配置缓存、Studio 策略缓存和异步任务、Func 队列/锁/执行状态。图上分框不能推断实例数量或故障隔离范围。

若已配置 source_root，可按实际目录查阅 `kodo/apis/kodo_request.go`、`kodo/utils/common.go`、`kodo/workers/worker_event.go` 以及 `dataflux-func/worker/beat.py` 和 `dataflux-func/worker/tasks/cron_job_starter.py`。源码描述可行路径，线上是否走到该分支须有运行证据。
