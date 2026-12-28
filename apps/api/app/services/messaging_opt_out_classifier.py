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
# A whole reply that asks to stop, without courtesy words such as "please".
# "Cancel, thank you" can answer an appointment reminder, so CANCEL, END and QUIT count only alone.
GLOBAL_STOP_REPLIES = {
    "i want to opt out",
    "opt me out",
    "opt out",
    "optout",
    "remove me",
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
COURTESY_WORDS = {"please", "pls", "plz", "thank", "thanks", "you"}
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
    "opt me out",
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
# A clear request inside a longer message. Whole words only, and not after a negation:
# "I don't want to opt out" and "remove medical records" keep the current consent.
OPT_OUT_REQUEST_RE = re.compile(
    r"\b(?:opt out|opt me out|stop messaging|stop texting|unsubscribe"
    r"|remove me from (?:your|the|this|these|all)(?: \w+)? (?:lists?|texts?|messages?|contacts))\b"
)
NEGATED_REQUEST_RE = re.compile(
    r"\b(?:dont|do not|didnt|did not|wont|will not|not|never)"
    r"(?: (?:want|wants|wanted|wish|need|mean|meant|intend|trying|asking|going|you|to|me|be))*"
    rf" {OPT_OUT_REQUEST_RE.pattern}"
)


_NON_ALNUM_RUN_RE = re.compile(r"[^a-z0-9]+")


def _normalize(value: str) -> str:
    folded = value.casefold().replace("'", "").replace("’", "")
    return _NON_ALNUM_RUN_RE.sub(" ", folded).strip()


def classify_consent_instruction(message_text: str) -> ConsentInstruction:
    """Classify one instruction without network calls or probabilistic behavior."""
    normalized = _normalize(message_text)
    if normalized in RESTORE_KEYWORDS:
        return "restore"
    reply = " ".join(word for word in normalized.split() if word not in COURTESY_WORDS)
    if normalized in GLOBAL_STOP_KEYWORDS or reply in GLOBAL_STOP_REPLIES:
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
    # One negated request must not hide a second, clear one.
    if OPT_OUT_REQUEST_RE.search(NEGATED_REQUEST_RE.sub(" ", normalized)):
        return "ambiguous_hold"
    return "none"
