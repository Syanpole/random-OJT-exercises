def check_url(address: str) -> str:
    if address.startswith("http://"):
        rest = address[len("http://"):]
    elif address.startswith("https://"):
        rest = address[len("https://"):]
    else:
        return "invalid"

    if not rest or "." not in rest:
        return "invalid"

    for ch in rest:
        if not (ch.isalnum() or ch in "-."):
            return "invalid"

    return "valid"


def main() -> None:
    try:
        address = input().strip()
    except EOFError:
        print("invalid")
        return

    print(check_url(address))


if __name__ == "__main__":
    main()