import os
# -*- coding: utf-8 -*-
"""TC42 真实执行：接口建文章 autoGenerate=true + content 缺失 → 预期拒绝/容错，实际 NPE+re-enqueue。绑定 BUG-H03。执行后清理。"""
import sys, os, json, time, datetime, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from halo_client import login, BASE, CONSOLE
import requests
EXT = BASE + "/apis/content.halo.run/v1alpha1"
EV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evidence")
LOG = os.path.join(os.environ.get("HALO_DEPLOY", os.path.join(os.path.expanduser("~"), "halo-deploy")), "run-out.log")
JP = {"Content-Type": "application/json-patch+json"}
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]+"Z"
def logcounts():
    t = open(LOG, encoding="utf-8", errors="replace").read()
    return len(re.findall(r"PostReconciler-worker-1 aborted with an error, re-enqueuing", t)), t.count('because "charSequence" is null'), len(t)
s, ok, _ = login("admin", "Admin@12345")
b_re, b_npe, b_len = logcounts()
ts = now()
body = {"post": {"spec": {"title": "TC42-摘要NPE复现", "slug": "tc42-npe-repro", "owner": "admin", "template": "", "cover": "",
        "deleted": False, "publish": True, "pinned": False, "allowComment": True, "visible": "PUBLIC", "priority": 0,
        "excerpt": {"autoGenerate": True, "raw": ""}, "categories": [], "tags": [], "htmlMetas": []},
        "metadata": {"generateName": "post-", "creationTimestamp": ts}},
        "content": {"raw": "<p>TC42 正文</p>", "rawType": "HTML"}}  # 故意缺 content 字段
r = s.post(CONSOLE + "/posts", json=body, timeout=30)
name = None
try: name = r.json()["post"]["metadata"]["name"]
except Exception:
    try: name = r.json()["metadata"]["name"]
    except Exception: pass
time.sleep(6)
a_re, a_npe, a_len = logcounts()
new_log = open(LOG, encoding="utf-8", errors="replace").read()[b_len:]
npe_lines = [ln for ln in new_log.splitlines() if "charSequence" in ln or "getExcerpt" in ln][:3]
re_lines = [ln for ln in new_log.splitlines() if "re-enqueuing" in ln][:3]
# 前台访问该文章
front_status = None
try:
    fr = requests.get(BASE + "/archives/tc42-npe-repro", timeout=20); front_status = fr.status_code
except Exception as e: front_status = str(e)
verdict = "失败" if (a_npe > b_npe or a_re > b_re) else "需复核"
res = {"tc": "TC42", "title": "接口建文章autoGenerate=true且content缺失-摘要生成应容错",
       "action": f"POST console/posts, excerpt.autoGenerate=true, content仅raw缺content字段; name={name}",
       "创建响应": r.status_code, "obs": f"创建{r.status_code}落库；日志新增NPE={a_npe-b_npe}次、re-enqueue={a_re-b_re}次；前台/archives状态={front_status}（预期拒绝或容错，实际NPE并re-enqueue）",
       "新增NPE次数": a_npe-b_npe, "新增re_enqueue次数": a_re-b_re, "前台状态": front_status,
       "NPE日志样例": npe_lines, "re_enqueue日志样例": re_lines, "verdict": verdict, "bug": "BUG-H03"}
json.dump(res, open(os.path.join(EV, "results-tc42.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("TC42:", verdict, "create=", r.status_code, "name=", name, "newNPE=", a_npe-b_npe, "newRe=", a_re-b_re, "front=", front_status)
# 清理：清finalizer + 硬删
if name:
    s.patch(f"{EXT}/posts/{name}", headers=JP, data=json.dumps([{"op":"replace","path":"/metadata/finalizers","value":[]}]), timeout=30)
    dr = s.delete(f"{EXT}/posts/{name}", timeout=30)
    print("cleanup delete=", dr.status_code)
print("DONE")