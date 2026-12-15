import os
# -*- coding: utf-8 -*-
"""BUG-H01 纯 UI 复现：控制台改文章A别名为已存在的 hello-halo 并保存，观察是否拦截。
抓保存请求/响应、截图、查库计数、访问前台与公开列表，最后恢复 test-post-a。"""
import json, os, subprocess, re, time
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:8090"
EV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evidence")
A = "40b05b70-f0de-4221-b6f0-9ad49af4fa48"
writes = []
def h2(sql):
    cmd=["java","-Dfile.encoding=UTF-8","-cp",os.path.join(os.environ.get("HALO_DEPLOY", os.path.join(os.path.expanduser("~"), "halo-deploy")), "h2-2.3.232.jar"),"org.h2.tools.Shell",
         "-url","jdbc:h2:file:D:/halo-deploy/work/db/halo-next;MODE=MySQL;AUTO_SERVER=TRUE","-user","admin","-password","123456","-sql",sql]
    p=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=60)
    m=re.findall(r"^\s*(\d+)\s*$",p.stdout,re.M); return (m[0] if m else None)
SQL_DUP="SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '/registry/content.halo.run/posts/%' AND UTF8TOSTRING(DATA) LIKE '%\"slug\":\"hello-halo\"%';"
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width":1440,"height":900})
    def on_resp(resp):
        try:
            u=resp.url; m=resp.request.method
            if "/posts" in u and m in ("PUT","PATCH","POST") and "content.halo.run" in u:
                body=""
                try: body=resp.text()[:400]
                except Exception: pass
                req=""
                try: req=resp.request.post_data or ""
                except Exception: pass
                writes.append({"method":m,"url":u,"status":resp.status,"请求体":req[:800],"响应体":body})
        except Exception: pass
    pg.on("response", on_resp)
    pg.goto(BASE + "/login", timeout=30000); pg.wait_for_timeout(1200)
    pg.fill("#username","admin"); pg.fill("#plainPassword","Admin@12345")
    pg.click("button:has-text('登录')"); pg.wait_for_timeout(3000)
    pg.goto(BASE + f"/console/posts/editor?name={A}", timeout=30000); pg.wait_for_timeout(4000)
    try: pg.click("text=不再提示此版本", timeout=4000); pg.wait_for_timeout(600)
    except Exception: pass
    pg.locator("button:has-text('Setting')").first.click(force=True); pg.wait_for_timeout(2500)
    slug = pg.locator("input[name='slug']")
    before = slug.input_value()
    slug.fill("hello-halo"); pg.wait_for_timeout(500)
    pg.screenshot(path=EV + r"\H01-ui-04-别名改hello-halo.png", full_page=True)
    # 点击抽屉内 Save（逐个尝试直到触发 posts 写请求）
    saves = pg.locator("button:has-text('Save')")
    n = saves.count(); fired=False; used=-1
    for i in range(n):
        try:
            saves.nth(i).click(force=True, timeout=4000); pg.wait_for_timeout(2000)
            if writes: fired=True; used=i; break
        except Exception: pass
    pg.wait_for_timeout(1500)
    pg.screenshot(path=EV + r"\H01-ui-05-保存后.png", full_page=True)
    toast = pg.eval_on_selector_all("[class*='toast'],[class*='Toast'],[role='alert'],[class*='notification']",
        "els=>els.map(e=>(e.innerText||'').trim()).filter(Boolean)")
    body_txt = pg.inner_text("body")
    saved_ok = ("成功" in body_txt) or ("success" in body_txt.lower()) or ("Saved" in body_txt)
    # 查库
    cnt = h2(SQL_DUP)
    # 前台与公开列表
    pg.goto(BASE + "/archives/hello-halo", timeout=30000); pg.wait_for_timeout(3500)
    front_title = pg.title()
    front_h1 = ""
    try: front_h1 = pg.locator("h1").first.inner_text()[:60]
    except Exception: pass
    pg.screenshot(path=EV + r"\H01-ui-06-前台hello-halo.png", full_page=True)
    b.close()
import requests
pl = requests.get(BASE + "/apis/api.content.halo.run/v1alpha1/posts", params={"page":1,"size":50}, timeout=20).json()
perms=[{"title":i["spec"]["title"],"slug":i["spec"]["slug"],"permalink":i.get("status",{}).get("permalink")} for i in pl.get("items",[])]
same=[x for x in perms if x["permalink"]=="/archives/hello-halo"]
ui_triggered = (cnt=="2" and len(same)>=2)
result={"缺陷":"BUG-H01","路径":"纯控制台UI","别名原值":before,"改为":"hello-halo",
        "保存写请求":writes,"使用第几个Save按钮":used,"触发写请求":fired,
        "页面提示":toast,"保存成功迹象":saved_ok,
        "现场SQL_slug_hello_halo计数":cnt,"公开列表_permalink_hello_halo":same,
        "前台标题":front_title,"前台H1":front_h1,
        "UI可复现":ui_triggered,
        "结论":("UI 可复现：控制台改重复别名保存未拦截，落库2篇同slug，permalink冲突" if ui_triggered
                else "UI 未触发重复落库（计数=%s，冲突=%s），需保留API路径并标注"%(cnt,len(same)))}
json.dump(result, open(os.path.join(EV,"BUG-H01-UI复现.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)
print("UI_triggered=",ui_triggered,"cnt=",cnt,"same=",len(same),"fired=",fired,"used=",used)
print("writes=",json.dumps(writes,ensure_ascii=False)[:500])
print("toast=",json.dumps(toast,ensure_ascii=False)[:300])
# 恢复 test-post-a（API）
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from halo_client import login, BASE as B2
EXT = B2 + "/apis/content.halo.run/v1alpha1"
s, ok, _ = login("admin", "Admin@12345")
s.patch(f"{EXT}/posts/{A}", headers={"Content-Type":"application/json-patch+json"},
        data=json.dumps([{"op":"replace","path":"/spec/slug","value":"test-post-a"}]), timeout=30)
time.sleep(2)
cnt_after = h2("SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '/registry/content.halo.run/posts/%' AND UTF8TOSTRING(DATA) LIKE '%\"slug\":\"test-post-a\"%';")
print("恢复后 slug=test-post-a 计数=", cnt_after)