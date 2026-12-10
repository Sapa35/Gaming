"""调用文生图 API 生成图标原图，再交给 tools/pixelate.py 转像素。

    python tools/gen_image.py --prompt "..." --provider zhipu --out art/in/raw_zhipu.png

支持：
  zhipu        智谱 BigModel，模型 cogview-3-flash（有免费额度）
  siliconflow  硅基流动，模型 Kwai-Kolors/Kolors
  openai       OpenAI images（gpt-image-1 / dall-e-3）

Key 读取顺序：--key > 环境变量 > tools/api_keys.json
  tools/api_keys.json  {"zhipu": "...", "siliconflow": "...", "openai": "..."}
  该文件已在 .gitignore 中，不会被提交。
"""
import argparse
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYS = os.path.join(ROOT, "tools", "api_keys.json")

ENDPOINTS = {
    "zhipu": "https://open.bigmodel.cn/api/paas/v4/images/generations",
    "siliconflow": "https://api.siliconflow.cn/v1/images/generations",
    "openai": "https://api.openai.com/v1/images/generations",
}
MODELS = {
    "zhipu": "cogview-3-flash",
    "siliconflow": "Kwai-Kolors/Kolors",
    "openai": "gpt-image-1",
}
ENV = {
    "zhipu": ["ZHIPU_API_KEY", "BIGMODEL_API_KEY"],
    "siliconflow": ["SILICONFLOW_API_KEY"],
    "openai": ["OPENAI_API_KEY"],
}


def get_key(provider, cli_key):
    if cli_key:
        return cli_key
    for name in ENV[provider]:
        if os.environ.get(name):
            return os.environ[name]
    if os.path.exists(KEYS):
        with open(KEYS, encoding="utf-8") as f:
            data = json.load(f)
        if data.get(provider):
            return data[provider]
    return None


def post(url, payload, key):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")[:400]


def extract_url(provider, resp):
    if not isinstance(resp, dict):
        return None
    for key in ("data", "images"):
        arr = resp.get(key)
        if isinstance(arr, list) and arr:
            item = arr[0]
            if isinstance(item, dict):
                return item.get("url") or item.get("b64_json")
            if isinstance(item, str):
                return item
    return resp.get("url")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--provider", default="zhipu", choices=list(ENDPOINTS))
    ap.add_argument("--model", default=None)
    ap.add_argument("--size", default="1024x1024")
    ap.add_argument("--out", default="art/in/raw.png")
    ap.add_argument("--key", default=None)
    ap.add_argument("--dry-run", action="store_true", help="只打印将要发送的请求")
    a = ap.parse_args()

    key = get_key(a.provider, a.key)
    if not key:
        print(f"缺少 {a.provider} 的 API key。")
        print(f"  方式1: 设置环境变量 {ENV[a.provider][0]}")
        print(f"  方式2: 写入 {KEYS}  ->  {{\"{a.provider}\": \"<key>\"}}")
        print(f"  方式3: 命令行 --key <key>")
        sys.exit(2)

    model = a.model or MODELS[a.provider]
    payload = {"model": model, "prompt": a.prompt, "size": a.size, "n": 1}
    if a.provider == "openai":
        payload["response_format"] = "url"

    if a.dry_run:
        print("POST", ENDPOINTS[a.provider])
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    status, resp = post(ENDPOINTS[a.provider], payload, key)
    if status not in (200, 201):
        print("FAILED", status)
        print(resp if isinstance(resp, str) else json.dumps(resp, ensure_ascii=False)[:600])
        sys.exit(3)

    url = extract_url(a.provider, resp)
    if not url:
        print("响应里没有图片地址：")
        print(json.dumps(resp, ensure_ascii=False)[:600])
        sys.exit(4)

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if url.startswith("data:") or len(url) > 2000:      # base64
        import base64
        b64 = url.split(",", 1)[-1]
        with open(a.out, "wb") as f:
            f.write(base64.b64decode(b64))
    else:
        urllib.request.urlretrieve(url, a.out)

    print("saved", a.out, round(os.path.getsize(a.out) / 1024, 1), "KB")
    print("下一步： python tools/pixelate.py", a.out, "--grid 160 --colors 28")


if __name__ == "__main__":
    main()
