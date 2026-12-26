import pytest

from ml.english import HINGLISH, NOT_ENGLISH, NOT_LATIN, has_non_latin_word, is_hinglish, why_not_english


@pytest.mark.parametrize("text", ["नौकरी के लिए संपर्क करें", "Salary 20k, வேலை available", "Job title: Web designer, Москва"])
def test_other_scripts_are_found(text):
    assert has_non_latin_word(text)


@pytest.mark.parametrize("text", ["𝗛𝗶𝗿𝗶𝗻𝗴 now 🎉 ₹25,000 per month", "Résumé for a café job", "Measure 5 µm parts"])
def test_styled_letters_accents_and_symbols_are_not_other_scripts(text):
    assert not has_non_latin_word(text)


@pytest.mark.parametrize("text", ["Ghar baithe kamaiye Rs 2000", "Registration fee jama karo", "Interview ke baad fee ka payment"])
def test_hinglish_is_found(text):
    assert is_hinglish(text)


@pytest.mark.parametrize(
    "text",
    [
        "Your profile on Naukri matches this role",
        "Java SE developer, Bengaluru, KA",
        "Please bring a copy of your resume to the main office",
    ],
)
def test_english_that_shares_a_word_with_hindi_is_kept(text):
    assert not is_hinglish(text)


def test_reasons():
    pytest.importorskip("lingua", reason="only needed for data preparation: see requirements-data.txt")
    assert why_not_english("Please pay a registration fee of Rs 500 to confirm your interview") is None
    assert why_not_english("वेतन बहुत अच्छा है") == NOT_LATIN
    assert why_not_english("Sirf Rs 500 fee, turant join karo") == HINGLISH
    assert why_not_english("Buscamos un vendedor con experiencia para nuestra oficina en Madrid") == NOT_ENGLISH
