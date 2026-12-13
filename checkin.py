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

#!/usr/bin/env python3
"""Open GLaDOS in Chromium and click the daily check-in button."""

import json
import os
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import (
    Response,
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)

CHECKIN_URL = "https://glados.rocks/console/checkin"
ARTIFACT_DIR = Path(os.getenv("ARTIFACT_DIR", "artifacts"))


def parse_cookie_header(cookie_header: str) -> list[dict[str, Any]]:
    """Convert a browser Cookie request header into Playwright cookies."""
    cookies = []
    for item in cookie_header.split(";"):
        name, separator, value = item.strip().partition("=")
        if separator and name:
            cookies.append(
                {
                    "name": name,
                    "value": value,
                    "domain": ".glados.rocks",
                    "path": "/",
                    "secure": True,
                }
            )
    if not cookies:
        raise ValueError("GLADOS_COOKIE 中没有有效的 Cookie。")
    return cookies


def redact_secrets(text: str) -> str:
    """Prevent Cookie values from appearing in logs or diagnostic files."""
    cookie_header = os.getenv("GLADOS_COOKIE", "")
    secrets = [cookie_header]
    for item in cookie_header.split(";"):
        _, separator, value = item.strip().partition("=")
        if separator and len(value) >= 4:
            secrets.append(value)
    for secret in sorted(filter(None, secrets), key=len, reverse=True):
        text = text.replace(secret, "[REDACTED]")
    return text


def save_failure_artifacts(page: Any, error: Exception) -> None:
    """Save diagnostics without writing the page HTML or any cookies."""
    try:
        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        page.screenshot(
            path=str(ARTIFACT_DIR / "checkin-failure.png"), full_page=True
        )
        detail = redact_secrets(f"{type(error).__name__}: {error}\n")
        (ARTIFACT_DIR / "error.txt").write_text(detail, encoding="utf-8")
    except Exception as artifact_error:
        print(f"保存故障截图失败：{artifact_error}", file=sys.stderr)


def read_response(response: Response) -> dict[str, Any]:
    try:
        data = response.json()
    except (json.JSONDecodeError, ValueError) as error:
        raise RuntimeError(
            f"签到接口返回了非 JSON 内容（HTTP {response.status}）。"
        ) from error
    if not isinstance(data, dict):
        raise RuntimeError("签到接口返回了无法识别的数据。")
    return data


def run_checkin() -> None:
    cookie_header = os.getenv("GLADOS_COOKIE", "").strip()
    if not cookie_header:
        raise RuntimeError(
            "未设置 GLADOS_COOKIE。请在 GitHub 仓库的 Actions Secrets 中添加它。"
        )

    headless = os.getenv("HEADLESS", "true").lower() not in {
        "0",
        "false",
        "no",
    }
    user_agent = os.getenv("GLADOS_USER_AGENT", "").strip()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=headless)
        context_options: dict[str, Any] = {
            "locale": "zh-CN",
            "viewport": {"width": 1280, "height": 900},
        }
        if user_agent:
            context_options["user_agent"] = user_agent

        context = browser.new_context(**context_options)
        context.add_cookies(parse_cookie_header(cookie_header))
        page = context.new_page()
        page.set_default_timeout(30_000)

        try:
            page.goto(CHECKIN_URL, wait_until="domcontentloaded", timeout=60_000)
            if "/authenticate" in page.url or "/login" in page.url:
                raise RuntimeError("Cookie 已失效或未登录，请重新获取 GLADOS_COOKIE。")

            button = page.locator("button.ckb").first
            button.wait_for(state="visible", timeout=60_000)

            # The response is authoritative; localized button text is not.
            with page.expect_response(
                lambda response: response.request.method == "POST"
                and response.url.rstrip("/").endswith("/api/user/checkin"),
                timeout=150_000,
            ) as response_info:
                button.click(timeout=150_000)

            response = response_info.value
            data = read_response(response)
            message = str(data.get("message") or "无返回消息")
            repeated = data.get("repeated") is True

            if response.ok and (data.get("code") == 0 or repeated):
                result = "今天已经签到过" if repeated else "签到成功"
                points = data.get("points")
                suffix = f"，获得 {points} 点" if points is not None else ""
                print(f"{result}{suffix}：{message}")
                return

            reason = str(data.get("reason") or "unknown")
            if reason == "turnstile":
                detail = "网站要求 Cloudflare Turnstile 人机验证"
            elif reason == "device-mismatch":
                detail = "网站检测到登录设备不一致，需要重新登录"
            else:
                detail = f"签到失败（HTTP {response.status}，reason={reason}）"
            raise RuntimeError(f"{detail}：{message}")
        except Exception as error:
            save_failure_artifacts(page, error)
            raise
        finally:
            browser.close()


def main() -> int:
    try:
        run_checkin()
        return 0
    except Exception as error:
        message = redact_secrets(str(error)).replace("\r", " ").replace("\n", " ")
        if isinstance(error, PlaywrightTimeoutError):
            message += "。请下载故障截图，检查是否出现了人机验证或设备校验"
        print(f"::error::{message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
