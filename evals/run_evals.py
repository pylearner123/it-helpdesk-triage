import argparse
import time
from dataclasses import dataclass
from pydantic_evals import Case, Dataset
from pydantic_evals.evaluators import Evaluator, EvaluatorContext
from app.ai.decide import decide
from app.ai.schemas import Decision
from evals.golden_emails import GOLDEN_EMAILS
@dataclass
class SectionMatches(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return ctx.output.section == ctx.expected_output["section"]
@dataclass
class ActionMatches(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return ctx.output.action == ctx.expected_output["action"]
@dataclass
class ProposedActionMatches(Evaluator):
    """Fix #4: verify the deterministic proposed_action, not just section and action."""
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return ctx.output.proposed_action == ctx.expected_output["proposed_action"]
def run_with_retry(raw_email: str, max_retries: int = 4) -> Decision:
    for attempt in range(max_retries):
        try:
            return decide(raw_email)
        except Exception as exc:
            msg = str(exc)
            retryable = "429" in msg or "503" in msg or "UNAVAILABLE" in msg or "RESOURCE_EXHAUSTED" in msg
            if not retryable or attempt == max_retries - 1:
                raise
            wait = 20 * (attempt + 1)
            print(f"[retry {attempt + 1}/{max_retries}] API busy/rate-limited, waiting {wait}s...")
            time.sleep(wait)
    raise RuntimeError("unreachable")
def main() -> None:
    parser = argparse.ArgumentParser(description="Run golden email evals.")
    parser.add_argument("--filter", dest="pattern", default="", help="Only run cases containing this substring")
    parser.add_argument("--limit", type=int, default=0, help="Max number of cases to run (0 = all)")
    parser.add_argument("--delay", type=float, default=12.0, help="Seconds between cases (free tier: 15 RPM)")
    args = parser.parse_args()
    selected = [c for c in GOLDEN_EMAILS if args.pattern.lower() in c["name"].lower()]
    if args.limit > 0:
        selected = selected[: args.limit]
    if not selected:
        print("No cases matched.")
        return
    def run_pipeline(raw_email: str) -> Decision:
        decision = run_with_retry(raw_email)
        if args.delay > 0:
            time.sleep(args.delay)
        return decision
    dataset = Dataset(
        name=f"golden-emails-{len(selected)}",
        cases=[
            Case(
                name=case["name"],
                inputs=case["email"],
                expected_output={
                    "section": case["section"],
                    "action": case["action"],
                    "proposed_action": case["proposed_action"],
                },
            )
            for case in selected
        ],
        evaluators=[SectionMatches(), ActionMatches(), ProposedActionMatches()],
    )
    report = dataset.evaluate_sync(run_pipeline, max_concurrency=1)
    report.print(include_input=False, include_output=True, include_durations=False)
if __name__ == "__main__":
    main()