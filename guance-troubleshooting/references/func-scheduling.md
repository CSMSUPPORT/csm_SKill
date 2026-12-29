# Func 定时任务没有按期执行

先在 Func 自观测空间的任务日志索引核实 `DFF_task_record_func` 覆盖，查业务空间、规则或函数标识、计划时刻附近的任务 ID、实际开始和结束时间。采集函数、监控检测函数、通知函数分别查，勿拿同分钟的另一类成功记录替代。仅凭任务日志缺失不能推断调度未发生。

## 取一轮异常和相邻正常轮比较

1. **规则是否生效**。对照 Studio 业务规则与 Func 注册的定时任务、函数版本、时区、启停、暂停、有效期及周期。保存成功后仍要找注册和派发证据。
2. **是否派发**。Func2 默认由 worker-beat 触发系统任务，经 Redis Q0 交给调度角色（常见 worker-0）执行 CronJobStarter，读取任务配置并判断本轮是否匹配。多个无关任务同一时刻漏跑，可先查 beat、Q0 消费及调度实例变化。
3. **投到了哪里**。按脚本 extraConfig.queue、默认定时队列与部署监听映射确认 Qn。默认 Q2 不能推出由 worker-2 执行。核对队列长度限制及当时的可用性。已核对版本的 `put_tasks` 遇队列不可用可跳过该轮投递，须有当时限制和队列证据才能判断。
4. **延迟或积压**。区分立即入 Qn 与进入延迟队列后由 beat 到期释放到 Qn。比较计划触发、预期释放、实际入队、worker 开始和结束。区分配置等待、分散调度、排队与执行耗时，优先查同队列其他任务和实际监听的 worker。
5. **执行到哪一步**。已运行则查具体脚本的查询请求、返回对象数、生成点数/事件数、回写状态和耗时。任务 success 只说明该次任务的返回状态。没有结果记录时核对结果保留和 ignoreResult 配置。

如有源码，可按 source_root 核对 `dataflux-func/worker/tasks/cron_job_starter.py` 的 `get_cron_job_queue`、`is_worker_queue_available`、`put_tasks`，以及 `dataflux-func/worker/beat.py` 的 `release_delayed_tasks`。

可对照[采集与检测同秒发生的案例 M02](../cases/monitor-alert.md)，区分任务完成、数据写入与当轮可查时间。
