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

BASE = "https://glados.rocks"
CHECKIN_URL = f"{BASE}/api/user/checkin"
STATUS_URL = f"{BASE}/api/user/status"
CHALLENGE_URL = f"{BASE}/api/user/checkin/challenge"
REFERER = f"{BASE}/console/checkin"

# 抓包中 proof = sha256(nonce + salt)，salt 仍使用这个
SALT = ".glados-observe-v1"


def push(text):
    """Server酱推送，SERVE=on 且配置 SCKEY 时才推送"""
    serve = os.getenv("SERVE", "off").lower()
    sckey = os.getenv("SCKEY", "")

    if serve != "on":
        return
    if not sckey:
        print("SERVE=on 但未配置 SCKEY，跳过推送")
        return

    try:
        resp = requests.get(
            f"https://sctapi.ftqq.com/{sckey}.send",
            params={"text": text},
            timeout=20,
        )
        print("推送结果:", resp.status_code, resp.text[:200])
    except Exception as e:
        print("推送失败:", e)


def build_headers(cookie, json_body=False):
    headers = {
        "cookie": cookie,
        "accept": "application/json, text/plain, */*",
        "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
        "origin": BASE,
        "referer": REFERER,
        "user-agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "sec-ch-ua": '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "dnt": "1",
        "priority": "u=1, i",
    }

    if json_body:
        headers["content-type"] = "application/json;charset=UTF-8"

    return headers


def start():
    cookie = os.getenv("COOKIE", "")

    if not cookie:
        text = "未配置 COOKIE 环境变量"
        print(text)
        push(text)
        return text

    headers = build_headers(cookie)

    # 1. 获取 challenge nonce
    try:
        challenge_resp = requests.get(
            CHALLENGE_URL,
            headers=headers,
            impersonate="chrome131",
            timeout=30,
        )
        print("challenge status:", challenge_resp.status_code)
        challenge_data = challenge_resp.json()
        print("challenge data:", challenge_data)
    except Exception as e:
        text = f"获取 challenge 失败: {e}"
        print(text)
        push(text)
        return text

    nonce = challenge_data.get("nonce")

    if not nonce:
        text = f"无法获取 nonce，challenge 失败: {challenge_data}"
        print(text)
        push(text)
        return text

    # 抓包里 turnstile 为 null，如果以后非空说明站点又升级了人机校验
    if challenge_data.get("turnstile") not in (None, "", False):
        print("警告：challenge 返回了 turnstile，非空，可能需要额外验证")

    # 2. 模拟人工等待
    time.sleep(2.7)

    # 3. 计算 proof
    proof = hashlib.sha256((nonce + SALT).encode()).hexdigest()

    payload = {
        "token": "glados.rocks",
        "nonce": nonce,
        "proof": proof,
        "tsState": "off",
    }

    # 4. 签到
    try:
        checkin = requests.post(
            CHECKIN_URL,
            headers=build_headers(cookie, json_body=True),
            data=json.dumps(payload),
            impersonate="chrome131",
            timeout=30,
        )
        print("checkin status:", checkin.status_code)
        print("checkin text:", checkin.text)
        checkin_json = checkin.json()
    except Exception as e:
        text = f"签到请求失败: {e}"
        print(text)
        push(text)
        return text

    # 5. 查询剩余天数
    left_days = "未知"
    try:
        state = requests.get(
            STATUS_URL,
            headers=headers,
            impersonate="chrome131",
            timeout=30,
        )
        state_json = state.json()
        raw_left_days = state_json.get("data", {}).get("leftDays")
        if raw_left_days is not None:
            left_days = str(raw_left_days).split(".")[0]
    except Exception as e:
        print("查询状态失败:", e)

    # 6. 推送结果
    message = checkin_json.get("message")

    if message:
        text = f"{message}，剩余 {left_days} 天"
        print(text)
        push(text)
        return text

    # 没有 message 时，按原脚本思路推送 cookie 过期/异常
    if checkin.status_code in (401, 403):
        text = "cookie过期"
    else:
        text = f"签到返回异常: {checkin.text[:300]}"

    print(text)
    push(text)
    return text


def main_handler(event, context):
    return start()


if __name__ == "__main__":
    start()
