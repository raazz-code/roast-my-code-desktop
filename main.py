import sys
import traceback
from pathlib import Path

import webview

from core.linters import analyze_code
from core.roaster import check_ollama_status, generate_roast

BASE_DIR = Path(__file__).resolve().parent
UI_ENTRYPOINT = BASE_DIR / "ui" / "index.html"


class RoastTerminalAPI:
    """
    JS-to-Python Inter-Process Communication (IPC) Bridge.
    All public methods in this class become automatically callable
    from JavaScript via `window.pywebview.api.<method_name>()`.
    """

    def get_system_status(self) -> dict:
        """Called by UI on startup to check if Local Ollama LLM is online."""
        try:
            return check_ollama_status()
        except Exception:
            return {"online": False, "model": "OFFLINE-SYNTH-ENGINE"}

    def roast_code(self, code: str, language: str = "python", intensity: int = 4) -> dict:
        """
        Executes the Two-Stage Hybrid Engine:
          Stage 1: Hard Static Compiler / Linter Analysis (Truth Layer)
          Stage 2: Local Ollama LLM Roast Generation (Vibe Layer)
        """
        try:
            # Stage 1: Run real compilers/linters
            linter_report = analyze_code(code, language)

            # Stage 2: Generate persona roast based on real compiler output
            roast_report = generate_roast(
                code=code,
                language=language,
                intensity=int(intensity),
                linter_report=linter_report,
            )

            # Merge both dictionaries for the frontend HUD
            return {
                "language": linter_report.get("language", language),
                "engine": linter_report.get("engine", "Static Analyzer"),
                "health_score": linter_report.get("health_score", 100),
                "issues": linter_report.get("issues", []),
                "roast_text": roast_report.get("roast_text", ""),
                "persona": roast_report.get("persona", "Senior Dev"),
                "ai_mode": roast_report.get("ai_mode", "LOCAL AI"),
                "ai_online": roast_report.get("ai_online", False),
                "rank": roast_report.get("rank", "F-RANK"),
                "rank_title": roast_report.get("rank_title", "COMPILER HAZARD"),
                "rank_color": roast_report.get("rank_color", "#FF0055"),
            }
        except Exception as exc:
            traceback.print_exc()
            return {
                "language": language,
                "engine": "Backend error",
                "health_score": 0,
                "issues": [{
                    "line": 1,
                    "severity": "CRITICAL",
                    "code": "APP_ERR",
                    "message": f"Backend error: {exc}",
                    "fix": "Check the terminal running main.py for the full traceback.",
                }],
                "roast_text": f"The roaster itself crashed: {exc}",
                "persona": "System",
                "ai_mode": "ERROR",
                "ai_online": False,
                "rank": "F-RANK",
                "rank_title": "COMPILER HAZARD",
                "rank_color": "#FF0055",
            }


def main():
    if not UI_ENTRYPOINT.exists():
        print(f"[FATAL] UI file missing at: {UI_ENTRYPOINT}")
        sys.exit(1)

    api = RoastTerminalAPI()

    webview.create_window(
        title="ROAST MY CODE // TERMINAL",
        url=UI_ENTRYPOINT.as_uri(),
        js_api=api,
        width=1360,
        height=840,
        min_size=(1024, 680),
        background_color="#090A0F",
        text_select=True,
    )

    webview.start(debug=False)


if __name__ == "__main__":
    main()