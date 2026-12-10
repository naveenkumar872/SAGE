"""
test_cloudflare_ai.py
======================
Tests for Cloudflare Workers AI — three calling methods:

  Method 1 : Raw REST API  (requests — no extra install)
  Method 2 : Official Cloudflare Python SDK  (pip install cloudflare)
  Method 3 : OpenAI-compatible endpoint  (pip install openai)

Before running
--------------
1. Find your Account ID:
   - Go to https://dash.cloudflare.com
   - Any page URL contains your account id:
     https://dash.cloudflare.com/<ACCOUNT_ID>/...
   - OR: Cloudflare dashboard → AI → Workers AI → "Use REST API"

2. Set your credentials in the CREDENTIALS block below.

3. Install dependencies:
   pip install requests cloudflare openai
"""

import sys
import json
import os
from dotenv import load_dotenv

# Load credentials from .env in project root
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

API_TOKEN  = os.getenv("cloud_flare_api_key", "")
ACCOUNT_ID = os.getenv("cloud_flare_account_id", "")
# Model to test — a small, fast LLM available on all accounts
MODEL = "@cf/openai/gpt-oss-120b"

PROMPT = "In one sentence, explain what SymPy is."

# ── Helper ────────────────────────────────────────────────────────────────────
def banner(title: str):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

def check_account_id():
    if not ACCOUNT_ID:
        print("\n[ERROR] ACCOUNT_ID is empty.")
        print("  1. Go to https://dash.cloudflare.com")
        print("  2. The URL contains your account id:")
        print("     https://dash.cloudflare.com/<ACCOUNT_ID>/...")
        print("  3. Paste it into ACCOUNT_ID at the top of this file.")
        sys.exit(1)

# ── Step 0 : Verify the API token is valid ────────────────────────────────────
def step0_verify_token():
    banner("STEP 0 — Verify API token")
    import requests
    r = requests.get(
        "https://api.cloudflare.com/client/v4/user/tokens/verify",
        headers={"Authorization": f"Bearer {API_TOKEN}"},
        timeout=10,
    )
    data = r.json()
    if data.get("success"):
        status = data["result"]["status"]
        print(f"[OK] Token is valid. Status: {status}")
        return True
    else:
        print(f"[FAIL] Token verification failed: {data.get('errors')}")
        return False

# ── Method 1 : Raw REST API (requests) ───────────────────────────────────────
def method1_raw_requests():
    banner("METHOD 1 — Raw REST API (requests)")
    import requests

    url = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/{MODEL}"

    payload = {
        "messages": [
            {"role": "system", "content": "You are a concise assistant."},
            {"role": "user",   "content": PROMPT},
        ]
    }

    r = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {API_TOKEN}",
            "Content-Type":  "application/json",
        },
        json=payload,
        timeout=30,
    )

    print(f"Status code : {r.status_code}")

    if r.status_code == 200:
        data = r.json()
        if data.get("success"):
            result = data["result"]
            print(f"Raw result  : {json.dumps(result, indent=2)[:500]}")

            # Different models return different shapes:
            # LLM chat/prompt models  -> result["response"]
            # OpenAI-compat streaming -> result["choices"][0]["message"]["content"]
            if isinstance(result, dict):
                response_text = (
                    result.get("response")
                    or result.get("generated_text")
                    or (result.get("choices") or [{}])[0].get("message", {}).get("content")
                    or str(result)
                )
            else:
                response_text = str(result)

            print(f"Response    : {response_text}")
            return True
        else:
            print(f"[FAIL] API error: {data.get('errors')}")
    else:
        print(f"[FAIL] HTTP {r.status_code}: {r.text[:300]}")

    return False

# ── Method 2 : Official Cloudflare Python SDK ────────────────────────────────
def method2_cloudflare_sdk():
    banner("METHOD 2 — Official Cloudflare SDK (pip install cloudflare)")

    try:
        import cloudflare
    except ImportError:
        print("[SKIP] cloudflare package not installed.")
        print("       Run: pip install cloudflare")
        return False

    client = cloudflare.Cloudflare(
        api_token=API_TOKEN,
    )

    try:
        result = client.ai.run(
            account_id=ACCOUNT_ID,
            model_name=MODEL,
            messages=[
                {"role": "system", "content": "You are a concise assistant."},
                {"role": "user",   "content": PROMPT},
            ],
        )
        # Result is a dict-like object
        response_text = result.get("response") or str(result)
        print(f"Response : {response_text}")
        return True
    except Exception as e:
        print(f"[FAIL] SDK error: {e}")
        return False

# ── Method 3 : OpenAI-compatible endpoint ────────────────────────────────────
def method3_openai_compatible():
    banner("METHOD 3 — OpenAI-compatible endpoint (pip install openai)")
    print("Cloudflare exposes an OpenAI-compatible /chat/completions endpoint.")
    print("You can use the openai package pointed at Cloudflare's gateway.\n")

    try:
        from openai import OpenAI
    except ImportError:
        print("[SKIP] openai package not installed.")
        print("       Run: pip install openai")
        return False

    client = OpenAI(
        api_key    = API_TOKEN,
        base_url   = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/v1",
    )

    try:
        completion = client.chat.completions.create(
            model    = MODEL,
            messages = [
                {"role": "system", "content": "You are a concise assistant."},
                {"role": "user",   "content": PROMPT},
            ],
            max_tokens = 100,
        )
        response_text = completion.choices[0].message.content
        print(f"Response : {response_text}")
        return True
    except Exception as e:
        print(f"[FAIL] OpenAI-compat error: {e}")
        return False

# ── Method 4 : List available models ─────────────────────────────────────────
def method4_list_models():
    banner("METHOD 4 — List available Workers AI models (first 10)")
    import requests

    r = requests.get(
        f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/models/search?per_page=10",
        headers={"Authorization": f"Bearer {API_TOKEN}"},
        timeout=15,
    )

    if r.status_code == 200:
        data = r.json()
        if data.get("success"):
            models = data.get("result", [])
            print(f"Found {len(models)} models (showing up to 10):\n")
            for m in models:
                print(f"  {m.get('name')}")
            return True
    print(f"[FAIL] {r.status_code}: {r.text[:200]}")
    return False

# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Cloudflare Workers AI — Python Test")
    print(f"Model  : {MODEL}")
    print(f"Prompt : {PROMPT}")

    # Verify token first (no account id needed)
    token_ok = step0_verify_token()
    if not token_ok:
        print("\nFix your API_TOKEN and re-run.")
        sys.exit(1)

    # All remaining calls need ACCOUNT_ID
    check_account_id()

    results = {}
    results["raw_requests"]       = method1_raw_requests()
    results["cloudflare_sdk"]     = method2_cloudflare_sdk()
    results["openai_compatible"]  = method3_openai_compatible()
    results["list_models"]        = method4_list_models()

    banner("SUMMARY")
    for method, ok in results.items():
        status = "PASS" if ok else "FAIL/SKIP"
        print(f"  {method:<25} {status}")

    print()
