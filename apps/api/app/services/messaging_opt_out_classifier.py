"""Deterministic classification for inbound messaging consent instructions."""

from __future__ import annotations

import re
from typing import Literal

ConsentInstruction = Literal[
    "global_opt_out",
    "promotional_opt_out",
    "ambiguous_hold",
    "restore",
    "none",
]

GLOBAL_STOP_KEYWORDS = {"stop", "stopall", "unsubscribe", "cancel", "end", "quit"}
# A whole reply that asks to stop, without courtesy words such as "please". Longer messages
# do not match, because "I never asked to opt out" and quoted footers contain the same words.
# "Cancel, thank you" can answer an appointment reminder, so CANCEL, END and QUIT count only alone.
GLOBAL_STOP_REPLIES = {
    "i want to opt out",
    "i want to unsubscribe",
    "i would like to opt out",
    "i would like to unsubscribe",
    "opt me out",
    "opt out",
    "optout",
    "remove me",
    "remove me from this list",
    "remove me from your list",
    "revoke",
    "stop",
    "stop messages",
    "stop messaging",
    "stop messaging me",
    "stop texting",
    "stop texts",
    "stop the messages",
    "stop the texts",
    "stop these messages",
    "stop these texts",
    "stopall",
    "unsubscribe",
    "unsubscribe me",
}
COURTESY_RE = re.compile(r"\b(?:please|pls|plz|thank you|thanks)\b")
RESTORE_KEYWORDS = {"start", "unstop"}
PROMOTIONAL_TERMS = {
    "ad",
    "ads",
    "campaign",
    "marketing",
    "offer",
    "offers",
    "promotion",
    "promotional",
    "referral bonus",
}
REVOCATION_SIGNALS = (
    "stop",
    "unsubscribe",
    "opt out",
    "do not send",
    "dont send",
    "no more",
    "remove me",
)
GLOBAL_REVOCATION_PHRASES = (
    "stop all message",
    "stop texting me",
    "dont send me any more text",
    "do not send me any more text",
    "remove me from all message",
    "no more text",
    "opt me out of all",
    "dont contact me",
    "do not contact me",
    "dont text this number",
    "do not text this number",
)
AMBIGUOUS_REVOCATION_PHRASES = (
    "stop this",
    "stop these",
    "dont want this",
    "dont want these",
    "not interested in this",
)


_NON_ALNUM_RUN_RE = re.compile(r"[^a-z0-9]+")
_PUNCTUATION_RUN_RE = re.compile(r"[\W_]+")


def _fold(value: str) -> str:
    return value.casefold().replace("'", "").replace("’", "")


def _normalize(value: str) -> str:
    return _NON_ALNUM_RUN_RE.sub(" ", _fold(value)).strip()


def _whole_reply(value: str) -> str:
    """Drop punctuation and courtesy words.

    Letters of every script stay, because a word in another script can negate "opt out".
    """
    text = COURTESY_RE.sub(" ", _PUNCTUATION_RUN_RE.sub(" ", _fold(value)))
    return " ".join(text.split())


def classify_consent_instruction(message_text: str) -> ConsentInstruction:
    """Classify one instruction without network calls or probabilistic behavior."""
    normalized = _normalize(message_text)
    if normalized in RESTORE_KEYWORDS:
        return "restore"
    if normalized in GLOBAL_STOP_KEYWORDS or _whole_reply(message_text) in GLOBAL_STOP_REPLIES:
        return "global_opt_out"
    if any(phrase in normalized for phrase in GLOBAL_REVOCATION_PHRASES):
        return "global_opt_out"
    # Whole words only, so "ad" does not match inside "already" or "address".
    padded = f" {normalized} "
    has_promotional_term = any(f" {term} " in padded for term in PROMOTIONAL_TERMS)
    has_revocation_signal = any(signal in normalized for signal in REVOCATION_SIGNALS)
    if has_promotional_term and has_revocation_signal:
        return "promotional_opt_out"
    if any(phrase in normalized for phrase in AMBIGUOUS_REVOCATION_PHRASES):
        return "ambiguous_hold"
    return "none"
