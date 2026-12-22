import pytest

from app.gmail import has_reply_to, strip_quoted
from app.guards import skip_reason

OWN = "helpdesk@example.com"


@pytest.mark.parametrize(
    ("message", "headers", "expected"),
    [
        ({"labelIds": ["SENT"]}, {"from": "user@example.com"}, "sent by us"),
        ({"labelIds": ["INBOX"]}, {"from": "Helpdesk <helpdesk@example.com>"}, "from our own address"),
        ({"labelIds": ["INBOX"]}, {"from": "u@example.com", "auto-submitted": "auto-replied"}, "auto-submitted: auto-replied"),
        ({"labelIds": ["INBOX"]}, {"from": "u@example.com", "auto-submitted": "no"}, None),
        ({"labelIds": ["INBOX"]}, {"from": "u@example.com", "precedence": "bulk"}, "bulk or list mail"),
        ({"labelIds": ["INBOX"]}, {"from": "u@example.com", "precedence": "list"}, "bulk or list mail"),
        ({"labelIds": ["INBOX"]}, {"from": "u@example.com"}, None),
    ],
)
def test_skip_reason(message: dict, headers: dict[str, str], expected: str | None) -> None:
    assert skip_reason(message, headers, OWN) == expected


def test_has_reply_to_detects_existing_reply() -> None:
    thread = {
        "messages": [
            {
                "labelIds": ["INBOX"],
                "payload": {
                    "headers": [
                        {"name": "From", "value": "user@example.com"},
                        {"name": "Message-ID", "value": "<msg-1@example.com>"},
                    ]
                },
            },
            {
                "labelIds": ["SENT"],
                "payload": {
                    "headers": [
                        {"name": "From", "value": OWN},
                        {"name": "In-Reply-To", "value": "<msg-1@example.com>"},
                    ]
                },
            },
        ]
    }
    assert has_reply_to(thread, "<msg-1@example.com>", OWN) is True
    assert has_reply_to(thread, "<msg-2@example.com>", OWN) is False


def test_strip_quoted_drops_reply_history() -> None:
    raw = "My VPN still fails.\n\nOn Tue, Dec 22, 2026 at 10:00 AM Support wrote:\n> Old line"
    assert strip_quoted(raw) == "My VPN still fails."
