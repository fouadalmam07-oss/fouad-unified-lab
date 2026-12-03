html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Tech Lab — C++, Python, SQL & Oracle, Network, AI</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 16px;
      font-family: system-ui, -apple-system, sans-serif;
      background: #0f172a;
      color: #e2e8f0;
    }
    .wrap {
      max-width: 960px;
      margin: 0 auto;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .panel {
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 12px;
      padding: 16px;
    }
    h1 {
      margin: 0 0 6px;
      color: #38bdf8;
      font-size: 20px;
    }
    .sub {
      margin: 0 0 14px;
      color: #94a3b8;
      font-size: 13px;
    }
    .tabs {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 14px;
    }
    .tab-btn {
      background: #0b1120;
      color: #cbd5e1;
      border: 1px solid #475569;
      border-radius: 8px;
      padding: 8px 14px;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
    }
    .tab-btn.active {
      background: #0284c7;
      border-color: #38bdf8;
      color: #ffffff;
    }
    label {
      display: block;
      margin: 10px 0 6px;
      color: #7dd3fc;
      font-size: 13px;
      font-weight: 600;
    }
    textarea {
      width: 100%;
      background: #0b1120;
      color: #f8fafc;
      border: 1px solid #475569;
      border-radius: 8px;
      padding: 12px;
      font-size: 13px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      min-height: 175px;
      resize: vertical;
      line-height: 1.55;
    }
    .stdin-box {
      min-height: 90px;
    }
    .actions {
      display: flex;
      gap: 10px;
      margin-top: 12px;
      flex-wrap: wrap;
    }
    .btn-run {
      background: #22c55e;
      color: #052e16;
      border: none;
      border-radius: 8px;
      padding: 10px 16px;
      font-weight: 700;
      cursor: pointer;
    }
    .btn-clear {
      background: #334155;
      color: #f8fafc;
      border: none;
      border-radius: 8px;
      padding: 10px 16px;
      font-weight: 600;
      cursor: pointer;
    }
    .black-screen {
      background: #05070a;
      color: #e5e7eb;
      border: 1px solid #1f2937;
      border-radius: 10px;
      padding: 16px;
      min-height: 250px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 13px;
      line-height: 1.7;
      white-space: pre-wrap;
      word-break: break-word;
      overflow-y: auto;
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="panel">
      <h1>Programming, Database, Network &amp; AI Lab</h1>
      <p class="sub">Select a track, enter Stdin line by line, and display ordered output on the black terminal screen.</p>

      <div class="tabs" id="tabs">
        <button type="button" class="tab-btn active" data-sec="cpp">C++</button>
        <button type="button" class="tab-btn" data-sec="python">Python</button>
        <button type="button" class="tab-btn" data-sec="sql_oracle">SQL &amp; Oracle</button>
        <button type="button" class="tab-btn" data-sec="network">Network</button>
        <button type="button" class="tab-btn" data-sec="ai">AI</button>
      </div>

      <label for="codeBox">Source Code (<span id="secLabel">C++</span>):</label>
      <textarea id="codeBox"></textarea>

      <label for="stdinBox">Program Input (Stdin — one value per line):</label>
      <textarea id="stdinBox" class="stdin-box" placeholder="Example:&#10;Fuad&#10;Abdul Hammed&#10;Almam&#10;780129879"></textarea>

      <div class="actions">
        <button type="button" class="btn-run" onclick="runOrdered()">Run &amp; Order Output</button>
        <button type="button" class="btn-clear" onclick="clearOutput()">Clear Screen</button>
      </div>
    </div>

    <div class="panel">
      <label style="margin-top:0;">Black Output Screen (Ordered Line by Line):</label>
      <div id="outputScreen" class="black-screen">Ready. Select a track and click "Run &amp; Order Output".</div>
    </div>
  </div>

  <script>
    const SECTIONS = {
      cpp: {
        title: "C++",
        code: `#include <iostream>
#include <string>
using namespace std;

int main() {
    string fullName;
    getline(cin, fullName);
    cout << "Hello, " << fullName << "\\n";
    return 0;
}`
      },
      python: {
        title: "Python",
        code: `modules = ["C++", "Python", "SQL & Oracle", "Network", "AI"]
for idx, item in enumerate(modules, 1):
    print(f"{idx}. {item}")`
      },
      sql_oracle: {
        title: "SQL & Oracle",
        code: `SELECT department_id, COUNT(*) AS student_count
FROM students
GROUP BY department_id
ORDER BY department_id;`
      },
      network: {
        title: "Network",
        code: `ping -c 4 8.8.8.8
ip addr show`
      },
      ai: {
        title: "AI",
        code: `features = [0.8, 0.2, 0.9]
weights = [0.5, 0.4, 0.7]
score = sum(f * w for f, w in zip(features, weights))
print("Score:", round(score, 3))`
      }
    };

    let currentSec = "cpp";
    const codeBox = document.getElementById("codeBox");
    const stdinBox = document.getElementById("stdinBox");
    const secLabel = document.getElementById("secLabel");
    const outputScreen = document.getElementById("outputScreen");

    function loadSection(key) {
      currentSec = key;
      secLabel.textContent = SECTIONS[key].title;
      codeBox.value = SECTIONS[key].code;
      document.querySelectorAll(".tab-btn").forEach(btn => {
        btn.classList.toggle("active", btn.dataset.sec === key);
      });
    }

    document.getElementById("tabs").addEventListener("click", (e) => {
      const btn = e.target.closest(".tab-btn");
      if (btn) loadSection(btn.dataset.sec);
    });

    function runOrdered() {
      const inputs = stdinBox.value
        .split(/\\r?\\n/)
        .map(line => line.trim())
        .filter(Boolean);

      const codeLines = codeBox.value.split(/\\r?\\n/);

      const lines = [
        `=== Track: ${SECTIONS[currentSec].title} ===`,
        `Total Code Lines: ${codeLines.length}`,
        "--- Ordered Stdin Lines ---",
        ...(inputs.length ? inputs.map((v, idx) => `${idx + 1}) ${v}`) : ["(No stdin lines provided)"]),
        "--- Code Lines (In Order) ---",
        ...codeLines.map((line, idx) => `${String(idx + 1).padStart(2, "0")} | ${line}`)
      ];

      outputScreen.textContent = lines.join("\\n");
    }

    function clearOutput() {
      outputScreen.textContent = "";
    }

    loadSection("cpp");
  </script>
</body>
</html>
"""
with open("/data/data/com.termux/files/home/uni-stack/index.html", "w", encoding="utf-8") as f:
    f.write(html)
print("WROTE index.html SUCCESSFULLY")
