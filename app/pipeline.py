import logging
from email.utils import parseaddr

from app import db
from app.ai.decide import decide
from app.gmail import (
    ESCALATED_LABEL,
    PROCESSED_LABEL,
    Gmail,
    format_thread,
    get_body,
    get_headers,
    has_attachments,
    has_reply_to,
)
from app.guards import skip_reason

logger = logging.getLogger(__name__)
MAX_ATTEMPTS = 3


def handle_message(gmail: Gmail, message_id: str) -> None:
    event = db.start_event(message_id)
    if event is None:
        # Fix #1: do NOT label ai-processed here, because another worker may still be running
        # or this message may need stale-claim recovery later.
        logger.info("%s already claimed or handled; skipping without labeling", message_id)
        return
    try:
        status, result = process(gmail, message_id)
        db.finish_event(event["id"], status, result)
        # Fix #1: label only after finish_event commits status='processed' or 'skipped'.
        if status in ("processed", "skipped"):
            gmail.add_label(message_id, PROCESSED_LABEL)
        logger.info("%s %s %s", message_id, status, result)
    except Exception as error:
        db.fail_event(event["id"], str(error))
        if event["attempts"] >= MAX_ATTEMPTS:
            # Fix #1: after the final failed attempt, route to human and stop retrying.
            gmail.add_label(message_id, ESCALATED_LABEL)
            gmail.add_label(message_id, PROCESSED_LABEL)
        raise


def process(gmail: Gmail, message_id: str) -> tuple[str, dict]:
    message = gmail.get_message(message_id)
    headers = get_headers(message)

    reason = skip_reason(message, headers, gmail.address)
    if reason:
        return "skipped", {"reason": reason}

    sender = parseaddr(headers.get("from", ""))[1]
    ticket_id = db.upsert_ticket(message["threadId"], sender, headers.get("subject", ""))
    db.save_message(ticket_id, message_id, "in", sender, get_body(message))

    thread = gmail.get_thread(message["threadId"])
    if gmail.is_escalated(thread):
        # A technician owns this thread until they remove the needs-human label.
        return "skipped", {"reason": "thread is escalated"}

    # Fix #2: check if we already sent a reply referencing this Message-ID before sending.
    rfc_message_id = headers.get("message-id", "")
    if has_reply_to(thread, rfc_message_id, gmail.address):
        return "skipped", {"reason": "already replied"}

    decision = decide(format_thread(thread, gmail.address), has_attachments(message))

    sent = gmail.send_reply(message, decision.reply)
    db.save_message(ticket_id, sent["id"], "out", gmail.address, decision.reply)
    if decision.action == "escalate":
        gmail.add_label(message_id, ESCALATED_LABEL)
        db.update_ticket(ticket_id, "escalated", decision.section, decision.proposed_action)
    else:
        db.update_ticket(ticket_id, "answered", decision.section)
    return "processed", decision.model_dump()
