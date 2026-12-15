# -*- coding: utf-8 -*-
"""Halo 功能测试辅助客户端：仅用于测试执行与取证（登录会话、接口核对、权限矩阵）。
用法: py tools/halo_client.py <scenario>
所有结果打印为 JSON 行，便于归档到 evidence/。
"""
import json
import sys
import time

import requests

BASE = "http://127.0.0.1:8090"
CONSOLE = BASE + "/apis/api.console.halo.run/v1alpha1"
CONTENT = BASE + "/apis/api.content.halo.run/v1alpha1"


def login(username, password):
    """Halo 登录页会用内嵌 RSA 公钥加密密码后再提交（jsencrypt），此处复现该行为。"""
    import base64
    import re
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.serialization import load_der_public_key
    s = requests.Session()
    page = s.get(BASE + "/login", timeout=15)
    m = re.search(r'name="_csrf"[^>]*value="([^"]+)"', page.text)
    csrf = m.group(1) if m else ""
    k = re.search(r'const publicKey = "([^"]+)"', page.text)
    pub = k.group(1).replace("\\/", "/") if k else ""
    key = load_der_public_key(base64.b64decode(pub))
    enc = base64.b64encode(key.encrypt(password.encode(), padding.PKCS1v15())).decode()
    r = s.post(BASE + "/login", data={"username": username, "password": enc, "_csrf": csrf},
               allow_redirects=False, timeout=15)
    ok = "SESSION" in s.cookies.get_dict()
    return s, ok, r.status_code


def jprint(tag, obj):
    print(json.dumps({"tag": tag, "data": obj}, ensure_ascii=False, default=str))


def get_post(s, name):
    r = s.get(f"{CONSOLE}/posts/{name}", timeout=15)
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("application/json"):
        return {"status": r.status_code, "body": r.text[:300]}
    p = r.json()
    p = p.get("post", p)
    return {"status": 200, "title": p["spec"]["title"], "slug": p["spec"]["slug"],
            "publish": p["spec"]["publish"], "deleted": p["spec"]["deleted"],
            "visible": p["spec"].get("visible"), "phase": p.get("status", {}).get("phase"),
            "publishTime": p["spec"].get("publishTime"), "owner": p["spec"]["owner"]}


def head_content(s, name):
    r = s.get(f"{CONSOLE}/posts/{name}/head-content", timeout=15)
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("application/json"):
        return {"status": r.status_code, "body": r.text[:300]}
    c = r.json()
    return {"status": 200, "raw": (c.get("spec") or {}).get("raw", "")[:200]}


def list_posts(s):
    r = s.get(f"{CONSOLE}/posts", params={"page": 1, "size": 50}, timeout=15)
    if r.status_code != 200:
        return {"status": r.status_code, "body": r.text[:300]}
    d = r.json() if r.headers.get("content-type", "").startswith("application/json") else None
    if d is None:
        return {"status": r.status_code, "body": r.text[:200]}
    return {"status": 200, "total": d.get("total"),
            "items": [{"name": (i.get("post") or i)["metadata"]["name"],
                       "title": (i.get("post") or i)["spec"]["title"],
                       "publish": (i.get("post") or i)["spec"]["publish"],
                       "deleted": (i.get("post") or i)["spec"]["deleted"],
                       "owner": (i.get("post") or i)["spec"]["owner"]} for i in d.get("items", [])]}


def public_posts():
    r = requests.get(f"{CONTENT}/posts", params={"page": 1, "size": 50}, timeout=15)
    if not r.headers.get("content-type", "").startswith("application/json"):
        return {"status": r.status_code, "body": r.text[:200]}
    d = r.json()
    return {"status": r.status_code, "total": d.get("total"),
            "items": [{"title": i["spec"]["title"], "slug": i["spec"]["slug"],
                       "permalink": i.get("status", {}).get("permalink")} for i in d.get("items", [])]}


if __name__ == "__main__":
    scenario = sys.argv[1] if len(sys.argv) > 1 else "check"
    if scenario == "check":
        s, ok, code = login("admin", "Admin@12345")
        jprint("login", {"ok": ok, "code": code})
        jprint("list", list_posts(s))
        jprint("public", public_posts())
        for name in sys.argv[2:]:
            jprint("post:" + name, get_post(s, name))
            jprint("content:" + name, head_content(s, name))