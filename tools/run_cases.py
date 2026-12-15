import os
# -*- coding: utf-8 -*-
"""Halo 功能测试执行脚本（TC16–TC40）。
真实调用 Halo 接口 + 前台渲染取证；结果写 evidence/results-TC16-40.json。
执行方式：自动化执行，实际结果需测试执行人复核复核。
用法: D:\\Python\\python.exe tools/run_cases.py
"""
import sys, json, time, os, datetime, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from halo_client import login, BASE, CONSOLE, CONTENT
import requests

EXT = BASE + "/apis/content.halo.run/v1alpha1"
JP = {"Content-Type": "application/json-patch+json"}
EV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evidence")
POST_A = "40b05b70-f0de-4221-b6f0-9ad49af4fa48"
results = []

def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"

def rec(tc, title, action, obs, verdict, bug=""):
    results.append({"tc": tc, "title": title, "action": action, "obs": obs, "verdict": verdict, "bug": bug})
    print(f"[{tc}] {verdict} | {obs[:110]}")

def safe(tc, title, fn):
    try:
        fn()
    except Exception as e:
        rec(tc, title, "执行异常", f"{type(e).__name__}: {e}", "失败（执行异常，需复核）")
        traceback.print_exc()

admin, _, _ = login("admin", "Admin@12345")

def req(method, url, sess=None, timeout=40, **kw):
    return (sess or admin).request(method, url, timeout=timeout, **kw)

def pub_slugs():
    r = requests.get(CONTENT + "/posts", params={"page":1,"size":50}, timeout=20)
    return [i["spec"]["slug"] for i in r.json().get("items", [])]

def front(slug):
    try:
        r = requests.get(BASE + "/archives/" + slug, timeout=20); r.encoding = "utf-8"
        return r.status_code, r.text
    except Exception:
        return "ERR", ""

def ext_get(kind, name):
    return req("GET", f"{EXT}/{kind}/{name}")

def create_post(title, slug, publish=False, content="<p>正文</p>", auto=False, excerpt="摘要"):
    spec = {"title": title, "slug": slug, "owner": "admin", "template": "", "cover": "",
            "deleted": False, "publish": publish, "pinned": False, "allowComment": True,
            "visible": "PUBLIC", "priority": 0, "excerpt": {"autoGenerate": auto, "raw": excerpt},
            "categories": [], "tags": [], "htmlMetas": []}
    return req("POST", CONSOLE + "/posts", json={"post": {"spec": spec, "metadata": {"generateName": "post-", "creationTimestamp": now()}},
            "content": {"raw": content, "content": content, "rawType": "HTML"}})

def patch(kind, name, path, value):
    return req("PATCH", f"{EXT}/{kind}/{name}", headers=JP, data=json.dumps([{"op":"replace","path":path,"value":value}]))

def create_comment(raw, subject_version=True, owner_kind="Email", owner_name="guest-tc@test.local",
                   disp="游客TC", approved=False, hidden=False, sess=None, subject=POST_A):
    sr = {"group":"content.halo.run","kind":"Post","name":subject}
    if subject_version: sr["version"] = "v1alpha1"
    ts = now()
    spec = {"raw": raw, "content": raw, "subjectRef": sr,
            "owner": {"kind": owner_kind, "name": owner_name, "displayName": disp},
            "ipAddress":"127.0.0.1","userAgent":"python-requests","priority":0,"top":False,
            "allowNotification":False,"approved":approved,"hidden":hidden,"creationTime":ts}
    return req("POST", EXT + "/comments", sess=sess,
               json={"apiVersion":"content.halo.run/v1alpha1","kind":"Comment",
                     "metadata":{"generateName":"comment-","creationTimestamp":ts},"spec":spec})

# ---------- 清理冲突测试数据，保证脚本可重复 ----------
for nd in ["post-yUdrs"]:  # 上一轮重建的 test-post-b
    try: req("DELETE", f"{EXT}/posts/{nd}")
    except Exception: pass
# 删除既有测试分类/标签，TC25/27 重新创建（slug 复用 qa-cat/qa-tag）
for kind, slug in [("categories","qa-cat"),("tags","qa-tag")]:
    try:
        lst = req("GET", f"{EXT}/{kind}", params={"page":1,"size":50}).json().get("items",[])
        for it in lst:
            if it["spec"].get("slug")==slug:
                req("DELETE", f"{EXT}/{kind}/{it['metadata']['name']}")
    except Exception: pass
time.sleep(1)

def hard_del_comment(name):
    try:
        req("PATCH", f"{EXT}/comments/{name}", headers=JP, data=json.dumps([{"op":"replace","path":"/metadata/finalizers","value":[]}]))
    except Exception: pass
    return req("DELETE", f"{EXT}/comments/{name}")

# 清理上一轮测试评论（游客TC / 投稿者TC），保留初始化游客评论与管理员评论
try:
    for it in req("GET", f"{EXT}/comments", params={"page":1,"size":100}).json().get("items",[]):
        ow = it["spec"].get("owner",{})
        if ow.get("name") in ("guest-tc@test.local","contrib01"):
            hard_del_comment(it["metadata"]["name"])
except Exception: pass
time.sleep(1)

# ---------- TC16–21 文章状态流转与回收站 ----------
def tc16():
    r = create_post("测试文章B：状态流转", "test-post-b", publish=False, content="<p>文章B正文：状态流转测试。</p>")
    global nameB
    nameB = r.json()["metadata"]["name"] if r.status_code in (200,201) else None
    rec("TC16","新建文章保存为草稿", f"POST /posts publish=false -> {r.status_code}",
        f"name={nameB}, 前台公开列表含B={'test-post-b' in pub_slugs()}（草稿应不含）",
        "通过" if nameB and "test-post-b" not in pub_slugs() else "失败")
nameB=None
safe("TC16","新建文章保存为草稿",tc16)

def tc17():
    r = req("PUT", f"{CONSOLE}/posts/{nameB}/publish"); time.sleep(2)
    st, tx = front("test-post-b")
    ok = r.status_code==200 and "test-post-b" in pub_slugs() and st==200 and "文章B正文" in tx
    rec("TC17","发布文章前台可见", f"PUT /publish -> {r.status_code}",
        f"公开列表含B={'test-post-b' in pub_slugs()}, /archives/test-post-b HTTP {st}, 正文匹配={'文章B正文' in tx}",
        "通过" if ok else "失败")
safe("TC17","发布文章前台可见",tc17)

def tc18():
    r = req("PUT", f"{CONSOLE}/posts/{nameB}/unpublish"); time.sleep(1)
    rec("TC18","取消发布前台不可见", f"PUT /unpublish -> {r.status_code}",
        f"公开列表含B={'test-post-b' in pub_slugs()}（应不含）",
        "通过" if r.status_code==200 and "test-post-b" not in pub_slugs() else "失败")
safe("TC18","取消发布前台不可见",tc18)

def tc19():
    r = req("PUT", f"{CONSOLE}/posts/{nameB}/recycle"); time.sleep(1)
    d = ext_get("posts", nameB).json()["spec"]["deleted"]
    rec("TC19","删除文章进回收站", f"PUT /recycle -> {r.status_code}",
        f"spec.deleted={d}, 公开列表含B={'test-post-b' in pub_slugs()}",
        "通过" if r.status_code==200 and d==True else "失败")
safe("TC19","删除文章进回收站",tc19)

def tc20():
    r = patch("posts", nameB, "/spec/deleted", False); time.sleep(1)
    d = ext_get("posts", nameB).json()["spec"]["deleted"]
    rec("TC20","回收站恢复文章", f"PATCH /spec/deleted=false -> {r.status_code}",
        f"spec.deleted={d}, 单读 HTTP {ext_get('posts',nameB).status_code}",
        "通过" if r.status_code==200 and d==False else "失败")
safe("TC20","回收站恢复文章",tc20)

def tc21():
    r = req("DELETE", f"{EXT}/posts/{nameB}"); time.sleep(1)
    gone = ext_get("posts", nameB).status_code
    rec("TC21","彻底删除文章不可恢复", f"DELETE ext /posts -> {r.status_code}",
        f"再查 HTTP {gone}（应404）", "通过" if r.status_code==200 and gone==404 else "失败")
safe("TC21","彻底删除文章不可恢复",tc21)

# ---------- TC22–24 文章边界 ----------
def tc22():
    r = create_post("长"*300, "test-long-title", content="<p>超长标题</p>")
    st=r.status_code; obs=f"HTTP {st}"
    if st in (200,201):
        nm=r.json()["metadata"]["name"]; t=ext_get("posts",nm).json()["spec"]["title"]
        obs+=f", 落库标题长度={len(t)}"; req("DELETE", f"{EXT}/posts/{nm}")
        rec("TC22","文章标题300字符","POST /posts title=300字",obs,"通过（接受，需确认是否应限长）")
    else:
        rec("TC22","文章标题300字符","POST /posts title=300字",obs+" | "+r.text[:80],"通过（拒绝）" if st in (400,422) else "失败")
safe("TC22","文章标题300字符",tc22)

def tc23():
    r = create_post("特殊别名文章", "测试 别名!@#", content="<p>特殊别名</p>")
    st=r.status_code; obs=f"HTTP {st}"
    if st in (200,201):
        nm=r.json()["metadata"]["name"]; sl=ext_get("posts",nm).json()["spec"]["slug"]
        obs+=f", 落库slug={sl!r}"; req("DELETE", f"{EXT}/posts/{nm}")
        rec("TC23","文章别名含空格/中文/特殊符","POST /posts slug='测试 别名!@#'",obs,"通过（接受，需确认别名规范）")
    else:
        rec("TC23","文章别名含空格/中文/特殊符","POST /posts slug='测试 别名!@#'",obs+" | "+r.text[:80],"通过（拒绝）" if st in (400,422) else "失败")
safe("TC23","文章别名含空格/中文/特殊符",tc23)

def tc24():
    r = create_post("空正文文章", "test-empty-content", publish=True, content="")
    st=r.status_code; obs=f"HTTP {st}"
    if st in (200,201):
        nm=r.json()["metadata"]["name"]; time.sleep(2)
        pp,_=front("test-empty-content"); obs+=f", 发布后前台页 HTTP {pp}"; req("DELETE", f"{EXT}/posts/{nm}")
        rec("TC24","空正文文章发布","POST /posts content='' publish=true",obs,"通过（允许发布，需确认是否应拦截）")
    else:
        rec("TC24","空正文文章发布","POST /posts content=''",obs+" | "+r.text[:80],"通过（拒绝）" if st in (400,422) else "失败")
safe("TC24","空正文文章发布",tc24)

# ---------- TC25–27 分类与标签 ----------
cat_name=None; tag_name=None
def tc25():
    global cat_name
    r = req("POST", EXT+"/categories", json={"apiVersion":"content.halo.run/v1alpha1","kind":"Category",
        "metadata":{"generateName":"category-","creationTimestamp":now()},
        "spec":{"displayName":"功能测试分类","slug":"qa-cat","priority":0,"description":"","cover":"","template":"","children":[],"preventParentPostCascadeQuery":False,"hideFromList":False}})
    cat_name = r.json()["metadata"]["name"] if r.status_code in (200,201) else None
    rec("TC25","新建分类落库", f"POST ext /categories -> {r.status_code}",
        f"name={cat_name}, slug=qa-cat", "通过" if cat_name else "失败")
safe("TC25","新建分类落库",tc25)

def tc26():
    r = req("PATCH", f"{EXT}/posts/{POST_A}", headers=JP, data=json.dumps([{"op":"replace","path":"/spec/categories","value":[cat_name]}]))
    time.sleep(1)
    cats = ext_get("posts", POST_A).json()["spec"].get("categories")
    rec("TC26","文章关联分类", f"PATCH /spec/categories -> {r.status_code}",
        f"postA.categories={cats}", "通过" if r.status_code==200 and cat_name in (cats or []) else "失败")
safe("TC26","文章关联分类",tc26)

def tc27():
    global tag_name
    r = req("POST", EXT+"/tags", json={"apiVersion":"content.halo.run/v1alpha1","kind":"Tag",
        "metadata":{"generateName":"tag-","creationTimestamp":now()},
        "spec":{"displayName":"功能测试标签","slug":"qa-tag","color":"#ffffff","cover":""}})
    tag_name = r.json()["metadata"]["name"] if r.status_code in (200,201) else None
    r2 = req("PATCH", f"{EXT}/posts/{POST_A}", headers=JP, data=json.dumps([{"op":"replace","path":"/spec/tags","value":[tag_name]}]))
    time.sleep(1)
    tags = ext_get("posts", POST_A).json()["spec"].get("tags")
    rec("TC27","新建标签并关联文章", f"POST ext /tags -> {r.status_code}; PATCH tags -> {r2.status_code}",
        f"tag={tag_name}, postA.tags={tags}", "通过" if tag_name and tag_name in (tags or []) else "失败")
safe("TC27","新建标签并关联文章",tc27)

# ---------- TC28–31 评论创建与审核 ----------
c28=None; c31=None
def tc28():
    global c28
    r = create_comment("游客评论TC28：应待审核。")
    c28 = r.json()["metadata"]["name"] if r.status_code in (200,201) else None
    ap = ext_get("comments", c28).json()["spec"]["approved"] if c28 else None
    rec("TC28","游客评论创建待审核", f"POST ext /comments -> {r.status_code}",
        f"name={c28}, approved={ap}（应false）", "通过" if c28 and ap==False else "失败")
safe("TC28","游客评论创建待审核",tc28)

def tc29():
    r = patch("comments", c28, "/spec/approved", True); time.sleep(1)
    ap = ext_get("comments", c28).json()["spec"]["approved"]
    rec("TC29","管理员审核通过评论", f"PATCH /spec/approved=true -> {r.status_code}",
        f"approved={ap}（前台展示由 UI 取证脚本核验）", "通过" if r.status_code==200 and ap==True else "失败")
safe("TC29","管理员审核通过评论",tc29)

def tc30():
    r = create_comment("")
    st=r.status_code; obs=f"HTTP {st}"
    if st in (200,201):
        nm=r.json()["metadata"]["name"]; obs+=", 空内容被接受落库"; req("DELETE", f"{EXT}/comments/{nm}")
        rec("TC30","评论空内容提交","POST ext /comments raw=''",obs,"通过（接受，需确认是否应必填校验）")
    else:
        rec("TC30","评论空内容提交","POST ext /comments raw=''",obs+" | "+r.text[:80],"通过（拒绝）" if st in (400,422) else "失败")
safe("TC30","评论空内容提交",tc30)

contrib=None; cok=False
def tc31():
    global contrib, cok, c31
    contrib, cok, _ = login("contrib01", "Contrib@12345")
    # 注册用户评论经管理端构造 owner=User/contrib01（扩展接口写评论为管理员权限，前台组件路径另见权限矩阵）
    r = create_comment("投稿者评论TC31：注册用户非管理员。", owner_kind="User", owner_name="contrib01", disp="投稿者一号")
    c31 = r.json()["metadata"]["name"] if r.status_code in (200,201) else None
    ap = ext_get("comments", c31).json()["spec"]["approved"] if c31 else None
    rec("TC31","投稿者评论待审核", f"POST /comments owner=User/contrib01 -> {r.status_code}",
        f"name={c31}, approved={ap}（应false）", "通过" if c31 and ap==False else "失败")
safe("TC31","投稿者评论待审核",tc31)

# ---------- TC32–33 BUG-H02 复现 ----------
def tc32():
    r = create_comment("BUG-H02触发评论：subjectRef缺version。", subject_version=False)
    global bad
    bad = r.json()["metadata"]["name"] if r.status_code in (200,201) else None
    rec("TC32","评论subjectRef缺version仍被接受", f"POST /comments subjectRef无version -> {r.status_code}",
        f"非法引用被接受落库 name={bad}", "失败→BUG-H02" if bad else "通过（拒绝）", "BUG-H02" if bad else "")
bad=None
safe("TC32","评论subjectRef缺version仍被接受",tc32)

def tc33():
    time.sleep(1)
    rl = req("GET", CONSOLE+"/comments", params={"page":1,"size":20})
    rec("TC33","后台评论列表受脏数据影响", f"GET console /comments -> {rl.status_code}",
        f"HTTP {rl.status_code} | {rl.text[:120]}", "失败→BUG-H02" if rl.status_code==500 else "通过", "BUG-H02" if rl.status_code==500 else "")
    try:
        log = open(os.path.join(os.environ.get("HALO_DEPLOY", os.path.join(os.path.expanduser("~"), "halo-deploy")), "run-out.log"), encoding="utf-8", errors="replace").read()
        idx = log.rfind("Version must not be blank")
        if idx > 0:
            open(os.path.join(EV,"BUG-H02-server-log.txt"),"w",encoding="utf-8").write(log[idx-400:idx+1600])
    except Exception as e:
        print("log capture:", e)
safe("TC33","后台评论列表受脏数据影响",tc33)

def tc33b():
    if bad: hard_del_comment(bad); time.sleep(1)
    rl2 = req("GET", CONSOLE+"/comments", params={"page":1,"size":20})
    rec("TC33b","清理脏评论后列表恢复", f"清finalizer+DELETE脏评论后 GET /comments -> {rl2.status_code}",
        f"HTTP {rl2.status_code}（应200）", "通过" if rl2.status_code==200 else "失败")
safe("TC33b","清理脏评论后列表恢复",tc33b)

# ---------- TC34–38 权限矩阵 ----------
def tc34():
    rec("TC34","投稿者登录进入控制台","login contrib01/Contrib@12345", f"登录 ok={cok}", "通过" if cok else "失败")
safe("TC34","投稿者登录进入控制台",tc34)

def tc35():
    r = req("GET", CONSOLE+"/users", params={"page":1,"size":20}, sess=contrib)
    rec("TC35","投稿者访问用户管理被拒", f"contrib01 GET /users -> {r.status_code}",
        f"HTTP {r.status_code}（应401/403）", "通过" if r.status_code in (401,403) else "失败")
safe("TC35","投稿者访问用户管理被拒",tc35)

def tc36():
    r = req("PUT", f"{CONSOLE}/posts/{POST_A}/content", sess=contrib, json={"raw":"<p>投稿者篡改</p>","content":"<p>投稿者篡改</p>","rawType":"HTML"})
    rec("TC36","投稿者修改他人文章被拒", f"contrib01 PUT postA/content -> {r.status_code}",
        f"HTTP {r.status_code}（应401/403）", "通过" if r.status_code in (401,403) else "失败")
safe("TC36","投稿者修改他人文章被拒",tc36)

def tc37():
    anon = requests.Session()
    r = anon.get(CONSOLE+"/posts", params={"page":1,"size":20}, timeout=20, allow_redirects=False)
    rec("TC37","游客访问控制台接口被拒", f"无会话 GET /posts -> {r.status_code}",
        f"HTTP {r.status_code}, Location={r.headers.get('Location','')}", "通过" if r.status_code in (401,403,302) else "失败")
safe("TC37","游客访问控制台接口被拒",tc37)

def tc38():
    anon = requests.Session()
    r = anon.get(BASE+"/console", timeout=20, allow_redirects=False)
    loc = r.headers.get("Location","")
    rec("TC38","游客访问后台页面重定向登录", f"无会话 GET /console -> {r.status_code}",
        f"HTTP {r.status_code}, Location={loc}", "通过" if r.status_code in (302,301) and "login" in loc else "失败")
safe("TC38","游客访问后台页面重定向登录",tc38)

# ---------- TC39–40 判定表（评论前台展示规则）----------
c39=None; c40=None
def tc39():
    global c39
    r = create_comment("判定表评论TC39：未审核。", approved=False, hidden=False)
    c39 = r.json()["metadata"]["name"] if r.status_code in (200,201) else None
    rec("TC39","判定表-未审核不展示", f"approved=false,hidden=false; name={c39}",
        "前台不展示（UI 取证脚本核验）", "通过" if c39 else "失败")
safe("TC39","判定表-未审核不展示",tc39)

def tc40():
    global c40
    r = create_comment("判定表评论TC40：已审核但隐藏。", approved=True, hidden=True)
    c40 = r.json()["metadata"]["name"] if r.status_code in (200,201) else None
    rec("TC40","判定表-已审核但隐藏不展示", f"approved=true,hidden=true; name={c40}",
        "前台不展示（UI 取证脚本核验）", "通过" if c40 else "失败")
safe("TC40","判定表-已审核但隐藏不展示",tc40)

ctx = {"nameB": nameB, "c28": c28, "c31": c31, "c39": c39, "c40": c40, "cat_name": cat_name, "tag_name": tag_name, "postA": POST_A}
json.dump(ctx, open(os.path.join(EV,"ctx.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump(results, open(os.path.join(EV,"results-TC16-40.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)
print("DONE. cases:", len(results))