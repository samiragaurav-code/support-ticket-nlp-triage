"""
Generates Complete_AI_Driven_NLP_Project_Manual.docx in the project root: a
from-scratch, AI-assisted build manual for a novice using an LLM terminal
assistant (such as Claude Code) to construct the entire Enterprise Customer
Support Ticket NLP Triage Engine end to end.

Run directly:
    python docs/generate_manual.py
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = PROJECT_ROOT / "Complete_AI_Driven_NLP_Project_Manual.docx"

NAVY = RGBColor(0x1B, 0x2A, 0x4A)
ACCENT = RGBColor(0xC0, 0x50, 0x2E)
GRAY = RGBColor(0x55, 0x55, 0x55)


# --------------------------------------------------------------------------- #
# Formatting helpers
# --------------------------------------------------------------------------- #

def set_cell_background(cell, color_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.makeelement(qn("w:shd"), {qn("w:val"): "clear", qn("w:color"): "auto", qn("w:fill"): color_hex})
    tc_pr.append(shd)


def add_heading(doc: Document, text: str, level: int = 1):
    heading = doc.add_heading(text, level=level)
    for run in heading.runs:
        run.font.color.rgb = NAVY
    return heading


def add_body(doc: Document, text: str, bold: bool = False, italic: bool = False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(11)
    return p


def add_bullets(doc: Document, items: list[str]):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(item)


def add_numbered(doc: Document, items: list[str]):
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.add_run(item)


def add_code_block(doc: Document, code: str):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.3)
    for i, line in enumerate(code.strip("\n").split("\n")):
        run = p.add_run(line if i == 0 else "\n" + line)
        run.font.name = "Consolas"
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
    p_pr = p._p.get_or_add_pPr()
    shd = p_pr.makeelement(qn("w:shd"), {qn("w:val"): "clear", qn("w:color"): "auto", qn("w:fill"): "F2F2F2"})
    p_pr.append(shd)
    return p


def add_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Grid Accent 1"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        for p in hdr_cells[i].paragraphs:
            for r in p.runs:
                r.bold = True
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        set_cell_background(hdr_cells[i], "1B2A4A")

    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = val

    if col_widths:
        for row in table.rows:
            for i, w in enumerate(col_widths):
                row.cells[i].width = Inches(w)

    return table


def add_prompt_box(doc: Document, label: str, prompt_text: str, expect: str):
    p = doc.add_paragraph()
    run = p.add_run(f"Prompt to give the AI assistant: {label}")
    run.bold = True
    run.font.color.rgb = ACCENT

    box = doc.add_paragraph()
    box.paragraph_format.left_indent = Inches(0.3)
    for i, line in enumerate(prompt_text.strip("\n").split("\n")):
        r = box.add_run(line if i == 0 else "\n" + line)
        r.font.name = "Consolas"
        r.font.size = Pt(9.5)
        r.italic = True
    box_pr = box._p.get_or_add_pPr()
    shd = box_pr.makeelement(qn("w:shd"), {qn("w:val"): "clear", qn("w:color"): "auto", qn("w:fill"): "EFEAE3"})
    box_pr.append(shd)

    expect_p = doc.add_paragraph()
    r = expect_p.add_run("What a correct response looks like: ")
    r.bold = True
    r.italic = True
    expect_p.add_run(expect).italic = True


def add_tool_profile(doc: Document, name: str, when: str, why: str, outputs: list[str]):
    add_heading(doc, name, level=2)
    p = doc.add_paragraph()
    r = p.add_run("When it enters the picture: ")
    r.bold = True
    p.add_run(when)

    p = doc.add_paragraph()
    r = p.add_run("Why it exists (the production value over a plain script): ")
    r.bold = True
    p.add_run(why)

    p = doc.add_paragraph()
    r = p.add_run("What its UI actually shows you:")
    r.bold = True
    add_bullets(doc, outputs)


def add_gotcha(doc: Document, title: str, symptom: str, cause: str, fix_prompt: str):
    p = doc.add_paragraph()
    r = p.add_run(f"Real-world gotcha: {title}")
    r.bold = True
    r.font.color.rgb = ACCENT

    p2 = doc.add_paragraph()
    r2 = p2.add_run("Symptom: ")
    r2.bold = True
    p2.add_run(symptom)

    p3 = doc.add_paragraph()
    r3 = p3.add_run("Root cause: ")
    r3.bold = True
    p3.add_run(cause)

    p4 = doc.add_paragraph()
    r4 = p4.add_run("What to paste into the AI assistant: ")
    r4.bold = True
    add_code_block(doc, fix_prompt)


def add_page_break(doc: Document):
    doc.add_page_break()


# --------------------------------------------------------------------------- #
# Title page
# --------------------------------------------------------------------------- #

def add_title_page(doc: Document) -> None:
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("Complete AI-Driven NLP Project Manual")
    run.bold = True
    run.font.size = Pt(28)
    run.font.color.rgb = NAVY

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run2 = subtitle.add_run(
        "Building the Enterprise Customer Support Ticket NLP Triage Engine "
        "From Scratch With an AI Terminal Assistant"
    )
    run2.font.size = Pt(14)
    run2.font.color.rgb = GRAY
    run2.italic = True

    doc.add_paragraph()
    tagline = doc.add_paragraph()
    tagline.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r3 = tagline.add_run(
        "A milestone-driven, self-paced implementation guide: directory structure "
        "mastery, environmental linkage verification, and precise prompt engineering."
    )
    r3.font.size = Pt(11)
    r3.font.color.rgb = ACCENT

    add_page_break(doc)


# --------------------------------------------------------------------------- #
# SECTION 1 -- Participant Pre-flight Setup Guide
# --------------------------------------------------------------------------- #

def add_section_1(doc: Document) -> None:
    add_heading(doc, "Section 1: Participant Pre-Flight Setup Guide", level=1)
    add_body(doc,
        "Before an AI assistant can build anything on your machine, four tools must "
        "be present and verifiable from a terminal. This section is deliberately "
        "manual: understanding what each tool does and confirming it works yourself "
        "is what lets you tell, later, whether the AI assistant's suggestions are "
        "actually succeeding or silently failing against a missing dependency."
    )

    add_heading(doc, "1.1 Python", level=2)
    add_body(doc, "Install Python 3.12 or newer.")
    add_bullets(doc, [
        "Windows: download the installer from the official Python distribution and, "
        "during setup, check \"Add python.exe to PATH\" before installing.",
        "macOS: install via the official installer package, or via a package manager "
        "such as Homebrew.",
        "Linux: install via your distribution's package manager (most modern "
        "distributions ship Python 3.12+ directly).",
    ])
    add_body(doc, "Verify the install by opening a fresh terminal and running:")
    add_code_block(doc, "python --version\npip --version")
    add_body(doc,
        "Both commands must print a version number with no \"command not found\" "
        "error. If they fail, this is the very first thing to paste into your AI "
        "assistant -- terminal errors are meant to be pasted back verbatim, not "
        "paraphrased."
    )

    add_heading(doc, "1.2 Docker Desktop", level=2)
    add_body(doc,
        "Docker Desktop provides the containerized, open-source runtime this project "
        "depends on -- PostgreSQL, MLflow, Apache Airflow, Prometheus, Grafana, and "
        "Evidently AI all run as isolated containers rather than services installed "
        "directly on your machine."
    )
    add_bullets(doc, [
        "Install Docker Desktop for your operating system from the official source.",
        "Launch Docker Desktop and wait for its status indicator to show the engine "
        "as running before issuing any docker command.",
        "On Windows, Docker Desktop requires WSL2 (Windows Subsystem for Linux) -- "
        "the installer will prompt you to enable it if it is missing.",
    ])
    add_body(doc, "Verify with:")
    add_code_block(doc, "docker version\ndocker compose version")
    add_body(doc,
        "Both must return client and server version blocks. If the server block is "
        "missing or the command hangs, Docker Desktop's engine has not finished "
        "starting -- give it a moment and retry before assuming something is broken."
    )

    add_heading(doc, "1.3 Git CLI", level=2)
    add_body(doc,
        "Git is used for version control of the project you and the AI assistant "
        "build together, and many packaging tools (MLflow among them) probe for a "
        "git executable on PATH even in projects that don't use source control yet."
    )
    add_code_block(doc, "git --version")
    add_body(doc,
        "If this prints a version, Git is correctly on PATH. If your project "
        "directory is not yet a git repository and you want one, ask your AI "
        "assistant to initialize it -- do not do this silently yourself if you are "
        "unsure whether the participant wants version control enabled."
    )

    add_heading(doc, "1.4 The Claude Code Terminal Engine", level=2)
    add_body(doc,
        "Claude Code (or an equivalent AI terminal assistant) is the engine that "
        "turns the prompts in Section 6 into real files, real commands, and real "
        "running containers. Install it following its official distribution "
        "instructions, then launch it from inside your project's working directory "
        "-- not from your home directory or Desktop -- so every file it creates "
        "lands in the right place from the very first prompt."
    )
    add_body(doc,
        "Confirm it is working by asking it a trivial question first (e.g. \"list the "
        "files in this directory\") before asking it to scaffold anything. This "
        "single check catches path, permission, or authentication problems before "
        "they compound into a half-built project."
    )

    add_heading(doc, "1.5 Pre-Flight Checklist", level=2)
    add_table(doc,
        headers=["Tool", "Verification Command", "Expected Result"],
        rows=[
            ["Python 3.12+", "python --version", "Python 3.12.x or higher"],
            ["pip", "pip --version", "pip version tied to the Python above"],
            ["Docker Desktop", "docker version", "Client AND Server blocks both print"],
            ["Docker Compose", "docker compose version", "Docker Compose version x.y.z"],
            ["Git CLI", "git --version", "git version x.y.z"],
            ["AI terminal assistant", "(ask it to list the current directory)", "Correct file listing returned"],
        ],
        col_widths=[1.8, 2.4, 2.6],
    )
    add_page_break(doc)


# --------------------------------------------------------------------------- #
# SECTION 2 -- Business & Mathematical Problem Statement
# --------------------------------------------------------------------------- #

def add_section_2(doc: Document) -> None:
    add_heading(doc, "Section 2: The Business & Mathematical Problem Statement", level=1)

    add_heading(doc, "2.1 Why Legacy Manual Ticket Sorting Fails at Scale", level=2)
    add_body(doc,
        "Every enterprise support desk starts the same way: a human reads each "
        "incoming ticket and routes it to the right queue. This works when volume is "
        "low. It breaks down predictably as volume grows, for reasons that are "
        "structural, not incidental:"
    )
    add_bullets(doc, [
        "Throughput is bounded by headcount, not demand -- a spike in tickets "
        "(a billing incident, a security scare, a product outage) cannot be absorbed "
        "without proportionally more staff, and staff cannot be added instantaneously.",
        "Human triage is inconsistent -- two different staff members reading the same "
        "ticket will not always agree on its category, and the same staff member's "
        "judgment drifts across a long queue as fatigue sets in.",
        "Manual sorting has no early-warning capability -- a human works one ticket "
        "at a time and cannot surface \"we are suddenly getting ten times the normal "
        "rate of fraud complaints\" the way an aggregated, automated classifier can.",
        "Cost scales linearly (or worse) with ticket volume, while revenue from the "
        "underlying product does not necessarily scale at the same rate -- support "
        "cost-per-ticket becomes a growing drag on unit economics.",
    ])

    add_heading(doc, "2.2 The Business Impact of High Support-Queue Latency", level=2)
    add_body(doc,
        "Latency in this context means the time a ticket sits unrouted or misrouted "
        "before reaching the correct specialist queue. This is not a cosmetic delay -- "
        "it compounds into measurable business damage:"
    )
    add_bullets(doc, [
        "Customer churn: customers experiencing unresolved billing or account "
        "issues are measurably more likely to cancel, and the probability of churn "
        "rises the longer a ticket sits unrouted.",
        "SLA and contractual penalties: enterprise support contracts frequently "
        "carry financial penalties for missed response-time commitments -- a "
        "misrouted ticket that bounces between queues directly consumes that budget.",
        "Brand and word-of-mouth damage: public complaints about slow support "
        "escalate faster and travel further than private ones, especially when the "
        "underlying issue was a fraud or billing concern.",
        "Support agent burnout and attrition: a triage backlog forces agents to "
        "context-switch across unrelated ticket types instead of working within a "
        "specialty, degrading both morale and resolution quality.",
    ])

    add_heading(doc, "2.3 The Financial Risk of Missed Fraud Alert Escalations", level=2)
    add_body(doc,
        "Fraud Alert tickets deserve separate treatment from every other category in "
        "this system because the cost of an error is asymmetric. Consider the two "
        "possible mistakes a triage system can make on a genuine fraud ticket:"
    )
    add_bullets(doc, [
        "False negative (a real fraud ticket routed to General Feedback or left in a "
        "low-priority queue): the customer's exposure window widens, chargeback and "
        "reversal costs accumulate, regulatory reporting obligations may be missed, "
        "and the platform's fraud-detection reputation suffers -- all compounding the "
        "longer the ticket goes unescalated.",
        "False positive (a non-fraud ticket briefly routed to the fraud queue): the "
        "cost is a few minutes of an analyst's attention, then a quick reclassification.",
    ])
    add_body(doc,
        "Because these two error costs are wildly unequal, a production triage model "
        "cannot be evaluated on raw accuracy alone -- it must be evaluated (and, where "
        "needed, tuned) on recall specifically within the Fraud Alert class, since "
        "missing a true fraud ticket is categorically more expensive than an extra "
        "false alarm. This asymmetry is exactly why `training/src/train.py` in this "
        "project reports macro-averaged precision and recall per category rather than "
        "a single blended accuracy number -- a model that is 98% accurate overall but "
        "weak specifically on Fraud Alert recall is not production-ready no matter how "
        "good that headline number looks."
    )

    add_heading(doc, "2.4 The Mathematical Complexity: From Messy Text to a Trustworthy Probability Vector", level=2)
    add_body(doc,
        "The engineering challenge underneath this project is a mapping problem: turn "
        "an arbitrary, noisy string of natural-language text into a discrete probability "
        "distribution over a fixed set of categories, where the resulting confidence "
        "number can actually be trusted by an automated router. Several distinct "
        "mathematical difficulties stack on top of each other here:"
    )
    add_bullets(doc, [
        "High-dimensional, sparse feature space: once raw text is vectorized with "
        "TF-IDF (Term Frequency - Inverse Document Frequency), each ticket becomes a "
        "vector with tens of thousands of dimensions -- one per distinct word or "
        "word-pair (n-gram) seen anywhere in the training corpus -- almost all of "
        "which are zero for any single ticket. Classifiers must find a decision "
        "boundary in this sparse space that generalizes past the exact words seen "
        "in training.",
        "Noise as distributional shift: an HTML tag, a doubled letter from a typo, "
        "or a stray Spanish phrase is not just visual clutter -- each one changes the "
        "token frequency distribution the vectorizer sees. A model trained on clean "
        "text and evaluated on raw, uncleaned text is implicitly being evaluated on a "
        "different, shifted distribution than the one it learned, which is precisely "
        "why this project's cleaning pipeline (orchestration/pipeline/clean.py) must "
        "run identically at training time and at inference time -- any divergence "
        "between the two is a silent source of accuracy loss in production.",
        "Class imbalance: Fraud Alert tickets are, realistically, a small minority of "
        "total ticket volume compared to Billing Dispute or General Feedback. A naive "
        "classifier can achieve deceptively high overall accuracy by simply predicting "
        "the majority class more often -- which is exactly the failure mode Section "
        "2.3 warns against. This is why `training/src/train.py` uses class-balanced "
        "weighting in its logistic regression candidate.",
        "Calibration, not just ranking: for a human-facing dashboard, getting the "
        "category ranking right is enough. For an automated router that acts on a "
        "confidence threshold (e.g. \"only auto-close tickets above 90% confidence\"), "
        "the probability number itself must be meaningful -- a ticket scored at 90% "
        "confidence should, across many such tickets, actually be correct roughly 90% "
        "of the time. This is why the serving layer exposes the full softmax-style "
        "probability vector across every category (see `backend/app/schemas.py`), not "
        "just the single predicted label -- a downstream automation policy needs the "
        "whole distribution to make a sound decision.",
    ])
    add_page_break(doc)


# --------------------------------------------------------------------------- #
# SECTION 3 -- Milestone-Driven Curriculum Architecture
# --------------------------------------------------------------------------- #

def add_milestone(doc: Document, number: int, title: str, competency: str,
                   scaffold_prompt: str, verify_steps: list[str]):
    add_heading(doc, f"Milestone {number}: {title}", level=2)
    p = doc.add_paragraph()
    r = p.add_run("Core engineering competency: ")
    r.bold = True
    p.add_run(competency)

    p2 = doc.add_paragraph()
    r2 = p2.add_run("What to ask the AI assistant to scaffold:")
    r2.bold = True
    add_code_block(doc, scaffold_prompt)

    p3 = doc.add_paragraph()
    r3 = p3.add_run("How to verify this milestone is genuinely complete (not just \"the AI said so\"):")
    r3.bold = True
    add_numbered(doc, verify_steps)


def add_section_3(doc: Document) -> None:
    add_heading(doc, "Section 3: Milestone-Driven Curriculum Architecture", level=1)
    add_body(doc,
        "This project is not organized around a clock. It is organized around "
        "milestones: each one produces a concrete, independently testable artifact, "
        "and you move to the next milestone only once the current one is verified "
        "working -- at whatever pace suits you. An AI assistant can generate an "
        "entire milestone's code in moments, but verifying it actually works is a "
        "step only you can sign off on."
    )

    add_milestone(
        doc, 1, "Synthetic Data Generation", "Domain data modeling and production-noise simulation",
        "Create data/generate_tickets.py that generates several thousand rows of "
        "synthetic customer support tickets across categories including Fraud Alert, "
        "Billing Dispute, Account Lockout, and General Feedback. Each ticket's raw "
        "text must include realistic production noise: HTML tags, typos, boilerplate "
        "email signatures, and a growing proportion of mixed-language phrases over "
        "time. Write the output to a CSV under data/raw/.",
        [
            "Run the script and confirm it exits without error and reports a row count "
            "at or above your target.",
            "Open the generated CSV and manually read five or six rows -- do they read "
            "like something a real, slightly careless customer would type?",
            "Check the category distribution the script prints -- no category should "
            "have zero rows, and Fraud Alert being the rarest category is expected and "
            "realistic, not a bug.",
        ],
    )

    add_milestone(
        doc, 2, "Cleaning & Tokenizing Pipeline", "Text normalization and lineage-preserving data engineering",
        "Create orchestration/pipeline/clean.py that strips HTML tags and entities, "
        "removes boilerplate signatures and quoted-reply chains, normalizes a small "
        "set of common typed-in-a-hurry typos, and tokenizes the remaining text into "
        "lowercase alphabetic tokens. For every ticket, also compute and keep lineage "
        "columns recording whether HTML or boilerplate was present, so nothing about "
        "the original noisiness is silently discarded.",
        [
            "Feed the cleaner a hand-written string containing an HTML tag and a "
            "known typo, and confirm the tag and typo are both gone from the output.",
            "Confirm the lineage columns (e.g. had_html, had_boilerplate) are True "
            "exactly on the rows where you expect them to be True.",
            "Run the full raw dataset through the cleaner and read the printed summary "
            "-- do the counts of HTML/boilerplate tickets roughly match what you'd "
            "expect from how the data was generated in Milestone 1?",
        ],
    )

    add_milestone(
        doc, 3, "Data Contract Validation", "Blocking data-quality gates vs. deep data-governance review",
        "Create orchestration/pipeline/validate.py as a fast, dependency-light gate "
        "that checks the cleaned dataset for required columns, no unexpected nulls, "
        "categories matching the expected set, a minimum cleaned-text length, and no "
        "duplicate ticket IDs. Separately, create orchestration/pipeline/ge_validation.py "
        "using Great Expectations to build a persistent expectation suite and render "
        "human-readable Data Docs from the same dataset.",
        [
            "Deliberately corrupt a copy of the cleaned dataset (e.g. inject a category "
            "not in the expected set) and confirm validate.py reports a FAIL on exactly "
            "that check, not a false PASS.",
            "Run ge_validation.py against the real cleaned dataset and confirm every "
            "expectation reports PASS.",
            "Open the Great Expectations Data Docs HTML output in a browser and confirm "
            "it renders a readable summary, not a stack trace.",
        ],
    )

    add_milestone(
        doc, 4, "Feature Engineering, Training & MLflow Registration", "Reproducible experimentation and model lifecycle management",
        "Create training/src/features.py with a shared TF-IDF vectorizer configuration "
        "and a stratified train/test split, then training/src/train.py that trains at "
        "least two candidate classifiers on the same features, logs parameters and "
        "metrics for each to MLflow, and promotes whichever candidate has the better "
        "macro F1 score to a 'champion' alias in the MLflow Model Registry.",
        [
            "Run the training script twice in a row and confirm both runs appear as "
            "separate entries in the MLflow UI's experiment view, with metrics you can "
            "compare side by side.",
            "Check the MLflow Model Registry tab and confirm the champion alias points "
            "at the run with the better macro F1 score, not simply the most recent run.",
            "Read the per-category precision/recall the script prints -- specifically "
            "check the Fraud Alert row, per the recall-over-raw-accuracy argument in "
            "Section 2.3.",
        ],
    )

    add_milestone(
        doc, 5, "FastAPI Serving Layer With Strict Validation", "Production API contracts and train/serve consistency",
        "Create backend/app/schemas.py with strict Pydantic request/response models "
        "(reject unknown fields, reject blank or oversized text), backend/app/model_registry.py "
        "to load the MLflow champion model with an in-process cache, and backend/app/main.py "
        "exposing /classify, /health, /metrics, and /admin/reload. The /classify endpoint "
        "must run inbound raw text through the exact same cleaning function used in "
        "Milestone 2 before handing it to the model.",
        [
            "Send a request with an unexpected extra field and confirm the API rejects "
            "it with a 422 validation error rather than silently ignoring the field.",
            "Send a request with deliberately messy raw text (HTML, typos) and confirm "
            "the response's cleaned-text field shows genuinely cleaned output.",
            "Hit /health before and after training a model, and confirm model_loaded "
            "flips from false to true once a champion model exists.",
        ],
    )

    add_milestone(
        doc, 6, "Streamlit Analyst Console", "Human-in-the-loop model interfaces",
        "Create frontend/streamlit_app.py with a large raw-text input box, a classify "
        "button, and a live results view showing the predicted category, a confidence "
        "percentage, and a probability bar chart across every category, plus a way to "
        "inspect what the cleaning pipeline actually did to the pasted text.",
        [
            "Paste a ticket you know should be Fraud Alert and confirm the UI both "
            "predicts it correctly and shows a high confidence bar for that category.",
            "Paste an empty or whitespace-only ticket and confirm the UI shows a clear "
            "warning instead of crashing or calling the API with garbage.",
            "Expand the cleaned-text panel and confirm what you see matches what "
            "Milestone 2's cleaner would produce for that input.",
        ],
    )

    add_milestone(
        doc, 7, "Containerization & Docker Compose Networking", "Multi-service local orchestration",
        "Write a Dockerfile per service (backend, frontend, MLflow, Evidently, "
        "Airflow) and a docker-compose.yml that networks them together with "
        "PostgreSQL as the shared metadata store, using Docker's internal service "
        "names (not localhost) for all container-to-container URLs.",
        [
            "Run docker compose up --build and confirm every service reaches a "
            "Running (and, where defined, Healthy) state.",
            "From your host machine's browser, reach each service's mapped port and "
            "confirm each UI actually loads.",
            "Deliberately stop the backend container and confirm the frontend shows a "
            "connection error rather than crashing outright -- production services "
            "must degrade visibly, not silently.",
        ],
    )

    add_milestone(
        doc, 8, "Observability & Orchestration", "Continuous monitoring and automated retraining cycles",
        "Wire Prometheus to scrape the backend's /metrics endpoint, provision a "
        "Grafana dashboard against that Prometheus data source, write an Evidently "
        "drift report comparing early vs. recent cleaned tickets on token count and "
        "non-ASCII character ratio, and author an Airflow DAG chaining the pipeline, "
        "training, and drift-report scripts together.",
        [
            "Query Prometheus for the 'up' metric on your backend's job name and "
            "confirm it reports 1, not 0 or missing entirely.",
            "Open Grafana and confirm the provisioned dashboard renders real request "
            "and latency data after sending a few classification requests.",
            "Open the Airflow UI, confirm the DAG is listed, and trigger it manually "
            "at least once to confirm every task in the chain succeeds in order.",
        ],
    )

    add_page_break(doc)


# --------------------------------------------------------------------------- #
# SECTION 4 -- Open-Source Architecture Justification
# --------------------------------------------------------------------------- #

def add_section_4(doc: Document) -> None:
    add_heading(doc, "Section 4: Open-Source Architecture Justification", level=1)
    add_body(doc,
        "Every component in this stack -- scikit-learn, MLflow, FastAPI, Streamlit, "
        "Evidently AI, Great Expectations, PostgreSQL, Apache Airflow, Prometheus, and "
        "Grafana -- is open source and runs entirely on infrastructure you control. "
        "This is a deliberate architectural choice, not a cost-cutting shortcut, and "
        "the reasoning generalizes past this one project:"
    )
    add_bullets(doc, [
        "Cost structure: a third-party text-classification API typically bills per "
        "request or per character processed. At enterprise ticket volume, that "
        "per-call cost compounds into a large, permanent, usage-scaling line item. "
        "An open-source model, once trained, costs only the compute to run inference "
        "-- a cost you already control and can optimize.",
        "Data residency and privacy: support tickets routinely contain customer PII, "
        "account numbers, and descriptions of security incidents. Routing every "
        "ticket through a third-party API means that sensitive data leaves your "
        "infrastructure on every single request. An open-source, self-hosted model "
        "never sends ticket text anywhere outside your own network.",
        "Full model transparency: with scikit-learn's TF-IDF and linear/probabilistic "
        "classifiers, you can inspect exactly which words drove a given prediction. "
        "A third-party black-box API gives you a label and a confidence number with "
        "no way to audit why it produced them -- a serious liability when a wrong "
        "classification (especially a missed Fraud Alert) needs to be explained to "
        "a compliance reviewer.",
        "No rate limits or vendor throttling: a self-hosted model's throughput is "
        "bounded only by your own compute, not by a third party's pricing tier or "
        "rate-limit policy -- a genuine concern during exactly the kind of ticket-volume "
        "spike described in Section 2.1.",
        "Reproducibility and version pinning: every library in requirements.txt is "
        "pinned to a version you choose. A third-party API can silently change its "
        "underlying model at any time, changing your classification behavior without "
        "warning and without a changelog you control.",
        "No vendor lock-in: this project's model, pipeline, and serving code can be "
        "retrained, forked, or migrated to different infrastructure at will. A "
        "workflow built around a proprietary API is, by construction, tied to that "
        "vendor's continued existence, pricing, and terms of service.",
        "Domain-specific fine-tuning: a generic third-party text classifier has never "
        "seen your specific ticket taxonomy (Fraud Alert vs. Billing Dispute is a "
        "distinction your business defines, not a universal category a general-purpose "
        "API was trained to recognize). An open-source pipeline you own can be "
        "retrained the moment your taxonomy changes.",
    ])
    add_page_break(doc)


# --------------------------------------------------------------------------- #
# SECTION 5 -- Core MLOps Tooling Lifecycle
# --------------------------------------------------------------------------- #

def add_section_5(doc: Document) -> None:
    add_heading(doc, "Section 5: Core MLOps Tooling Lifecycle", level=1)
    add_body(doc,
        "Six tools carry distinct, non-overlapping responsibilities in this project. "
        "Understanding exactly when each one activates, why it exists rather than a "
        "simpler alternative, and what its interface actually displays is what lets "
        "you diagnose problems by reasoning about the architecture instead of guessing."
    )

    add_tool_profile(
        doc, "Apache Airflow",
        when=("a full retrain-and-monitor cycle needs to run as a single, dependency-ordered "
              "unit -- ingest, clean, validate, train, register, and check for drift, in that "
              "exact order, with each step gated on the previous one's success."),
        why=("running these steps by hand invites a step being skipped or run out of order. "
             "Airflow enforces the dependency graph, retries failed tasks automatically, and "
             "keeps a durable history of every run so a failure can be diagnosed after the fact "
             "instead of only in a terminal that has since been closed."),
        outputs=[
            "A DAG graph view showing every task (ingest_clean_validate, train_and_register, "
            "generate_drift_report, reload_backend_models) and the dependency arrows between them.",
            "Per-task, per-run logs -- exactly the stdout/stderr you'd see running the "
            "script by hand, but preserved and browsable after the fact.",
            "A run history showing which past runs succeeded, failed, or are still in "
            "progress, at a glance.",
        ],
    )

    add_tool_profile(
        doc, "MLflow",
        when=("every single time training/src/train.py executes -- whether run by hand at "
              "a terminal, inside a container, or as an Airflow task."),
        why=("without it, comparing two candidate models means manually copying metrics "
             "into a spreadsheet, and \"which model is currently live\" becomes a matter of "
             "memory rather than a queryable fact. MLflow's Model Registry turns \"promote "
             "this model to production\" into a single, auditable alias assignment."),
        outputs=[
            "An experiment view listing every run with its logged parameters and metrics "
            "(accuracy, macro F1, precision/recall) side by side for direct comparison.",
            "A Model Registry tab showing every registered model version and which "
            "version currently holds the 'champion' alias.",
            "An artifact browser letting you download the exact serialized model object "
            "produced by any past run.",
        ],
    )

    add_tool_profile(
        doc, "PostgreSQL",
        when=("continuously, in the background -- both MLflow and Airflow write their "
              "run/task metadata to it on every operation."),
        why=("MLflow and Airflow both default to lightweight local file-based storage for "
             "quick experimentation, but that storage is fragile under concurrent access and "
             "does not survive a container being recreated. A real relational database gives "
             "both tools durable, concurrent-safe metadata storage -- exactly what's needed "
             "the moment more than one process (a training job and a dashboard, say) touches "
             "the same tracking data at once."),
        outputs=[
            "No end-user interface of its own in this project -- its value shows up "
            "indirectly, as MLflow and Airflow both continuing to serve correct history "
            "even after their containers restart.",
        ],
    )

    add_tool_profile(
        doc, "FastAPI",
        when=("a client (the Streamlit console, an automated queue router, or a test script) "
              "needs a real-time classification for one ticket."),
        why=("a plain Python script can classify a ticket, but it can't be called over a "
             "network, can't validate its own inputs, and can't be observed. FastAPI adds a "
             "strict request/response contract (Section 3, Milestone 5), automatic interactive "
             "documentation, and structured metrics -- the minimum a real production service "
             "needs beyond \"the model works.\""),
        outputs=[
            "An interactive /docs page (Swagger UI) where you can send a test request "
            "and see the exact response schema without writing any client code.",
            "A /health endpoint reporting whether a champion model is currently loaded.",
            "A /metrics endpoint exposing request counts and latency histograms in the "
            "Prometheus exposition format, ready for Prometheus to scrape.",
        ],
    )

    add_tool_profile(
        doc, "Evidently AI",
        when=("after every retrain, or on a periodic review cadence chosen by the team "
              "operating this system -- whenever you need to ask \"has the incoming ticket "
              "text changed in a way that could be quietly degrading the model?\""),
        why=("a model's accuracy on last quarter's ticket text says nothing about its accuracy "
             "on this quarter's, if the vocabulary or language mix has shifted underneath it "
             "(exactly the scenario simulated by this project's synthetic data generator, "
             "which ramps up mixed-language phrases over time). Evidently AI quantifies that "
             "shift statistically instead of leaving it to be noticed only once support "
             "quality has already degraded."),
        outputs=[
            "An HTML drift report comparing a reference window of tickets against a "
            "current window, with a per-feature drift verdict (drifted / not drifted) "
            "for token count, non-ASCII character ratio, and category mix.",
            "A dataset-level summary verdict on whether meaningful overall drift was "
            "detected.",
        ],
    )

    add_tool_profile(
        doc, "Grafana",
        when=("continuously -- it is the live, always-on view of the system's operational "
              "health, meant to be left open on a support-operations dashboard rather than "
              "checked only when something seems wrong."),
        why=("Prometheus stores raw numeric time series, not a readable dashboard. Grafana "
             "turns those counters and histograms into the request-rate, latency, and "
             "error-count charts a support-operations lead actually needs to glance at, "
             "without querying Prometheus's own interface by hand."),
        outputs=[
            "A classification-requests-per-second panel broken down by predicted "
            "category and success/error status.",
            "A p95 latency panel showing how long classification requests are taking "
            "under real load.",
            "A dedicated Fraud Alert volume panel and a service-up/down stat panel, "
            "for at-a-glance operational awareness of exactly the high-stakes category "
            "flagged in Section 2.3.",
        ],
    )
    add_page_break(doc)


# --------------------------------------------------------------------------- #
# SECTION 6 -- The AI Prompt Compendium
# --------------------------------------------------------------------------- #

def add_section_6(doc: Document) -> None:
    add_heading(doc, "Section 6: The AI Prompt Compendium (The Novice Blueprint)", level=1)
    add_body(doc,
        "These are the exact prompts a beginner can type into an AI terminal assistant "
        "to construct each architectural tier of this project from nothing. Each one is "
        "deliberately specific: it names the file to create, the behavior it must have, "
        "and the constraint that makes it production-grade rather than a toy script. "
        "Vague prompts produce vague code -- precision here is what makes the difference."
    )

    add_heading(doc, "6.1 Scaffolding the Folder Structure", level=2)
    add_prompt_box(
        doc, "Initial workspace scaffold",
        "Create a clean project directory structure for an NLP ticket-triage MLOps "
        "project, separating: data/ (dataset generation and storage), orchestration/ "
        "(a cleaning/validation pipeline plus an Airflow dags/ folder), training/ "
        "(model training code), backend/ (a FastAPI service), frontend/ (a Streamlit "
        "app), config/ (shared settings), monitoring/ (Prometheus, Grafana, and "
        "Evidently configuration), docker/ (Dockerfiles), tests/ (pytest tests), and "
        "ci_cd/ (a GitHub Actions workflow). Do not put any code in these folders yet "
        "-- just create the directories and empty __init__.py files where a Python "
        "package is needed.",
        "The assistant creates the directories listed, adds __init__.py only where "
        "Python needs to import across that folder as a package, and does not yet "
        "write any business logic -- if it starts writing a full pipeline before you "
        "asked for one, rein it back to just the structure first.",
    )

    add_heading(doc, "6.2 The Cleaning Pipeline", level=2)
    add_prompt_box(
        doc, "Text cleaning and tokenizing",
        "In orchestration/pipeline/clean.py, write a function that takes one raw "
        "ticket string and: strips HTML tags and common HTML entities, removes "
        "boilerplate mobile-signature footers and quoted-reply chains using regex "
        "patterns, normalizes a small dictionary of common typed-in-a-hurry typos "
        "(e.g. \"dont\" -> \"don't\", \"recieved\" -> \"received\"), and tokenizes the "
        "remaining text into lowercase alphabetic tokens. Return the cleaned text "
        "plus lineage flags recording whether HTML or boilerplate was found. Then "
        "write a second function that applies this to an entire pandas DataFrame "
        "and returns both the cleaned DataFrame and a summary report of how many "
        "rows were affected.",
        "You get one function operating on a single string (easy to unit test in "
        "isolation) and a second function operating on a whole DataFrame that calls "
        "the first -- not one large function that mixes single-row logic with "
        "DataFrame plumbing, which is much harder to test and debug.",
    )

    add_heading(doc, "6.3 The MLflow Hooks", level=2)
    add_prompt_box(
        doc, "Training with MLflow tracking and registration",
        "In training/src/train.py, load the cleaned dataset, split it into a "
        "stratified train/test set, then train two candidate scikit-learn pipelines "
        "(each: a shared TF-IDF vectorizer configuration feeding a different "
        "classifier) inside nested MLflow runs under one parent run. Log each "
        "candidate's parameters and evaluation metrics (accuracy, macro F1, macro "
        "precision, macro recall) to MLflow, log the fitted pipeline itself as an "
        "MLflow sklearn model with an inferred signature, then register whichever "
        "candidate scored the higher macro F1 to the MLflow Model Registry and "
        "assign it the alias 'champion'.",
        "Running the script prints per-candidate metrics to the terminal, and "
        "afterward the MLflow UI shows two nested child runs under one parent run, "
        "with the Model Registry's 'champion' alias pointing at whichever run "
        "actually had the better macro F1 -- not just the most recently trained one.",
    )

    add_heading(doc, "6.4 The FastAPI Validation Layer", level=2)
    add_prompt_box(
        doc, "Strict request/response schemas and the classify endpoint",
        "In backend/app/schemas.py, define a strict Pydantic request model for a "
        "ticket classification request with a single raw_text field: enforce a "
        "minimum and maximum length, reject blank or whitespace-only text, and "
        "forbid any extra fields the client might send. Define a response model "
        "that returns the predicted category, a confidence score, the full "
        "probability distribution across every category, the cleaned text the "
        "model actually saw, and the served model's version and family. In "
        "backend/app/main.py, wire a POST /classify endpoint that validates the "
        "request against this schema, cleans the raw text using the exact same "
        "cleaning function the training pipeline uses, and returns a 422 error if "
        "cleaning leaves no classifiable content.",
        "Sending a request with an extra unexpected field or a non-string raw_text "
        "value returns a 422 with a clear validation error -- it does not get "
        "silently coerced or ignored. Sending an HTML-only ticket (no real words) "
        "returns a 422 explaining the text had no classifiable content after "
        "cleaning, rather than crashing the endpoint.",
    )

    add_heading(doc, "6.5 The Docker Environment Configuration", level=2)
    add_prompt_box(
        doc, "Multi-service docker-compose network",
        "Write a docker-compose.yml networking together: a PostgreSQL container "
        "backing both MLflow and Airflow's metadata (with separate databases/users "
        "for each, created via an init script), a custom-built MLflow server "
        "container, a custom-built FastAPI backend container, a custom-built "
        "Streamlit frontend container, Prometheus and Grafana using their official "
        "images, a custom-built Evidently AI container, and Airflow's init/webserver/"
        "scheduler containers sharing one custom image and bind-mounting the whole "
        "project directory. Use Docker Compose service names (not localhost) for "
        "every container-to-container URL, and add healthchecks so dependent "
        "services wait for Postgres and MLflow to actually be ready before starting.",
        "Running docker compose up --build brings up every service in dependency "
        "order without a container repeatedly restarting because a dependency "
        "(usually Postgres or MLflow) wasn't ready yet -- the healthcheck and "
        "depends_on: condition: service_healthy combination is what prevents that "
        "race condition.",
    )

    add_heading(doc, "6.6 A General-Purpose Debugging Prompt Template", level=2)
    add_body(doc,
        "For any error not covered above, the single most effective prompt pattern "
        "is to paste the complete, unedited terminal output alongside the exact "
        "command that produced it:"
    )
    add_code_block(doc,
        "I ran this command:\n"
        "    <paste the exact command>\n"
        "from this directory: <paste your current directory>\n\n"
        "and got this output:\n"
        "    <paste the FULL terminal output, including the full traceback -- "
        "do not summarize or truncate it>\n\n"
        "What is actually causing this, and what's the smallest fix?"
    )
    add_body(doc,
        "Truncating or paraphrasing the error is the single most common way a "
        "novice slows down their own debugging session -- the exact exception type, "
        "the exact failing line, and the exact library version in the traceback are "
        "often the entire diagnosis. See Section 7.3 for worked examples of this "
        "pattern against real errors this exact project produced."
    )
    add_page_break(doc)


# --------------------------------------------------------------------------- #
# SECTION 7 -- Deployment & AI Debugging Playbook
# --------------------------------------------------------------------------- #

def add_section_7(doc: Document) -> None:
    add_heading(doc, "Section 7: Step-by-Step Deployment & AI Debugging Playbook", level=1)

    add_heading(doc, "7.1 Local Environment Setup", level=2)
    add_code_block(doc,
        "python -m venv .venv\n"
        ".venv\\Scripts\\activate          # Windows\n"
        "source .venv/bin/activate        # macOS / Linux\n\n"
        "python -m pip install --upgrade pip\n"
        "pip install -r requirements.txt"
    )

    add_heading(doc, "7.2 Generate Data and Run the Local Pipeline", level=2)
    add_code_block(doc,
        "python data/generate_tickets.py\n"
        "python orchestration/pipeline/run_pipeline.py\n"
        "pytest tests/ -v"
    )
    add_body(doc,
        "Confirm the pipeline's printed validation checks all show PASS and pytest "
        "reports every test passing before moving on -- a green pipeline run here is "
        "the single most reliable signal that Milestones 1-3 are genuinely solid."
    )

    add_heading(doc, "7.3 Launch the Container Network", level=2)
    add_code_block(doc,
        "docker compose up --build -d\n"
        "docker compose ps"
    )
    add_body(doc,
        "Every service should reach Running (and, where a healthcheck is defined, "
        "Healthy). Then train inside the container network -- not your local venv -- "
        "so the model is trained under the same Linux environment it will be served "
        "from:"
    )
    add_code_block(doc,
        "docker compose run --rm trainer python /opt/airflow/project/training/src/train.py"
    )
    add_body(doc,
        "Finally, tell the running backend to pick up the newly registered champion "
        "model without restarting the container:"
    )
    add_code_block(doc, "curl -X POST http://localhost:8000/admin/reload")

    add_heading(doc, "7.4 Open the Streamlit Interface", level=2)
    add_body(doc,
        "Visit the Streamlit UI's mapped port in a browser, paste a raw ticket into "
        "the text box, and click classify. See Section 8 for how to read the result."
    )

    add_heading(doc, "7.5 Worked Debugging Examples", level=2)
    add_body(doc,
        "The following are real errors encountered while building this exact project, "
        "included so you recognize the pattern rather than panic the first time you "
        "hit one of them yourself."
    )

    add_gotcha(
        doc, "MLflow rejects the plain filesystem tracking backend",
        symptom="Running the training script locally raises "
                "\"MlflowException: The filesystem tracking backend ... is in maintenance "
                "mode\" the first time you point MLFLOW_TRACKING_URI at a local ./mlruns folder.",
        cause="Current MLflow major versions deprecated the raw filesystem store in "
              "favor of a database-backed store, even for local smoke testing.",
        fix_prompt=(
            "I got this error running training/src/train.py locally:\n"
            "mlflow.exceptions.MlflowException: The filesystem tracking backend "
            "(e.g. './mlruns') is in maintenance mode ...\n\n"
            "What tracking URI should I use instead for a quick local smoke test, "
            "without needing the full docker-compose MLflow server running?"
        ),
    )

    add_gotcha(
        doc, "An NLP dependency blocks importing itself from the project folder",
        symptom="Importing evidently (which pulls in nltk as a transitive dependency) "
                "raises \"ImportError: Blocked import of regex from current working "
                "directory for security reasons\" even though nothing was manually placed "
                "in the project folder.",
        cause="A security-hardened version of nltk installs an import guard that "
              "blocks any module resolving from inside the current working directory. "
              "If your virtual environment (.venv) lives inside your project folder -- "
              "an extremely common, perfectly normal layout -- its own site-packages "
              "directory is technically 'inside the current working directory,' and the "
              "guard's broad heuristic flags it as suspicious even though it's your own "
              "properly pip-installed package.",
        fix_prompt=(
            "I got this error:\n"
            "ImportError: Blocked import of regex from current working directory "
            "for security reasons. Use '-P' or set PYTHONSAFEPATH to prevent Python "
            "from searching the current working directory.\n\n"
            "My virtual environment lives inside my project folder as .venv, and the "
            "package it's flagging is genuinely installed in .venv/Lib/site-packages, "
            "not something I put in my project root. What's the correct, minimal way "
            "to resolve this false positive?"
        ),
    )

    add_gotcha(
        doc, "A docker compose run command mangles its own file path on Windows",
        symptom="Running `docker compose run --rm trainer /opt/airflow/project/training/"
                "src/train.py` from a Git Bash terminal fails with a nonsensical path like "
                "\"/opt/airflow/C:/Program Files/Git/opt/airflow/project/training/src/train.py\".",
        cause="Git Bash on Windows automatically rewrites arguments that look like "
              "absolute Unix paths into Windows paths before handing them to any "
              "program -- including arguments meant for a Linux container, where that "
              "rewrite is actively wrong.",
        fix_prompt=(
            "My docker compose run command's file path argument is getting mangled "
            "into a Windows path before docker even sees it -- I'm on Windows using "
            "Git Bash. How do I stop Git Bash from rewriting a path argument that's "
            "meant to be interpreted inside a Linux container, not on my host?"
        ),
    )

    add_gotcha(
        doc, "Two projects' docker-compose stacks collide on the same host ports",
        symptom="Running docker compose up for a second project fails with "
                "\"Bind for 0.0.0.0:8085 failed: port is already allocated\" (or the "
                "equivalent for 5432, 5000, 8000, 3000, 9090, or 8080).",
        cause="Each project's docker-compose.yml maps its containers to the same "
              "well-known host ports by default, and only one process on your machine "
              "can bind a given host port at a time.",
        fix_prompt=(
            "I'm getting \"port is already allocated\" when running docker compose up, "
            "because another project's stack is already running and using the same "
            "ports. Rather than stopping that other project, can you shift every "
            "host-side port in this docker-compose.yml up by a fixed offset so both "
            "stacks can run at the same time? Container-internal ports and "
            "inter-service URLs should stay exactly the same -- only the host-facing "
            "side should change."
        ),
    )
    add_page_break(doc)


# --------------------------------------------------------------------------- #
# SECTION 8 -- Real-Time Operational Playbook
# --------------------------------------------------------------------------- #

def add_section_8(doc: Document) -> None:
    add_heading(doc, "Section 8: Real-Time Operational Playbook", level=1)

    add_heading(doc, "8.1 Classifying a Live Ticket via the Streamlit Console", level=2)
    add_numbered(doc, [
        "Open the Streamlit UI in a browser. The sidebar reports the backend's "
        "health status and whether a champion model is currently loaded -- confirm "
        "both are green before proceeding.",
        "Paste a raw, uncleaned ticket into the text box exactly as a customer would "
        "have typed it -- HTML, typos, and all. You can also pick one of the built-in "
        "sample tickets from the sidebar to see the flow work before trying your own.",
        "Click Classify Ticket. The result panel shows the predicted category, a "
        "confidence percentage, and which model version served the prediction.",
        "Read the probability bar chart beneath the result -- the predicted category "
        "is highlighted, and every other category's probability is visible alongside "
        "it. A confidently correct classification shows one tall bar and the rest "
        "near zero; a genuinely ambiguous ticket shows two or three categories with "
        "comparable probability, which is itself useful operational information.",
        "Expand \"What the cleaning pipeline saw\" to inspect the exact cleaned text "
        "the model actually classified -- this is the fastest way to sanity-check a "
        "surprising prediction: if the cleaned text looks wrong, the issue is in the "
        "cleaning pipeline, not the model.",
    ])

    add_heading(doc, "8.2 Reading the Grafana Operational Dashboard", level=2)
    add_numbered(doc, [
        "Open Grafana and load the Support Ticket Triage API dashboard.",
        "The requests-per-second panel, broken down by predicted category and "
        "status, is your first signal of an unusual traffic pattern -- a sudden "
        "spike specifically in the Fraud Alert line deserves immediate attention "
        "given the asymmetric cost argument in Section 2.3.",
        "The p95 latency panel shows whether the service is keeping up with load -- "
        "a rising p95 with steady request volume points at resource contention "
        "worth investigating before it becomes a customer-facing delay.",
        "The dedicated Fraud Alert volume panel isolates that one high-stakes "
        "category so it doesn't get visually lost among the higher-volume "
        "categories on the combined panel.",
        "The service-up stat panel is the simplest possible signal: if it reads 0, "
        "the backend is unreachable and every other panel's data has gone stale.",
    ])

    add_heading(doc, "8.3 Tracking Vocabulary and Language Drift in Evidently AI", level=2)
    add_numbered(doc, [
        "Regenerate the drift report periodically by running "
        "monitoring/evidently/generate_drift_report.py (directly, or as the "
        "generate_drift_report task inside the Airflow DAG).",
        "Open the generated HTML report and check the non_ascii_ratio row first -- "
        "this descriptor is the direct proxy for the mixed-language drift this "
        "project's synthetic generator simulates over time, and a real production "
        "queue expanding into new language markets will show the same signature.",
        "Check the token_count row -- a shift here can indicate customers writing "
        "meaningfully longer or shorter tickets than the reference window, which can "
        "itself degrade a TF-IDF model tuned against the old length distribution.",
        "Check the category distribution row -- a shift here (e.g. Fraud Alert "
        "suddenly a much larger share of volume) is itself an operational signal "
        "worth escalating, independent of whether the model's accuracy has moved at "
        "all.",
        "If the report's overall dataset-drift verdict is positive, treat it as a "
        "trigger to retrain (Milestone 4) on a more recent window of tickets rather "
        "than waiting for a visible accuracy complaint from support operations.",
    ])
    add_page_break(doc)


# --------------------------------------------------------------------------- #
# Assembly
# --------------------------------------------------------------------------- #

def build_manual() -> None:
    doc = Document()

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    add_title_page(doc)
    add_section_1(doc)
    add_section_2(doc)
    add_section_3(doc)
    add_section_4(doc)
    add_section_5(doc)
    add_section_6(doc)
    add_section_7(doc)
    add_section_8(doc)

    doc.save(str(OUTPUT_PATH))
    print(f"Manual written to: {OUTPUT_PATH}")


if __name__ == "__main__":
    build_manual()
