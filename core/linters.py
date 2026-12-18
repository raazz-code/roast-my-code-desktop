"""Stage 1 (Truth Layer): static analysis for Python, C/C++ and HTML/CSS/JS."""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

# Scratch files go to the OS temp folder (works from a packaged .exe too).
TEMP_DIR = Path(tempfile.gettempdir()) / "roast_my_code_workspace"
TEMP_DIR.mkdir(parents=True, exist_ok=True)

# Prevents a console window flashing on Windows for every subprocess call.
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

_SEV_ORDER = {"CRITICAL": 0, "ERROR": 1, "WARNING": 2, "INFO": 3}


def _run(cmd: list, timeout: int):
    """Run a tool with English output (LC_ALL=C) so message matching is reliable."""
    env = {**os.environ, "LC_ALL": "C", "LANG": "C"}
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
        creationflags=_NO_WINDOW,
    )


def _clamp_score(score: int) -> int:
    """Keep the health score strictly between 0 and 100."""
    return max(0, min(100, score))


def _calculate_health(issues: list) -> int:
    """Deduct health points based on bug severity."""
    score = 100
    for issue in issues:
        sev = issue.get("severity", "INFO").upper()
        if sev == "CRITICAL":
            score -= 35
        elif sev == "ERROR":
            score -= 20
        elif sev == "WARNING":
            score -= 8
        else:
            score -= 3
    return _clamp_score(score)


def _finalize(issues: list) -> list:
    """Remove duplicates and sort: worst severity first, then by line."""
    seen = set()
    unique = []
    for issue in issues:
        key = (issue.get("line"), issue.get("code"), issue.get("message"))
        if key in seen:
            continue
        seen.add(key)
        unique.append(issue)
    unique.sort(key=lambda i: (_SEV_ORDER.get(i.get("severity", "INFO").upper(), 3), i.get("line") or 0))
    return unique


# ==========================================
# 1. PYTHON ANALYZER (AST + RUFF + SMELLS)
# ==========================================
_ERROR_PREFIXES = ("E9", "F63", "F7", "F82")  # real bugs; other F/E codes are warnings

_RUFF_HINTS = {
    "F401": "Remove this unused import so it doesn't waste memory.",
    "F841": "You created a variable and never used it. Delete it or use it.",
    "F821": "Undefined variable! Check your spelling or define it before using it.",
}


def _run_ruff(path: Path):
    """Returns (items, ruff_was_available)."""
    candidates = []
    if not getattr(sys, "frozen", False):  # inside a PyInstaller exe, `exe -m ruff` would relaunch the app
        candidates.append([sys.executable, "-m", "ruff"])
    exe = shutil.which("ruff")
    if exe:
        candidates.append([exe])

    # Pin the rule set (pyflakes + core pycodestyle errors) so results don't change between Ruff versions
    args = ["check", str(path), "--output-format=json", "--isolated", "--no-cache",
            "--select", "F,E4,E7,E9"]
    for base in candidates:
        try:
            res = _run(base + args, timeout=10)
        except Exception:
            continue
        out = (res.stdout or "").strip()
        if out:
            try:
                data = json.loads(out)
                if isinstance(data, list):
                    return data, True
            except json.JSONDecodeError:
                continue
        elif res.returncode == 0:
            return [], True
    return [], False


def analyze_python(code: str) -> dict:
    issues = []
    temp_file = TEMP_DIR / "submission.py"
    temp_file.write_text(code, encoding="utf-8")

    # Stage 1A: built-in AST parse (the authority on syntax errors)
    tree = None
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        issues.append({
            "line": e.lineno or 1,
            "severity": "CRITICAL",
            "code": "SYNTAX_ERR",
            "message": f"SyntaxError: {e.msg}",
            "fix": "Check missing colons (:), unclosed brackets, or broken indentation on or right before this line."
        })
    except Exception as e:
        issues.append({
            "line": 1,
            "severity": "CRITICAL",
            "code": "PARSE_ERR",
            "message": f"Parser failure: {str(e)}",
            "fix": "Ensure the file contains valid UTF-8 Python source code."
        })

    # Stage 1B: Ruff for unused imports/variables, undefined names, etc.
    ruff_items, ruff_ok = _run_ruff(temp_file)
    for item in ruff_items:
        code_id = item.get("code")
        # Real lint rules look like F401 / E722 / W291. Syntax errors come back as null,
        # "E999" or "invalid-syntax" depending on the Ruff version; the AST check above
        # already covers those, so skip anything that isn't a normal rule code.
        if not code_id or not re.fullmatch(r"[A-Z]{1,4}\d{1,4}", code_id) or code_id == "E999":
            continue
        if code_id == "E722" and tree is not None:
            continue  # bare except is reported below with an exact line from the AST
        msg = item.get("message", "Code quality issue detected.")
        line_no = (item.get("location") or {}).get("row", 1)
        severity = "ERROR" if code_id.startswith(_ERROR_PREFIXES) else "WARNING"

        fix_hint = "Clean up this line according to PEP8 / Ruff standards."
        ruff_fix = item.get("fix") or {}
        if ruff_fix.get("message"):
            fix_hint = ruff_fix["message"]
        elif code_id in _RUFF_HINTS:
            fix_hint = _RUFF_HINTS[code_id]

        issues.append({
            "line": line_no,
            "severity": severity,
            "code": code_id,
            "message": f"[{code_id}] {msg}",
            "fix": fix_hint
        })

    # Stage 1C: AST-based smells (accurate: ignores comments, strings and names like literal_eval)
    if tree is not None:
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                issues.append({
                    "line": node.lineno,
                    "severity": "WARNING",
                    "code": "BARE_EXCEPT",
                    "message": "Bare 'except:' catches everything, including KeyboardInterrupt.",
                    "fix": "Specify the exception type, like 'except Exception as e:'."
                })
            elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                  and node.func.id in ("eval", "exec")):
                issues.append({
                    "line": node.lineno,
                    "severity": "ERROR",
                    "code": "SEC_EVAL",
                    "message": f"Using {node.func.id}() is a massive security vulnerability and bad practice.",
                    "fix": "Replace it with safe parsing like ast.literal_eval() or direct logic."
                })

    issues = _finalize(issues)
    engine = "Python AST + Ruff Static Analyzer" if ruff_ok else "Python AST (Ruff not installed: pip install ruff)"
    return {
        "language": "python",
        "engine": engine,
        "issues": issues,
        "health_score": _calculate_health(issues)
    }


# ==========================================
# 2. C / C++ ANALYZER (GCC/G++ + FALLBACK)
# ==========================================
_GCC_LINE = re.compile(r":(\d+):(?:\d+:)?\s*(fatal error|error|warning|note):\s*(.+)", re.IGNORECASE)


def analyze_c_cpp(code: str, lang: str = "c") -> dict:
    issues = []
    is_cpp = lang.lower() in ("cpp", "c++")
    ext = ".cpp" if is_cpp else ".c"
    compiler = "g++" if is_cpp else "gcc"
    temp_file = TEMP_DIR / f"submission{ext}"
    temp_file.write_text(code, encoding="utf-8")

    compiler_path = shutil.which(compiler)
    engine_name = f"MinGW {compiler.upper()} (-fsyntax-only -Wall -Wextra)"

    if compiler_path:
        try:
            cmd = [compiler_path, "-fsyntax-only", "-Wall", "-Wextra", str(temp_file)]
            res = _run(cmd, timeout=10)
            stderr_output = res.stderr or ""

            for raw_line in stderr_output.splitlines():
                # Only diagnostics for OUR file (ignore errors inside system headers)
                if temp_file.name not in raw_line:
                    continue
                match = _GCC_LINE.search(raw_line)
                if not match:
                    continue

                line_no = int(match.group(1))
                kind = match.group(2).lower()
                # Normalise curly quotes so hint matching works on any GCC build
                msg = match.group(3).strip().replace("\u2018", "'").replace("\u2019", "'")

                if kind == "note":
                    continue
                # gets() gets its own, better diagnostic in the heuristic pass below
                if "implicit declaration" in msg and "'gets'" in msg:
                    continue

                if "fatal error" in kind:
                    sev = "CRITICAL"
                elif "error" in kind:
                    sev = "ERROR"
                else:
                    sev = "WARNING"

                fix_suggestion = "Inspect the C/C++ syntax, data types, and semicolons around this line."
                if "expected ';'" in msg:
                    fix_suggestion = "You forgot a semicolon (;) at the end of the statement (check the line above too)."
                elif "undeclared" in msg or "was not declared" in msg:
                    fix_suggestion = "Declare this variable with its data type (e.g., int, float) or include the missing header."
                elif "implicit declaration" in msg:
                    fix_suggestion = "Include the proper header file at the top (like #include <stdio.h> or #include <stdlib.h>)."
                elif "return-type" in msg or "control reaches end of non-void" in msg:
                    fix_suggestion = "Ensure your non-void function ends with a valid 'return' statement."
                elif "unused variable" in msg:
                    fix_suggestion = "Remove this unused variable or actually use it in your logic."
                elif "format" in msg and "expects argument" in msg:
                    fix_suggestion = "Mismatch between your printf/scanf format specifier (%d, %f, %s) and the variable type."

                issues.append({
                    "line": line_no,
                    "severity": sev,
                    "code": "GCC_DIAG",
                    "message": msg,
                    "fix": fix_suggestion
                })
        except Exception as e:
            issues.append({
                "line": 1,
                "severity": "WARNING",
                "code": "COMPILER_TIMEOUT",
                "message": f"Compiler execution issue: {str(e)}",
                "fix": "Check if your headers or macros are valid."
            })
    else:
        engine_name = f"Heuristic C/C++ Static Scanner ({compiler} not found in PATH)"

    # Heuristic memory-safety checks (run alongside GCC or as fallback)
    for idx, line in enumerate(code.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "/*", "*")):
            continue
        if re.search(r"\bgets\s*\(", stripped):
            issues.append({
                "line": idx,
                "severity": "CRITICAL",
                "code": "MEM_HAZARD",
                "message": "Dangerous function gets() detected! Guaranteed buffer overflow hazard.",
                "fix": "Never use gets(). Use fgets(buffer, sizeof(buffer), stdin) instead."
            })
        if re.search(r"\bscanf\s*\(\s*\"%s\"", stripped):
            issues.append({
                "line": idx,
                "severity": "WARNING",
                "code": "UNBOUNDED_SCANF",
                "message": "scanf(\"%s\", ...) without width limit risks buffer overflow.",
                "fix": "Specify a maximum field width (e.g., scanf(\"%49s\", str)) or use fgets()."
            })

    issues = _finalize(issues)
    return {
        "language": lang.lower(),
        "engine": engine_name,
        "issues": issues,
        "health_score": _calculate_health(issues)
    }


# ==========================================
# 3. WEB ANALYZER (HTML / CSS / JS)
# ==========================================
class _TagTrackerParser(HTMLParser):
    VOID_ELEMENTS = {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"
    }
    # Tags whose closing tag is optional in valid HTML (must not be reported as unclosed)
    OPTIONAL_END = {
        "p", "li", "dt", "dd", "tr", "td", "th", "thead", "tbody", "tfoot",
        "option", "optgroup", "colgroup", "caption", "html", "head", "body"
    }

    def __init__(self):
        super().__init__()
        self.stack = []
        self.issues = []

    def handle_starttag(self, tag, attrs):
        tag_lower = tag.lower()
        attr_dict = dict(attrs)
        line_no, _ = self.getpos()

        if tag_lower == "img" and "alt" not in attr_dict:
            self.issues.append({
                "line": line_no,
                "severity": "WARNING",
                "code": "A11Y_ALT",
                "message": "<img> tag is missing an 'alt' attribute for accessibility.",
                "fix": "Add alt=\"description\" inside your <img> tag."
            })

        if tag_lower not in self.VOID_ELEMENTS:
            self.stack.append((tag_lower, line_no))

    def handle_endtag(self, tag):
        tag_lower = tag.lower()
        line_no, _ = self.getpos()
        if tag_lower in self.VOID_ELEMENTS:
            return

        if not self.stack:
            self._orphan(tag_lower, line_no)
            return

        top, open_line = self.stack[-1]
        if top == tag_lower:
            self.stack.pop()
            return

        if any(t == tag_lower for t, _ in self.stack):
            # Close everything opened after the matching tag
            while self.stack[-1][0] != tag_lower:
                t, l = self.stack.pop()
                if t not in self.OPTIONAL_END:
                    self.issues.append({
                        "line": l,
                        "severity": "CRITICAL",
                        "code": "UNCLOSED_TAG",
                        "message": f"Unclosed HTML tag <{t}> opened on line {l}.",
                        "fix": f"Add a matching closing </{t}> tag before </{tag_lower}> on line {line_no}."
                    })
            self.stack.pop()
        elif top in self.OPTIONAL_END:
            self._orphan(tag_lower, line_no)
        else:
            self.issues.append({
                "line": line_no,
                "severity": "CRITICAL",
                "code": "TAG_MISMATCH",
                "message": f"Mismatched HTML tag: expected </{top}> (opened on line {open_line}), but found </{tag_lower}>.",
                "fix": f"Change </{tag_lower}> to </{top}> (or fix the opening tag)."
            })
            self.stack.pop()  # assume a typo and keep going

    def _orphan(self, tag_lower, line_no):
        self.issues.append({
            "line": line_no,
            "severity": "ERROR",
            "code": "ORPHAN_TAG",
            "message": f"Unexpected closing tag </{tag_lower}> with no matching opening tag.",
            "fix": f"Remove </{tag_lower}> or add the missing <{tag_lower}> opening tag earlier."
        })


_STRING_RE = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`(?:\\.|[^`\\])*`')


def _clean_line(line: str) -> str:
    """Blank out strings and comments so braces/keywords inside them are ignored."""
    line = _STRING_RE.sub('""', line)
    line = re.sub(r"/\*.*?\*/", "", line)
    line = re.sub(r"(?<!:)//.*$", "", line)
    return line


def _embedded_code_only(code: str) -> str:
    """Keep only <script>/<style> contents (blank elsewhere) so line numbers stay correct."""
    chars = [c if c == "\n" else " " for c in code]
    for m in re.finditer(r"<(script|style)\b[^>]*>(.*?)</\1\s*>", code, re.S | re.I):
        for i in range(m.start(2), m.end(2)):
            chars[i] = code[i]
    return "".join(chars)


def _looks_like_html(code: str) -> bool:
    return bool(
        re.search(r"(?m)^\s*<[!a-zA-Z/]", code)
        or re.search(r"</[a-zA-Z]", code)
    )


def analyze_web(code: str) -> dict:
    issues = []
    temp_file = TEMP_DIR / "submission.html"
    temp_file.write_text(code, encoding="utf-8")

    is_html = _looks_like_html(code)

    # 1. HTML DOM structure & tag matching
    if is_html:
        parser = _TagTrackerParser()
        try:
            parser.feed(code)
            parser.close()
            issues.extend(parser.issues)
            for unclosed_tag, open_line in parser.stack:
                if unclosed_tag in parser.OPTIONAL_END:
                    continue
                issues.append({
                    "line": open_line,
                    "severity": "CRITICAL",
                    "code": "UNCLOSED_TAG",
                    "message": f"Unclosed HTML tag <{unclosed_tag}> opened on line {open_line}.",
                    "fix": f"Add a matching closing </{unclosed_tag}> tag."
                })
        except Exception as e:
            issues.append({
                "line": 1,
                "severity": "ERROR",
                "code": "HTML_PARSE_ERR",
                "message": f"HTML Parser error: {str(e)}",
                "fix": "Check for broken angle brackets (< or >) in your markup."
            })

    # 2. CSS / JS brace balance + common JS smells (only inside <script>/<style> for HTML files)
    scan_text = _embedded_code_only(code) if is_html else code
    brace_stack = []
    for idx, raw in enumerate(scan_text.splitlines(), start=1):
        line = _clean_line(raw).strip()
        if not line:
            continue

        if re.search(r"\bif\s*\(\s*[A-Za-z_$][\w$]*\s*=(?![=>])", line):
            issues.append({
                "line": idx,
                "severity": "ERROR",
                "code": "JS_ASSIGN_COND",
                "message": "Suspicious single '=' inside an if() condition. That assigns a value instead of comparing!",
                "fix": "Use '===' or '==' for comparison inside if() statements."
            })

        if re.search(r"\bvar\s+[A-Za-z_$]", line):
            issues.append({
                "line": idx,
                "severity": "WARNING",
                "code": "JS_VAR_USED",
                "message": "Outdated 'var' keyword detected (function-scoped & prone to hoisting bugs).",
                "fix": "Use block-scoped 'let' or 'const' instead of 'var'."
            })

        for ch in line:
            if ch == "{":
                brace_stack.append(idx)
            elif ch == "}":
                if not brace_stack:
                    issues.append({
                        "line": idx,
                        "severity": "CRITICAL",
                        "code": "EXTRA_BRACE",
                        "message": "Unexpected closing curly brace '}' with no matching '{'.",
                        "fix": "Delete this extra '}' or add the missing opening '{' above."
                    })
                else:
                    brace_stack.pop()

    for open_line in brace_stack:
        issues.append({
            "line": open_line,
            "severity": "CRITICAL",
            "code": "UNCLOSED_BRACE",
            "message": f"Unclosed curly brace '{{' opened on line {open_line}.",
            "fix": "Add a closing '}' to complete the CSS rule or JS block."
        })

    issues = _finalize(issues)
    return {
        "language": "web",
        "engine": "DOM Tag Parser + CSS/JS Static Inspector",
        "issues": issues,
        "health_score": _calculate_health(issues)
    }


# ==========================================
# 4. MASTER ROUTER FUNCTION
# ==========================================
def analyze_code(code: str, language: str) -> dict:
    """Main entry point called by the app backend."""
    if not code or not code.strip():
        return {
            "language": language,
            "engine": "Static Guard",
            "issues": [{
                "line": 1,
                "severity": "CRITICAL",
                "code": "EMPTY_FILE",
                "message": "You submitted an empty void of nothingness.",
                "fix": "Type or paste actual code into the editor before hitting Roast!"
            }],
            "health_score": 0
        }

    lang_norm = (language or "python").strip().lower()
    try:
        if lang_norm == "python":
            return analyze_python(code)
        if lang_norm in ("c", "cpp", "c++"):
            return analyze_c_cpp(code, lang_norm)
        if lang_norm in ("web", "html", "css", "js", "html/css/js"):
            return analyze_web(code)
        return analyze_python(code)
    except Exception as e:  # never let an analyzer crash the UI
        return {
            "language": lang_norm,
            "engine": "Analyzer crashed",
            "issues": [{
                "line": 1,
                "severity": "ERROR",
                "code": "ANALYZER_CRASH",
                "message": f"Internal analyzer error: {e}",
                "fix": "Try again; if it keeps happening, check the terminal for the traceback."
            }],
            "health_score": 80
        }