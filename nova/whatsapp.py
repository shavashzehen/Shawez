from __future__ import annotations

from urllib.parse import quote_plus

from nova.memory import add_log


def build_whatsapp_web_link(phone_e164: str, message: str) -> str:
    """Return a WhatsApp Web URL for user-initiated send flow.

    This intentionally avoids background/hidden message sending.
    """

    cleaned = "".join(ch for ch in phone_e164 if ch.isdigit())
    url = f"https://web.whatsapp.com/send?phone={cleaned}&text={quote_plus(message)}"
    add_log("info", f"Prepared WhatsApp link for {cleaned}")
    return url
