from dataclasses import dataclass
import unicodedata


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    column: int


OPERATORS = (
    "==", "!=", ">=", "<=",
    "+", "-", "*", "/", "%",
    "=", ">", "<",
)

PUNCTUATION = "()[]{},:."

def match_keyword(source, position, keywords):
    for word in sorted(keywords, key=len, reverse=True):
        normalized = unicodedata.normalize("NFC", word)
        if not source.startswith(normalized, position):
            continue

        end = position + len(normalized)
        if end < len(source):
            candidate = normalized + source[end]
            if candidate.isidentifier():
                continue

        return normalized

    return None



def lex(source, keywords=None):
    if not isinstance(source, str):
        raise TypeError("Source must be a string")

    keywords = keywords or {}
    tokens = []

    i = 0
    line = 1
    column = 1

    while i < len(source):
        char = source[i]

        if char in " \t\r":
            i += 1
            column += 1
            continue

        if char == "\n":
            tokens.append(Token("NEWLINE", "\n", line, column))
            i += 1
            line += 1
            column = 1
            continue

        if char == "#":
            while i < len(source) and source[i] != "\n":
                i += 1
                column += 1
            continue

        if char in ("'", '"'):
            quote = char
            start = i
            start_column = column
            i += 1
            column += 1

            while i < len(source):
                current = source[i]

                if current == "\\":
                    i += 1
                    column += 1
                    if i < len(source):
                        i += 1
                        column += 1
                    continue

                if current == quote:
                    i += 1
                    column += 1
                    break

                if current == "\n":
                    raise SyntaxError(
                        f"Unterminated string at line {line}"
                    )

                i += 1
                column += 1
            else:
                raise SyntaxError(
                    f"Unterminated string at line {line}"
                )

            tokens.append(Token(
                "STRING", source[start:i], line, start_column
            ))
            continue

        if char.isdecimal():
            start = i
            start_column = column
            value = []

            while i < len(source):
                current = source[i]

                if current.isdecimal():
                    value.append(str(unicodedata.decimal(current)))
                    i += 1
                    column += 1
                elif current == "." and i + 1 < len(source) and source[i + 1].isdecimal():
                    value.append(".")
                    i += 1
                    column += 1
                else:
                    break

            tokens.append(Token(
                "NUMBER", "".join(value), line, start_column
            ))
            continue

        matched_keyword = match_keyword(source, i, keywords)
        if matched_keyword is not None:
            tokens.append(Token(
                "KEYWORD",
                keywords[matched_keyword],
                line,
                column,
            ))
            i += len(matched_keyword)
            column += len(matched_keyword)
            continue

        if char.isidentifier():
            start = i
            start_column = column
            word = char
            i += 1
            column += 1

            while i < len(source):
                candidate = word + source[i]
                if candidate.isidentifier():
                    word = candidate
                    i += 1
                    column += 1
                else:
                    break

            normalized_word = unicodedata.normalize("NFC", word)
            kind = "KEYWORD" if normalized_word in keywords else "IDENTIFIER"
            value = keywords.get(normalized_word, normalized_word)

            tokens.append(Token(kind, value, line, start_column))
            continue

        matched = next(
            (op for op in OPERATORS if source.startswith(op, i)),
            None
        )

        if matched:
            tokens.append(Token("OPERATOR", matched, line, column))
            i += len(matched)
            column += len(matched)
            continue

        if char in PUNCTUATION:
            tokens.append(Token("PUNCTUATION", char, line, column))
            i += 1
            column += 1
            continue

        raise SyntaxError(
            f"Unexpected character {char!r} at line {line}, column {column}"
        )

    tokens.append(Token("EOF", "", line, column))
    return tokens
