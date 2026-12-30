# 观测云排障技能 · 团队安装与配置

## 1　安装后即可离线使用

解压后将整个 `guance-troubleshooting` 文件夹放在 Codex 的技能目录，默认主文件应为 `~/.codex/skills/guance-troubleshooting/SKILL.md`。使用自定义 CODEX_HOME 时，放在其 skills 子目录。避免重复套一层同名文件夹。已有旧版本先备份个人改动。新会话中可直接指定 `$guance-troubleshooting`。

例如“日志上报成功但页面晚几分钟才查到，帮我分析这个脱敏 BR”。离线分析可使用附带的 7 个专题和 21 条案例摘要，无需账号、Owl、源码或原始报告。只问入口不会触发查询。

## 排障时可以做什么

Ego、Owl 和其他工具均遵守[排障默认只读](../SKILL.md#排障默认只读)。管理员权限不会自动授权变更。该规则约束技能的操作行为，不会降低账号或凭据的实际权限。需要平台强制限制时，使用只读角色或只读凭据。

- “查一下为什么没告警”允许查看已授权范围内的事件、策略和发送记录。即便发现配置错误，也只给修改建议，不改规则或发测试消息。
- “把指定监控器的阈值从 90 改为 95”只授权这项修改。确认目标和单位后，在已有访问权限范围内执行并回读，不能顺带修改其他监控器。
- 用 POST 查询数据时，先确认接口只做检索。浏览器开关若会自动保存，切换前就需要明确授权。

## 2　按需要设置自己的入口

以下命令在技能文件夹下执行。自定义 CODEX_HOME 时，将下方 cd 路径替换为实际安装目录，例如 `cd "$CODEX_HOME/skills/guance-troubleshooting"`。自检只需要 Python 3.9 或更高版本的标准库。Windows 可将 python3 换为 py -3，~ 指个人主目录。

```sh
cd ~/.codex/skills/guance-troubleshooting
python3 scripts/check-environment.py
python3 scripts/check-environment.py --init
```

`--init` 将[空模板](../config/workspace.example.yaml)复制到 `~/.config/guance-troubleshooting/workspace.yaml`，不会覆盖已有文件。也可以手工复制。只编辑技能目录外的这一份。配置采用 YAML 兼容的 JSON 写法，请保留双引号、花括号和逗号，不加注释或尾逗号。这样自检不需要安装 YAML 解析库。Windows 路径推荐用正斜杠，例如 `"source_root": "D:/work/repos"`。

| 字段 | 填写方法 |
| --- | --- |
| role | platform 为国内平台日志，func 为任务和通知，overseas 为海外跨站日志。按需复制一行并改为 dedicated（专属部署）、explicit（明确指定才用）或 customer（客户业务） |
| site、name、uuid | 填自观测空间自身的站点、名称和完整工作空间 UUID。UUID 常见格式为 wksp_ 后接 32 位十六进制字符，自检按此格式验证。只配置自己需要的条目，其他行留空或删除。已填写的每行须有这三项 |
| index | 常用日志索引，默认示例为 default，按实际环境核对 |
| owl_host、profile | 可选。仅填接口主机名及可选端口、Owl 中已有的配置名称，帮助核对连接。这里的值不会登录或切换 Owl |
| browser | auto 使用可用的已授权浏览器，ego 使用 Ego，off 禁用浏览器。也可填写其他已安装工具名称。用户当次要求优先 |
| source_root、reports_root | 可选。填写代码仓库父目录和个人报告根目录，可使用 ~/。缺少源码不影响排查流程。复核原始案例时可在个人配置旁建立 sources.md，按案例编号记录本机相对路径 |

例如，客户的业务站点 B 由站点 A 的平台空间统一观测。platform 行填 A 的信息，实际筛选用 `guance_site:B`。客户业务空间是另一个目标。多个空间可按实际情况使用相同角色，靠站点、名称和 UUID 区分。不要根据角色自动授予查询权限。

## 3　需要线上数据时再接入 Owl

按团队渠道安装 Owl CLI 和 `owl-diagnostics` 技能，使用自己的账号与授权。在本机终端用 `owl -h`、`owl login --help` 核实命令。需要登录时按本机版本选择 `owl login` 的交互方式或 `owl login --dpop` 的 Studio 临时授权码方式。已有合适身份可复用。用 `owl workspace current` 核对目标，多个配置按 CLI 帮助显式指定 profile，避免改变默认空间。客户空间实查前须再次取得明确同意。

API Key 等凭据只进入个人 Owl 凭据配置。请勿将凭据写进此映射、命令示例、聊天或共享包。需要查看控制台时，使用自己已登录且有对应权限的浏览器。选择 ego 的成员另需 ego-browser 命令及技能。

```sh
python3 scripts/check-environment.py --require-owl
```

该选项在缺少 Owl 命令、常用目录中的配套技能或有效空间映射时返回非零。默认检查允许以上三项缺失。两种检查均不读取 Owl 凭据，不验证网络、登录、权限和目标 UUID。若插件安装在其他目录，配套技能发现结果需人工核对。`--config 路径` 仅用于检查其他映射，运行技能仍以默认位置为准。

## 4　验证与更新

- 问“自观测”。配置后应看到自己的候选入口，未配置时应提示缺项。不会访问云端。
- 问“监控器当轮对象数为 0，现在 raw 能查到，为什么没恢复”。应先检查当轮是否有可判定的对象、无数据策略和历史状态，再查恢复事件及通知。
- 更新时仅替换技能文件夹，保留个人配置目录。共享时仅发经过检查的技能包，个人配置、原始案例、浏览器会话和 Owl 目录均留在个人设备。
