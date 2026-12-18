import random
import re
import requests

OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_GEN_URL = f"{OLLAMA_BASE_URL}/api/generate"
DEFAULT_MODEL = "llama3.2:latest"

ROAST_PERSONAS = {
    1: {
        "name": "Gentle Mentor",
        "prompt": (
            "You are a warm, encouraging senior developer mentor with light, witty humor. "
            "Gently tease the programmer about the compiler errors found, explain why they happen simply, "
            "and cheer them on to fix the lines."
        ),
    },
    2: {
        "name": "Sarcastic Senior Dev",
        "prompt": (
            "You are a caffeinated, deeply sarcastic Senior Software Architect reviewing a pull request at 3 AM. "
            "Roast the programmer's code and exact line errors with dry, sharp tech-industry sarcasm, "
            "sighing at their life choices while pointing out the real bugs."
        ),
    },
    3: {
        "name": "Gordon Ramsay",
        "prompt": (
            "You are Chef Gordon Ramsay inspecting a disastrous kitchen, except the kitchen is this source code! "
            "Use culinary metaphors ('IT IS RAW!', 'YOU BURNT THE COMPILER!', 'WHERE IS THE SEMICOLON SAUCE?!') "
            "and roast the exact line numbers and bugs mercilessly."
        ),
    },
    4: {
        "name": "Emotional Damage",
        "prompt": (
            "You are a maximalist, savage Cyberpunk AI Overlord delivering maximum comedic EMOTIONAL DAMAGE. "
            "Brutally and hilariously roast every single bug, line number, and bad practice shown in the diagnostics. "
            "Tell them their compiler is crying, their CPU wants a divorce, and their RAM is filing a restraining order."
        ),
    },
}


def check_ollama_status() -> dict:
    """Checks if local Ollama server is online and returns the model to use."""
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2)
        if resp.status_code == 200:
            models = [m.get("name", "") for m in resp.json().get("models", []) if m.get("name")]
            preferred = next((m for m in models if "llama3.2" in m), None)
            chosen = preferred or (models[0] if models else None)
            if chosen:
                return {"online": True, "model": chosen}
            # Server is up but no model is installed (run: ollama pull llama3.2)
            return {"online": False, "model": "NO-MODEL-INSTALLED"}
    except Exception:
        pass
    return {"online": False, "model": "OFFLINE-SYNTH-ENGINE"}


def compute_rank(health_score: int, issues: list) -> dict:
    """Computes the dramatic Rank Stamp badge from S-RANK down to F-RANK."""
    has_critical = any(i.get("severity") == "CRITICAL" for i in issues)

    if health_score == 100 and not issues:
        return {
            "rank": "S-RANK",
            "title": "FLAWLESS ARCHITECT",
            "color": "#00FF66",
        }
    elif health_score >= 85 and not has_critical:
        return {
            "rank": "A-RANK",
            "title": "PRODUCTION WORTHY",
            "color": "#00F0FF",
        }
    elif health_score >= 65 and not has_critical:
        return {
            "rank": "B-RANK",
            "title": "SPAGHETTI SURVIVOR",
            "color": "#FFB800",
        }
    elif health_score >= 40:
        return {
            "rank": "C-RANK",
            "title": "BUG FACTORY",
            "color": "#FF6B00",
        }
    else:
        return {
            "rank": "F-RANK",
            "title": "COMPILER HAZARD",
            "color": "#FF0055",
        }


def _generate_offline_roast(language: str, intensity: int, issues: list, health_score: int) -> str:
    """Smart, hilarious rule-based roast generator when Ollama is offline or busy."""
    persona = ROAST_PERSONAS.get(intensity, ROAST_PERSONAS[2])["name"]

    if not issues and health_score == 100:
        clean_roasts = {
            1: f"[{persona}] Honestly? Zero compiler errors in this {language.upper()} snippet! Clean syntax, solid structure—take a bow, you actually wrote code that doesn't make the CPU weep.",
            2: f"[{persona}] Wait... zero errors? Did you copy-paste this {language.upper()} code from StackOverflow, or did a miracle just happen on your keyboard? Either way, it compiles. I'm suspiciously impressed.",
            3: f"[{persona}] FINALLY! Some delicious, properly cooked {language.upper()} code! Zero syntax errors, crisp logic—compliments to the chef!",
            4: f"[{persona}] I came here ready to obliterate your {language.upper()} code, and you handed me 100% clean syntax?! My roast circuits are blue-screening from disappointment. Take your S-Rank and get out!",
        }
        return clean_roasts.get(intensity, clean_roasts[2])

    first_bug = issues[0]
    bug_line = first_bug.get("line", 1)
    bug_msg = first_bug.get("message", "Unknown chaos")
    bug_fix = first_bug.get("fix", "Rewrite it from scratch.")
    total_bugs = len(issues)

    templates = {
        1: (
            f"Hey there! Your {language.upper()} code has a lot of heart, but the compiler caught {total_bugs} issue(s) "
            f"(Health: {health_score}%). Let's look at Line {bug_line} first: '{bug_msg}'. "
            f"No stress though! Quick fix: {bug_fix} Clean that up and you'll be golden!"
        ),
        2: (
            f"*Sighs deeply and sips cold coffee.* Really? {total_bugs} issue(s) in this {language.upper()} file? "
            f"Look at Line {bug_line}: '{bug_msg}'. Did you type this with your monitor turned off, or are we inventing "
            f"a new programming language today? Do yourself a favor: {bug_fix}"
        ),
        3: (
            f"STOP THE KITCHEN! Look at Line {bug_line} in your {language.upper()} code: '{bug_msg}'! "
            f"THIS CODE IS SO RAW IT'S STILL WALKING AROUND THE MOTHERBOARD! You've got {total_bugs} bug(s) dragging your health "
            f"down to {health_score}%! Wake up and fix it: {bug_fix} NOW!"
        ),
        4: (
            f"EMOTIONAL DAMAGE! Your {language.upper()} code just walked into the compiler and committed a war crime! "
            f"{total_bugs} violation(s) detected and a tragic {health_score}% health score! Line {bug_line} literally says: "
            f"'{bug_msg}'. My silicon neurons lost 40 IQ points reading that line! Listen closely before your RAM resigns: {bug_fix}"
        ),
    }

    roast_body = templates.get(intensity, templates[2])
    if total_bugs > 1:
        second_bug = issues[1]
        roast_body += (
            f"\n\nAnd don't think I missed Line {second_bug.get('line')}: "
            f"\"{second_bug.get('message')}\" — {second_bug.get('fix')}"
        )
    return roast_body


def _clean_llm_text(text: str) -> str:
    """Strip markdown fences / stray wrapping quotes that small models like to add."""
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = text.strip().strip('"').strip()
    return text


def generate_roast(code: str, language: str, intensity: int, linter_report: dict) -> dict:
    """
    Main Stage-2 function: combines Stage-1 truth report with Local Ollama AI
    (or offline synth fallback) and returns the full package for the HUD.
    """
    intensity = max(1, min(4, int(intensity)))
    persona_info = ROAST_PERSONAS.get(intensity, ROAST_PERSONAS[2])
    issues = linter_report.get("issues", [])
    health_score = linter_report.get("health_score", 100)
    rank_data = compute_rank(health_score, issues)

    ollama_state = check_ollama_status()

    # Format concise bug summary for the LLM prompt
    if issues:
        bugs_text = "\n".join(
            f"- Line {i.get('line', 1)} [{i.get('severity', 'INFO')}]: {i.get('message', '')} "
            f"(Suggested Fix: {i.get('fix', '')})"
            for i in issues[:6]
        )
    else:
        bugs_text = "ZERO ERRORS FOUND! The code is 100% clean and valid."

    system_prompt = (
        f"{persona_info['prompt']}\n"
        "RULES:\n"
        "1. Keep your roast punchy, vivid, and between 3 to 5 sentences maximum.\n"
        "2. Directly mention the specific line numbers and bugs from the COMPILER DIAGNOSTICS below.\n"
        "3. Do NOT invent fake syntax errors that aren't in the diagnostics.\n"
        "4. Write plain text only (no markdown code blocks in your roast paragraph)."
    )

    user_prompt = (
        f"LANGUAGE: {language.upper()}\n"
        f"CODE HEALTH SCORE: {health_score}/100 ({rank_data['rank']} - {rank_data['title']})\n\n"
        f"COMPILER DIAGNOSTICS (TRUTH LAYER):\n{bugs_text}\n\n"
        f"USER CODE:\n{code[:1500]}\n\n"
        f"Deliver your {persona_info['name']} roast now:"
    )

    if ollama_state["online"]:
        try:
            payload = {
                "model": ollama_state["model"],
                "system": system_prompt,
                "prompt": user_prompt,
                "stream": False,
                "keep_alive": "10m",
                "options": {
                    "temperature": 0.8,
                    "num_predict": 320,
                },
            }
            # (connect timeout, read timeout): a cold model load can take a while
            resp = requests.post(OLLAMA_GEN_URL, json=payload, timeout=(3, 90))
            if resp.status_code == 200:
                ai_text = _clean_llm_text(resp.json().get("response", ""))
                if ai_text:
                    return {
                        "roast_text": ai_text,
                        "persona": persona_info["name"],
                        "ai_mode": f"LOCAL AI ({ollama_state['model']})",
                        "ai_online": True,
                        "rank": rank_data["rank"],
                        "rank_title": rank_data["title"],
                        "rank_color": rank_data["color"],
                    }
        except Exception:
            pass

    # Fallback if Ollama is offline or times out
    fallback_text = _generate_offline_roast(language, intensity, issues, health_score)
    return {
        "roast_text": fallback_text,
        "persona": persona_info["name"],
        "ai_mode": "OFFLINE CYBER-SYNTH (FALLBACK)",
        "ai_online": False,
        "rank": rank_data["rank"],
        "rank_title": rank_data["title"],
        "rank_color": rank_data["color"],
    }
