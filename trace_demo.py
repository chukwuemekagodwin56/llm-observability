"""Simulated agent run traced to Langfuse. No model API key needed.

The model replies, token counts and costs are made-up demo values.
Run:  python trace_demo.py         (no masking)
      python trace_demo.py --mask  (hides emails and phone numbers)
"""
import re
import sys

from dotenv import load_dotenv
from langfuse import Langfuse

load_dotenv()

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"\+?\d[\d ]{8,}\d")


def mask(*, data, **kwargs):
    if isinstance(data, str):
        return PHONE.sub("[PHONE]", EMAIL.sub("[EMAIL]", data))
    if isinstance(data, dict):
        return {key: mask(data=value) for key, value in data.items()}
    if isinstance(data, list):
        return [mask(data=item) for item in data]
    return data


langfuse = Langfuse(mask=mask if "--mask" in sys.argv else None)

# Fake personal data, used only to test masking
question = "Weather in Lagos? Email it to ada@example.com or call +234 800 000 0000."

with langfuse.start_as_current_observation(as_type="agent", name="weather-agent", input=question) as agent:
    with langfuse.start_as_current_observation(
        as_type="generation", name="choose-tool", model="demo-model", input=question
    ) as step:
        step.update(
            output="Call get_weather(city='Lagos')",
            usage_details={"input": 32, "output": 9},
            cost_details={"input": 0.000032, "output": 0.000018},
        )

    with langfuse.start_as_current_observation(as_type="tool", name="get_weather", input={"city": "Lagos"}) as tool:
        weather = {"temp_c": 31, "sky": "hazy"}
        tool.update(output=weather)

    with langfuse.start_as_current_observation(
        as_type="generation", name="write-answer", model="demo-model", input=weather
    ) as step:
        answer = "Lagos is hazy at 31°C. I will send this to ada@example.com."
        step.update(
            output=answer,
            usage_details={"input": 48, "output": 18},
            cost_details={"input": 0.000048, "output": 0.000036},
        )

    agent.update(output=answer)

langfuse.flush()
print("Trace sent. Open http://localhost:3000")