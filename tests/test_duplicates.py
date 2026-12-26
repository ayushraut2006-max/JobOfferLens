from ml.duplicates import NearCopies, exact_key

SCAM = "Dear candidate, your interview with Infosys is confirmed. Pay Rs 500 for the training kit: https://a.in/1"


def test_exact_copies_ignore_case_spacing_and_styled_letters():
    assert exact_key("Pay  NOW\nto join") == exact_key("pay now to 𝗷𝗼𝗶𝗻")
    assert exact_key("Pay Rs 500") != exact_key("Pay Rs 900")


def test_a_changed_company_amount_link_or_ending_is_still_a_near_copy():
    copies = NearCopies([SCAM])
    assert copies.of(SCAM.replace("Infosys", "Wipro").replace("500", "1,500").replace("a.in/1", "b.in/2"))
    assert copies.of(SCAM + " For queries, call our helpline during office hours.")


def test_a_different_message_is_not_a_near_copy():
    copies = NearCopies([SCAM])
    assert not copies.of("Your interview is on Tuesday at 11 AM at our office. Please bring your resume.")


def test_the_result_points_to_the_right_message():
    copies = NearCopies(["Earn daily by liking videos on your phone", SCAM])
    assert list(copies.of(SCAM)) == [1]
