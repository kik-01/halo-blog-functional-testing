import os
# -*- coding: utf-8 -*-
"""缺陷证据补强 + TC41(R4) 真实执行。所有临时改动结束后恢复原状态。"""
import sys, os, json, time, datetime, subprocess, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from halo_client import login, BASE, CONSOLE, CONTENT
import requests
EXT = BASE + "/apis/content.halo.run/v1alpha1"
JP = {"Content-Type": "application/json-patch+json"}
EV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evidence")
A = "40b05b70-f0de-4221-b6f0-9ad49af4fa48"
s, ok, _ = login("admin", "Admin@12345")
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]+"Z"
def patch(kind, name, path, value):
    return s.patch(f"{EXT}/{kind}/{name}", headers=JP, data=json.dumps([{"op":"replace","path":path,"value":value}]), timeout=30)
def h2(sql):
    cmd=["java","-Dfile.encoding=UTF-8","-cp",os.path.join(os.environ.get("HALO_DEPLOY", os.path.join(os.path.expanduser("~"), "halo-deploy")), "h2-2.3.232.jar"),"org.h2.tools.Shell",
         "-url","jdbc:h2:file:D:/halo-deploy/work/db/halo-next;MODE=MySQL;AUTO_SERVER=TRUE","-user","admin","-password","123456","-sql",sql]
    p=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=60)
    m=re.findall(r"^\s*(\d+)\s*$",p.stdout,re.M); return (m[0] if m else None), p.stdout.strip()
def pub_comments():
    r=requests.get(BASE+"/apis/api.halo.run/v1alpha1/comments",params={"group":"content.halo.run","kind":"Post","name":A,"page":1,"size":50},timeout=20)
    return r.json()

# ---------- TC41 R4: approved=false + hidden=true ----------
ts=now()
spec={"raw":"判定表评论TC41：未审核且隐藏。","content":"判定表评论TC41：未审核且隐藏。",
      "subjectRef":{"group":"content.halo.run","version":"v1alpha1","kind":"Post","name":A},
      "owner":{"kind":"Email","name":"guest-tc@test.local","displayName":"游客TC"},
      "ipAddress":"127.0.0.1","userAgent":"python-requests","priority":0,"top":False,
      "allowNotification":False,"approved":False,"hidden":True,"creationTime":ts}
r=s.post(EXT+"/comments",json={"apiVersion":"content.halo.run/v1alpha1","kind":"Comment","metadata":{"generateName":"comment-","creationTimestamp":ts},"spec":spec},timeout=30)
c41=r.json()["metadata"]["name"] if r.status_code in (200,201) else None
time.sleep(1)
names=[it["metadata"]["name"] for it in pub_comments().get("items",[])]
tc41_pass = c41 is not None and c41 not in names
json.dump({"tc":"TC41","title":"判定表R4-未审核且隐藏不展示","action":f"approved=false,hidden=true; name={c41}",
           "obs":f"公开评论接口在列={c41 in names}（应False）","verdict":"通过" if tc41_pass else "失败"},
          open(os.path.join(EV,"results-tc41.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("TC41:", "通过" if tc41_pass else "失败", "c41=",c41,"in=",c41 in names)

# ---------- BUG-H01 现场复现（临时改slug，取证后恢复）----------
patch("posts", A, "/spec/slug", "hello-halo"); time.sleep(2)
cnt,_=h2("SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '/registry/content.halo.run/posts/%' AND UTF8TOSTRING(DATA) LIKE '%\"slug\":\"hello-halo\"%';")
pl=requests.get(CONTENT+"/posts",params={"page":1,"size":50},timeout=20).json()
perms=[{"title":i["spec"]["title"],"slug":i["spec"]["slug"],"permalink":i.get("status",{}).get("permalink")} for i in pl.get("items",[])]
same=[p for p in perms if p["permalink"]=="/archives/hello-halo"]
h01={"缺陷":"BUG-H01","现场SQL_slug_hello_halo计数":cnt,"公开列表_permalink_hello_halo":same,
     "全部permalink":perms,"结论":"两篇文章slug均为hello-halo，permalink相同，固定链接冲突" if cnt=="2" and len(same)>=2 else "需复核"}
json.dump(h01,open(os.path.join(EV,"BUG-H01-现场.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("BUG-H01 现场: slug=hello-halo计数=",cnt,"permalink冲突条数=",len(same))
# 恢复
patch("posts", A, "/spec/slug", "test-post-a"); time.sleep(2)
cnt2,_=h2("SELECT COUNT(*) FROM EXTENSIONS WHERE NAME LIKE '/registry/content.halo.run/posts/%' AND UTF8TOSTRING(DATA) LIKE '%\"slug\":\"test-post-a\"%';")
print("恢复后 slug=test-post-a计数=",cnt2)

# ---------- BUG-H02 完整请求体 + 500响应 + 恢复200 ----------
ts=now()
bad_spec={"raw":"BUG-H02触发评论：subjectRef缺version。","content":"BUG-H02触发评论：subjectRef缺version。",
      "subjectRef":{"group":"content.halo.run","kind":"Post","name":A},
      "owner":{"kind":"Email","name":"guest-tc@test.local","displayName":"游客TC"},
      "ipAddress":"127.0.0.1","userAgent":"python-requests","priority":0,"top":False,
      "allowNotification":False,"approved":False,"hidden":False,"creationTime":ts}
bad_body={"apiVersion":"content.halo.run/v1alpha1","kind":"Comment","metadata":{"generateName":"comment-","creationTimestamp":ts},"spec":bad_spec}
r=s.post(EXT+"/comments",json=bad_body,timeout=30)
bad=r.json()["metadata"]["name"] if r.status_code in (200,201) else None
time.sleep(1)
rl=s.get(CONSOLE+"/comments",params={"page":1,"size":20},timeout=30)
resp500={"status":rl.status_code,"body":rl.text[:500]}
# 恢复：清finalizer + DELETE
s.patch(f"{EXT}/comments/{bad}",headers=JP,data=json.dumps([{"op":"replace","path":"/metadata/finalizers","value":[]}]),timeout=30)
s.delete(f"{EXT}/comments/{bad}",timeout=30); time.sleep(1)
rl2=s.get(CONSOLE+"/comments",params={"page":1,"size":20},timeout=30)
h02={"缺陷":"BUG-H02","创建请求体":bad_body,"创建响应":r.status_code,"脏评论name":bad,
     "后台列表500响应":resp500,"恢复步骤":"PATCH /metadata/finalizers=[] 清 comment-protection → DELETE → GET",
     "恢复后列表状态":rl2.status_code}
json.dump(h02,open(os.path.join(EV,"BUG-H02-请求与响应.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("BUG-H02: 创建",r.status_code,"列表500=",rl.status_code,"恢复后=",rl2.status_code)

# ---------- BUG-H03 日志重试次数 + 请求体 ----------
log=open(os.path.join(os.environ.get("HALO_DEPLOY", os.path.join(os.path.expanduser("~"), "halo-deploy")), "run-out.log"),encoding="utf-8",errors="replace").read()
reenq=len(re.findall(r"PostReconciler-worker-1 aborted with an error, re-enqueuing", log))
npe=log.count('because "charSequence" is null')
h03_req={"post":{"spec":{"title":"BUG-H03复现文章","slug":"bug-h03-repro","owner":"admin","template":"","cover":"",
        "deleted":False,"publish":True,"pinned":False,"allowComment":True,"visible":"PUBLIC","priority":0,
        "excerpt":{"autoGenerate":True,"raw":""},"categories":[],"tags":[],"htmlMetas":[]},
        "metadata":{"generateName":"post-"}},"content":{"raw":"<p>正文</p>","rawType":"HTML"}}
h03={"缺陷":"BUG-H03（一般/P2）","复现请求体":h03_req,"说明":"content仅给raw未给content字段，excerpt.autoGenerate=true",
     "日志_re_enqueuing次数":reenq,"日志_charSequence_NPE次数":npe,
     "现象":"PostReconciler.getExcerpt:391 NPE 并 re-enqueue（日志连续多次）","对照":"autoGenerate=false 时正常"}
json.dump(h03,open(os.path.join(EV,"BUG-H03-请求与日志.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("BUG-H03: re-enqueue次数=",reenq,"NPE次数=",npe)
print("DONE")