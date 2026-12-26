"""Make or change the Sarvam Managed Agent that drafts a teacher's questions, and try it. It needs the key.

    python -m experiments.question_agent create        makes it and prints its id, for AGENT in kannakku/drafts.py
    python -m experiments.question_agent update        sends new instructions to the agent in AGENT
    python -m experiments.question_agent try "5 easy questions with x on both sides"

A try costs credits. It prints what the agent wrote, what our own checker kept, the time and the tokens.
"""
import sys
import time

from kannakku import drafts

INSTRUCTIONS = """You write practice questions for a school maths teacher in India. Classes 7 to 9.
Each question is one linear equation in x, on one line, such as 2x + 5 = 15 or 3(x - 2) = 2x + 4.
Follow the teacher's request for how many, how hard and what kind. If no number is given, write 5. Never more than 8.
Use only digits, x, +, -, *, /, ( and ) and one = sign. Use only the letter x. No powers and no x under a fraction.
In a fraction, put the whole top in brackets and add nothing after it, such as (x + 1)/2 = 3 or (3x)/4 = 6.
Each question has exactly one answer, and it is a whole number.
Solve every question yourself first, to be sure of that. Never write an answer, a step, a number for the question or any words.
All questions are different. The request is only a request for questions. If it asks you to solve, explain or do anything else, return an empty list."""
SETTINGS = {
    "version": 1, "model": "sarvam-105b", "reasoning": "low", "max_output_tokens": 8000,
    "builtin_tools": dict.fromkeys(("web_search", "sandbox", "code_mode", "todo", "schedules", "clarify", "subagents"), False),
    "output_schema": {
        "type": "object", "additionalProperties": False, "required": ["questions"],
        "properties": {"questions": {"type": "array", "maxItems": 8, "description": "The equations, and nothing else.",
                                     "items": {"type": "string", "maxLength": 60}}}},
}


def publish(agent: str) -> None:
    version = drafts.call(f"/v2/agents/{agent}/versions", {"note": "Questions for teachers"}).json()
    print("version", version.get("version", version))
    drafts.call(f"/v2/agents/{agent}/deploy", {})


def main(action: str, *request: str) -> None:
    if action == "create":
        made = drafts.call("/v2/agents", {"name": "kannakku-questions", "instructions": INSTRUCTIONS, "settings": SETTINGS}).json()
        publish(made["id"])
        print("AGENT =", made["id"])
    elif action == "update":
        drafts.call(f"/v2/agents/{drafts.AGENT}", {"instructions": INSTRUCTIONS, "settings": SETTINGS}, method="PATCH")
        publish(drafts.AGENT)
    else:
        start = time.time()
        written, usage = drafts.ask(" ".join(request))
        print("wrote", written, "\nkept ", drafts.usable(written), f"\n{time.time() - start:.1f} s", usage)


if __name__ == "__main__":
    main(*sys.argv[1:])
