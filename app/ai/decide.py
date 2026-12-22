import time
from app.ai.agent import write_reply
from app.ai.classifier import classify
from app.ai.rules import REPLY_ACTIONS, resolve_issue
from app.ai.schemas import Decision
# Fix #5: fixed, validated template instead of unvalidated free-text from the classifier.
ESCALATION_TEMPLATE = (
    "Hi,\n\n"
    "Thanks for reaching out. We received your message and a technician "
    "will follow up within one business day.\n\n"
    "Northstar IT Helpdesk"
)
def decide(thread: str, has_attachments: bool = False) -> Decision:
    """Run the AI steps for one email thread. The models propose, Python decides."""
    started = time.perf_counter()
    input_tokens = 0
    output_tokens = 0
    cls_run = classify(thread)
    classification = cls_run.output
    input_tokens += cls_run.usage.input_tokens
    output_tokens += cls_run.usage.output_tokens
    def finish(
        action: str,
        reply: str,
        reason: str,
        proposed_action: str | None = None,
    ) -> Decision:
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return Decision(
            action=action,
            section=classification.section,
            reply=reply,
            reason=reason,
            proposed_action=proposed_action,
            latency_ms=elapsed_ms,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
    def escalate(reason: str, proposed_action: str | None = None) -> Decision:
        return finish("escalate", ESCALATION_TEMPLATE, reason, proposed_action)
    if has_attachments:
        return escalate("The email has attachments")
    if classification.needs_human:
        return escalate(classification.reason)
    agent_run = write_reply(thread, classification.section)
    answer = agent_run.output
    input_tokens += agent_run.usage.input_tokens
    output_tokens += agent_run.usage.output_tokens
    proposed_action = resolve_issue(answer.issue) if answer.issue else None
    if answer.action == "escalate":
        return escalate(answer.reasoning, proposed_action=proposed_action)
    if not answer.enough_information:
        return escalate("The documentation does not answer this", proposed_action=proposed_action)
    if proposed_action is not None:
        if proposed_action not in REPLY_ACTIONS:
            return escalate(f"Next step: {proposed_action}", proposed_action=proposed_action)
        if answer.promises_an_action:
            return escalate("The reply claims or promises an action", proposed_action=proposed_action)
        return finish("reply", answer.reply, answer.reasoning, proposed_action=proposed_action)
    if answer.promises_an_action:
        return escalate("The reply claims or promises an action")
    return finish("reply", answer.reply, answer.reasoning)