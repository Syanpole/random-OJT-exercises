def flames_count(name1: str, name2: str) -> int:
    clean1 = [ch.lower() for ch in name1 if ch.isalnum()]
    clean2 = [ch.lower() for ch in name2 if ch.isalnum()]

    for ch in clean1[:]:
        if ch in clean2:
            clean1.remove(ch)
            clean2.remove(ch)

    return len(clean1) + len(clean2)


def flames_result(count: int) -> str:
    letters = ["F", "L", "A", "M", "E", "S"]
    idx = 0

    while len(letters) > 1:
        idx = (idx + count - 1) % len(letters)
        letters.pop(idx)

    return letters[0]


def main() -> None:
    try:
        name1 = input("Enter 1st name: ").strip()
        name2 = input("Enter 2nd name: ").strip()
    except EOFError:
        return

    count = flames_count(name1, name2)
    result_letter = flames_result(count)
    mapping = {
        "F": "Friendship",
        "L": "Love",
        "A": "Affection",
        "M": "Marriage",
        "E": "Enemy",
        "S": "Sister",
    }

    print(mapping[result_letter])


if __name__ == "__main__":
    main()
