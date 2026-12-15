# 06-Postman 接口证据

集合：`Halo核心接口.postman_collection.json`（Postman v2.1，10 个请求，含状态码/关键字段断言）。

## 使用前置

1. 启动 Halo（见项目 README），浏览器登录 admin/Admin@12345。
2. 从浏览器 Cookie 复制 `SESSION` 值，填入集合变量 `session`。
3. `postA` 已预填文章 A 的 metadata.name；`base` 默认 http://127.0.0.1:8090。

## 请求清单

| # | 请求 | 方法 | 断言 |
|---|---|---|---|
| 01 | 公开文章列表 | GET | 200 + items 数组 |
| 02 | 控制台文章列表 | GET | 200 + items（需 SESSION） |
| 03 | 创建文章（草稿） | POST | 200/201 + metadata.name（自动写入 postName） |
| 04 | 发布文章 | PUT | 200 |
| 05 | 撤回文章 | PUT | 200 |
| 06 | 删除进回收站 | PUT | 200 |
| 07 | 公开评论列表（前台组件同源） | GET | 200 + 仅 approved=true 且 hidden=false |
| 08 | 后台评论列表（BUG-H02 验证） | GET | 清理脏评论后应 200 |
| 09 | 用户列表（管理员） | GET | 200 |
| 10 | 彻底删除文章（清理） | DELETE | 200 |

## 说明

- 登录接口需 RSA 加密密码 + csrf，Postman 不便复现，故用浏览器登录后取 SESSION  cookie 的方式鉴权（与 halo_client.py 的 RSA 登录互补）。
- 请求 03 创建的文章 slug=postman-api-post，请求 10 清理；如中途停止，请手动删除该文章避免残留。
- 请求 07 断言对应判定表 R1（仅已审核可见评论展示）；请求 08 对应 BUG-H02 恢复验证。
- 本集合为接口调试/证据用途，与 tools/run_cases.py（批量执行）互补，不堆砌工具。