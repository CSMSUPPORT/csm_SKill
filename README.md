# 观测云 CSM 技能库

遇到客户问题，先把故障定位到具体环节。问题处理后，可以把脱敏材料写成技术文章，或制作成客户能离线打开的实操课件。三个 Codex Skill 可单独安装，按任务选用。

| 想完成的事 | 选择 Skill | 从这里开始 |
| --- | --- | --- |
| 定位告警、查询、采集或回放问题 | [guance-troubleshooting](guance-troubleshooting/SKILL.md) | [7 个排障专题](guance-troubleshooting/references) · [21 条脱敏案例](guance-troubleshooting/cases) |
| 将 SOP、排障笔记改成文章，或在发布前审稿 | [guance-best-practice-writing](guance-best-practice-writing/SKILL.md) | [文章写法](guance-best-practice-writing/references/article-pattern.md) · [发布检查表](guance-best-practice-writing/references/publication-review.md) · [21 条审稿判例](guance-best-practice-writing/references/review-cases.md) |
| 制作可翻页、可搜索、可打印的 HTML 教程 | [guance-html-tutorial](guance-html-tutorial/SKILL.md) | [示例课件源码](guance-html-tutorial/assets/training.html) · [培训与验收](guance-html-tutorial/references/training.md) |

## 安装

在 Codex 对话中粘贴以下请求，按需保留要安装的目录。已有同名技能时先检查本机版本和个人改动。

> 请用 skill-installer 从 GitHub 仓库 CSMSUPPORT/csm_SKill 安装 guance-troubleshooting、guance-best-practice-writing 和 guance-html-tutorial。跳过已有目录。

也可以[下载 ZIP](https://github.com/CSMSUPPORT/csm_SKill/archive/refs/heads/main.zip)，解压后将需要的技能文件夹完整复制到 `~/.codex/skills/`，或自定义的 `$CODEX_HOME/skills/`。每个技能目录下应直接包含 `SKILL.md`。安装后重启 Codex。

<details>
<summary>使用命令行安装本次新增的两个技能</summary>

以下命令适用于有 Python 3 和内置 skill-installer 的 macOS 或 Linux 环境。已安装某项时请从参数中去掉对应目录。

```sh
python3 "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-installer/scripts/install-skill-from-github.py" \
  --repo CSMSUPPORT/csm_SKill \
  --path guance-best-practice-writing guance-html-tutorial
```

</details>

## 用同一个问题试用三个技能

以下为教学示例。可以只选其中一个，或把上一步的脱敏结果作为下一步输入。

**定位问题**

[排障默认只读](guance-troubleshooting/SKILL.md#排障默认只读)。Ego、Owl 和其他工具都按操作的实际效果判断读写。即使账号有管理员权限，也只有用户明确授权后才能修改配置、触发任务或发送测试通知。

> $guance-troubleshooting 用户点提交后没有提示。HAR 显示 HTTP 200，但我们没有业务响应体。只用现有材料，说明能确认什么、还要查什么。

**整理文章**

> $guance-best-practice-writing 把这份脱敏排障笔记整理成一篇关于“怎样判断提交是否成功”的观测云最佳实践。保留图片顺序，区分实测与预期，单列缺失的证据。

**制作课件**

> $guance-html-tutorial 用这份文章制作面向一线支持的离线培训课件。从一次提交操作串起 Session、Action 和 Resource。保留阅读模式，在附页加入数据类型速查。

下载后可直接用浏览器打开 `guance-html-tutorial/assets/training.html` 体验示例。模板含 4 页正文和 1 页附录。修改工作副本后可用以下命令从仓库根目录生成单文件课件。

```sh
python3 guance-html-tutorial/scripts/pack_offline_html.py \
  --src guance-html-tutorial/assets/training.html --out ./delivery.html
```

## 按需配置

| 功能 | 使用条件 |
| --- | --- |
| 离线排查、文章起草和静态评审 | 使用已有脱敏材料即可。访问飞书、控制台或在线文档时使用自己的授权 |
| 线上排查 | 按[安装与配置指南](guance-troubleshooting/references/setup.md)准备 Owl、owl-diagnostics 和本机入口映射。查询客户空间前明确授权 |
| 文章里的可执行 DQL | 使用 dql 和 dqlcheck 逐条核验。没有校验环境时保留待验证说明 |
| HTML 打包 | Python 3.9+。PNG/JPEG 转 WebP 需 cwebp，使用 `--keep-original` 可保留原图。原图应先检查敏感信息和元数据 |
| 课件自动验收 | 可选 Node.js、Playwright 和 Chromium 或 Chrome。手工验收请参照[培训验收](guance-html-tutorial/references/training.md#验收) |

## 维护与更新

只提交可公开的规则、示例和模板。个人操作偏好及工作空间映射保存在仓库外。请勿提交客户原始材料、真实账号、凭据或内部链接。审稿、制作课件不自动授权修改源文档或发布内容。

- 2026-12-30　统一排障工具的只读规则，补充查询、自动保存和测试通知的授权示例。
- 2026-12-29　新增最佳实践编写与审核、HTML 培训教程，提供脱敏写作示例、发布检查表和离线课件验收工具。
- 2026-12-29　发布观测云排障技能，包含离线自检与个人配置模板。

<details>
<summary>查看观测云排障 Skill 宣传海报</summary>

![观测云排障 Skill 的六类常见问题和排查方式](docs/guance-troubleshooting.png)

</details>
