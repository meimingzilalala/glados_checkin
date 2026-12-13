# import json,os
# # server酱开关，填off不开启(默认)，填on同时开启cookie失效通知和签到成功通知
# sever = os.environ["SERVE"]
# # 填写server酱sckey,不开启server酱则不用填
# sckey = os.environ["SCKEY"]
# #'SCU89402Tf98b7f01ca3394b9ce9aa5e2ed1abbae5e6ca42796bb9'
# # 填入glados账号对应cookie
# cookie = os.environ["COOKIE"]
# #'__cfduid=d3459ec306384ca67a65170f8e2a5bd561593049467; _ga=GA1.2.766373509.1593049472; _gid=GA1.2.1338236108.1593049472; koa:sess=eyJ1c2VySWQiOjQxODMwLCJfZXhwaXJlIjoxNjE4OTY5NTI4MzY4LCJfbWF4QWdlIjoyNTkyMDAwMDAwMH0=; koa:sess.sig=6qG8SyMh_5KpSB6LBc9yRviaPvI'
# from curl_cffi import requests

# def start():
    
#     url= "https://glados.network/api/user/checkin"
#     url2= "https://glados.network/api/user/status"
#     referer = 'https://glados.network/console/checkin'
#     CHALLENGE_URL = "https://glados.network/api/user/checkin/challenge"
#     myHeaders = {
#         "cookie": cookie,
#         "accept": "application/json, text/plain, */*",
#         "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
#         "content-type": "application/json;charset=UTF-8",
#         "origin": "https://glados.network",
#         "referer": "https://glados.network/console/checkin",
#         "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
#         "sec-ch-ua": '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
#         "sec-ch-ua-mobile": "?0",
#         "sec-ch-ua-platform": '"Windows"',
#         "sec-fetch-dest": "empty",
#         "sec-fetch-mode": "cors",
#         "sec-fetch-site": "same-origin",
#     }
    
#     # checkin = requests.post(url,headers={'cookie': cookie ,'referer': referer },data={"token": "glados.one" })
#     # checkin = requests.post(url,headers=myHeaders,data={"token": "glados.network" })

#     challenge_resp = requests.get(CHALLENGE_URL, headers=myHeaders, impersonate="chrome131")
#     challenge_data = challenge_resp.json()
#     nonce = challenge_data.get("nonce")
#     if not nonce:
#         print("无法获取 nonce，challenge 失败:", challenge_data)
#         return
#     # 2. 等待约 2.7 秒（模拟人类操作）
#     time.sleep(2.7)
#     # 3. 计算 proof
#     salt = ".glados-observe-v1"
#     proof = hashlib.sha256((nonce + salt).encode()).hexdigest()

#     PAYLOAD = {
#         "token": "glados.network",
#         "nonce": nonce,
#         "proof": proof,
#         "tsState": "off",
#     }
#     # 使用 impersonate 参数指定要模拟的浏览器
#     session = requests.Session()
#     # 模拟 Chrome 的 TLS 指纹
#     checkin = requests.post(
#         url,
#         headers=myHeaders,
#         data=json.dumps(PAYLOAD),
#         impersonate="chrome131",  # 与 UA 中的版本一致
#     )
#     print(checkin.json())
#     state =  requests.get(url2,headers=myHeaders)

#     if 'message' in checkin.text:
#         mess = checkin.json()['message']
#         time = state.json()['data']['leftDays']
#         time = time.split('.')[0]
#         print(time)
        
#         if sever == 'on':
#             requests.get('https://sctapi.ftqq.com/' + sckey + '.send?text='+mess+'，' + time)
#     else:
#         requests.get('https://sctapi.ftqq.com/' + sckey + '.send?text=cookie过期')

# def main_handler(event, context):
#   return start()

# if __name__ == '__main__':
#     start()


import json
import os
import time
import hashlib
from curl_cffi import requests

sever = os.environ.get("SERVE", "off")
sckey = os.environ.get("SCKEY", "")
cookie = os.environ["COOKIE"]

# 关键：全部使用 glados.cloud 域名
BASE = "https://glados.network"
CHECKIN_URL = f"{BASE}/api/user/checkin"
STATUS_URL = f"{BASE}/api/user/status"
CHALLENGE_URL = f"{BASE}/api/user/checkin/challenge"


def safe_json(resp):
    """安全解析 JSON，失败时返回 None 并打印原始响应，方便排障。"""
    try:
        return resp.json()
    except Exception:
        print(f"[非 JSON 响应] status={resp.status_code}, "
              f"content-type={resp.headers.get('content-type')}, "
              f"body[:200]={resp.text[:200]!r}")
        return None


def start():
    headers = {
        "accept": "application/json, text/plain, */*",
        "accept-language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
        "content-type": "application/json;charset=UTF-8",
        "cookie": cookie,
        "dnt": "1",
        "origin": BASE,
        "referer": f"{BASE}/console/checkin",
        "priority": "u=1, i",
        "sec-ch-ua": '"Microsoft Edge";v="159", "Not/A)Brand";v="8", "Chromium";v="159"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/159.0.0.0 Safari/537.36 Edg/159.0.0.0",
    }

    # ── 1. 获取 nonce ──────────────────────────────────────────────
    challenge_resp = requests.get(
        CHALLENGE_URL, headers=headers, impersonate="chrome131", timeout=30
    )
    challenge_data = safe_json(challenge_resp)

    if not isinstance(challenge_data, dict) or not challenge_data.get("nonce"):
        print("challenge 失败，无法获取 nonce。原始响应已在上方打印。")
        return

    nonce = challenge_data["nonce"]
    print(f"获取 nonce 成功: {nonce[:12]}…")

    # ── 2. 模拟人类间隔 ──────────────────────────────────────────
    time.sleep(2.7)

    # ── 3. 计算 proof ───────────────────────────────────────────
    proof = hashlib.sha256((nonce + ".glados-observe-v1").encode()).hexdigest()

    # ── 4. 提交签到（token 也必须为 glados.cloud）─────────────────
    payload = {
        "token": "glados.cloud",
        "nonce": nonce,
        "proof": proof,
        "tsState": "off",
    }

    checkin_resp = requests.post(
        CHECKIN_URL,
        headers=headers,
        data=json.dumps(payload),
        impersonate="chrome131",
        timeout=30,
    )
    checkin_data = safe_json(checkin_resp)

    if checkin_data is None:
        print("签到接口返回非 JSON，终止。")
        return

    print("签到响应:", checkin_data)

    # ── 5. 根据 code 判断结果 ──────────────────────────────────
    code = checkin_data.get("code")

    if code == 0:                                   # 签到成功
        mess = checkin_data.get("message", "签到成功")
        state_resp = requests.get(
            STATUS_URL, headers=headers, impersonate="chrome131", timeout=30
        )
        state_data = safe_json(state_resp)

        left = "未知"
        if isinstance(state_data, dict):
            try:
                left = str(state_data["data"]["leftDays"]).split(".")[0]
            except Exception:
                pass

        print(f"签到成功：{mess}，剩余 {left} 天")
        if sever == "on":
            requests.get(
                f"https://sctapi.ftqq.com/{sckey}.send",
                params={"text": f"{mess}，剩余 {left} 天"},
                timeout=30,
            )

    elif code == 5 and checkin_data.get("reason") == "turnstile":
        # Cloudflare Turnstile 拦截，继续重试只会浪费次数
        print("被 Turnstile 拦截，停止重试。", checkin_data)
        if sever == "on":
            requests.get(
                f"https://sctapi.ftqq.com/{sckey}.send",
                params={"text": "签到被 Turnstile 拦截，请手动签到"},
                timeout=30,
            )

    else:                                           # 其他失败（cookie 过期、bot 等）
        print("签到失败:", checkin_data)
        if sever == "on":
            requests.get(
                f"https://sctapi.ftqq.com/{sckey}.send",
                params={"text": f"签到失败：{checkin_data.get('message', '未知原因')}"},
                timeout=30,
            )


def main_handler(event, context):
    return start()


if __name__ == "__main__":
    start()
