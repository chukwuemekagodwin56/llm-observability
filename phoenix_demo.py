"""Same simulated weather-agent run as trace_demo.py, sent to a local Arize Phoenix.

Uses OpenTelemetry spans with OpenInference attribute names. No model API key needed.
The model replies and token counts are made-up demo values.
"""
from phoenix.otel import register

tracer_provider = register(
    project_name="observability-demo",
    endpoint="http://localhost:6006/v1/traces",
    protocol="http/protobuf",
)
tracer = tracer_provider.get_tracer("phoenix-demo")

question = "Weather in Lagos? Email it to ada@example.com or call +234 800 000 0000."

with tracer.start_as_current_span("weather-agent") as agent:
    agent.set_attribute("openinference.span.kind", "AGENT")
    agent.set_attribute("input.value", question)

    with tracer.start_as_current_span("choose-tool") as step:
        step.set_attribute("openinference.span.kind", "LLM")
        step.set_attribute("llm.model_name", "demo-model")
        step.set_attribute("input.value", question)
        step.set_attribute("output.value", "Call get_weather(city='Lagos')")
        step.set_attribute("llm.token_count.prompt", 32)
        step.set_attribute("llm.token_count.completion", 9)
        step.set_attribute("llm.token_count.total", 41)

    with tracer.start_as_current_span("get_weather") as tool:
        tool.set_attribute("openinference.span.kind", "TOOL")
        tool.set_attribute("tool.name", "get_weather")
        tool.set_attribute("input.value", '{"city": "Lagos"}')
        tool.set_attribute("output.value", '{"temp_c": 31, "sky": "hazy"}')

    with tracer.start_as_current_span("write-answer") as step:
        step.set_attribute("openinference.span.kind", "LLM")
        step.set_attribute("llm.model_name", "demo-model")
        step.set_attribute("input.value", '{"temp_c": 31, "sky": "hazy"}')
        answer = "Lagos is hazy at 31°C. I will send this to ada@example.com."
        step.set_attribute("output.value", answer)
        step.set_attribute("llm.token_count.prompt", 48)
        step.set_attribute("llm.token_count.completion", 18)
        step.set_attribute("llm.token_count.total", 66)

    agent.set_attribute("output.value", answer)

tracer_provider.force_flush()
print("Trace sent. Open http://localhost:6006")