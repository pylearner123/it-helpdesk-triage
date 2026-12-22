import pytest

from app.ai.agent import FORBIDDEN_REPLY_PATTERN
from app.ai.rules import resolve_issue
from app.ai.schemas import Issue


@pytest.mark.parametrize(
    ("issue", "expected"),
    [
        (Issue(problem="forgotten-password", employee_id="EMP-1042"), "send-reset-link"),
        (Issue(problem="forgotten-password"), "ask-details"),
        (Issue(problem="account-locked", employee_id="EMP-1042"), "unlock-account"),
        (Issue(problem="account-locked"), "ask-details"),
        (Issue(problem="vpn-or-wifi", basic_checks_done=False), "basic-checks"),
        (Issue(problem="vpn-or-wifi", basic_checks_done=True), "assign-network-team"),
        (Issue(problem="hardware-fault", asset_tag="AST-2048"), "dispatch-technician"),
        (Issue(problem="hardware-fault"), "ask-details"),
        (Issue(problem="software-or-access", manager_approval_given=True), "grant-access"),
        (Issue(problem="software-or-access", manager_approval_given=False), "ask-details"),
    ],
)
def test_resolve_issue(issue: Issue, expected: str) -> None:
    assert resolve_issue(issue) == expected


@pytest.mark.parametrize(
    ("text", "should_match"),
    [
        ("I am an AI assistant.", True),
        ("This uses artificial intelligence.", True),
        ("According to our Knowledge Base, try restarting.", True),
        ("J'ai un probleme avec mon VPN.", False),
        ("Ho provato ai miei colleghi a scrivere.", False),
        ("Please share your employee ID.", False),
    ],
)
def test_forbidden_reply_regex(text: str, should_match: bool) -> None:
    assert bool(FORBIDDEN_REPLY_PATTERN.search(text)) is should_match
