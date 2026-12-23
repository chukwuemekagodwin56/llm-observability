# LLM Observability Stack: Langfuse, Helicone, Arize Phoenix, OpenLLMetry

**Date:** 22 December 2026
**Scope:** survey of four LLM observability tools, with one (Langfuse) stood up locally and used to trace a simulated agent run.

## Summary

Observability is the "during" layer of an LLM system: guardrails prevent problems, red-teaming verifies the system, and observability shows what a running system is doing and what went wrong.

The four tools are not four versions of the same thing:

- **Langfuse** and **Arize Phoenix** are platforms: they receive, store and display traces, and add evaluation features.
- **OpenLLMetry** is instrumentation: it makes your code emit OpenTelemetry traces, which you send to a backend of your choice.
- **Helicone** is a proxy: your LLM calls pass through it, and it logs them as they go.

Three findings matter most:

1. **Integration style decides the trace schema.** A platform that receives spans sees a tree of steps. A proxy sees individual requests, so step-level structure depends on extra headers.
2. **PII protection is not on by default.** OpenLLMetry records prompts and completions unless you switch that off. Langfuse's client-side masking works, but its server-side masking needs a paid licence key.
3. **Ownership changed in 2026 for all four tools**, which matters for a long-lived choice (see "Ownership and maintenance risk").

## Comparison matrix

Cells marked *(tested)* were confirmed in my local runs of Langfuse and Phoenix. Everything else comes from vendor documentation and secondary sources, not hands-on testing.

| | **Langfuse** | **Arize Phoenix** | **Helicone** | **OpenLLMetry** |
|---|---|---|---|---|
| **What it is** | Platform: traces, evals, prompts, dashboards | Platform: traces, evals, experiments | Proxy and gateway with logging | Instrumentation library (no storage or UI) |
| **Trace schema** | Tree of observations (agent, generation, tool). Records input, output, model, token usage, cost, latency *(tested)* | OpenTelemetry spans using OpenInference conventions for LLM, retrieval and embedding spans. Agent, LLM and tool spans with prompts, completions and token counts *(tested)* | One logged record per proxied request (prompt, response, tokens, cost, latency). Sessions group requests via headers | OpenTelemetry spans with `gen_ai.*` attributes for prompts, completions and token use |
| **Self-hostability** | Yes. Docker Compose runs web, worker, Postgres, ClickHouse, Redis and MinIO *(tested)*. Core is MIT; `ee/` directories have a separate licence | Yes. Ran locally as a Python package (`pip install arize-phoenix`, then `phoenix serve`) *(tested)*; a Docker image also exists but was not tested. Licence is Elastic License 2.0 (source-available, not OSI open source) | Yes. Apache 2.0, via Docker or Helm. Needs dashboard, API/proxy server, Postgres, ClickHouse and S3-compatible storage | Not applicable: nothing to host. Library is Apache 2.0. You choose the backend |
| **PII handling** | Client-side `mask` function in the SDK *(tested)*. Server-side masking and retention policies need an Enterprise/Government licence key | OpenInference supports hiding inputs and outputs through configuration (*not verified in this research*). Data-retention policies built in | `Helicone-Omit-Request` and `Helicone-Omit-Response` headers keep bodies out of logs. The proxy still sees raw traffic in transit | Content is logged **by default**. `TRACELOOP_TRACE_CONTENT=false` turns it off globally, and it can be re-enabled per workflow |
| **Eval integration** | LLM-as-a-judge, code evaluators, annotation queues, datasets, experiments. Evaluators can run on production traces | Evals library (LLM, code and decision evaluators), datasets, experiments | Eval scores shown in the dashboard; less evaluation tooling than the two platforms | None of its own. Evaluation depends on the backend you send traces to |
| **OpenTelemetry alignment** | Receives OTLP over HTTP at `/api/public/otel` (not gRPC). Maps `gen_ai.*` attributes and known instrumentation scopes | Built on OpenTelemetry (OTLP) with the OpenInference extension | Not OTel-native. Can ingest OTel via an OpenLLMetry async integration | OpenTelemetry-native. Its AI semantic conventions were contributed to OpenTelemetry |
| **Status at time of writing** | Active | Active | **Maintenance mode** since March 2026 | Active |

## Interpreting the schema differences

The tools record almost the same facts (prompt, completion, tokens, cost, latency) but organise them differently, and that changes what you can answer later.

- **Tree versus flat record.** In Langfuse, one agent run is one trace containing steps, so you can ask which step was slow or expensive. A proxy like Helicone only sees requests leaving your app, so it cannot see the tool call or any logic between model calls unless you add session headers.
- **Two naming conventions.** Phoenix uses OpenInference attribute names; OpenLLMetry uses `gen_ai.*` names that follow the OpenTelemetry direction. Langfuse accepts both families. Moving traces between tools is therefore easy in principle, but dashboards and queries built on one naming scheme may need rewriting.
- **The proxy sits in the request path.** If Helicone is slow or down, live traffic is affected, not just telemetry. Langfuse, Phoenix and OpenLLMetry observe from the side, so an outage there does not block model calls.
- **"Logs everything" is a risk as well as a feature.** OpenLLMetry's default of recording full prompts and completions is useful for debugging and a liability for sensitive data. The right default depends on the team.

## Traced agent run (Langfuse, self-hosted)

**Setup.** Langfuse ran locally through its Docker Compose file in WSL2 Ubuntu, with the default placeholder secrets replaced by random values. A Python script (`trace_demo.py`) sent one traced run using the Langfuse Python SDK.

**What the run contains.** The "agent" answers a weather question in three steps. The model's replies were simulated, so no model API was called.

```
weather-agent  (agent)
├── choose-tool   (generation)  input 32 tokens, output 9 tokens, cost $0.000050
├── get_weather   (tool)        input {city: Lagos}, output {temp_c: 31, sky: hazy}
└── write-answer  (generation)  input 48 tokens, output 18 tokens, cost $0.000084
```

Totals: 80 input tokens, 27 output tokens, $0.000134. The token counts and costs were supplied by the script, not measured by Langfuse.

**Screenshots** (taken from the Langfuse Tracing view):

![Step tree of the traced run](screenshots/1-tree.png)

![Tokens and cost for a model step](screenshots/2-cost.png)

**PII masking test.** The question contained a fake email address and phone number. The script ran twice, without and with a client-side masking function that replaces emails with `[EMAIL]` and phone numbers with `[PHONE]`.

Without masking:

![Unmasked input](screenshots/3a-unmasked.png)

With masking:

![Masked input](screenshots/3b-masked.png)

**What this shows.** Masking happens in the application before data leaves for Langfuse, so the stored trace never contains the raw values. It also means every team must apply the function in every service. Server-side enforcement, which would catch what a service forgot to mask, requires a paid licence key.

## Second tool: Arize Phoenix (local)

**Setup.** Phoenix (package version 23.2.0) ran locally as a Python package in its own virtual environment, started with `phoenix serve` on port 6006, next to Langfuse. I first tried the Docker image, but the download kept failing on my connection, so the Docker route was not tested. A second script (`phoenix_demo.py`) sent the same simulated weather-agent run as plain OpenTelemetry spans, using OpenInference attribute names (span kinds AGENT, LLM and TOOL, plus prompt, completion and token-count attributes).

**What differed from Langfuse.**

- **Setup effort.** Phoenix started with one command in a single process, against six services for Langfuse. The install pulled in many Python dependencies and took several retries on a slow connection, but for a quick local trial it was still the lighter option.
- **Instrumentation.** The script used standard OpenTelemetry calls with attribute names set by hand, instead of a vendor SDK with dedicated "generation" and "tool" types. The same spans could be sent to any OpenTelemetry backend that understands those attributes.
- **Cost.** I supplied token counts but no cost values. Phoenix works costs out from its own model price table, and "demo-model" is not a real model, so this run does not show Phoenix's cost tracking.
- **PII.** I did not repeat the masking test on Phoenix, so its PII row stays documentation-based.

![Phoenix trace tree](screenshots/4-phoenix-tree.png)

![Phoenix span details](screenshots/5-phoenix-span.png)

## Recommendations by team context

**Self-hosted compliance team: Langfuse.** Its MIT core and full self-hosting keep trace data inside your network, and it accepts OpenTelemetry, so instrumentation is not locked in. Plan for two gaps: server-side masking needs a licence key, and regular-expression masking misses things such as personal names (my test covered only emails and phone numbers). Pair it with OpenLLMetry content controls and a review of what gets recorded. Phoenix is a lighter alternative if its Elastic licence is acceptable to your legal team.

**Cost-sensitive startup: start with Phoenix or Langfuse Cloud's free tier, instrumented through OpenTelemetry.** Phoenix runs as a single service, which makes it cheap to operate (I did not test a production database setup). Langfuse Cloud's free tier (50,000 counted units per month) avoids running servers at all. Instrument with OpenLLMetry or OpenInference so you can switch backends later. Avoid starting a new deployment on Helicone given its maintenance status.

**Vendor-locked enterprise: keep your existing monitoring vendor and emit OpenTelemetry.** Use OpenLLMetry to send LLM traces into the collector and platform you already run, and add Langfuse or Phoenix only if you need LLM-specific evaluation. This respects the existing contract while keeping the instrumentation portable.

## Ownership and maintenance risk

Secondary sources report that 2026 brought ownership changes across this category: Helicone moved to Mintlify and entered maintenance mode in March 2026; Langfuse was acquired by ClickHouse; Traceloop (OpenLLMetry's maintainer) by ServiceNow; and Arize (Phoenix) by Dynatrace. I could confirm the Helicone status from several sources. The other three acquisitions come from one secondary article and should be checked against vendor announcements before being relied on. The practical lesson is the same either way: build on OpenTelemetry so the backend can be replaced.

## Limitations

- **Simulated model.** No real model was called in either run. Token counts (and costs, for Langfuse) were written into the scripts, so neither run shows a tool counting tokens or calculating cost from a pricing table.
- **Only Langfuse and Phoenix were run.** Helicone and OpenLLMetry were assessed from documentation and secondary sources, so their matrix cells are untested claims. Phoenix was tested only for trace display, run as a Python package; the Docker image, masking, cost tracking and evaluation were not tested.
- **One small trace.** I did not test load, long agent runs, trace-sending overhead or the proxy's added latency.
- **Narrow masking test.** The masking function used simple patterns on fake data. It would not catch names, addresses or unusual formats.
- **Unverified items.** Phoenix's PII configuration is marked unverified. The three acquisitions other than Helicone rest on a single secondary source.
- **Setup trouble.** The first Langfuse start-up failed on image-download timeouts and was retried, and the Phoenix Docker image could not be downloaded at all, so Phoenix was installed with pip instead. These are network issues on my side, not findings about the tools.
- **Licence details.** Licence statements come from repository and vendor documentation and should be rechecked with the legal team before a real adoption.

## Sources

- Langfuse OpenTelemetry integration: https://langfuse.com/integrations/native/opentelemetry
- Langfuse self-hosting and Docker Compose: https://langfuse.com/self-hosting
- Langfuse vs Phoenix comparison (licences, masking, retention): https://dev.to/devtoaaron/langfuse-vs-phoenix-open-source-llm-observability-10ji
- Migration guide, Phoenix to Langfuse: https://langfuse.com/resources/engineering/migrate-from-phoenix
- Arize Phoenix repository: https://github.com/Arize-ai/phoenix
- Phoenix self-hosting walkthrough: https://exe.dev/deploy/arize-phoenix
- Helicone headers reference: https://docs.helicone.ai/helicone-headers
- Helicone self-hosting components: https://railway.com/deploy/helicone-v202508-llm-observability-gatew
- Helicone status and licence: https://www.morphllm.com/ai-agent-observability-tools
- OpenLLMetry repository: https://github.com/traceloop/openllmetry
- OpenLLMetry content-tracing controls: https://www.traceloop.com/docs/openllmetry/privacy/traces
- 2026 ownership changes: https://classicdba.com/generative-ai/who-owns-your-llm-observability-tool-the-2026-consolidation-the-arize-deal-and-how-to-stay-portable-october-2026