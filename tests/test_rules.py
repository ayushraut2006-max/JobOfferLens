import time

import pytest

from app.rules import find_flags


def codes(message):
    flags = find_flags(message)
    for flag in flags:
        assert message[flag.start : flag.end] == flag.evidence
    return {flag.code for flag in flags}


def strong_codes(message):
    return codes(message) & {flag.code for flag in find_flags(message) if flag.severity == "strong"}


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
    assert strong_codes(message) == {"PAY_FIRST"}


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
        "We pay the joining fee for you.",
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
        "We will pay your travel cost of Rs 1,840 for the interview.",
        "We have approved Rs 950 for your interview travel. The money will be credited to your account on Friday.",
        "Your train fare of ₹640 for the interview will be reimbursed to your bank account.",
        "Your cab bill of Rs 420 for the interview was approved by HR.",
        "The company will reimburse your hotel bill of Rs 2,300 for the interview.",
        "Your travel cost of Rs 1,840 for the interview will be reimbursed. Please send your ticket to HR.",
        "Your travel cost of Rs. 1,840 for the interview has been approved. Submit the bill before Friday.",
        "Rs 1,200 for your interview travel was refunded to your account.",
        "We will refund your travel cost of Rs 900 for the interview.",
        "Your travel claim is approved. We will transfer Rs 1,200 for the interview to your account.",
    ],
)
def test_money_paid_to_the_candidate_is_not_a_request(message):
    assert codes(message) == set()


@pytest.mark.parametrize(
    "message",
    [
        "Pay Rs 500 for the job, we will refund it later.",
        "Pay Rs 500, we will refund it later.",
        "Your travel cost of Rs 1,840 for the interview must be paid first. We will pay it back after joining.",
        "Interview travel charges Rs 1,840. We will refund it into your account.",
        "Your registration fee of Rs 500 has been approved. We will pay it into your account.",
        "Your travel cost of Rs 1,840 for the interview is approved. Pay Rs 200 processing fee to receive it.",
        "Send Rs 900 for the interview travel booking. The company will reimburse it.",
        "To join the company pay Rs 500 for the interview travel.",
        "Contact HR, send Rs 500 for interview travel today.",
        "Your travel allowance is approved. Give Rs 300 for the interview slot to our agent.",
        "Your travel cost of Rs 1,840 for the interview is approved. Google Pay Rs 200 to our agent.",
        "We have approved your job. Rs 750 for the interview ticket, clear it today.",
        "Hotel bill of Rs 900 for the interview is yours to clear today, HR has approved it.",
        "Your travel cost of Rs 900 for the interview will be paid by you.",
        "Deposit Rs 1,500 for your travel ticket, it will be credited with your first salary.",
    ],
)
def test_a_promised_refund_is_still_a_request(message):
    assert strong_codes(message)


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


@pytest.mark.parametrize(
    ("message", "code"),
    [
        ("Please share the OTP sent to your phone to confirm the job.", "SECRET_CODE"),
        ("You will receive an OTP from us, please share it.", "SECRET_CODE"),
        ("Your bank will send a 6 digit code, read it to me for the job.", "SECRET_CODE"),
        ("Send your UPI PIN so we can credit the joining bonus.", "SECRET_CODE"),
        ("Enter your net banking details to open the salary account.", "SECRET_CODE"),
        ("Provide your card number and CVV for the joining bonus.", "SECRET_CODE"),
        ("You will receive customer payments in your bank account and transfer them to us.", "MOVE_MONEY"),
        ("Accept the funds into your account and forward it to our supplier.", "MOVE_MONEY"),
        ("Deposit the client cheque and send the balance to our vendor.", "MOVE_MONEY"),
        ("Work from home: receive parcels at your address and reship them.", "MOVE_MONEY"),
        ("Your first task is to buy Apple gift cards for the client.", "MOVE_MONEY"),
        ("Railway job: pay ₹50,000 to our agent for direct joining.", "GOVERNMENT_JOB_FEE"),
        ("Government clerk vacancy through special quota, no exam.", "GOVERNMENT_JOB_FEE"),
        ("Remit the work permit fee of ₹65,000 to our agent.", "VISA_FEE"),
        ("Job in Dubai. Visa and ticket charges ₹40,000 in advance.", "VISA_FEE"),
        ("To process your visa, please pay a fee of $300.", "VISA_FEE"),
    ],
)
def test_other_strong_signals(message, code):
    assert strong_codes(message) == {code}


@pytest.mark.parametrize(
    "message",
    [
        "Never share your OTP, PIN or bank password with anyone.",
        "Your OTP is 482913. Do not share it with anyone.",
        "We will never ask you to share your OTP or CVV.",
        "Please share your address and PIN code for the courier.",
        "The offer letter is a password-protected PDF.",
        "Enter the OTP on our careers page to confirm your interview slot.",
        "You will receive your salary payment in your bank account every month.",
        "Send your invoice and we transfer the money to your bank account.",
        "Our compensation package includes health cover.",
        "Sort mail and deliver packages to customers.",
        "We will sponsor your visa. Visa charges are paid by the company.",
        "Carry a photo ID and a passport-size photo.",
        "Railway recruitment. Application fee: ₹500 (exempted for SC/ST), paid on the official website.",
        "Beware of agents asking for visa fees.",
    ],
)
def test_no_other_strong_signal(message):
    assert codes(message) == set()


@pytest.mark.parametrize(
    ("message", "code"),
    [
        ("Send your resume to hr.amazon.jobs@gmail.com for this role.", "FREE_EMAIL"),
        ("For the job, contact HR on WhatsApp +91 98765 43210.", "CHAT_ONLY"),
        ("Join our Telegram group for the job details.", "CHAT_ONLY"),
        ("You are directly selected for the Data Analyst role.", "NO_INTERVIEW"),
        ("Joining is on Monday, an interview is not required.", "NO_INTERVIEW"),
        ("Limited seats for this job.", "URGENCY"),
        ("Confirm the job offer within 2 hours.", "URGENCY"),
        ("Part time work, earn ₹5,000 per day from your phone.", "EASY_PAY"),
        ("We pay you to like YouTube videos from home.", "CLICK_WORK"),
        ("Get paid when you rate hotels online.", "CLICK_WORK"),
        ("You are selected for a part time job.", "SUDDEN_OFFER"),
        ("Your job application has been approved.", "SUDDEN_OFFER"),
        ("I am a manager, we are hiring a team, salary paid monthly.", "VAGUE_JOB"),
        ("All you need is a mobile phone for this job.", "VAGUE_JOB"),
        ("Do this work with your phone, no company named.", "VAGUE_JOB"),
        ("Download your interview letter by clicking on https://example.com/a", "LETTER_LINK"),
        ("For further details of the job click here.", "LETTER_LINK"),
        ("I am the hiring manager, contact: https://example.com/hr", "ODD_LINK"),
        ("Follow the page and send a screenshot to get paid for this job.", "CLICK_WORK"),
        ("Get paid daily, just follow 3 insta pages.", "CLICK_WORK"),
        ("Easy job from home: we pay ₹500 per task.", "EASY_PAY"),
        ("Online job, you can get 5700Rs a day.", "EASY_PAY"),
        ("Online job, daily salary: 800-3000.", "EASY_PAY"),
        ("Part time job, wages 800 to 3000 Rs daily.", "EASY_PAY"),
        ("Online job, easily earn 800-3000GHS for a day.", "EASY_PAY"),
        ("Online job, only 1 hour needed and you can earn $300-$800.", "EASY_PAY"),
        ("Hiring a team, consult on whats: https://example.com/hr", "CHAT_ONLY"),
        ("Please share your Aadhaar and PAN card for the job.", "EARLY_ID"),
        ("Reply with your bank details for the salary account.", "EARLY_ID"),
        ("Apply for the job at bit.ly/amazon-job-india", "ODD_LINK"),
        ("Apply for the job at www.tiktok-workdaily.com/start.", "ODD_LINK"),
        ("Register for the job at hotelshift.shop today.", "ODD_LINK"),
        ("Install our job app from this link.", "ODD_LINK"),
    ],
)
def test_weaker_signals(message, code):
    flags = find_flags(message)
    assert codes(message) == {code}
    assert all(flag.severity == "weak" for flag in flags)


@pytest.mark.parametrize(
    "message",
    [
        "Your interview is on 14 March at 11 AM at our Pune office. Please bring your resume and ID proof.",
        "Please send your resume to careers@infosys.com.",
        "Apply on our careers page at www.tcs.com/careers or careers.google.com.",
        "Bring your bank details on your first day so we can set up payroll.",
        "We review products for quality before they are shipped.",
        "Take care of testing and gauges.Work closely with the team.",
        "Salary is ₹45,000 per month plus benefits.",
        "Reminder: your interview is in 2 hours.",
        "You have been selected for the role of Analyst at our Pune office.",
        "If you are looking for a great job in a real start-up, apply today.",
        "You will work on mobile apps with our Android team.",
        "Contact Meera at reception, or see https://example.com/careers for the job.",
        "Your offer letter has been emailed to you by the HR team.",
        "Online sales role: earn $50,000 to $200,000 plus benefits.",
        "Online role: we deploy up to 30 times per day.",
        "Reports must be ready within 24 hours of the visit.",
        "We will never ask you to share your Aadhaar over WhatsApp.",
        "Do not click on bit.ly links sent in our name.",
    ],
)
def test_ordinary_job_messages_have_no_flags(message):
    assert codes(message) == set()


@pytest.mark.parametrize(
    ("message", "evidence"),
    [
        ("Send clear photos of your Aadhaar and PAN card before we tell you the company name.", "Send clear photos of your Aadhaar and PAN card before we tell you the company"),
        ("For the job, share your passport copy. We will tell you the company name after that.", "share your passport copy"),
        ("We cannot tell you the company name until you send your Aadhaar for this job.", "until you send your Aadhaar"),
        ("We can't share the company name until we have your PAN card for this job.", "until we have your PAN card"),
        ("The company name will be shared only after you send your PAN card.", "PAN card"),
        ("Submit your Aadhaar card first, then we will disclose the client name.", "Submit your Aadhaar card"),
    ],
)
def test_id_wanted_before_naming_the_company(message, evidence):
    assert strong_codes(message) == {"ID_BEFORE_COMPANY"}
    assert any(evidence in flag.evidence for flag in find_flags(message))


@pytest.mark.parametrize(
    "message",
    [
        "Please send your resume, then we will share the company details.",
        "The client name will be shared after your first interview. Carry a photo ID.",
        "After you join, submit your PAN card and Aadhaar to the HR team of the company.",
        "Send your PAN card to our HR team before your joining day at the company.",
        "Submit your PAN card for payroll, then we will share the client details for your job.",
        "Never send your Aadhaar for a job before they tell you the company name.",
        "Please provide your ID number and company name at the front desk.",
        "Send your PAN card and inform the company before your joining date.",
        "Share your Aadhaar card, then give your current company name in the form.",
        "Upload your ID card and then tell the company when you can start.",
        "We will never ask for your Aadhaar before we tell you the company name.",
    ],
)
def test_ordinary_id_and_company_wording(message):
    assert "ID_BEFORE_COMPANY" not in codes(message)


@pytest.mark.parametrize(
    ("message", "code", "evidence"),
    [
        ("Your number was picked by our HR team and your job is confirmed.", "SUDDEN_OFFER", "your job is confirmed"),
        ("Congratulations! Your mobile number has been selected for a company job.", "SUDDEN_OFFER", "Your mobile number has been selected"),
        ("Your WhatsApp number was randomly chosen by our recruiter.", "SUDDEN_OFFER", "randomly chosen"),
        ("Dear candidate, your job is confirmed. Reply YES to accept.", "SUDDEN_OFFER", "your job is confirmed"),
        ("Make 4,000 rupees a day from your phone, simple online job.", "EASY_PAY", "4,000 rupees a day"),
        ("Earn Rs 3,500 per day in your free time, no experience needed.", "EASY_PAY", "Rs 3,500 per day"),
        ("Get 2,000 rupees daily in your free hours, easy typing.", "EASY_PAY", "2,000 rupees daily"),
        ("Open this link to get your appointment letter: http://offer-desk.example/get", "LETTER_LINK", "Open this link to get your appointment letter"),
        ("Tap the link below to see your joining letter.", "LETTER_LINK", "letter"),
        ("Click on this link and sign the contract today.", "LETTER_LINK", "Click on this link and sign the contract"),
    ],
)
def test_other_wordings_of_weaker_signs(message, code, evidence):
    assert any(flag.code == code and evidence in flag.evidence for flag in find_flags(message))


@pytest.mark.parametrize(
    "message",
    [
        "Your job interview is confirmed for Monday at 10 AM.",
        "Hi Meera, your position is confirmed. HR will email the joining details.",
        "Hi Meera, your position is confirmed for the Analyst job. Reply yes to accept the 9 AM slot.",
        "Your number was selected for the interview call list for the Analyst job.",
        "Your reference number was approved by the payroll team.",
        "Please confirm your phone number for the interview call.",
        "Open this link to join the video interview at 3 PM.",
        "The training is free. Our staff make 40 calls a day.",
        "You will receive Rs 45,000 a month and free lunch every day.",
    ],
)
def test_ordinary_wording_close_to_the_weaker_signs(message):
    assert codes(message) == set()


@pytest.mark.parametrize("scheme", ["", "https://"])
def test_a_letter_behind_an_odd_link_is_two_signs(scheme):
    message = f"Open this link to get your offer letter for the job: {scheme}jobs-offer.xyz/a"
    assert codes(message) == {"LETTER_LINK", "ODD_LINK"}


def test_a_free_offer_is_still_not_a_fee():
    assert codes("Training fee is free for all staff.") == set()


def test_a_denied_fee_does_not_hide_a_real_one():
    message = "There is no registration fee. Please pay ₹1,500 for the training kit."
    flags = find_flags(message)
    assert [flag.evidence for flag in flags] == ["Please pay ₹1,500 for the training kit"]


def test_an_id_request_beside_a_code_request_is_kept():
    flags = find_flags("For the job, send your Aadhaar and PAN card on WhatsApp, share the OTP you receive.")
    assert [(flag.code, flag.evidence) for flag in flags if flag.code != "CHAT_ONLY"] == [
        ("EARLY_ID", "send your Aadhaar and PAN card"),
        ("SECRET_CODE", "share the OTP"),
    ]


def test_the_same_words_twice_are_marked_in_both_places():
    message = "Registration fee ₹500. I repeat, registration fee ₹500."
    first, second = find_flags(message)
    assert first.start == 0 and second.start == message.rindex("registration")


@pytest.mark.parametrize("piece", ["pay ", "₹1 fee ", "no fee, ", "to unlock tasks ", "a", "1,", "registration ", "visa ", "receive cheque ", "share otp ", "railway job pay ", "a-", "a.", "like ", "hiring team ", "you are selected for ", "salary 500 ", "contact me ", "application ", "work from home ", "share pan, ", "x@", "send pan then ", "company name shared after ", "your number was picked ", "open this link ", "travel cost of ₹1 for the interview "])
def test_a_long_message_is_checked_quickly(piece):
    started = time.perf_counter()
    find_flags((piece * 10_000)[:10_000])
    assert time.perf_counter() - started < 2
