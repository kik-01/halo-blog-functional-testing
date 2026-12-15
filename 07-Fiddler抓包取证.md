# 07-抓包取证（登录链路 RSA+CSRF · 辅助）

> 定位：**辅助取证**，展示抓包查看请求/响应、改参重放的分析能力。不是主交付。
> 本节证据为 **Playwright 录制的真实 HAR**（`evidence/fiddler/halo-login.har`，70 条请求）。HAR 可导入 Fiddler/Charles 复现分析；抓包对象为登录链路（RSA 加密 + CSRF）。

## 一、抓包对象：Halo 登录（RSA 加密 + CSRF，有技术含量）

选登录链路是因为它**密码非明文传输**：前端用内嵌 RSA 公钥（jsencrypt）加密密码后再提交，并带 CSRF token，适合展示抓包分析能力。

## 二、请求分析（POST /login）

| 项 | 值 |
|---|---|
| URL / 方法 | `http://127.0.0.1:8090/login` / POST |
| Content-Type | `application/x-www-form-urlencoded` |
| 关键参数 | `username=admin`；`password=<RSA 密文，base64，长度 684>`；`_csrf=pdFmVlh46KcPpdpj…` |
| 请求 Cookie | `XSRF-TOKEN=e53ff5fc-…` |
| Origin / Referer | `http://127.0.0.1:8090` / `/login` |

**加密字段说明**：`password` 不是明文，是 RSA 公钥加密后的 base64 密文（684 字符）。抓包只能看到密文，看不到原始密码——这正是 HTTPS 之外应用层再加一层加密的设计；`_csrf` 与 Cookie 中 `XSRF-TOKEN` 配合防跨站请求伪造。

## 三、响应分析

| 项 | 值 |
|---|---|
| 状态码 | **302 Found** |
| Location | `/uc`（登录成功跳转用户中心） |
| Set-Cookie | `SESSION=797b15c0-…`（会话凭证）、`device_id=0fd59047…` |

登录后续请求（`GET /apis/api.console.halo.run/v1alpha1/users/-` 等）携带 SESSION Cookie，返回 200，证明会话生效。

## 四、改参重放（仅测试取证，非攻击）

用同一 `_csrf`/`username`，仅改 `password` 重放：

| 重放 | 改了什么 | 状态码 | Location | 获得 SESSION |
|---|---|---|---|---|
| 错误密码 | password 改为 `WrongPass@999` 的 RSA 密文 | 302 | `/login?error=invalid-credential&method=local` | 否 |
| 正确密码 | password 为 `Admin@12345` 的 RSA 密文 | 302 | `/uc` | 是 |

**结论**：改参重放可区分凭证有效/无效——错误密码被重定向回登录页（invalid-credential）且不下发 SESSION，正确密码 302 跳转并下发 SESSION。说明服务端校验的是解密后的凭证，密文不可随意篡改复用。

## 五、证据文件

| 文件 | 内容 |
|---|---|
| evidence/fiddler/halo-login.har | Playwright 录制真实 HAR（70 条，含登录请求/响应/Headers/Cookie） |
| evidence/fiddler/抓包详情.json | 登录请求/响应结构化提取（参数/密文长度/状态码/Set-Cookie） |
| evidence/fiddler/改参重放.json | 错误/正确密码重放结果 |
| evidence/fiddler/登录页.png、登录后控制台.png | 页面截图 |

> 抓包证据格式为 HAR（真实录制）；如需 Fiddler 图形界面截图/.saz，可将 HAR 导入 Fiddler 后导出。