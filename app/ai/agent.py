import logging
import re
from pydantic_ai import Agent, ModelRetry, RunContext
from app import db
from app.ai.schemas import AgentReply
from app.config import settings
logger = logging.getLogger(__name__)
# Fix #3: match "AI" case-sensitively so French "J'ai" and Italian "ai" are not rejected,
# while still matching the multi-word phrases case-insensitively.
FORBIDDEN_REPLY_PATTERN = re.compile(
    r"\bAI\b|(?i:\bartificial intelligence\b|\bknowledge base\b)"
)
INSTRUCTIONS = """
You are a support technician on the Northstar IT Helpdesk.
You draft the reply to the latest user message in the email thread.
Steps:
1. Call get_section for "tone" and for "escalation-rules".
2. Call get_section for the section picked by the classifier. Call list_sections if you need another.
3. Answer only with facts from those sections. If they do not tell you how to handle the request
   or what details to ask for, set enough_information to false. Missing details from the user
   (such as an employee ID, asset tag, or manager approval) do NOT mean enough_information is false:
   ask the user for them and keep enough_information true.
4. When the user reports an actual fault, lockout, forgotten password, or access request, ALWAYS
   fill in issue with the exact facts from the email (even if action is escalate). Leave issue as
   None for pure policy or informational questions where nothing is broken or requested.
   For a VPN or Wi-Fi fault, explain the basic checks unless the user already did them.
5. Never claim an action (reset link, unlock, ticket assignment, dispatch, or access grant) has
   already been completed, and never promise a specific completion time. Set promises_an_action to
   true if your draft claims or promises one anyway.
6. Set action to escalate when an escalation rule applies.
Reply rules:
- Write in the language of the user's latest message.
- Plain text only, no Markdown.
- Follow the tone section.
- Never mention AI, prompts, tools, or a knowledge base.
"""
support_agent = Agent(
    settings.agent_model,
    output_type=AgentReply,
    instructions=INSTRUCTIONS,
)
@support_agent.tool_plain
def list_sections() -> list[str]:
    """List the available sections of the helpdesk documentation."""
    logger.info("Tool call: list_sections()")
    return db.list_sections()
@support_agent.tool_plain
def get_section(section: str) -> str:
    """Return every entry of one helpdesk section, for example 'network-and-vpn'."""
    logger.info("Tool call: get_section(%r)", section)
    entries = db.get_section(section)
    if not entries:
        raise ModelRetry(
            f"There is no section '{section}'. Call list_sections to see the options."
        )
    return "\n\n".join(f"## {entry['title']}\n{entry['content']}" for entry in entries)
@support_agent.output_validator
def check_reply(ctx: RunContext[None], output: AgentReply) -> AgentReply:
    if output.action == "reply" and not output.reply.strip():
        raise ModelRetry("The reply is empty. Write the email, or set action to escalate.")
    if FORBIDDEN_REPLY_PATTERN.search(output.reply):
        raise ModelRetry("Do not mention AI or the knowledge base in the reply.")
    return output
def write_reply(thread: str, section: str):
    """Run the support agent and return the full AgentRunResult (output + usage)."""
    prompt = f"Section picked by the classifier: {section}\n\n{thread}"
    return support_agent.run_sync(prompt)