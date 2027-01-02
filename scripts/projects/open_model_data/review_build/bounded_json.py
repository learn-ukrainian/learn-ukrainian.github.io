"""Fail-closed JSON reader: every limit is checked before the document is parsed."""

import json
import re

from .errors import BuildError, require

DEFAULT_MAX_BYTES = 16 * 1024 * 1024
DEFAULT_MAX_DEPTH = 32
DEFAULT_MAX_STRING_LEN = 1_048_576

# A whole string (so its brackets never count), or one bracket. Possessive
# repeats never backtrack: hostile quotes and escapes still scan in linear time.
# An unterminated string runs to the end of the text and the parser refuses it.
_TOKEN = re.compile(r'"[^"\\]*+(?:\\.[^"\\]*+)*+"?|[\[\]{}]', re.DOTALL)


def _check_tokens(text: str, error_code: str, max_depth: int, max_string_len: int) -> None:
    depth = 0
    for match in _TOKEN.finditer(text):
        start, end = match.span()
        char = text[start]
        if char == '"':
            # Escapes only shorten a string, so decode just the ones whose source is too long.
            if end - start - 2 > max_string_len:
                require(len(json.loads(text[start:end])) <= max_string_len, error_code)
        elif char in "[{":
            depth += 1
            require(depth <= max_depth, error_code)
        else:
            # An unmatched closer can only undercount after the point where the parser stops.
            depth -= 1


def load_bounded_json(
    raw: bytes | str,
    *,
    error_code: str,
    max_bytes: int = DEFAULT_MAX_BYTES,
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_string_len: int = DEFAULT_MAX_STRING_LEN,
):
    """Parse UTF-8 JSON, or raise ``BuildError(error_code)``.

    ``max_bytes`` counts UTF-8 bytes, ``max_depth`` counts nested containers (a
    flat array is 1), and ``max_string_len`` counts decoded characters in any
    key or value, including keys that a later duplicate would replace.
    """
    # Text never has more characters than bytes, so this also bounds the encode below.
    require(len(raw) <= max_bytes, error_code)
    try:
        if isinstance(raw, str):
            require(len(raw.encode()) <= max_bytes, error_code)
            text = raw
        else:
            text = raw.decode("utf-8-sig")  # json.loads(bytes) also accepts a leading BOM
        _check_tokens(text, error_code, max_depth, max_string_len)
        return json.loads(text)
    except ValueError:  # includes UnicodeError and JSONDecodeError
        raise BuildError(error_code) from None
