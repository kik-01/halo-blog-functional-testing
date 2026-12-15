# 05-SQL 校验（Halo 博客功能测试）

> 定位：**辅助取证**（资源级 + 状态级校验），不是全量逐笔对账，也不是自动化框架。
> 数据库：H2 file（MODE=MySQL，AUTO_SERVER=TRUE 并发只读）。表 `EXTENSIONS`（NAME=资源注册路径，DATA=BLOB 存 JSON，用 `UTF8TOSTRING(DATA)` 读取）。仅 SELECT，不改数据。
> 连接：`java -cp <halo-deploy>\h2-2.3.232.jar org.h2.tools.Shell -url "jdbc:h2:file:<halo-deploy>/work/db/halo-next;MODE=MySQL;AUTO_SERVER=TRUE" -user admin -password 123456 -sql "<SQL>"`
> 实跑 16 条（资源级 10 + 状态级 6），结果见 evidence/results-sql.json。资源路径前缀：文章 `/registry/content.halo.run/posts/%`、评论 `.../comments/%`、分类 `.../categories/%`、标签 `.../tags/%`。

## 一、资源级校验（10 条）

| 编号 | 校验目的 | SQL（省略号代表对应资源路径前缀） | 结果 | 结论 |
|---|---|---|---|---|
| SQL01 | 文章资源总数 | `SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '.../posts/%';` | 4 | 文章 A、Hello Halo、未命名文章、测试文章 C（测试文章 B 已硬删） |
| SQL02 | 已发布文章数 | `... posts/% AND UTF8TOSTRING(DATA) LIKE '%"publish":true%';` | 2 | 已发布 2 篇，与前台公开列表一致 |
| SQL03 | slug=test-post-a 唯一性 | `... posts/% AND ... LIKE '%"slug":"test-post-a"%';` | 1 | 改回合法别名后唯一 |
| SQL04 | 评论资源总数 | `SELECT COUNT(*) ... NAME LIKE '.../comments/%';` | 7 | 7 条评论（含 TC41） |
| SQL05 | 已审核评论数 | `... comments/% AND ... LIKE '%"approved":true%';` | 4 | 已审核 4 条 |
| SQL06 | 隐藏评论数 | `... comments/% AND ... LIKE '%"hidden":true%';` | 2 | 隐藏 2 条（TC40/TC41） |
| SQL07 | 分类 qa-cat 落库 | `... categories/% AND ... LIKE '%"slug":"qa-cat"%';` | 1 | 功能测试分类唯一 |
| SQL08 | 标签 qa-tag 落库 | `... tags/% AND ... LIKE '%"slug":"qa-tag"%';` | 1 | 功能测试标签唯一 |
| SQL09 | 回收站文章数 | `... posts/% AND ... LIKE '%"deleted":true%';` | 0 | 回收站 0 篇，状态流转后无残留 |
| SQL10 | 用户资源数 | `SELECT COUNT(*) ... NAME LIKE '%/users/%';` | 4 | 含 admin、contrib01 及系统账号 |

## 二、状态级校验（6 条，指定资源的具体字段）

| 编号 | 校验目的 | SQL | 结果 | 结论 |
|---|---|---|---|---|
| SQL11 | 文章 A publish=true | `... NAME LIKE '%/posts/40b05b70…' AND ... LIKE '%"publish":true%';` | 1 | 文章 A 已发布 |
| SQL12 | 文章 A deleted=false | `... NAME LIKE '%/posts/40b05b70…' AND ... LIKE '%"deleted":true%';` | 0 | 文章 A 未删除 |
| SQL13 | 文章 A slug=test-post-a | `... NAME LIKE '%/posts/40b05b70…' AND ... LIKE '%"slug":"test-post-a"%';` | 1 | 别名正确 |
| SQL14 | 游客评论 approved=true | `... NAME LIKE '%/comments/47033063…' AND ... LIKE '%"approved":true%';` | 1 | 已审核 |
| SQL15 | 游客评论 hidden=false | `... NAME LIKE '%/comments/47033063…' AND ... LIKE '%"hidden":true%';` | 0 | 未隐藏 |
| SQL16 | slug=hello-halo 计数（恢复后） | `... posts/% AND ... LIKE '%"slug":"hello-halo"%';` | 1 | 恢复后=1；**缺陷现场=2 见 BUG-H01-现场.json** |

## 附：BUG-H01 缺陷现场完整 SQL（坐实重复 slug）

缺陷现场（UI 改文章 A 别名为 hello-halo 保存后）执行完整语句，计数=2：

```sql
SELECT COUNT(*) FROM EXTENSIONS
WHERE NAME LIKE '%/posts/%'
  AND UTF8TOSTRING(DATA) LIKE '%"slug":"hello-halo"%';
-- 缺陷现场结果 = 2（文章 A 与 Hello Halo 同 slug）
```

恢复后（改回 test-post-a）同一语句计数=1；并核对 SQL03 / SQL16：

```sql
SELECT COUNT(*) FROM EXTENSIONS
WHERE NAME LIKE '%/posts/%'
  AND UTF8TOSTRING(DATA) LIKE '%"slug":"test-post-a"%';
-- 恢复后结果 = 1
```

证据：evidence/BUG-H01-现场.json、BUG-H01-UI复现.json（含完整 SQL 与计数）。

## 三、校验结论

- 资源级：创建/更新/删除/状态变化后落库与接口/前台一致（文章状态流转后 SQL01/02/09 数量自洽）。
- 状态级：指定文章 publish/deleted/slug、指定评论 approved/hidden 与接口/前台展示一致。
- BUG-H01 缺陷现场经 SQL 坐实：slug=hello-halo 计数=2（BUG-H01-现场.json），改回后=1（SQL03/SQL16）。
- 评论审核/隐藏状态（SQL05/06/14/15）与判定表及公开评论接口口径一致。
- 说明：本校验为资源级 + 状态级抽样核对，非全量逐笔对账；如需全量对账属下一轮扩展。