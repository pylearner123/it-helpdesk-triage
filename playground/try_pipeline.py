import sys
from pathlib import Path

import nest_asyncio

sys.path.append(str(Path(__file__).resolve().parents[1]))

nest_asyncio.apply()
from app.ai.decide import decide

question = (
    "Subject: Laptop screen cracked\n\n"
    "Customer (Maya Patel <maya@example.com>):\n"
    "Hi, my laptop screen cracked this morning. Asset tag is AST-2048."
)
decision = decide(question)
print(decision.model_dump_json(indent=2))
