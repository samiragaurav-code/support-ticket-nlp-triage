# Project 2 Testing Guide — Support Ticket NLP Triage Engine

**Master instructional reference for validating the full local MLOps stack on Windows.**

This guide assumes the project has already been scaffolded (source code, Dockerfiles,
`docker-compose.yml`, and a local `.venv` all exist) and walks a Senior MLOps Engineer
— or anyone standing in for one — through auditing every tool in the architecture and
then exercising the running system end to end from a Windows terminal.

> **Port note for this deployment.** This stack's `docker-compose.yml` maps host-side
> ports with a deliberate offset from each tool's textbook default, so it can run
> side-by-side with other local Docker stacks on the same machine without a port
> collision. Every URL in this guide reflects the **actual** mapped ports for this
> deployment, not the generic defaults:
>
> | Service | Actual URL | Textbook Default |
> |---|---|---|
> | FastAPI backend | `http://localhost:8001` | 8000 |
> | Streamlit UI | `http://localhost:8502` | 8501 |
> | MLflow | `http://localhost:5001` | 5000 |
> | Apache Airflow | `http://localhost:8081` | 8080 |
> | Prometheus | `http://localhost:9091` | 9090 |
> | Grafana | `http://localhost:3001` | 3000 |
> | Evidently AI | `http://localhost:8086` | 8085 |
> | PostgreSQL | `localhost:5433` | 5432 |
>
> If your own `docker-compose.yml` has not been remapped, substitute the textbook
> default column instead. Always confirm with `docker compose ps`, which is exactly
> what Step 1 below has you do.

---

## Section 1: The MLOps Lifecycle Encyclopedia & When to Use Prometheus for NLP

Six tools carry distinct responsibilities in this architecture. Before touching a
terminal, understand what triggers each one, why it exists instead of a plain Python
script, and what its interface actually displays — that knowledge is what turns a
red panel or a failed task into a two-minute diagnosis instead of a guessing game.

### 1.1 Apache Airflow

**When it comes into the picture:** at the orchestration boundary — the moment raw
ticket data needs to move through ingestion, cleaning, validation, training, model
registration, and drift-checking as one dependency-ordered unit, rather than as
scripts a person remembers to run in the right order.

**Why it is mandatory over plain scripts:** a shell script or a manually-run sequence
of Python files has no memory of partial failure. If cleaning succeeds but validation
fails, a plain script either silently continues or stops with no durable record of
*which* run, *which* task, and *why*. Airflow enforces the dependency graph, retries
failed tasks automatically, and keeps a queryable history of every run — essential the
moment more than one person depends on the pipeline running correctly on a recurring
basis.

**What it shows in its UI:**
- A **DAG graph view** of `support_ticket_nlp_triage_pipeline`, rendering all four
  tasks in sequence: `ingest_clean_validate` → `train_and_register` →
  `generate_drift_report` → `reload_backend_models`.
- **Task duration graphs** (the Gantt view) showing how long each task took on each
  run, making a suddenly slow cleaning or training step visually obvious.
- **Per-task execution logs** — the exact stdout/stderr each script produced,
  preserved and browsable long after the terminal that triggered it has closed.
- A **run history grid** color-coded by success/failure, so a pattern of recurring
  failures on one specific task (e.g., data validation) is visible at a glance.

### 1.2 MLflow Registry

**When it comes into the picture:** every time `training/src/train.py` executes —
whether triggered by hand, inside a container, or as the Airflow `train_and_register`
task.

**Why it is mandatory over plain scripts:** without a registry, "which model is
currently live" is a matter of memory or a comment in a script, and comparing two
candidate classifiers means manually copying numbers into a spreadsheet. MLflow turns
model promotion into a single auditable action — assigning the `champion` alias — and
keeps every past experiment queryable indefinitely.

**What it shows in its UI:**
- An **experiment view** (`support_ticket_nlp_triage`) listing every training run,
  with the TF-IDF vectorizer configuration and each classifier's hyperparameters
  (e.g. `max_features`, `alpha` for Naive Bayes, `C` and `class_weight` for Logistic
  Regression) logged as run parameters.
- **Evaluation metrics per run** — accuracy, macro-averaged F1, weighted F1,
  macro-averaged precision, and macro-averaged recall — displayed side by side so two
  candidates trained in the same parent run can be compared directly.
- A **Model Registry tab** for `support_ticket_triage_classifier` showing every
  registered version and which version currently holds the `champion` alias.
- An **artifact browser** exposing the exact serialized scikit-learn pipeline (TF-IDF
  vectorizer plus classifier, bundled as one artifact) for any past run, downloadable
  for offline inspection.

### 1.3 PostgreSQL Database

**When it comes into the picture:** continuously, in the background — both MLflow and
Airflow write their tracking and task metadata to it on every operation, not just
during training or a DAG run.

**Why it is mandatory over plain scripts:** MLflow and Airflow can both fall back to
lightweight local file storage, but that storage is fragile under concurrent access
and does not survive a container being recreated. A relational database gives both
tools durable, concurrent-safe metadata storage, so a training job and a dashboard
query touching the same data at the same moment don't corrupt each other's view of it.

**What it shows:** Postgres has no end-user interface of its own in this deployment —
its value shows up indirectly, as MLflow's experiment history and Airflow's DAG run
history both continuing to report correctly even after their respective containers
restart. (This project does not additionally persist raw ticket text into Postgres;
raw and cleaned ticket data lives in `data/raw/` and `data/processed/` as CSV/Parquet
files, while Postgres exclusively backs MLflow's and Airflow's own metadata.)

### 1.4 FastAPI Endpoint Server

**When it comes into the picture:** whenever a client — the Streamlit console, a
PowerShell test request, or an automated ticket router — needs a real-time
classification for one piece of ticket text.

**Why it is mandatory over plain scripts:** a bare Python function can classify a
ticket, but it cannot be called over a network, cannot validate its own inputs, and
exposes no observability. FastAPI adds a strict request/response contract, automatic
interactive documentation, and structured metrics — the minimum a production-grade
serving layer needs beyond "the model works in a notebook."

**What it shows in its UI:**
- An interactive **`/docs` Swagger UI** portal at `http://localhost:8001/docs`, where
  a `POST /classify` request can be composed and sent directly from the browser, with
  the exact request and response schema documented inline.
- A **`/health` endpoint** reporting whether a champion model is currently loaded in
  memory.
- A **`/metrics` endpoint** exposing request counts (labeled by predicted category and
  success/error status) and latency histograms in Prometheus's exposition format —
  the raw feed Prometheus itself scrapes.

### 1.5 Prometheus vs. Evidently AI — The Critical NLP Operational Distinction

These two tools are the most commonly confused in this stack because both produce
"monitoring dashboards," but they answer fundamentally different questions and must
never be treated as interchangeable:

**Use Prometheus (`http://localhost:9091`) when auditing live API operational
health** — is the *service* itself behaving correctly right now:
- Request latency (p95 response time for `/classify` calls).
- Text-processing throughput (classification requests per second).
- Backend HTTP response codes and error rates.
- Whether the backend process is up or down at all.

Prometheus has no concept of what a ticket's text actually *says* — it only measures
the serving layer's behavior as a black box: how fast it responds and how often it
errors.

**Use Evidently AI when auditing model statistical decay** — is the *data feeding the
model* still shaped the way it was when the model was trained:
- Vocabulary and language drift (this project tracks a `non_ascii_ratio` descriptor
  per ticket specifically to catch a growing share of non-English text).
- Text length distribution changes (`token_count` drift — customers suddenly writing
  much longer or shorter tickets than the training distribution).
- Category-mix drift (a category's share of ticket volume shifting over time).

Evidently AI has no concept of API response time or uptime — it only measures whether
the statistical shape of incoming ticket text still resembles the reference window
the model was trained and evaluated against.

**The operational rule of thumb:** if the complaint is "the API is slow" or "the API
is throwing errors," look at Prometheus/Grafana. If the complaint is "the model's
predictions seem to be getting worse" with no corresponding service outage, look at
Evidently AI — that is a data-drift problem, not an infrastructure problem, and no
amount of scaling the FastAPI service will fix it.

**An important architectural note for this deployment:** in this stack, Evidently AI
drift reports are generated as an on-demand or Airflow-scheduled **batch** process
(`monitoring/evidently/generate_drift_report.py`), comparing an early reference window
of cleaned tickets against a recent window. Grafana's provisioned dashboard in this
project visualizes **Prometheus metrics only** (request rate, latency, Fraud Alert
volume, error counts) — it does not currently render Evidently's drift verdicts as a
panel. The two tools are viewed separately: Grafana for live traffic health, and the
Evidently HTML report (or the Evidently UI container) for periodic drift review. Keep
this distinction in mind during Step 6, where it matters operationally.

### 1.6 Grafana Analytics Hub

**When it comes into the picture:** continuously — it is the always-on operational
view, meant to be left open on a support-operations screen rather than checked only
when something already seems wrong.

**Why it is mandatory over plain scripts:** Prometheus stores raw numeric time
series, not a readable dashboard. Grafana turns those counters and histograms into
the request-rate, latency, and error-count charts an operations lead actually needs
at a glance, without hand-querying Prometheus's own query interface.

**What it shows in its UI:**
- A **Classification Requests / sec** panel broken down by predicted category and
  success/error status.
- A **p95 latency panel** for the `/classify` endpoint.
- A **dedicated Fraud Alert volume panel**, isolating the highest-stakes category so
  a spike in fraud-related tickets doesn't get visually lost among higher-volume
  categories like Billing Dispute or General Feedback.
- **Total classification error** and **backend service-up** stat panels, for
  immediate confirmation the service is reachable at all.

---

## Section 2: Windows-Native Step-by-Step Operational Manual (Error-Proofed)

All commands below are written for **Windows PowerShell**, run from the project root
(`C:\Samira\MLOPS_projects\project2` or wherever this repository has been cloned).

### STEP 1 — Verifying Container Infrastructure

Before touching any service URL, confirm Docker Desktop is actually running and every
container in the stack is healthy.

1. Open **Docker Desktop** and confirm its status indicator shows the engine running
   (not "starting" or a red/stopped icon).
2. In PowerShell, confirm the CLI can reach the engine:

   ```powershell
   docker version
   ```

   You must see both a `Client:` block and a `Server:` block. If the `Server:` block
   is missing, Docker Desktop has not finished starting — wait and retry before
   proceeding.

3. From the project root, bring the stack up if it isn't already running:

   ```powershell
   docker compose up -d
   ```

4. Confirm every service reports `Up` (and, where a healthcheck is defined, `healthy`):

   ```powershell
   docker compose ps
   ```

   Expected services: `postgres`, `mlflow`, `backend`, `frontend`, `prometheus`,
   `grafana`, `evidently`, `airflow-webserver`, `airflow-scheduler`. `postgres` and
   `mlflow` should show `(healthy)` explicitly; the remaining services show `Up`.

5. As a plain container-level sanity check independent of Compose:

   ```powershell
   docker ps
   ```

   Confirm the `PORTS` column matches the table in the note at the top of this guide
   (e.g. `0.0.0.0:8001->8000/tcp` for the backend).

### STEP 2 — Triggering Ingestion & NLP Training via Apache Airflow

1. Navigate a browser to:

   ```
   http://localhost:8081
   ```

2. Log in with:
   - **Username:** `admin`
   - **Password:** `admin`

3. In the DAGs list, locate **`support_ticket_nlp_triage_pipeline`**. If its toggle
   switch (top-left of its row) is off, click it to activate the DAG.

4. Trigger a manual run by clicking the **Play (▶) icon** on the DAG's row, then
   **Trigger DAG**.

5. Click into the run and open the **Graph** view. Confirm the four tasks execute in
   order and each turns dark green (success) in sequence:

   | Task | What it does |
   |---|---|
   | `ingest_clean_validate` | Reads the raw ticket CSV, strips HTML/boilerplate, tokenizes, and validates the cleaned dataset against the data contract. |
   | `train_and_register` | Vectorizes the cleaned text with TF-IDF, trains both candidate classifiers on the 5,500+ ticket dataset, and registers the stronger candidate as `champion` in MLflow. |
   | `generate_drift_report` | Produces the Evidently AI drift report comparing an early ticket window to a recent one. |
   | `reload_backend_models` | Calls the FastAPI backend's `/admin/reload` endpoint so it picks up the freshly registered champion model without a container restart. |

6. If any task shows red (failed), click that task instance and open **Logs** — the
   full stdout/stderr from that specific script's run is captured there.

### STEP 3 — Inspecting Registered NLP Models via MLflow

1. Navigate a browser to:

   ```
   http://localhost:5001
   ```

2. Open the **`support_ticket_nlp_triage`** experiment. You should see a parent run
   (`triage_classifier_parent`) containing two nested child runs:
   `naive_bayes_baseline` and `logistic_regression_candidate`.

3. Select both child runs and use MLflow's **Compare** view to line up their metrics
   side by side: `accuracy`, `macro_f1`, `weighted_f1`, `macro_precision`, and
   `macro_recall`.

4. Open the **Models** tab and select **`support_ticket_triage_classifier`**. Confirm
   the version tagged with the `champion` alias matches whichever candidate had the
   higher `macro_f1` in the comparison above — not simply the most recently trained
   version.

5. Open that champion version's **Artifacts** tab to confirm a full serialized
   scikit-learn pipeline (vectorizer + classifier bundled together) was logged, along
   with its inferred input/output signature.

### STEP 4 — Launching the Live Runtime User Interface

> ⚠️ **WARNING — Read before running Streamlit locally.** Running
> `streamlit run frontend/streamlit_app.py` from a raw PowerShell window **without**
> first activating this project's isolated virtual environment will crash with:
>
> ```
> ModuleNotFoundError: No module named 'streamlit'
> ```
>
> This happens because `streamlit`, `pandas`, `plotly`, and `requests` are installed
> **only** inside this project's local `.venv` folder, never into the system-wide
> Python installation. A fresh PowerShell window has no memory of a previous
> session's activation — you must activate `.venv` in *every new* terminal window
> before running project code locally.

Follow this exact sequence:

1. Move into the project root:

   ```powershell
   cd C:\Samira\MLOPS_projects\project2
   ```

2. Activate the isolated virtual environment:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   Your prompt should now be prefixed with `(.venv)`. If PowerShell blocks the script
   with an execution-policy error, run this once per machine (in an administrator
   PowerShell) and then retry activation:

   ```powershell
   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
   ```

3. Point the local Streamlit process at the **Dockerized** backend's host-mapped port
   (the script's built-in default assumes port 8000, which is the backend's
   *container-internal* port, not reachable directly from your host — you must
   override it):

   ```powershell
   $env:BACKEND_BASE_URL = "http://localhost:8001"
   ```

4. Launch the interface:

   ```powershell
   streamlit run frontend/streamlit_app.py
   ```

5. Streamlit will print a local URL (typically `http://localhost:8501`, Streamlit's
   own default dev-server port — this is independent of the Dockerized frontend
   container already running at `8502`). Open whichever URL Streamlit prints.

6. In the sidebar, confirm **Backend status: ok** and **Champion model loaded: True**
   before attempting to classify anything.

### STEP 5 — Windows-Native API Testing via PowerShell Dispatch

Test the live `/classify` endpoint directly, without any browser UI, using
`Invoke-RestMethod` from a blank PowerShell window (activation of `.venv` is **not**
required for this step — you are only calling an HTTP endpoint, not importing any
Python package):

```powershell
$body = @{
    raw_text = "<div>URGENT!! Someone logged into my account and charged me $349.00 that I NEVER approved.</div><br>Sent from my iPhone"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8001/classify" `
    -Method Post `
    -Body $body `
    -ContentType "application/json"
```

Expected response shape (values will vary slightly by trained run):

```powershell
predicted_category : Fraud Alert
confidence         : 0.9988
probabilities      : {@{category=Fraud Alert; probability=0.9988}, ...}
cleaned_text       : urgent someone logged into my account and charged me that never approved
model_family       : multinomial_naive_bayes
model_version      : 1
```

If this call fails with a connection error, re-run `docker compose ps` (Step 1) and
confirm the `backend` container is `Up` and mapped to `8001`. If it returns an HTTP
`503`, no champion model has been registered yet — return to Step 2 and confirm
`train_and_register` completed successfully.

### STEP 6 — Simulating an Enterprise Vocabulary Drift Scenario

This exercise demonstrates the Section 1.5 distinction between live operational
health (Prometheus/Grafana) and statistical model decay (Evidently AI) hands-on.

1. Open the local or Dockerized Streamlit interface (Step 4) in a browser.

2. Paste a **highly anomalous ticket** into the raw text box — a block containing
   foreign-language phrases or vocabulary unrelated to any trained category, for
   example:

   ```
   Bonjour, je voudrais signaler un probleme technique tres grave avec mon compte.
   Necesito ayuda urgente, esto es una emergencia total y no entiendo que esta pasando.
   ```

3. Click **Classify Ticket**. Observe the result: because this text sits well outside
   the training distribution, expect either a low-confidence prediction (probabilities
   spread more evenly across categories) or a confidently wrong category — both are
   legitimate, informative outcomes for this exercise, not failures.

4. Open Grafana at:

   ```
   http://localhost:3001
   ```

   Log in with `admin` / `admin`, then open the **Support Ticket Triage API**
   dashboard. The **Classification Requests / sec** panel will show this single
   request register immediately under whichever category it was classified into —
   this is Grafana doing exactly what it is built for: reflecting live traffic
   against the service in real time.

5. **Important:** a single pasted ticket will **not** move Evidently AI's drift
   verdict, and it will **not** appear on any Grafana panel as a "drift" signal —
   Grafana in this deployment does not visualize Evidently metrics at all (see
   Section 1.5). Statistical drift is, by definition, an aggregate-window
   phenomenon. To actually observe Evidently AI capture a vocabulary/semantic shift,
   you need a **batch** of new-style tickets, not one:

   a. Add a representative batch of similarly anomalous tickets into the raw dataset
      (or regenerate synthetic data with an increased multilingual mix using the
      `--seed` option on the data-generation script), then re-run the cleaning
      pipeline so they're reflected in the cleaned dataset.

   b. Regenerate the drift report:

      ```powershell
      docker compose run --rm trainer python /opt/airflow/project/monitoring/evidently/generate_drift_report.py
      ```

   c. Open the generated HTML report (written to
      `monitoring/evidently/reports/drift_report_support_tickets.html`, and also
      browsable through the Evidently UI container at `http://localhost:8086`).
      Check the `non_ascii_ratio` and `token_count` descriptor rows specifically —
      these are the two statistics most sensitive to exactly the kind of
      foreign-vocabulary shift this exercise simulates.

6. Treat a positive drift verdict from Evidently as the trigger to retrain (Step 2)
   against a more recent ticket window — not something Grafana will ever surface on
   its own.

---

## Section 3: Git Version Control — Push & Pull Workflow

This project ships with a GitHub Actions workflow
(`ci_cd/.github/workflows/ci.yml`) that lints, tests, and Docker-builds the
stack on every `push` and `pull_request` targeting `main`. That automation is
inert until this directory is an actual git repository connected to a remote
— this section covers both the one-time setup and the day-to-day push/pull
loop.

**Where to run this:** every command below runs from the project root
(`C:\Samira\MLOPS_projects\project2`) in a plain PowerShell window. Unlike
Step 4, activating `.venv` is **not** required — `git` is a system tool, not
a Python package.

### 3.1 Current state of this repository

A local git repository already exists here (initialized as part of this
setup): the `main` branch has one commit containing the full source tree,
with the following intentionally **excluded** via `.gitignore` (mirroring
`.dockerignore`, which excludes the same paths from image builds):

| Excluded path | Why |
|---|---|
| `.venv/` | 1+ GB local interpreter; every developer/CI runner rebuilds it from `requirements*.txt` |
| `mlruns/`, `mlruns_smoketest.db`, `mlartifacts/` | Local MLflow tracking data, regenerated by training runs |
| `data/raw/*`, `data/processed/*` | Synthetic dataset, regenerated by `data/generate_tickets.py` + the pipeline (Step 2) |
| `monitoring/evidently/reports/` | Drift HTML reports, regenerated by Step 6 |
| `gx/uncommitted/` | Great Expectations local store, excluded by convention (its own `gx/.gitignore`) |
| `.env` | Secrets — only `.env.example` (a template with no real values) is tracked |
| `.pytest_cache/`, `__pycache__/` | Python/test tool scratch state |
| `.claude/settings.local.json` | Machine-local Claude Code permission settings |

No remote is configured yet — `git remote -v` currently prints nothing. That
is expected until you complete Step 3.2 once.

### 3.2 One-time setup — connecting a remote

1. Create an empty repository on GitHub (or another git host) — **do not**
   initialize it with a README, license, or `.gitignore`, since this project
   already has an initial commit and those would conflict.

2. Back in PowerShell, point this local repo at it as `origin`. Use whichever
   URL GitHub gives you — HTTPS is simplest to start with:

   ```powershell
   git remote add origin https://github.com/<your-username>/<your-repo-name>.git
   ```

3. Push the existing `main` branch and set it to track `origin/main`, so
   future plain `git push` / `git pull` calls don't need the branch name
   spelled out:

   ```powershell
   git push -u origin main
   ```

4. If prompted for credentials over HTTPS, GitHub no longer accepts your
   account password — use a **Personal Access Token** (generate one under
   GitHub → Settings → Developer settings → Personal access tokens) pasted in
   place of the password, or switch the remote to SSH if you already have a
   key registered with GitHub.

5. Confirm the connection:

   ```powershell
   git remote -v
   git branch -vv
   ```

   You should see `origin` listed for both fetch and push, and `main`
   reported as `[origin/main]`.

Pushing `main` for the first time is exactly what triggers the `push`
condition in `ci_cd/.github/workflows/ci.yml` — check the **Actions** tab on
the GitHub repo page afterward to confirm `lint-and-test` and `docker-build`
both go green.

### 3.3 Day-to-day workflow — pull before you start, push when you're done

1. **Before starting any new work session**, pull the latest `main` so you're
   not building on stale code (important the moment more than one person, or
   more than one machine, touches this repo):

   ```powershell
   git pull
   ```

2. Make your changes (code, config, docs — including edits to this guide
   itself).

3. Check what changed and stage it deliberately — avoid `git add .` if you've
   just run the pipeline or trained a model locally, since that would try to
   stage the generated files `.gitignore` is meant to keep out:

   ```powershell
   git status
   git add <specific files or folders>
   ```

4. Commit with a message describing *why*, not just *what*:

   ```powershell
   git commit -m "Tune Logistic Regression class_weight for Fraud Alert recall"
   ```

5. Pull again immediately before pushing, in case someone else (or another
   machine you're using) pushed in the meantime — this avoids a rejected
   push:

   ```powershell
   git pull
   git push
   ```

6. If `git pull` reports a merge conflict, git will mark the conflicting
   sections directly in the affected files with `<<<<<<<` / `=======` /
   `>>>>>>>` markers. Open each flagged file, resolve the conflict by hand,
   then:

   ```powershell
   git add <resolved file>
   git commit
   git push
   ```

### 3.4 Working with feature branches (recommended once collaborating)

Pushing straight to `main` is fine solo, but the CI workflow is already
configured for a pull-request flow (`on: pull_request: branches: [main]`), so
it's worth using branches once more than one person touches this repo:

```powershell
# start a new branch for one focused change
git checkout -b feature/add-urgency-scoring

# ...make changes, then commit as in Step 3.3...

# push the branch and open a PR against main
git push -u origin feature/add-urgency-scoring
```

Opening a pull request on GitHub from that branch into `main` triggers the
same `lint-and-test` / `docker-build` jobs *before* the change merges, giving
a chance to catch a failing test or a broken Docker build without ever
touching the shared `main` history.

### 3.5 Troubleshooting

- **`fatal: not a git repository`** — you're not in
  `C:\Samira\MLOPS_projects\project2`. Run `cd C:\Samira\MLOPS_projects\project2`
  first.
- **`warning: LF will be replaced by CRLF the next time Git touches it`** —
  cosmetic, from Windows' line-ending normalization. Safe to ignore; it does
  not indicate a problem with your commit.
- **`! [rejected] main -> main (fetch first)`** on `git push` — someone else's
  commits landed on the remote after your last pull. Run `git pull` (resolve
  any conflict per Step 3.3.6), then `git push` again.
- **`Please tell me who you are`** — git identity isn't set. This repo's local
  identity was configured once via `git config user.name` / `git config
  user.email` (scoped to this repository only, not machine-wide); if it's
  ever missing, re-run those two commands from the project root.
- **Accidentally staged a generated file** (e.g. `mlruns/` or
  `data/raw/support_tickets_raw.csv`) — unstage it and confirm `.gitignore`
  covers it:

  ```powershell
  git restore --staged <path>
  git check-ignore -v <path>
  ```

  If `git check-ignore` prints nothing, the path isn't covered — add a rule
  to `.gitignore` before committing again.

---

## Quick-Reference Command Summary

```powershell
# Step 1 -- infrastructure check
docker version
docker compose up -d
docker compose ps

# Step 2 / 3 -- Airflow (http://localhost:8081) and MLflow (http://localhost:5001)
# are browser-driven; no additional commands required.

# Step 4 -- local Streamlit UI
cd C:\Samira\MLOPS_projects\project2
.\.venv\Scripts\Activate.ps1
$env:BACKEND_BASE_URL = "http://localhost:8001"
streamlit run frontend/streamlit_app.py

# Step 5 -- direct API test
$body = @{ raw_text = "Sample uncleaned support ticket text goes here." } | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:8001/classify" -Method Post -Body $body -ContentType "application/json"

# Step 6 -- regenerate the Evidently drift report after adding new-style tickets
docker compose run --rm trainer python /opt/airflow/project/monitoring/evidently/generate_drift_report.py

# Section 3 -- one-time remote setup (Step 3.2)
git remote add origin https://github.com/<your-username>/<your-repo-name>.git
git push -u origin main

# Section 3 -- day-to-day pull/commit/push loop (Step 3.3)
git pull
git status
git add <specific files or folders>
git commit -m "Describe why this change was made"
git pull
git push

# Section 3 -- feature branch + PR flow (Step 3.4)
git checkout -b feature/<short-description>
git push -u origin feature/<short-description>
```
