# Halo 博客功能测试（开源项目功能测试）

> **项目定位：基础测试主项目**——主交付是测试计划 / 测试用例 / 缺陷管理 / 测试报告，证明基础测试底子。
> 接口自动化加分项见「订单交易链路测试（接口自动化与数据校验）」；本项目不是接口自动化框架。
> 被测对象为真实开源产品 Halo（博客/CMS），交付测试文档与证据，**不做源码贡献、不改 Halo 源码**。

## 核心交付（基础测试岗主项目）

| 顺序 | 交付 | 内容 |
|---|---|---|
| 1 | [00-测试计划.md](00-测试计划.md) | 被测对象/环境/范围/策略/准入准出/风险/进度 |
| 2 | [01-测试用例表.md](01-测试用例表.md) / [.xlsx](01-测试用例表.xlsx) | **42 条用例（TC01–TC42）12 字段** + 评论展示判定表（R1–R4 均执行） |
| 3 | [02-缺陷记录.md](02-缺陷记录.md) / [.xlsx](02-缺陷记录.xlsx) | 禅道格式，**2 严重 + 1 一般 = 3 个缺陷**（BUG-H01/H02/H03，均绑定用例），含复现/验证标准/证据/生命周期 |
| 4 | 执行 / [03-回归记录.md](03-回归记录.md) | 42 条：通过 34 / 观察项 3 / 失败 5 / 阻塞 0；现场恢复 + 最新版本 v2.27.4 回归 |
| 5 | [04-测试报告.md](04-测试报告.md) | 结论/覆盖/统计/缺陷分布/遗留风险/下一轮建议 |

缺陷摘要：**BUG-H01**（严重，文章别名 slug 不校验唯一，重复 slug 占用固定链接，**纯 UI 可复现**，TC13/14）、**BUG-H02**（严重，评论 subjectRef 缺 version 被接受落库致后台评论列表 500，TC32/33，定级说明见 02）、**BUG-H03**（一般/P2，接口建文章 autoGenerate=true 且 content 缺失时摘要生成 NPE 并 re-enqueue，**TC42**）。


## 测试能力覆盖

| 能力项 | 本项目证据 | 覆盖 |
|---|---|---|
| 测试流程 | 00-计划/01-用例/02-缺陷/03-回归/04-报告 | 完整 |
| 用例设计 | 等价类/边界/场景/判定表；42 条 12 字段（R4/TC42 已补） | 完整 |
| 缺陷管理 | 禅道格式；2 严重 + 1 一般；复现/验证标准/生命周期；均绑定用例 | 完整 |
| 接口测试 | Postman 10 请求 + 断言（辅助取证） | 基本 |
| 数据库校验 | SQL 16 条（资源级 + 状态级，辅助取证） | 基本 |
| 抓包取证 | 登录 RSA+CSRF 抓包 HAR + 改参重放（HAR 可导入 Fiddler 复现） | 基本 |
| 自动化 | Playwright/requests 辅助执行；自动化框架见订单项目 | 辅助 |
| 性能 | 订单项目 JMeter 2267/0 | 不在本项目 |
| Linux/Git | 订单项目 CI/Linux；本项目 Windows | 部分 |
| 真实产品 | Halo 开源 CMS，多角色/工作流 | 完整 |


## 环境与版本

| 项 | 值 |
|---|---|
| 被测项目 | Halo 2.20.18 LTS（主基线，2.20 为官方首个 LTS）；另部署最新 v2.27.4 做真回归（H02/H03 已修复、H01 仍未修复） |
| 操作系统 | Windows（本地） |
| 运行时 | OpenJDK 21.0.2 |
| 数据库 | H2 file（MODE=MySQL，AUTO_SERVER=TRUE） |
| 访问地址 | http://127.0.0.1:8090 |
| 主题 | theme-earth-1.18.0 |
| 测试工具 | Playwright、Python requests、H2 Shell、Postman（辅助） |

## 默认账号（仅本地测试环境）

| 角色 | 账号 | 密码 |
|---|---|---|
| 管理员 | admin | Admin@12345 |
| 投稿者 | contrib01 | Contrib@12345 |

> 以上账号仅用于本地测试环境，非任何生产/真实站点凭据。

## 部署步骤

1. 准备 `<halo-deploy>\halo-2.20.18.jar`、`h2-2.3.232.jar`、`application.yaml`（work-dir=<halo-deploy>/work，r2dbc H2 file，user=admin/password=123456）。
2. 启动（工作目录 <halo-deploy>）：`java -jar halo-2.20.18.jar --spring.config.additional-location=file:<halo-deploy>/application.yaml`
3. 首次访问 http://127.0.0.1:8090 完成初始化（站点名「测试博客」，admin/Admin@12345）。
4. 安装主题 theme-earth；新建投稿者 contrib01（角色 post-contributor）。
5. 冒烟：登录→控制台→新建文章→发布→前台 /archives/{slug} 可见。

## 如何复现测试

- 批量执行 TC16–40：`<python> tools/run_cases.py`（results-TC16-40.json）。
- TC41（判定表 R4）与缺陷证据补强：`<python> tools/evidence_boost.py`（results-tc41.json、BUG-H0x-*.json）。
- TC42（摘要生成 NPE，绑 BUG-H03）：`<python> tools/tc42.py`（results-tc42.json，执行后自动清理）。
- BUG-H01 纯 UI 复现：`<python> tools/pw_h01_ui.py`（控制台改别名→保存→查库→前台→恢复；BUG-H01-UI复现.json）。
- 最新版本 v2.27.4 真回归：`<python> tools/regression_2274.py`（需先按 application-2274.yaml 起 8091 实例；BUG-2274-回归.json）。
- 抓包取证：`<python> tools/fiddler_capture.py`（evidence/fiddler/ HAR + 改参重放）。
- 前台取证（评论判定表/分类/标签/搜索）：`<python> tools/pw_verify.py`（results-ui.json）。
- SQL 校验：`<python> tools/run_sql.py`（results-sql.json，16 条实跑）。
- 接口客户端：`tools/halo_client.py`（RSA 登录、文章/评论核对）。
- TC01–15 为浏览器自动化执行，记录见 evidence/执行记录.md。

## 测试数据清理

- run_cases.py 开头自动清理上一轮测试文章 B、测试分类/标签、测试评论（游客 TC/投稿者），保证可重复。
- BUG-H02 脏评论需清 `comment-protection` finalizer 后 DELETE 才能硬删（软删不生效）。
- 手动残留：删除 slug 为 postman-api-post / test-* 的测试文章；测试评论 owner.name=guest-tc@test.local。
- 本环境为本地测试库；勿动初始化游客评论（47033063…）与管理员评论（3a726b22…）以外的数据。

## 辅助取证（SQL / Postman / Fiddler，非主交付）

- [05-SQL校验.md](05-SQL校验.md)：16 条实跑（资源级 10 + 状态级 6），资源级 + 状态级抽样核对，**不是全量逐笔对账，也不是自动化框架**。
- [06-Postman/](06-Postman/)：10 个核心接口请求 + 状态码/关键字段断言，接口调试/证据用途。

## 交付物索引

| 文件 | 内容 |
|---|---|
| 00-测试计划.md | 对象/环境/范围/策略/准入准出/风险/进度 |
| 01-测试用例表.md / .xlsx | 42 条 12 字段 + 评论展示判定表（R1–R4） |
| 02-缺陷记录.md / .xlsx | 禅道格式：2 严重 + 1 一般 = 3 缺陷（均绑定用例 + 生命周期表） |
| 03-回归记录.md | 现场恢复验证 + 最新版本 v2.27.4 回归 |
| 04-测试报告.md | 结论/覆盖/统计/缺陷分布/遗留风险/建议 |
| 05-SQL校验.md | 16 条实跑（资源级+状态级，辅助） |
| 06-Postman/ | 10 请求集合 + 断言（辅助） |
| 07-Fiddler抓包取证.md | 登录加密链路 HAR + 改参重放（辅助） |
| 复跑验证表.md | 20 条核心用例复核记录 |
| 复跑操作清单.md | 每条 3 步（前置/操作/预期） |
| evidence/ | 截图、日志、执行结果 JSON、缺陷请求/响应 |
| tools/ | 执行/取证/SQL/Postman 生成脚本 |

## 本项目不测什么

性能压测、安全渗透、兼容性矩阵（本轮范围外）；不做源码修改与代码贡献；不测生产环境；未经明确授权不向公开社区提 issue。