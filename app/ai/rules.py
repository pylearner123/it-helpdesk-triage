from app.ai.schemas import Issue

# Actions where the bot replies directly so the user can try checks or send missing info.
REPLY_ACTIONS = {"basic-checks", "ask-details"}


def resolve_issue(issue: Issue) -> str:
    """Decide the proposed next step from structured issue facts. The model proposes, code decides."""
    if issue.problem == "forgotten-password":
        return "send-reset-link" if issue.employee_id else "ask-details"
    if issue.problem == "account-locked":
        return "unlock-account" if issue.employee_id else "ask-details"
    if issue.problem == "vpn-or-wifi":
        return "assign-network-team" if issue.basic_checks_done else "basic-checks"
    if issue.problem == "hardware-fault":
        return "dispatch-technician" if issue.asset_tag else "ask-details"
    if issue.problem == "software-or-access":
        return "grant-access" if issue.manager_approval_given else "ask-details"
    return "ask-details"
