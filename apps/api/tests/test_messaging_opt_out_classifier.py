import pytest

from app.services.messaging_opt_out_classifier import classify_consent_instruction


def test_stop_keyword_is_a_global_opt_out() -> None:
    assert classify_consent_instruction("STOP") == "global_opt_out"


@pytest.mark.parametrize("keyword", ["STOPALL", "UNSUBSCRIBE", "CANCEL", "END", "QUIT"])
def test_standard_stop_keywords_are_global_opt_outs(keyword: str) -> None:
    assert classify_consent_instruction(keyword) == "global_opt_out"


@pytest.mark.parametrize("keyword", ["START", "UNSTOP"])
def test_restore_keywords_are_classified_for_purpose_restoration(keyword: str) -> None:
    assert classify_consent_instruction(keyword) == "restore"


@pytest.mark.parametrize(
    "message_text",
    [
        "Stop promotional messages",
        "Please unsubscribe me from marketing offers",
        "Do not send referral bonus ads",
    ],
)
def test_explicit_marketing_revocations_are_promotional_only(message_text: str) -> None:
    assert classify_consent_instruction(message_text) == "promotional_opt_out"


@pytest.mark.parametrize(
    "message_text",
    ["Please stop texting me", "Don't send me any more texts", "Remove me from all messages"],
)
def test_clear_natural_language_revocations_are_global(message_text: str) -> None:
    assert classify_consent_instruction(message_text) == "global_opt_out"


@pytest.mark.parametrize(
    "message_text",
    [
        "Stop all messages, including promotional offers",
        "Do not contact me again",
        "Please don't text this number anymore",
    ],
)
def test_explicit_all_channel_revocations_take_priority_over_promotional_terms(
    message_text: str,
) -> None:
    assert classify_consent_instruction(message_text) == "global_opt_out"


@pytest.mark.parametrize(
    "message_text",
    [
        "please stop",
        "Stop please!",
        "Stop, thank you",
        "opt out",
        "Opt-out",
        "OPTOUT",
        "Opt me out please",
        "I want to opt out",
        "unsubscribe me",
        "Remove me",
        "REVOKE",
        "stop texting",
        "Please stop messaging me",
        "Please stop these texts",
    ],
)
def test_short_opt_out_replies_are_global(message_text: str) -> None:
    assert classify_consent_instruction(message_text) == "global_opt_out"


@pytest.mark.parametrize(
    "message_text",
    [
        "Hi Anna, I found another agency so please unsubscribe my number",
        "I would like to opt out now that I found another agency",
        "We are done here, remove me from your list",
    ],
)
def test_longer_opt_out_requests_create_a_provisional_hold(message_text: str) -> None:
    assert classify_consent_instruction(message_text) == "ambiguous_hold"


@pytest.mark.parametrize(
    "message_text",
    [
        "I don't want to opt out",
        "Please don't unsubscribe me",
        "I did not mean to unsubscribe",
        "I accidentally unsubscribed",
        "Please remove medical records from the email",
        "Please remove me from the Tuesday appointment",
        "Cancel, thank you",
        "Please cancel",
    ],
)
def test_unrelated_and_negated_replies_do_not_change_consent(message_text: str) -> None:
    assert classify_consent_instruction(message_text) == "none"


def test_clear_request_after_a_negated_one_creates_a_provisional_hold() -> None:
    text = "I did not opt out before but now please unsubscribe my number"
    assert classify_consent_instruction(text) == "ambiguous_hold"


def test_marketing_request_keeps_operational_messages() -> None:
    text = "Please opt me out of marketing"
    assert classify_consent_instruction(text) == "promotional_opt_out"


@pytest.mark.parametrize("message_text", ["Please", "Thank you", "Please start", "stop by please"])
def test_courtesy_words_alone_do_not_change_consent(message_text: str) -> None:
    assert classify_consent_instruction(message_text) == "none"


@pytest.mark.parametrize("message_text", ["Stop this", "I don't want these updates"])
def test_unclear_revocation_scope_creates_a_provisional_hold(message_text: str) -> None:
    assert classify_consent_instruction(message_text) == "ambiguous_hold"


def test_unrelated_reply_does_not_change_consent() -> None:
    assert classify_consent_instruction("Can we talk tomorrow?") == "none"


def test_incidental_stop_word_does_not_change_consent() -> None:
    assert classify_consent_instruction("Can you stop by tomorrow?") == "none"


@pytest.mark.parametrize(
    "message_text",
    [
        "Can you stop by to drop off the address form?",
        "I already sent it, no more questions on my end",
    ],
)
def test_promotional_terms_inside_other_words_do_not_opt_out(message_text: str) -> None:
    assert classify_consent_instruction(message_text) == "none"
