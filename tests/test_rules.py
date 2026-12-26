import time

import pytest

from app.rules import find_flags


def codes(message):
    flags = find_flags(message)
    for flag in flags:
        assert message[flag.start : flag.end] == flag.evidence
    return {flag.code for flag in flags}


@pytest.mark.parametrize(
    "message",
    [
        "Pay a refundable kit deposit of Rs 1,500 to confirm your joining.",
        "Registration fee ₹499 only. Seats are limited.",
        "You are selected. Please transfer Rs. 2000 today to book your slot.",
        "No interview, just pay ₹500 and start work.",
        "No interview needed, registration charges Rs 750 apply.",
        "There is no fee, only a refundable security deposit of ₹2,000.",
        "It is not a fee, it is a refundable training deposit of ₹1,500.",
        "Don't delay, pay the ₹999 registration fee now.",
        "You will not get the offer letter until you pay the processing fee.",
        "You cannot join without paying the ₹800 uniform charge.",
        "This is not a scam, pay ₹500 to get your ID card.",
        "We never charge for interviews. Kindly deposit ₹1,200 for the background check.",
        "Purchase the starter kit of ₹2,249 before your first day.",
        "𝗣𝗮𝘆 ₹𝟱𝟬𝟬 registration fee 😀 to join",
    ],
)
def test_payment_requests(message):
    assert codes(message) == {"PAY_FIRST"}


@pytest.mark.parametrize(
    "message",
    [
        "No registration fee.",
        "There is no registration, training or security deposit at any stage.",
        "We never charge candidates; our fees are paid by the client.",
        "We don't ask for any registration fee, training fee or deposit.",
        "Please do not pay any registration fee to anyone.",
        "Registration fee: nil. Training fee is not required.",
        "Beware of fraudsters asking for a registration fee of ₹500 in our name.",
        "If anyone asks you for a joining fee, report it to us.",
        "Is there a registration fee?",
        "Application fee: ₹100 (exempted for SC/ST/women candidates), payable online.",
        "We will cover your visa and laptop charges. Relocation is paid.",
        "Your training fee is paid by the company.",
        "Starting pay is $14.00 an hour. We pay ₹500 per review.",
        "Your salary of ₹45,000 has been credited to your account.",
        "Duties include collecting security deposits from tenants.",
        "Joining formalities happen at the centre; no payment is required.",
    ],
)
def test_no_payment_request(message):
    assert codes(message) == set()


@pytest.mark.parametrize(
    "message",
    [
        "Recharge ₹2,000 to continue with today's tasks.",
        "Deposit ₹500 to unlock the higher commission level.",
        "Your account has a negative balance, please clear it to withdraw.",
        "To activate your VIP tier earnings, add ₹3,000 to the wallet.",
        "You received a lucky merge order in the task app.",
    ],
)
def test_paying_to_unlock_tasks(message):
    assert "PAY_TO_UNLOCK" in codes(message)


def test_a_denied_fee_does_not_hide_a_real_one():
    message = "There is no registration fee. Please pay ₹1,500 for the training kit."
    flags = find_flags(message)
    assert [flag.evidence for flag in flags] == ["Please pay ₹1,500 for the training kit"]


def test_the_same_words_twice_are_marked_in_both_places():
    message = "Registration fee ₹500. I repeat, registration fee ₹500."
    first, second = find_flags(message)
    assert first.start == 0 and second.start == message.rindex("registration")


@pytest.mark.parametrize("piece", ["pay ", "₹1 fee ", "no fee, ", "to unlock tasks ", "a", "1,", "registration "])
def test_a_long_message_is_checked_quickly(piece):
    started = time.perf_counter()
    find_flags((piece * 10_000)[:10_000])
    assert time.perf_counter() - started < 2
