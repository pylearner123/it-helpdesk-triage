from typing import Literal

from pydantic import BaseModel, Field

Section = Literal[
    "accounts-and-passwords",
    "network-and-vpn",
    "hardware",
    "software-and-access",
    "other",
]


class Classification(BaseModel):
    section: Section
    language: str = Field(description="Language of the latest user message, e.g. English")
    needs_human: bool = Field(description="True when an always-escalate rule applies")
    reason: str = Field(description="One sentence explaining the classification")


class Issue(BaseModel):
    problem: Literal[
        "forgotten-password",
        "account-locked",
        "vpn-or-wifi",
        "hardware-fault",
        "software-or-access",
    ]
    employee_id: str | None = Field(
        default=None, description="Employee ID if provided, e.g. EMP-1042"
    )
    asset_tag: str | None = Field(
        default=None, description="Device asset tag if provided, e.g. AST-2048"
    )
    basic_checks_done: bool = Field(
        default=False,
        description="True when the user already tried restarting Wi-Fi, VPN, or the laptop",
    )
    manager_approval_given: bool = Field(
        default=False,
        description="True when the user states manager approval has been given",
    )


class AgentReply(BaseModel):
    action: Literal["reply", "escalate"]
    reply: str = Field(description="Plain-text email to the user")
    reasoning: str = Field(description="Which knowledge base entries you used, and why")
    enough_information: bool = Field(
        description="True when the knowledge base answers the question"
    )
    promises_an_action: bool = Field(
        description="True if the reply claims or promises an action was already done or will be done by a deadline"
    )
    issue: Issue | None = Field(
        default=None,
        description="Fill in ONLY when the user reports an actual fault, lockout, forgotten password, or access/software request. MUST be null for policy, eligibility, or general how-to questions (e.g. asking whether something is allowed).",
    )


class Decision(BaseModel):
    action: Literal["reply", "escalate"]
    section: str
    reply: str
    reason: str
    proposed_action: str | None = None
    latency_ms: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
