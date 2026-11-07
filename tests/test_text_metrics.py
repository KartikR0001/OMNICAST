from orchestration.quality.text_metrics import cer, normalize, wer


def test_normalize_keeps_indic_vowel_signs(observe):
    # Devanagari matras (category Mc/Mn) must survive normalisation.
    assert normalize("कि की कु") == "कि की कु"
    observe(normalized=normalize("कि की कु"))


def test_normalize_strips_punctuation_and_case(observe):
    assert normalize("Hello, World!  —  Ça va?") == "hello world ça va"
    observe(normalized=normalize("Hello, World!  —  Ça va?"))


def test_wer_undefined_without_reference(observe):
    assert wer("", "anything") is None
    assert cer("  ", "x") is None
    observe(wer_empty_ref=wer("", "anything"), cer_blank_ref=cer("  ", "x"))


def test_empty_hypothesis_is_full_error(observe):
    assert wer("a b c", "") == 1.0
    observe(wer_empty_hyp=wer("a b c", ""))


def test_wer_basic(observe):
    assert wer("the cat sat", "the cat sat") == 0.0
    assert abs(wer("the cat sat", "the bat sat") - 1 / 3) < 1e-9
    observe(wer_exact=wer("the cat sat", "the cat sat"), wer_one_sub=round(wer("the cat sat", "the bat sat"), 6))
