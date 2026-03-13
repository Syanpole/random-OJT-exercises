def line(length, text):
    if text == "":
        print("*" * length)
    else:
        print(text[0] * length)

# Example usage:
line(7, "%")
line(10, "LOL")
line(3, "")