import os
# -*- coding: utf-8 -*-
"""v2.27.4 最新版本真回归：初始化独立实例后重测 BUG-H01/H02/H03，记录修复/未修复。不改源码。"""
import json, os, re, time, datetime, base64
import requests
from playwright.sync_api import sync_playwright
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import load_der_public_key
BASE = "http://127.0.0.1:8091"
CONSOLE = BASE + "/apis/api.console.halo.run/v1alpha1"
CONTENT = BASE + "/apis/api.content.halo.run/v1alpha1"
EXT = BASE + "/apis/content.halo.run/v1alpha1"
EV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evidence")
LOG = os.path.join(os.environ.get("HALO_DEPLOY", os.path.join(os.path.expanduser("~"), "halo-deploy")), "run-out-2274.log")
JP = {"Content-Type": "application/json-patch+json"}
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]+"Z"
def logcounts():
    t = open(LOG, encoding="utf-8", errors="replace").read()
    return len(re.findall(r"aborted with an error, re-enqueuing", t)), t.count('because "charSequence" is null'), len(t)
# 1. UI 初始化
with sync_playwright() as p:
    b = p.chromium.launch(headless=True); pg = b.new_page(viewport={"width":1280,"height":900})
    pg.goto(BASE + "/login", timeout=30000); pg.wait_for_timeout(2500)
    if "/system/setup" in pg.url:
        pg.fill("#externalUrl", BASE); pg.fill("#siteTitle", "回归测试博客")
        pg.fill("#username", "admin"); pg.fill("#email", "admin@test.local")
        pg.fill("#password", "Admin@12345"); pg.fill("#confirmPassword", "Admin@12345")
        pg.click("button:has-text('初始化')"); pg.wait_for_timeout(4000)
        pg.screenshot(path=EV + r"\2274-02-初始化后.png", full_page=True)
    b.close()
# 2. RSA 登录
def login():
    s = requests.Session(); page = s.get(BASE + "/login", timeout=15)
    csrf = re.search(r'name="_csrf"[^>]*value="([^"]+)"', page.text).group(1)
    pub = re.search(r'const publicKey = "([^"]+)"', page.text).group(1).replace("\\/", "/")
    key = load_der_public_key(base64.b64decode(pub))
    enc = base64.b64encode(key.encrypt("Admin@12345".encode(), padding.PKCS1v15())).decode()
    r = s.post(BASE + "/login", data={"username":"admin","password":enc,"_csrf":csrf}, allow_redirects=False, timeout=15)
    return s, "SESSION" in s.cookies.get_dict()
s, ok = login()
print("login ok=", ok)
def mkpost(slug, title, with_content=True, auto=True):
    ts = now()
    content = {"raw": "<p>正文</p>", "rawType": "HTML"}
    if with_content: content["content"] = "<p>正文</p>"
    spec = {"title": title, "slug": slug, "owner": "admin", "template": "", "cover": "", "deleted": False,
            "publish": True, "pinned": False, "allowComment": True, "visible": "PUBLIC", "priority": 0,
            "excerpt": {"autoGenerate": auto, "raw": ""}, "categories": [], "tags": [], "htmlMetas": []}
    body = {"post": {"spec": spec, "metadata": {"generateName": "post-", "creationTimestamp": ts}}, "content": content}
    r = s.post(CONSOLE + "/posts", json=body, timeout=30)
    nm = None
    try: nm = r.json()["post"]["metadata"]["name"]
    except Exception: pass
    return r.status_code, nm, r.text[:300]
results = {"版本": "Halo v2.27.4（最新稳定版，2026-12-04）", "端口": 8091, "登录": ok}
# BUG-H01：重复 slug
c1, n1, _ = mkpost("dup-reg", "回归文章1")
time.sleep(1)
c2, n2, body2 = mkpost("dup-reg", "回归文章2")  # 同 slug
time.sleep(1)
# 公开列表 permalink 冲突检查
pl = requests.get(CONTENT + "/posts", params={"page":1,"size":50}, timeout=20).json()
dup_perm = [i.get("status",{}).get("permalink") for i in pl.get("items",[]) if i["spec"]["slug"]=="dup-reg"]
h01_fixed = (c2 >= 400) or (len(dup_perm) <= 1)
results["BUG-H01"] = {"创建文章1": c1, "创建同slug文章2": c2, "文章2响应": body2,
    "dup-reg_permalink条数": len(dup_perm), "结论": "已修复（重复slug被拒绝或规范化）" if h01_fixed else "最新版本仍未修复（重复slug被接受，permalink冲突）"}
# BUG-H02：评论缺 version
ts = now()
bad_spec = {"raw": "回归缺version评论", "content": "回归缺version评论",
    "subjectRef": {"group": "content.halo.run", "kind": "Post", "name": n1},
    "owner": {"kind": "Email", "name": "guest-reg@test.local", "displayName": "游客回归"},
    "ipAddress": "127.0.0.1", "userAgent": "python-requests", "priority": 0, "top": False,
    "allowNotification": False, "approved": False, "hidden": False, "creationTime": ts}
bad_body = {"apiVersion": "content.halo.run/v1alpha1", "kind": "Comment", "metadata": {"generateName": "comment-", "creationTimestamp": ts}, "spec": bad_spec}
rc = s.post(EXT + "/comments", json=bad_body, timeout=30)
bad_name = None
try: bad_name = rc.json()["metadata"]["name"]
except Exception: pass
time.sleep(1)
rl = s.get(CONSOLE + "/comments", params={"page":1,"size":20}, timeout=30)
h02_fixed = (rc.status_code >= 400) or (rl.status_code == 200)
results["BUG-H02"] = {"缺version创建状态": rc.status_code, "后台评论列表状态": rl.status_code,
    "结论": "已修复（缺version被拒绝或列表容错200）" if h02_fixed else "最新版本仍未修复（缺version被接受且列表500）"}
# 清理脏评论
if bad_name:
    s.patch(f"{EXT}/comments/{bad_name}", headers=JP, data=json.dumps([{"op":"replace","path":"/metadata/finalizers","value":[]}]), timeout=30)
    s.delete(f"{EXT}/comments/{bad_name}", timeout=30)
# BUG-H03：autoGenerate=true + content 缺失
b_re, b_npe, b_len = logcounts()
c3, n3, _ = mkpost("h03-reg", "回归H03文章", with_content=False, auto=True)
time.sleep(6)
a_re, a_npe, a_len = logcounts()
h03_fixed = (a_npe == b_npe and a_re == b_re)
results["BUG-H03"] = {"创建状态": c3, "新增NPE": a_npe-b_npe, "新增re_enqueue": a_re-b_re,
    "结论": "已修复（autoGenerate=true+空content不再NPE）" if h03_fixed else "最新版本仍未修复（NPE并re-enqueue）"}
# 清理测试文章
for nm in [n1, n2, n3]:
    if nm:
        s.patch(f"{EXT}/posts/{nm}", headers=JP, data=json.dumps([{"op":"replace","path":"/metadata/finalizers","value":[]}]), timeout=30)
        s.delete(f"{EXT}/posts/{nm}", timeout=30)
json.dump(results, open(os.path.join(EV, "BUG-2274-回归.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(results, ensure_ascii=False, indent=1))
print("DONE")