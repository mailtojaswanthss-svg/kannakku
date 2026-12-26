"""Make or change the Sarvam Managed Agent that drafts a teacher's questions, and try it. It needs the key.

    python -m experiments.question_agent create        makes it and prints its id, for AGENT in kannakku/drafts.py
    python -m experiments.question_agent update        sends new instructions to the agent in AGENT
    python -m experiments.question_agent try "5 easy questions with x on both sides"

A try costs credits. It prints what the agent wrote, what our own checker kept, the time and the tokens.
"""
import sys
import time

from kannakku import drafts


def main(action: str, *request: str) -> None:
    if action == "create":
        print("AGENT =", drafts.make_agent())
    elif action == "update":
        drafts.call(f"/v2/agents/{drafts.AGENT}", {"instructions": drafts.INSTRUCTIONS, "settings": drafts.SETTINGS}, method="PATCH")
        drafts.publish(drafts.AGENT)
    else:
        start = time.time()
        written, usage = drafts.ask(" ".join(request))
        print("wrote", written, "\nkept ", drafts.usable(written), f"\n{time.time() - start:.1f} s", usage)


if __name__ == "__main__":
    main(*sys.argv[1:])
