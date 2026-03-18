def is_palindrome(sequence: str) -> bool:
    cleaned = "".join(ch.lower() for ch in sequence if ch != " ")
    return cleaned == cleaned[::-1]


def main() -> None:
    try:
        sequence = input()
    except EOFError:
        return

    print(is_palindrome(sequence))


if __name__ == "__main__":
    main()
