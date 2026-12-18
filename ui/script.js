/* ==========================================================================
   ROAST MY CODE // TERMINAL — FRONTEND CONTROLLER & WEB AUDIO SYNTH
   ========================================================================== */

// --------------------------------------------------------------------------
// 1. PURE WEB AUDIO API SYNTHESIZER (Zero External Audio Files)
// --------------------------------------------------------------------------
class CyberSynth {
    constructor() {
        this.enabled = true;
        this.ctx = null;
    }

    _init() {
        if (!this.ctx) {
            const AudioCtx = window.AudioContext || window.webkitAudioContext;
            this.ctx = new AudioCtx();
        }
        if (this.ctx.state === "suspended") {
            this.ctx.resume();
        }
    }

    playTone(freq, type = "sine", duration = 0.08, gainVal = 0.08) {
        if (!this.enabled) return;
        try {
            this._init();
            const osc = this.ctx.createOscillator();
            const gain = this.ctx.createGain();
            osc.type = type;
            osc.frequency.setValueAtTime(freq, this.ctx.currentTime);

            gain.gain.setValueAtTime(gainVal, this.ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.0001, this.ctx.currentTime + duration);

            osc.connect(gain);
            gain.connect(this.ctx.destination);

            osc.start();
            osc.stop(this.ctx.currentTime + duration);
        } catch (e) {
            // Ignore audio errors if blocked by OS
        }
    }

    click() {
        this.playTone(880, "triangle", 0.045, 0.06);
    }

    scanStart() {
        this.playTone(440, "sine", 0.07, 0.06);
        setTimeout(() => this.playTone(660, "sine", 0.09, 0.06), 70);
    }

    criticalAlert() {
        this.playTone(150, "sawtooth", 0.18, 0.11);
        setTimeout(() => this.playTone(115, "sawtooth", 0.25, 0.12), 140);
    }

    rankClean() {
        this.playTone(523.25, "triangle", 0.1, 0.08); // C5
        setTimeout(() => this.playTone(659.25, "triangle", 0.1, 0.08), 90); // E5
        setTimeout(() => this.playTone(783.99, "triangle", 0.2, 0.09), 180); // G5
    }
}

const sfx = new CyberSynth();

// --------------------------------------------------------------------------
// 2. SAMPLE CODE ARSENAL (BROKEN & CLEAN SAMPLES FOR ALL 4 LANGUAGES)
// --------------------------------------------------------------------------
const BROKEN_SAMPLES = {
    python: `# BROKEN PYTHON SAMPLE — Press "ROAST MY CODE" to test!
import os
import sys

def calculate_GPA(marks):
    unused_secret = 42
    user_formula = eval("2 + 2")
    try:
        total = sum(marks) / len(marks)
    except:
        pass
    if total > 90
        return "S-RANK"
    return total
`,
    c: `/* BROKEN C SAMPLE — Missing semicolons & memory hazards! */
#include <stdio.h>

int main() {
    int unused_counter = 99;
    char username[12];

    printf("Enter your hacker alias: ");
    gets(username);

    printf("Welcome %s!\\n", username)
    return 0;
}
`,
    cpp: `// BROKEN C++ SAMPLE — Undeclared variables & syntax faults!
#include <iostream>
using namespace std;

int computePower(int base) {
    int unused_temp = 100;
    int result = base * mysteryMultiplier;
    cout << "Computed: " << result << endl
}

int main() {
    computePower(5);
    return 0;
}
`,
    web: `<!-- BROKEN HTML/CSS/JS SAMPLE — Mismatched tags & JS bugs! -->
<div class="cyber-card">
    <h2>User Profile</h3>
    <img src="avatar.png">
    <script>
        var score = 100;
        if (score = 0) {
            console.log("Game Over!");
    </script>
</div>
`
};

const CLEAN_SAMPLES = {
    python: `def fibonacci_sequence(limit: int) -> list[int]:
    """Generate Fibonacci numbers cleanly up to a given count."""
    if limit <= 0:
        return []
    seq = [0, 1]
    while len(seq) < limit:
        seq.append(seq[-1] + seq[-2])
    return seq[:limit]


if __name__ == "__main__":
    print(fibonacci_sequence(8))
`,
    c: `#include <stdio.h>

int main(void) {
    char buffer[32];
    printf("Enter safe input: ");
    if (fgets(buffer, sizeof(buffer), stdin) != NULL) {
        printf("Received safely: %s", buffer);
    }
    return 0;
}
`,
    cpp: `#include <iostream>
#include <vector>

int main() {
    std::vector<int> values = {10, 20, 30, 40};
    int sum = 0;
    for (int v : values) {
        sum += v;
    }
    std::cout << "Total Sum: " << sum << std::endl;
    return 0;
}
`,
    web: `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Clean Widget</title>
</head>
<body>
    <section class="card">
        <h1>System Ready</h1>
        <img src="status.png" alt="System Online Indicator">
    </section>
    <script>
        const status = "ONLINE";
        if (status === "ONLINE") {
            console.log("All systems nominal.");
        }
    </script>
</body>
</html>
`
};

const LANGUAGE_META = {
    python: { file: "submission.py", analyzer: "Python AST + Ruff Static Analyzer" },
    c:      { file: "submission.c",  analyzer: "MinGW GCC (-fsyntax-only -Wall -Wextra)" },
    cpp:    { file: "submission.cpp", analyzer: "MinGW G++ (-fsyntax-only -Wall -Wextra)" },
    web:    { file: "submission.html", analyzer: "DOM Tag Parser + CSS/JS Inspector" }
};

const INTENSITY_LABELS = {
    1: "LVL 1 // GENTLE MENTOR",
    2: "LVL 2 // SARCASTIC SENIOR DEV",
    3: "LVL 3 // GORDON RAMSAY",
    4: "LVL 4 // EMOTIONAL DAMAGE"
};

const KNOWN_SEVERITIES = ["CRITICAL", "ERROR", "WARNING", "INFO"];

// --------------------------------------------------------------------------
// 3. DOM ELEMENTS & STATE
// --------------------------------------------------------------------------
let currentLang = "python";
let currentErrorLines = new Set();
let activeJumpLine = null;
let typewriterTimer = null;
let statusProbed = false;

const appShell = document.getElementById("app-shell");
const codeEditor = document.getElementById("code-editor");
const lineNumbersEl = document.getElementById("line-numbers");
const lineCountEl = document.getElementById("line-count");
const charCountEl = document.getElementById("char-count");
const cursorPosEl = document.getElementById("cursor-pos");
const activeFilePill = document.getElementById("active-file-pill");
const activeAnalyzerName = document.getElementById("active-analyzer-name");
const highlightedLinePill = document.getElementById("highlighted-line-pill");

const langButtons = document.querySelectorAll(".lang-btn");
const intensitySlider = document.getElementById("intensity-slider");
const intensityBadge = document.getElementById("intensity-badge");
const loadSampleBtn = document.getElementById("load-sample-btn");
const loadCleanBtn = document.getElementById("load-clean-btn");
const clearEditorBtn = document.getElementById("clear-editor-btn");
const roastBtn = document.getElementById("roast-btn");
const roastBtnText = document.getElementById("roast-btn-text");
const audioToggleBtn = document.getElementById("audio-toggle-btn");

const aiStatusPill = document.getElementById("ai-status-pill");
const aiStatusText = document.getElementById("ai-status-text");
const healthValueText = document.getElementById("health-value-text");
const healthBarFill = document.getElementById("health-bar-fill");

const rankTitle = document.getElementById("rank-title");
const roastPersonaTag = document.getElementById("roast-persona-tag");
const rankBadge = document.getElementById("rank-badge");
const aiModeBadge = document.getElementById("ai-mode-badge");
const roastOutput = document.getElementById("roast-output");
const issueCountBadge = document.getElementById("issue-count-badge");
const issuesList = document.getElementById("issues-list");

// --------------------------------------------------------------------------
// 4. EDITOR LINE NUMBERS & CURSOR SYNCHRONIZATION
// --------------------------------------------------------------------------
function updateEditorMetrics() {
    const text = codeEditor.value;
    const lines = text.split("\n");
    const totalLines = Math.max(1, lines.length);

    lineCountEl.textContent = totalLines;
    charCountEl.textContent = text.length;

    let gutterHTML = "";
    for (let i = 1; i <= totalLines; i++) {
        let cls = "line-num";
        if (currentErrorLines.has(i)) cls += " error-line";
        if (activeJumpLine === i) cls += " active-jump";
        gutterHTML += `<div class="${cls}" id="gutter-line-${i}">${i}</div>`;
    }
    lineNumbersEl.innerHTML = gutterHTML;

    // Rebuilding the gutter can reset its scroll position; re-sync it.
    lineNumbersEl.scrollTop = codeEditor.scrollTop;
}

function updateCursorPosition() {
    const pos = codeEditor.selectionStart || 0;
    const textUpToCursor = codeEditor.value.substring(0, pos);
    const lines = textUpToCursor.split("\n");
    const ln = lines.length;
    const col = lines[lines.length - 1].length + 1;
    cursorPosEl.textContent = `LN ${ln}, COL ${col}`;
}

// Replace the editor content and reset all per-run state (used by every "load" action)
function loadIntoEditor(text) {
    codeEditor.value = text;
    currentErrorLines.clear();
    activeJumpLine = null;
    highlightedLinePill.classList.add("hidden");
    codeEditor.scrollTop = 0;
    codeEditor.scrollLeft = 0;
    updateEditorMetrics();
    updateCursorPosition();
}

// Keep line numbers scroll synced with textarea scroll
codeEditor.addEventListener("scroll", () => {
    lineNumbersEl.scrollTop = codeEditor.scrollTop;
});

codeEditor.addEventListener("input", () => {
    activeJumpLine = null;
    currentErrorLines.clear(); // old error marks point at stale line numbers once the code changes
    highlightedLinePill.classList.add("hidden");
    updateEditorMetrics();
    updateCursorPosition();
});

codeEditor.addEventListener("click", updateCursorPosition);
codeEditor.addEventListener("keyup", updateCursorPosition);

// Support Tab key indentation inside textarea (keeps Ctrl+Z undo working)
codeEditor.addEventListener("keydown", (e) => {
    if (e.key === "Tab") {
        e.preventDefault();
        let inserted = false;
        try {
            inserted = document.execCommand("insertText", false, "    ");
        } catch (err) {
            inserted = false;
        }
        if (!inserted) {
            const start = codeEditor.selectionStart;
            const end = codeEditor.selectionEnd;
            codeEditor.value = codeEditor.value.substring(0, start) + "    " + codeEditor.value.substring(end);
            codeEditor.selectionStart = codeEditor.selectionEnd = start + 4;
            updateEditorMetrics();
            updateCursorPosition();
        }
    }
});

// --------------------------------------------------------------------------
// 5. JUMP TO LINE WHEN CLICKING A DIAGNOSTIC CARD
// --------------------------------------------------------------------------
function jumpToLine(lineNumber) {
    sfx.click();
    const lines = codeEditor.value.split("\n");
    const clampedLine = Math.max(1, Math.min(Number(lineNumber) || 1, lines.length));

    // Calculate character start/end offsets for that line
    let charStart = 0;
    for (let i = 0; i < clampedLine - 1; i++) {
        charStart += lines[i].length + 1;
    }
    const charEnd = charStart + lines[clampedLine - 1].length;

    activeJumpLine = clampedLine;
    highlightedLinePill.textContent = `JUMPED TO LINE: ${clampedLine}`;
    highlightedLinePill.classList.remove("hidden");
    updateEditorMetrics();

    codeEditor.focus();
    codeEditor.setSelectionRange(charStart, charEnd);

    // Scroll editor so the line sits a few rows from the top
    const lineHeight = 22;
    const targetScroll = Math.max(0, (clampedLine - 4) * lineHeight);
    codeEditor.scrollTop = targetScroll;
    lineNumbersEl.scrollTop = targetScroll;
    updateCursorPosition();
}

// --------------------------------------------------------------------------
// 6. TYPEWRITER STREAMING EFFECT FOR AI ROAST
// --------------------------------------------------------------------------
function runTypewriter(text) {
    if (typewriterTimer) clearInterval(typewriterTimer);
    roastOutput.textContent = "";
    let idx = 0;

    typewriterTimer = setInterval(() => {
        if (idx < text.length) {
            roastOutput.textContent += text.charAt(idx);
            idx++;
        } else {
            clearInterval(typewriterTimer);
            typewriterTimer = null;
        }
    }, 12);
}

// --------------------------------------------------------------------------
// 7. RENDER DIAGNOSTICS & HUD TELEMETRY
// --------------------------------------------------------------------------
function updateHealthGauge(score) {
    healthValueText.textContent = `${score}%`;
    healthBarFill.style.width = `${score}%`;

    if (score >= 85) {
        healthValueText.style.color = "var(--neon-green)";
        healthBarFill.style.background = "linear-gradient(90deg, var(--neon-cyan), var(--neon-green))";
        healthBarFill.style.boxShadow = "0 0 12px var(--neon-green)";
    } else if (score >= 50) {
        healthValueText.style.color = "var(--neon-amber)";
        healthBarFill.style.background = "linear-gradient(90deg, #FF6B00, var(--neon-amber))";
        healthBarFill.style.boxShadow = "0 0 12px var(--neon-amber)";
    } else {
        healthValueText.style.color = "var(--neon-crimson)";
        healthBarFill.style.background = "linear-gradient(90deg, #990033, var(--neon-crimson))";
        healthBarFill.style.boxShadow = "0 0 14px var(--neon-crimson)";
    }
}

function escapeHtml(str) {
    return String(str == null ? "" : str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function renderFullReport(result) {
    const {
        health_score = 100,
        issues = [],
        roast_text = "",
        persona = "Senior Dev",
        ai_mode = "LOCAL AI",
        ai_online = true,
        rank = "S-RANK",
        rank_title = "FLAWLESS",
        rank_color = "#00FF66",
        engine = ""
    } = result;

    // 1. Update Top HUD & AI Pill
    updateHealthGauge(health_score);
    if (engine) activeAnalyzerName.textContent = engine;

    if (ai_online) {
        aiStatusPill.className = "status-pill status-ai";
        aiStatusText.textContent = `LOCAL AI: ${ai_mode}`;
    } else {
        aiStatusPill.className = "status-pill status-offline";
        aiStatusText.textContent = "LOCAL AI: FALLBACK SYNTH";
    }

    // 2. Highlight Error Lines in Editor Gutter
    currentErrorLines = new Set(issues.map((i) => i.line));
    updateEditorMetrics();

    // 3. Animate Rank Badge Stamp
    rankTitle.textContent = rank_title;
    roastPersonaTag.textContent = `PERSONA: ${String(persona).toUpperCase()}`;
    aiModeBadge.textContent = ai_mode;

    rankBadge.textContent = rank;
    rankBadge.style.color = rank_color;
    rankBadge.style.borderColor = rank_color;
    rankBadge.style.boxShadow = `0 0 18px ${rank_color}44`;

    rankBadge.classList.remove("stamp-animate");
    void rankBadge.offsetWidth; // Force reflow to restart keyframe animation
    rankBadge.classList.add("stamp-animate");

    // 4. Screen Shake & Sound FX based on severity
    const hasCritical = issues.some((i) => i.severity === "CRITICAL" || i.severity === "ERROR");
    if (hasCritical) {
        sfx.criticalAlert();
        appShell.classList.remove("critical-alert");
        void appShell.offsetWidth;
        appShell.classList.add("critical-alert");
    } else {
        sfx.rankClean();
        appShell.classList.remove("critical-alert");
    }

    // 5. Stream the Roast Text
    runTypewriter(roast_text);

    // 6. Render Clickable Stage-1 Diagnostic Cards
    issueCountBadge.textContent = `${issues.length} ${issues.length === 1 ? "ISSUE" : "ISSUES"}`;
    if (issues.length === 0) {
        issuesList.innerHTML = `
            <div class="empty-issues-state" style="color: var(--neon-green);">
                &#10004; ZERO COMPILER VIOLATIONS! Code passed static truth verification with 100% integrity.
            </div>
        `;
        return;
    }

    issuesList.innerHTML = "";
    issues.forEach((issue) => {
        let sev = String(issue.severity || "WARNING").toUpperCase();
        if (!KNOWN_SEVERITIES.includes(sev)) sev = "WARNING";
        const card = document.createElement("div");
        card.className = `issue-card sev-${sev}`;
        card.innerHTML = `
            <div class="issue-card-top">
                <span class="issue-sev-tag sev-tag-${sev}">${sev} // ${escapeHtml(issue.code || "DIAG")}</span>
                <span class="issue-line-badge">LINE ${escapeHtml(issue.line)} &#8599;</span>
            </div>
            <div class="issue-msg">${escapeHtml(issue.message)}</div>
            <div class="issue-fix"><strong>FIX:</strong> ${escapeHtml(issue.fix)}</div>
        `;
        card.addEventListener("click", () => jumpToLine(issue.line));
        issuesList.appendChild(card);
    });

    // Always show the first diagnostic from the top
    const scrollBody = document.querySelector(".diagnostics-scroll-body");
    if (scrollBody) scrollBody.scrollTop = 0;
}

// --------------------------------------------------------------------------
// 8. CONTROL DECK EVENT LISTENERS & BACKEND BRIDGE
// --------------------------------------------------------------------------
function isPristineEditor() {
    const text = codeEditor.value;
    if (!text.trim()) return true;
    return Object.values(BROKEN_SAMPLES).includes(text) || Object.values(CLEAN_SAMPLES).includes(text);
}

langButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
        sfx.click();
        langButtons.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");

        currentLang = btn.dataset.lang;
        const meta = LANGUAGE_META[currentLang] || LANGUAGE_META.python;
        activeFilePill.textContent = meta.file;
        activeAnalyzerName.textContent = meta.analyzer;

        // Only swap in a sample if the editor is empty or still holds an untouched sample,
        // so switching language never destroys the user's own code.
        if (isPristineEditor()) {
            loadIntoEditor(BROKEN_SAMPLES[currentLang] || "");
        }
    });
});

intensitySlider.addEventListener("input", () => {
    sfx.click();
    const lvl = parseInt(intensitySlider.value, 10);
    intensityBadge.textContent = INTENSITY_LABELS[lvl] || INTENSITY_LABELS[4];
});

loadSampleBtn.addEventListener("click", () => {
    sfx.click();
    loadIntoEditor(BROKEN_SAMPLES[currentLang] || "");
});

loadCleanBtn.addEventListener("click", () => {
    sfx.click();
    loadIntoEditor(CLEAN_SAMPLES[currentLang] || "");
});

clearEditorBtn.addEventListener("click", () => {
    sfx.click();
    loadIntoEditor("");
});

audioToggleBtn.addEventListener("click", () => {
    sfx.enabled = !sfx.enabled;
    audioToggleBtn.innerHTML = sfx.enabled ? "&#128266; SFX: ON" : "&#128263; SFX: MUTED";
    if (sfx.enabled) sfx.click();
});

function bridgeAvailable() {
    return !!(window.pywebview && window.pywebview.api && typeof window.pywebview.api.roast_code === "function");
}

// Trigger the Two-Stage Roast Engine via PyWebView Bridge
roastBtn.addEventListener("click", async () => {
    sfx.scanStart();
    const code = codeEditor.value;
    const intensity = parseInt(intensitySlider.value, 10);

    roastBtn.disabled = true;
    roastBtnText.innerHTML = "&#9889; ANALYZING &amp; ROASTING...";
    roastOutput.textContent = ">> Stage 1: Running static compiler diagnostics...\n>> Stage 2: Summoning Local LLM Roaster...";

    try {
        if (bridgeAvailable()) {
            const response = await window.pywebview.api.roast_code(code, currentLang, intensity);
            renderFullReport(response);
        } else {
            roastOutput.textContent = "Bridge not ready yet. Wait a second and try again. If this keeps happening, launch the app with 'python main.py' (not by opening index.html).";
        }
    } catch (err) {
        roastOutput.textContent = `Execution Error: ${err}`;
    } finally {
        roastBtn.disabled = false;
        roastBtnText.innerHTML = "&#128293; ROAST MY CODE";
    }
});

// Ask the backend whether Ollama is online (runs once, as soon as the bridge exists)
async function probeAiStatus() {
    if (statusProbed || !bridgeAvailable()) return;
    statusProbed = true;
    try {
        const status = await window.pywebview.api.get_system_status();
        if (status && status.online) {
            aiStatusPill.className = "status-pill status-ai";
            aiStatusText.textContent = `LOCAL AI: ${String(status.model).toUpperCase()}`;
        } else {
            aiStatusPill.className = "status-pill status-offline";
            aiStatusText.textContent = "LOCAL AI: FALLBACK READY";
        }
    } catch (e) {
        aiStatusText.textContent = "LOCAL AI: STANDBY";
    }
}

function initSystemStatus() {
    loadIntoEditor(BROKEN_SAMPLES.python);

    // pywebview fires this event when window.pywebview.api is ready
    window.addEventListener("pywebviewready", probeAiStatus);
    // ...but it may already be ready, so also check right away and keep a short retry as a safety net
    probeAiStatus();
    let tries = 0;
    const retry = setInterval(() => {
        tries++;
        probeAiStatus();
        if (statusProbed || tries > 40) clearInterval(retry);
    }, 250);
}

window.addEventListener("DOMContentLoaded", initSystemStatus);