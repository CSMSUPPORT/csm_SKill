# RUM 上报和会话回放

定位站点、空间、应用、SDK 版本、端类型、session_id、view_id 和准确时间。先区分 RUM 上报接口自身失败、RUM 记录的业务接口失败、回放不可用。业务接口超时看 [请求排查](data-query.md)。海外跨站先核对所配海外日志空间的 guance_site 覆盖。

## DataWay 写入 503

- 日志查看器历史筛选 `service:dataway AND guance_site:<业务站点> AND dataway_code:503 AND "/v1/write/rum"`。按实际站点、字段和状态替换，区分普通 RUM 和回放路径。先按 pod_name 和分钟对齐客户端失败记录，再按尖峰缩小分桶。同期比较总请求、503 占比、受影响实例及正常实例。
- 可在已核实的日志索引（常见 default）的 gin / dataway-log 找请求和转发证据。若有 `dw` 指标，按实例、路由和时间比较 `dataway_http_concurrency_in_flight`、`dataway_http_concurrency_waiting` 与 `dataway_http_concurrency_requests_total{result="waiting_full"}` 的增量。核对实例和 Pod 映射，检查重启和计数器回退。
- 等待队列满与拒绝时间一致时可支持并发拒绝的判断。区分直接拒绝原因和占满原因，继续看请求量、下游等待、慢请求和版本配置。观测峰值不能代替配置上限。

## 入口置灰、无分片、播放异常

1. **标记与数据**。在授权范围内对齐应用和 Session，检查 `has_replay`、View 的 `session_has_replay`、SDK 采样及 `session_replay_stats`，再核对 `session_replay` 实际分片、起止时间与完整快照。查询 200 仍要看 series 和错误。标记、分片存在、连续可播放是三项不同证据。
2. **会话边界**。从会话开始覆盖到结束及上传余量。短会话、跳转、切域时对比后续 URL、时间和设备特征，核对 session_id 是否变更。优先选同应用、页面和版本的正常会话。不要把会话计数当作播放成功率。
3. **上传与存储**。历史入口 `source=gin`、`service=dataway`、`POST /v1/write/rum/replay`，转发可见 `/v1/upload/rum/replay`。对齐上传时间、响应、分片与存储操作。访问日志若没有 Session ID，只能说明该路径的总体情况。应用 ID 命中告警排除规则、用量统计、旧文件清理或其他会话慢写均不能证明目标会话上传结果。
4. **读取与渲染**。有分片时查 `/api/v1/session/replay/get` 返回体、解码、完整快照和播放器错误。只有样式或音频异常时，比较原分片序列化内容、资源加载与回放 DOM 的实际属性，区分录制缺失和播放器恢复异常。另一个会话复现相同症状只作线索。

需要对照相似故障时，读[脱敏案例 R 组](../cases/rum.md)。
