# -*- coding: utf-8 -*-
"""生成 Halo 接口 Postman 集合（v2.1），含状态码/关键字段断言。"""
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "06-Postman")
os.makedirs(OUT, exist_ok=True)

def req(name, method, url, body=None, tests=None, header=None):
    r = {"name": name, "request": {"method": method, "header": header or [],
         "url": {"raw": url, "host": ["{{base}}"], "path": url.replace("{{base}}/","").split("?")[0].split("/"),
                 "query": []}}}
    if "?" in url:
        q = url.split("?")[1].split("&")
        r["request"]["url"]["query"] = [{"key": kv.split("=")[0], "value": kv.split("=")[1]} for kv in q]
        r["request"]["url"]["raw"] = url
    if body is not None:
        r["request"]["body"] = {"mode": "raw", "raw": json.dumps(body, ensure_ascii=False),
                                "options": {"raw": {"language": "json"}}}
        r["request"]["header"].append({"key": "Content-Type", "value": "application/json"})
    if tests:
        r["event"] = [{"listen": "test", "script": {"type": "text/javascript", "exec": tests}}]
    return r

T200 = ["pm.test('状态码200', function(){ pm.response.to.have.status(200); });"]
items = [
 req("01-公开文章列表", "GET", "{{base}}/apis/api.content.halo.run/v1alpha1/posts?page=1&size=50",
     tests=T200+["pm.test('含items数组', function(){ var j=pm.response.json(); pm.expect(j.items).to.be.an('array'); });"]),
 req("02-控制台文章列表(需SESSION)", "GET", "{{base}}/apis/api.console.halo.run/v1alpha1/posts?page=1&size=50",
     header=[{"key":"Cookie","value":"SESSION={{session}}"}],
     tests=T200+["pm.test('含items', function(){ pm.expect(pm.response.json().items).to.be.an('array'); });"]),
 req("03-创建文章(草稿)", "POST", "{{base}}/apis/api.console.halo.run/v1alpha1/posts",
     body={"post":{"spec":{"title":"Postman接口文章","slug":"postman-api-post","owner":"admin","template":"","cover":"","deleted":False,"publish":False,"pinned":False,"allowComment":True,"visible":"PUBLIC","priority":0,"excerpt":{"autoGenerate":False,"raw":"摘要"},"categories":[],"tags":[],"htmlMetas":[]},"metadata":{"generateName":"post-"}},"content":{"raw":"<p>Postman正文</p>","content":"<p>Postman正文</p>","rawType":"HTML"}},
     header=[{"key":"Cookie","value":"SESSION={{session}}"}],
     tests=["pm.test('创建成功200/201', function(){ pm.expect(pm.response.code).to.be.oneOf([200,201]); });",
            "var j=pm.response.json(); pm.collectionVariables.set('postName', j.metadata.name);",
            "pm.test('返回metadata.name', function(){ pm.expect(j.metadata.name).to.be.a('string'); });"]),
 req("04-发布文章", "PUT", "{{base}}/apis/api.console.halo.run/v1alpha1/posts/{{postName}}/publish",
     header=[{"key":"Cookie","value":"SESSION={{session}}"}], tests=T200),
 req("05-撤回文章", "PUT", "{{base}}/apis/api.console.halo.run/v1alpha1/posts/{{postName}}/unpublish",
     header=[{"key":"Cookie","value":"SESSION={{session}}"}], tests=T200),
 req("06-删除进回收站", "PUT", "{{base}}/apis/api.console.halo.run/v1alpha1/posts/{{postName}}/recycle",
     header=[{"key":"Cookie","value":"SESSION={{session}}"}], tests=T200),
 req("07-公开评论列表(前台组件同源)", "GET", "{{base}}/apis/api.halo.run/v1alpha1/comments?group=content.halo.run&kind=Post&name={{postA}}&page=1&size=50",
     tests=T200+["pm.test('仅返回已审核可见评论', function(){ var j=pm.response.json(); j.items.forEach(function(it){ pm.expect(it.spec.approved).to.eql(true); pm.expect(it.spec.hidden).to.eql(false); }); });"]),
 req("08-后台评论列表(BUG-H02验证应200)", "GET", "{{base}}/apis/api.console.halo.run/v1alpha1/comments?page=1&size=20",
     header=[{"key":"Cookie","value":"SESSION={{session}}"}],
     tests=["pm.test('清理脏评论后应200(BUG-H02)', function(){ pm.response.to.have.status(200); });"]),
 req("09-用户列表(管理员)", "GET", "{{base}}/apis/api.console.halo.run/v1alpha1/users?page=1&size=20",
     header=[{"key":"Cookie","value":"SESSION={{session}}"}], tests=T200),
 req("10-彻底删除文章(清理)", "DELETE", "{{base}}/apis/content.halo.run/v1alpha1/posts/{{postName}}",
     header=[{"key":"Cookie","value":"SESSION={{session}}"}], tests=T200),
]
col = {"info": {"name": "Halo博客功能测试-核心接口", "_postman_id": "halo-qa-func-001",
        "description": "Halo 2.20.18 核心接口证据。使用前：浏览器登录 admin/Admin@12345 后，从 Cookie 复制 SESSION 值填入集合变量 session；postA 填文章A的 metadata.name。请求03会创建文章并自动写入 postName，请求10清理。",
        "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
       "item": items,
       "variable": [{"key":"base","value":"http://127.0.0.1:8090"},
                    {"key":"session","value":"<登录后复制SESSION>"},
                    {"key":"postA","value":"40b05b70-f0de-4221-b6f0-9ad49af4fa48"},
                    {"key":"postName","value":""}]}
json.dump(col, open(os.path.join(OUT,"Halo核心接口.postman_collection.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)
print("OK requests=", len(items))