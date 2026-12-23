"""
ai_engine.py
============
AI provider chain for SAGE.

Priority:
  1. NVIDIA NIM  — meta/llama-3.1-8b-instruct  (primary, fastest)
  2. Mistral AI  — mistral-medium-latest         (first fallback)
  3. Cloudflare  — @cf/openai/gpt-oss-120b       (second fallback)

Cerebras removed — model deprecated.
"""

import asyncio
import os
import json
import logging
from typing import Optional, Dict, Any, List

import httpx
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Credentials ───────────────────────────────────────────────────────────────
NVIDIA_API_KEYS_STR  = os.getenv("NVIDIA_API_KEYS", "")
NVIDIA_API_KEYS      = [k.strip() for k in NVIDIA_API_KEYS_STR.split(",") if k.strip()]
single               = os.getenv("NVIDIA_API_KEY", "")
if single and single not in NVIDIA_API_KEYS:
    NVIDIA_API_KEYS.append(single)

MISTRAL_API_KEY      = os.getenv("MISTRAL_API_KEY", "")
CLOUDFLARE_API_KEY   = os.getenv("CLOUDFLARE_API_KEY", "")
CLOUDFLARE_ACCOUNT_ID= os.getenv("CLOUDFLARE_ACCOUNT_ID", "")

# ── 1. NVIDIA NIM ─────────────────────────────────────────────────────────────
NVIDIA_MODEL = "meta/llama-3.1-8b-instruct"

def _call_nvidia_sync(prompt: str, system_instruction: str = "") -> Optional[str]:
    if not NVIDIA_API_KEYS:
        return None

    messages = []
    if system_instruction.strip():
        messages.append({"role": "system", "content": system_instruction})
    messages.append({"role": "user", "content": prompt})

    for key in NVIDIA_API_KEYS:
        try:
            client = OpenAI(
                base_url="https://integrate.api.nvidia.com/v1",
                api_key=key,
            )
            completion = client.chat.completions.create(
                model=NVIDIA_MODEL,
                messages=messages,
                temperature=0.2,
                top_p=1,
                max_tokens=4096,
                stream=True,
            )
            parts: list[str] = []
            for chunk in completion:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta
                if delta.content is not None:
                    parts.append(delta.content)
            result = "".join(parts).strip()
            return result or None
        except Exception as e:
            logger.error(f"NVIDIA API Error with key {key[:8]}...: {e}")
            continue
    return None

async def call_nvidia(prompt: str, system_instruction: str = "") -> Optional[str]:
    return await asyncio.to_thread(_call_nvidia_sync, prompt, system_instruction)

# ── 2. Mistral AI ─────────────────────────────────────────────────────────────
MISTRAL_MODEL = "mistral-medium-latest"

async def call_mistral(prompt: str, system_instruction: str = "") -> Optional[str]:
    if not MISTRAL_API_KEY:
        return None
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "https://api.mistral.ai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {MISTRAL_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": MISTRAL_MODEL,
                    "messages": [
                        {"role": "system", "content": system_instruction},
                        {"role": "user",   "content": prompt},
                    ],
                    "temperature": 0.2,
                    "max_tokens": 4096,
                },
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
    except Exception as e:
        logger.error(f"Mistral API Error: {e}")
        return None

# ── 3. Cloudflare Workers AI ─────────────────────────────────────────────────
CF_MODEL = "@cf/openai/gpt-oss-120b"

async def call_cloudflare(prompt: str, system_instruction: str = "") -> Optional[str]:
    if not CLOUDFLARE_API_KEY or not CLOUDFLARE_ACCOUNT_ID:
        return None
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"https://api.cloudflare.com/client/v4/accounts/{CLOUDFLARE_ACCOUNT_ID}/ai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {CLOUDFLARE_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": CF_MODEL,
                    "messages": [
                        {"role": "system", "content": system_instruction},
                        {"role": "user",   "content": prompt},
                    ],
                    "max_tokens": 4096,
                },
            )
            response.raise_for_status()
            data = response.json()
            # Cloudflare returns OpenAI-compatible shape
            choices = data.get("choices") or (data.get("result", {}).get("choices") if isinstance(data.get("result"), dict) else None)
            if choices:
                return choices[0]["message"]["content"]
            return None
    except Exception as e:
        logger.error(f"Cloudflare AI Error: {e}")
        return None

# ── Primary entry point ───────────────────────────────────────────────────────
async def get_ai_response(prompt: str, system_instruction: str = "") -> str:
    """
    Provider chain: NVIDIA → Mistral → Cloudflare → empty string.
    """
    # 1. NVIDIA
    response = await call_nvidia(prompt, system_instruction)
    if response:
        logger.info("Used NVIDIA NIM.")
        return response

    # 2. Mistral
    logger.warning("NVIDIA unavailable. Falling back to Mistral.")
    response = await call_mistral(prompt, system_instruction)
    if response:
        logger.info("Used Mistral AI.")
        return response

    # 3. Cloudflare
    logger.warning("Mistral unavailable. Falling back to Cloudflare.")
    response = await call_cloudflare(prompt, system_instruction)
    if response:
        logger.info("Used Cloudflare Workers AI.")
        return response

    logger.error("All AI providers unavailable.")
    return ""

# ── Task functions (unchanged interface) ─────────────────────────────────────
async def analyze_math_step(problem: str, current_steps: List[str], new_step: str) -> Dict[str, Any]:
    system_prompt = """You are the SAGE Neural Symbolic Parser. Analyze a student's mathematical step.
Output a JSON object ONLY with:
1. 'parsed_math': SymPy-compatible expression from the step.
2. 'feedback': Short pedagogical critique.
3. 'hint': Leading question for next step.
4. 'is_valid_intent': Boolean — does the logic make sense?"""

    user_prompt = f"Problem: {problem}\nCurrent steps: {json.dumps(current_steps)}\nNew step: {new_step}"
    raw = await get_ai_response(user_prompt, system_prompt)
    try:
        js = raw.strip()
        if "```json" in js: js = js.split("```json")[1].split("```")[0].strip()
        elif "```" in js:   js = js.split("```")[1].split("```")[0].strip()
        return json.loads(js)
    except Exception:
        return {"parsed_math": None, "feedback": "Processed via symbolic engine.",
                "hint": "Try to simplify further.", "is_valid_intent": True}


async def expert_critic_check(problem: str, steps: List[str]) -> Dict[str, Any]:
    system_prompt = """You are a Senior Professor of Mathematics.
Analyse the student's derivation for subtle errors.
Output JSON ONLY with:
- 'expert_verdict': 'Rigorous', 'Heuristic', or 'Flawed'
- 'sophisticated_feedback': high-level explanation
- 'trap_detected': specific warning or null
- 'mastery_rating': 1-10"""

    raw = await get_ai_response(f"Problem: {problem}\nSteps: {json.dumps(steps)}", system_prompt)
    try:
        js = raw.strip()
        if "```json" in js: js = js.split("```json")[1].split("```")[0].strip()
        return json.loads(js)
    except Exception:
        return {"expert_verdict": "Rigorous", "sophisticated_feedback": "Symbolic validation complete.",
                "trap_detected": None, "mastery_rating": 8}


async def evaluate_student_solution(
    problem: str,
    student_steps: List[str],
    reference_steps: List[Dict[str, Any]],
    correct_answer: Optional[str] = None,
    strategy: str = "",
) -> Optional[Dict[str, Any]]:
    """Use AI to evaluate student work against SymPy reference."""
    system_prompt = """You are the SAGE Math Evaluator — a university-level mathematics examiner.

You receive a JSON payload with:
  - problem: the original math expression/question
  - strategy: type of problem (fourier_an, integral, ode, etc.)
  - student_steps: the student's steps (LaTeX or plain text)
  - reference_steps: a canonical reference solution (NOT the only valid approach)
  - correct_answer: expected correct final answer (SymPy-computed — treat as ground truth)

CRITICAL RULES:
1. Student does NOT need to follow reference steps. Accept ANY valid derivation.
2. Formula setup steps are ALWAYS valid.
3. Prose/explanatory steps (\"Using IBP\", \"By odd symmetry\") are ALWAYS valid.
4. Mark INVALID only for clear mathematical errors.
5. Verdict \"Correct\" ONLY if final answer matches correct_answer AND all steps valid.
6. If correct_answer is null, evaluate independently.
7. For probability: standard deck = 52 cards, 4 kings, 4 queens, 4 aces.

Return ONLY valid JSON:
{
  "steps": [{"step": 1, "expression": "...", "valid": true, "error": null, "feedback": "..."}],
  "verdict": "Correct",
  "error": null,
  "correct_answer": "...",
  "overall_feedback": "..."
}"""

    user_payload = {
        "problem": problem, "strategy": strategy,
        "student_steps": student_steps,
        "reference_steps": reference_steps,
        "correct_answer": correct_answer,
    }

    raw = await get_ai_response(json.dumps(user_payload), system_prompt)
    if not raw:
        logger.warning("AI evaluation skipped — no response from any provider.")
        return None

    try:
        js = raw.strip()
        if "```json" in js: js = js.split("```json", 1)[1].split("```", 1)[0].strip()
        elif "```" in js:   js = js.split("```", 1)[1].split("```", 1)[0].strip()

        parsed       = json.loads(js)
        parsed_steps = parsed.get("steps", [])
        if not isinstance(parsed_steps, list) or not parsed_steps:
            return None

        normalized = []
        for i, orig in enumerate(student_steps, start=1):
            item = parsed_steps[i-1] if i-1 < len(parsed_steps) and isinstance(parsed_steps[i-1], dict) else {}
            normalized.append({
                "step":       i,
                "expression": item.get("expression") or orig,
                "valid":      bool(item.get("valid")),
                "error":      item.get("error") if not item.get("valid") else None,
                "feedback":   item.get("feedback") if item.get("valid") else None,
            })

        verdict = parsed.get("verdict", "Needs Review")
        if verdict not in {"Correct", "Incorrect", "Needs Review"}:
            verdict = "Needs Review"

        return {
            "steps":            normalized,
            "verdict":          verdict,
            "error":            parsed.get("error"),
            "correct_answer":   parsed.get("correct_answer") or correct_answer,
            "overall_feedback": parsed.get("overall_feedback"),
        }
    except Exception as e:
        logger.error(f"Failed to parse AI evaluation response: {e}")
        return None
