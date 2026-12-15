import os
# -*- coding: utf-8 -*-
"""抓包取证：Playwright 录制 Halo 登录 HAR（RSA 加密密码 + csrf），并做改参重放。
本 HAR 为 Playwright 录制的真实抓包证据，可导入 Fiddler/Charles 复现。"""
import json, os, re, base64
from playwright.sync_api import sync_playwright
import requests
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import load_der_public_key
BASE = "http://127.0.0.1:8090"
FD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evidence", "fiddler")
os.makedirs(FD, exist_ok=True)
HAR = os.path.join(FD, "halo-login.har")
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(record_har_path=HAR, record_har_content="embed", viewport={"width":1280,"height":800})
    pg = ctx.new_page()
    pg.goto(BASE + "/login", timeout=30000); pg.wait_for_timeout(1500)
    pg.screenshot(path=os.path.join(FD, "登录页.png"))
    pg.fill("#username", "admin"); pg.fill("#plainPassword", "Admin@12345")
    pg.click("button:has-text('登录')"); pg.wait_for_timeout(3500)
    pg.goto(BASE + "/console/posts", timeout=30000); pg.wait_for_timeout(2500)
    pg.screenshot(path=os.path.join(FD, "登录后控制台.png"))
    ctx.close(); b.close()
# 解析 HAR 提取登录请求
har = json.load(open(HAR, encoding="utf-8"))
login_req = None; login_resp = None; gets = []
for e in har["log"]["entries"]:
    u = e["request"]["url"]; m = e["request"]["method"]
    if u.endswith("/login") and m == "POST":
        login_req = e["request"]; login_resp = e["response"]
    if m == "GET" and ("/apis/" in u or u.endswith("/login")):
        gets.append({"method": m, "url": u, "status": e["response"]["status"]})
pd = login_req.get("postData", {}) if login_req else {}
params = {x["name"]: x["value"] for x in pd.get("params", [])} if pd.get("params") else {}
text = pd.get("text", "")
if not params and text:
    import urllib.parse
    params = dict(urllib.parse.parse_qsl(text))
enc_pwd = params.get("password", "")
detail = {
    "说明": "Playwright 录制的真实 HAR，可导入 Fiddler/Charles 复现",
    "登录请求": {"method": login_req["method"], "url": login_req["url"],
               "headers": {h["name"]: h["value"] for h in login_req["headers"] if h["name"].lower() in ("content-type","cookie","referer","origin")},
               "form参数": {"username": params.get("username"), "_csrf": params.get("_csrf","")[:24]+"…",
                          "password(RSA密文,base64)": enc_pwd[:48]+"…(len=%d)"%len(enc_pwd)},
               "password密文长度": len(enc_pwd)},
    "登录响应": {"status": login_resp["status"], "statusText": login_resp.get("statusText"),
               "Location": next((h["value"] for h in login_resp["headers"] if h["name"].lower()=="location"), None),
               "Set-Cookie": [h["value"][:40]+"…" for h in login_resp["headers"] if h["name"].lower()=="set-cookie"]},
    "其他请求样例": gets[:6],
}
# 改参重放（requests）：错误密码 vs 正确密码
def rsa_encrypt(pwd):
    s = requests.Session(); page = s.get(BASE + "/login", timeout=15)
    csrf = re.search(r'name="_csrf"[^>]*value="([^"]+)"', page.text).group(1)
    pub = re.search(r'const publicKey = "([^"]+)"', page.text).group(1).replace("\\/", "/")
    key = load_der_public_key(base64.b64decode(pub))
    enc = base64.b64encode(key.encrypt(pwd.encode(), padding.PKCS1v15())).decode()
    return s, csrf, enc
s1, csrf1, enc1 = rsa_encrypt("WrongPass@999")
r1 = s1.post(BASE + "/login", data={"username":"admin","password":enc1,"_csrf":csrf1}, allow_redirects=False, timeout=15)
s2, csrf2, enc2 = rsa_encrypt("Admin@12345")
r2 = s2.post(BASE + "/login", data={"username":"admin","password":enc2,"_csrf":csrf2}, allow_redirects=False, timeout=15)
replay = {
    "改参重放_错误密码": {"改了什么": "password 改为 WrongPass@999 的 RSA 密文，username/_csrf 不变",
                  "status": r1.status_code, "Location": r1.headers.get("Location"), "获得SESSION": "SESSION" in s1.cookies.get_dict()},
    "重放_正确密码": {"status": r2.status_code, "Location": r2.headers.get("Location"), "获得SESSION": "SESSION" in s2.cookies.get_dict()},
    "结论": "改参重放可区分凭证有效/无效：错误密码重定向回登录页(invalid-credential)无SESSION，正确密码302并下发SESSION；仅测试取证，非攻击",
}
json.dump(detail, open(os.path.join(FD,"抓包详情.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump(replay, open(os.path.join(FD,"改参重放.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)
print("HAR entries=", len(har["log"]["entries"]), "login_status=", login_resp["status"] if login_resp else None)
print("enc_pwd_len=", len(enc_pwd), "csrf=", params.get("_csrf","")[:16])
print("replay_wrong=", r1.status_code, r1.headers.get("Location"), "SESSION=", "SESSION" in s1.cookies.get_dict())
print("replay_right=", r2.status_code, r2.headers.get("Location"), "SESSION=", "SESSION" in s2.cookies.get_dict())
print("DONE")