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
        "I would like to unsubscribe, thanks",
        "Please remove me from your list",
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
        "I don't want to opt out",
        "I never asked to opt out",
        "Please don't unsubscribe me",
        "Please don't opt me out of marketing",
        "I accidentally unsubscribed",
        "Please remove medical records from the email",
        "Please remove me from the waiting list",
        'Liked "Your appointment is tomorrow. Reply STOP to opt out."',
        "Cancel, thank you",
        "Please cancel",
        "I want you to opt out",
        "Stop texting you?",
        "我不想 opt out",
        "Не opt out",
    ],
)
def test_longer_and_unrelated_replies_do_not_change_consent(message_text: str) -> None:
    assert classify_consent_instruction(message_text) == "none"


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
