-- BUG-H02 脏数据诊断与恢复（测试环境数据清理，非产品源码修改）
-- 现象：subjectRef 缺 version 的评论被接受落库，GET console/comments 返回 500（Version must not be blank）。
-- 本轮实际恢复方法（接口，见 03-回归记录.md / results-TC16-40.json TC33b）：
--   1) PATCH /apis/content.halo.run/v1alpha1/comments/{name}
--      Content-Type: application/json-patch+json
--      body: [{"op":"replace","path":"/metadata/finalizers","value":[]}]   -- 清除 comment-protection finalizer
--   2) DELETE /apis/content.halo.run/v1alpha1/comments/{name}              -- 硬删（直接 DELETE 为软删，不生效）
--   3) GET console/comments 恢复 200。

-- 诊断：列出缺 version 的脏评论（H2 Shell 只读）
SELECT name
FROM extensions
WHERE name LIKE '/registry/content.halo.run/comments/%'
  AND UTF8TOSTRING(data) LIKE '%"subjectRef":%'
  AND UTF8TOSTRING(data) NOT LIKE '%"version":"v1alpha1"%';

-- 备选 SQL 修复（为脏评论补 version，使 reconciler 能完成 finalizer 清理；将 {comment-name} 替换为上面查出的 name 末段）
-- UPDATE extensions
-- SET data = STRINGTOUTF8(REPLACE(UTF8TOSTRING(data),
--     '"subjectRef":{"group":"content.halo.run","kind":"Post"',
--     '"subjectRef":{"group":"content.halo.run","version":"v1alpha1","kind":"Post"'))
-- WHERE name = '/registry/content.halo.run/comments/{comment-name}';

-- 核对：清理后后台评论列表应恢复（接口 GET console/comments -> 200）
SELECT COUNT(*) AS comment_total
FROM extensions
WHERE name LIKE '/registry/content.halo.run/comments/%';