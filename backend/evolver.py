"""Small text helpers."""

from collections import Counter
import re

# A word is letters or digits, optionally joined by apostrophes ("don't").
_WORD = re.compile(r"[a-z0-9]+(?:'[a-z0-9]+)*")


def increment():
    count = 0
    count += 1
    return count


def top_words(text, n):
    """Return the n most common words in text, as (word, count) tuples.

    Words are compared case-insensitively and punctuation is ignored, but an
    apostrophe inside a word keeps it whole ("don't" is one word). Results are
    sorted by count, highest first; ties keep the order in which the words
    first appear in the text.

    Args:
        text: The string to count words in.
        n: How many words to return. Zero or less returns an empty list.

    Returns:
        A list of up to n (word, count) tuples.
    """
    if n <= 0:
        return []
    words = _WORD.findall(text.lower().replace("’", "'"))
    return Counter(words).most_common(n)


print(increment())
