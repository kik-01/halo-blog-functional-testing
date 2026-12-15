import os
# -*- coding: utf-8 -*-
"""Halo H2 数据库 SQL 校验（实跑）。结果写 evidence/results-sql.json。
连接：H2 Shell（AUTO_SERVER 并发只读），仅 SELECT，不改数据。"""
import subprocess, json, os, re
EV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evidence")
JAR = os.path.join(os.environ.get("HALO_DEPLOY", os.path.join(os.path.expanduser("~"), "halo-deploy")), "h2-2.3.232.jar")
URL = "jdbc:h2:file:D:/halo-deploy/work/db/halo-next;MODE=MySQL;AUTO_SERVER=TRUE"
P = "/registry/content.halo.run/posts/%"
C = "/registry/content.halo.run/comments/%"
CAT = "/registry/content.halo.run/categories/%"
TAG = "/registry/content.halo.run/tags/%"

QUERIES = [
 ("SQL01","文章资源总数", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '{P}';", ">=3"),
 ("SQL02","已发布文章数(publish=true)", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '{P}' AND UTF8TOSTRING(DATA) LIKE '%\"publish\":true%';", ">=2"),
 ("SQL03","slug=test-post-a 的文章数(唯一性核对BUG-H01)", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '{P}' AND UTF8TOSTRING(DATA) LIKE '%\"slug\":\"test-post-a\"%';", "=1"),
 ("SQL04","评论资源总数", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '{C}';", ">=3"),
 ("SQL05","已审核评论数(approved=true)", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '{C}' AND UTF8TOSTRING(DATA) LIKE '%\"approved\":true%';", ">=3"),
 ("SQL06","隐藏评论数(hidden=true)", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '{C}' AND UTF8TOSTRING(DATA) LIKE '%\"hidden\":true%';", ">=1"),
 ("SQL07","分类资源数(含qa-cat)", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '{CAT}' AND UTF8TOSTRING(DATA) LIKE '%\"slug\":\"qa-cat\"%';", "=1"),
 ("SQL08","标签资源数(含qa-tag)", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '{TAG}' AND UTF8TOSTRING(DATA) LIKE '%\"slug\":\"qa-tag\"%';", "=1"),
 ("SQL09","回收站文章数(deleted=true)", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '{P}' AND UTF8TOSTRING(DATA) LIKE '%\"deleted\":true%';", ">=0"),
 ("SQL10","用户资源数(admin/contrib01)", "SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '%/users/%';", ">=2"),
 # ---- 状态级校验（指定资源的具体字段，非全量逐笔对账）----
 ("SQL11","文章A publish=true（状态级）", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '%/posts/40b05b70-f0de-4221-b6f0-9ad49af4fa48' AND UTF8TOSTRING(DATA) LIKE '%\"publish\":true%';", "=1"),
 ("SQL12","文章A deleted=false（状态级）", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '%/posts/40b05b70-f0de-4221-b6f0-9ad49af4fa48' AND UTF8TOSTRING(DATA) LIKE '%\"deleted\":true%';", "=0"),
 ("SQL13","文章A slug=test-post-a（状态级）", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '%/posts/40b05b70-f0de-4221-b6f0-9ad49af4fa48' AND UTF8TOSTRING(DATA) LIKE '%\"slug\":\"test-post-a\"%';", "=1"),
 ("SQL14","游客评论approved=true（状态级）", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '%/comments/47033063-58f5-4ef6-9e90-ac36ef06132c' AND UTF8TOSTRING(DATA) LIKE '%\"approved\":true%';", "=1"),
 ("SQL15","游客评论hidden=false（状态级）", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '%/comments/47033063-58f5-4ef6-9e90-ac36ef06132c' AND UTF8TOSTRING(DATA) LIKE '%\"hidden\":true%';", "=0"),
 ("SQL16","slug=hello-halo计数（恢复后=1，缺陷现场=2见BUG-H01-现场.json）", f"SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '{P}' AND UTF8TOSTRING(DATA) LIKE '%\"slug\":\"hello-halo\"%';", "=1"),
]

def run(sql):
    cmd = ["java","-Dfile.encoding=UTF-8","-cp",JAR,"org.h2.tools.Shell","-url",URL,"-user","admin","-password","123456","-sql",sql]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    out = p.stdout
    m = re.findall(r"^\s*(\d+)\s*$", out, re.M)
    val = m[0] if m else None
    return val, out.strip()

results = []
for qid, title, sql, expect in QUERIES:
    val, out = run(sql)
    results.append({"id":qid,"title":title,"sql":sql,"expect":expect,"value":val,"raw":out[-200:]})
    print(f"[{qid}] {title} = {val} (期望{expect})")
json.dump(results, open(os.path.join(EV,"results-sql.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)
print("SQL DONE", len(results))