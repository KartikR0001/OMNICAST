from orchestration.quality.text_metrics import cer, normalize, wer


def test_normalize_keeps_indic_vowel_signs():
    # Devanagari matras (category Mc/Mn) must survive normalisation.
    assert normalize("कि की कु") == "कि की कु"


def test_normalize_strips_punctuation_and_case():
    assert normalize("Hello, World!  —  Ça va?") == "hello world ça va"


def test_wer_undefined_without_reference():
    assert wer("", "anything") is None
    assert cer("  ", "x") is None


def test_empty_hypothesis_is_full_error():
    assert wer("a b c", "") == 1.0


def test_wer_basic():
    assert wer("the cat sat", "the cat sat") == 0.0
    assert abs(wer("the cat sat", "the bat sat") - 1 / 3) < 1e-9
