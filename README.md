# LLM Observability Stack: Langfuse, Helicone, Arize Phoenix, OpenLLMetry

A survey of four LLM observability tools, with two of them (Langfuse and Arize Phoenix) run locally to trace a simulated agent run.

This is the third piece in a series on LLM system safety: guardrails (prevention), red-teaming (verification) and observability (operation).

## What this project covers

- A comparison of the four tools on trace schema, self-hostability, PII handling, evaluation integration and OpenTelemetry alignment.
- A traced agent run on a self-hosted Langfuse, including a PII masking test.
- The same run traced on a local Arize Phoenix.
- A short recommendation for three kinds of team: a self-hosted compliance team, a cost-sensitive startup and a vendor-locked enterprise.

The full write-up is in **[report.md](report.md)**.

## Repository contents

| File | Purpose |
|---|---|
| `report.md` | The report: matrix, traced run, recommendations, limitations |
| `trace_demo.py` | Simulated weather agent traced to Langfuse (`--mask` hides emails and phone numbers) |
| `phoenix_demo.py` | The same run sent to Phoenix as OpenTelemetry spans |
| `set_secrets.sh` | Replaces the placeholder secrets in Langfuse's `docker-compose.yml` with random values |
| `.env.example` | Template for the Langfuse keys (the real `.env` is not committed) |
| `screenshots/` | Evidence from both tools |

## How to reproduce

The model's replies, token counts and costs in the demos are simulated, so no model API key is needed.

**Langfuse (self-hosted)**

```bash
git clone https://github.com/langfuse/langfuse.git ~/langfuse
bash set_secrets.sh                 # edits ~/langfuse/docker-compose.yml, keeps a .bak copy
cd ~/langfuse && docker compose up -d
```

Open `http://localhost:3000`, create an account, organisation and project, then create API keys and copy `.env.example` to `.env` with your keys.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install langfuse python-dotenv
python trace_demo.py          # normal run
python trace_demo.py --mask   # run with client-side PII masking
```

**Arize Phoenix**

```bash
python3 -m venv ~/phoenix-venv && source ~/phoenix-venv/bin/activate
pip install arize-phoenix
phoenix serve                 # keep running; UI at http://localhost:6006
```

In a second terminal:

```bash
source .venv/bin/activate
pip install arize-phoenix-otel
python phoenix_demo.py
```

## Findings in brief

- The four tools are different kinds of thing: Langfuse and Phoenix are platforms, OpenLLMetry is instrumentation and Helicone is a proxy.
- Integration style shapes the trace: platforms and instrumentation capture a tree of steps, while a proxy sees individual requests.
- PII protection is not automatic. Masking in the application worked in the Langfuse test; server-side masking needs a paid licence, according to a third-party comparison.
- Helicone was reported to be in maintenance mode from March 2026, so it is not recommended for new deployments.

## Limitations

- The model was simulated, so neither run shows a tool counting tokens or calculating cost itself.
- Only Langfuse and Phoenix were run. Helicone and OpenLLMetry are assessed from documentation only.
- Phoenix was run as a Python package; its Docker image could not be downloaded on my connection and was not tested.
- The masking test used simple patterns on fake data and would miss names and unusual formats.

## Security note

Never commit `.env`, the edited Langfuse `docker-compose.yml` or its `.bak` file. They hold keys or secrets. `.gitignore` excludes `.env` and the virtual environments.