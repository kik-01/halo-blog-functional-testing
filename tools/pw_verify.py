import os
# -*- coding: utf-8 -*-
"""前台 UI 取证：评论展示判定表（公开评论接口+组件计数）+ 分类/标签页 + 搜索。
结果写 evidence/results-ui.json。执行方式：自动化，需测试执行人复核。"""
import json, os, requests
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:8090"
EV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evidence")
ctx = json.load(open(os.path.join(EV,"ctx.json"), encoding="utf-8"))
A = ctx["postA"]
res = []
def rec(tc, title, obs, verdict):
    res.append({"tc":tc,"title":title,"obs":obs,"verdict":verdict}); print(f"[{tc}] {verdict} | {obs[:110]}")
# 公开评论接口（前台评论组件同源）判定表
r = requests.get(BASE + "/apis/api.halo.run/v1alpha1/comments",
                 params={"group":"content.halo.run","kind":"Post","name":A,"page":1,"size":50}, timeout=20)
d = r.json(); names = [it["metadata"]["name"] for it in d.get("items",[])]
total = d.get("total")
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page()
    pg.goto(BASE + "/archives/test-post-a", timeout=30000)
    pg.wait_for_timeout(4000); pg.mouse.wheel(0, 5000); pg.wait_for_timeout(3500)
    widget = ""
    try: widget = pg.locator(".comment-widget").first.inner_text()[:60]
    except Exception: pass
    pg.screenshot(path=EV + r"\TC29-前台评论展示.png", full_page=True)
    rec("TC29-ui","已审核可见评论前台展示",
        f"公开评论接口total={total}, c28在列={ctx['c28'] in names}; 组件计数='{widget}'",
        "通过" if ctx["c28"] in names else "失败")
    rec("TC39-ui","判定表-未审核前台不展示",
        f"c39(approved=false)在列={ctx['c39'] in names}（应False）", "通过" if ctx["c39"] not in names else "失败")
    rec("TC40-ui","判定表-已审核但隐藏前台不展示",
        f"c40(approved=true,hidden=true)在列={ctx['c40'] in names}（应False）", "通过" if ctx["c40"] not in names else "失败")
    pg.goto(BASE + "/categories/qa-cat", timeout=30000); pg.wait_for_timeout(3000)
    cb = pg.inner_text("body")
    rec("TC26-ui","分类页展示关联文章", f"/categories/qa-cat 含'测试文章A'={'测试文章A' in cb}", "通过" if "测试文章A" in cb else "失败")
    pg.screenshot(path=EV + r"\TC26-前台分类页.png", full_page=True)
    pg.goto(BASE + "/tags/qa-tag", timeout=30000); pg.wait_for_timeout(3000)
    tb = pg.inner_text("body")
    rec("TC27-ui","标签页展示关联文章", f"/tags/qa-tag 含'测试文章A'={'测试文章A' in tb}", "通过" if "测试文章A" in tb else "失败")
    pg.screenshot(path=EV + r"\TC27-前台标签页.png", full_page=True)
    pg.goto(BASE + "/search?keyword=测试文章A", timeout=30000); pg.wait_for_timeout(3500)
    sb = pg.inner_text("body")
    rec("TC-search","前台搜索命中文章", f"/search?keyword=测试文章A 含'测试文章A'={'测试文章A' in sb}", "通过" if "测试文章A" in sb else "失败")
    pg.screenshot(path=EV + r"\TC-前台搜索.png", full_page=True)
    b.close()
json.dump(res, open(os.path.join(EV,"results-ui.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)
print("UI DONE", len(res))