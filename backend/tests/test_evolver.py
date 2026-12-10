from evolver import top_words


def test_example_from_the_spec():
    assert top_words("The cat and the dog. The dog ran!", 2) == [
        ("the", 3),
        ("dog", 2),
    ]


def test_ignores_case_and_punctuation():
    assert top_words("Hi! hi, HI? bye...", 5) == [("hi", 3), ("bye", 1)]


def test_ties_keep_first_appearance_order():
    assert top_words("b a c a b c d", 3) == [("b", 2), ("a", 2), ("c", 2)]


def test_apostrophes_stay_inside_words():
    assert top_words("Don't stop. don’t 'quote' it's", 3) == [
        ("don't", 2),
        ("stop", 1),
        ("quote", 1),
    ]


def test_n_larger_than_word_count_returns_all():
    assert top_words("one two", 10) == [("one", 1), ("two", 1)]


def test_empty_text_and_non_positive_n():
    assert top_words("", 3) == []
    assert top_words("a b c", 0) == []
    assert top_words("a b c", -1) == []
