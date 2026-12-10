"""
test_mistral_ai.py
==================
Tests for Mistral AI Python SDK (mistralai v3+)

Packages available in the mistralai SDK:
  - client.chat.complete()          — text chat / LLM completions
  - client.chat.stream()            — streaming chat
  - client.embeddings.create()      — text embeddings
  - client.models.list()            — list all available models
  - client.fim.complete()           — Codestral fill-in-the-middle (code completion)
  - client.ocr.process()            — OCR on PDFs / images
  - client.agents.complete()        — Mistral Agents API
  - client.batch.jobs.*             — async batch inference

Install:
    pip install mistralai   (already done in .venv)

Run:
    d:\nexstep\.venv\Scripts\python.exe test_mistral_ai.py
"""

from mistralai import Mistral
import os
from dotenv import load_dotenv

# Load credentials from .env in project root
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

API_KEY = os.getenv("mistral_api_key", "")
if not API_KEY:
    raise ValueError("mistral_api_key not found in .env")

client = Mistral(api_key=API_KEY)

DIVIDER = "=" * 60


def banner(title: str):
    print(f"\n{DIVIDER}")
    print(f"  {title}")
    print(DIVIDER)


# ── TEST 1 : List available models ────────────────────────────────────────────
def test_list_models():
    banner("TEST 1 — List available models")
    try:
        result = client.models.list()
        models = result.data
        print(f"Total models available: {len(models)}\n")

        # Group by type for readability
        chat_models      = [m for m in models if "mistral" in m.id.lower() or "mixtral" in m.id.lower()]
        codestral_models = [m for m in models if "codestral" in m.id.lower()]
        embed_models     = [m for m in models if "embed" in m.id.lower()]
        ocr_models       = [m for m in models if "ocr" in m.id.lower()]

        def print_group(label, group):
            if group:
                print(f"  {label}:")
                for m in group:
                    print(f"    {m.id}")

        print_group("Chat / LLM models",   chat_models)
        print_group("Codestral (code)",    codestral_models)
        print_group("Embedding models",    embed_models)
        print_group("OCR models",          ocr_models)

        # Print any remaining models not categorised above
        shown = set(m.id for m in chat_models + codestral_models + embed_models + ocr_models)
        others = [m for m in models if m.id not in shown]
        print_group("Other models",        others)

        return True
    except Exception as e:
        print(f"[FAIL] {e}")
        return False


# ── TEST 2 : Basic chat completion ────────────────────────────────────────────
def test_chat_basic():
    banner("TEST 2 — Basic chat completion (mistral-medium-latest)")
    try:
        response = client.chat.complete(
            model    = "mistral-medium-latest",
            messages = [{"role": "user", "content": "In one sentence, what is SymPy?"}],
        )
        content = response.choices[0].message.content
        print(f"Model    : {response.model}")
        print(f"Response : {content}")
        print(f"Tokens   : prompt={response.usage.prompt_tokens}  completion={response.usage.completion_tokens}")
        return True
    except Exception as e:
        print(f"[FAIL] {e}")
        return False


# ── TEST 3 : Streaming chat ───────────────────────────────────────────────────
def test_chat_streaming():
    banner("TEST 3 — Streaming chat (mistral-small-latest)")
    try:
        print("Response (streamed): ", end="", flush=True)
        with client.chat.stream(
            model    = "mistral-small-latest",
            messages = [{"role": "user", "content": "Count from 1 to 5."}],
        ) as stream:
            for event in stream:
                delta = event.data.choices[0].delta.content
                if delta:
                    print(delta, end="", flush=True)
        print()   # newline after stream
        return True
    except Exception as e:
        print(f"\n[FAIL] {e}")
        return False


# ── TEST 4 : Text embeddings ──────────────────────────────────────────────────
def test_embeddings():
    banner("TEST 4 — Text embeddings (mistral-embed)")
    try:
        texts = [
            "Integration by parts formula",
            "Fourier series coefficients",
        ]
        response = client.embeddings.create(
            model = "mistral-embed",
            inputs = texts,
        )
        for i, emb in enumerate(response.data):
            vec = emb.embedding
            print(f"  Text {i+1}: '{texts[i]}'")
            print(f"    Vector dim   : {len(vec)}")
            print(f"    First 5 vals : {[round(v, 4) for v in vec[:5]]}")
        return True
    except Exception as e:
        print(f"[FAIL] {e}")
        return False


# ── TEST 5 : Codestral (fill-in-the-middle) ───────────────────────────────────
def test_codestral_fim():
    banner("TEST 5 — Codestral fill-in-the-middle (code completion)")
    try:
        response = client.fim.complete(
            model  = "codestral-latest",
            prompt = "def integrate_by_parts(u, dv):\n    # returns u*v - integral of v*du\n    ",
            suffix = "\n    return result",
        )
        completion = response.choices[0].message.content
        print(f"Code completion:\n{completion}")
        return True
    except Exception as e:
        print(f"[FAIL] {e}")
        return False


# ── TEST 6 : JSON / structured output ─────────────────────────────────────────
def test_json_output():
    banner("TEST 6 — Structured JSON output")
    try:
        import json
        response = client.chat.complete(
            model       = "mistral-small-latest",
            messages    = [
                {"role": "user", "content":
                 "Return JSON with keys: topic, difficulty (easy/medium/hard), example_expression. "
                 "Topic: Laplace Transforms."}
            ],
            response_format = {"type": "json_object"},
        )
        raw = response.choices[0].message.content
        parsed = json.loads(raw)
        print("Parsed JSON:")
        for k, v in parsed.items():
            print(f"  {k}: {v}")
        return True
    except Exception as e:
        print(f"[FAIL] {e}")
        return False


# ── TEST 7 : OpenAI-compatible endpoint ───────────────────────────────────────
def test_openai_compatible():
    banner("TEST 7 — OpenAI-compatible endpoint (using openai package)")
    try:
        from openai import OpenAI
        oa_client = OpenAI(
            api_key  = API_KEY,
            base_url = "https://api.mistral.ai/v1",
        )
        resp = oa_client.chat.completions.create(
            model    = "mistral-small-latest",
            messages = [{"role": "user", "content": "Say hello in French."}],
            max_tokens = 30,
        )
        print(f"Response : {resp.choices[0].message.content}")
        return True
    except ImportError:
        print("[SKIP] openai package not installed — pip install openai")
        return False
    except Exception as e:
        print(f"[FAIL] {e}")
        return False


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Mistral AI — Python SDK Test")
    print(f"SDK     : mistralai (official)")
    print(f"Key     : {API_KEY[:12]}...  (loaded from .env)")

    results = {
        "list_models"       : test_list_models(),
        "chat_basic"        : test_chat_basic(),
        "chat_streaming"    : test_chat_streaming(),
        "embeddings"        : test_embeddings(),
        "codestral_fim"     : test_codestral_fim(),
        "json_output"       : test_json_output(),
        "openai_compatible" : test_openai_compatible(),
    }

    banner("SUMMARY")
    for test, ok in results.items():
        status = "PASS" if ok else "FAIL/SKIP"
        print(f"  {test:<25} {status}")
    print()
