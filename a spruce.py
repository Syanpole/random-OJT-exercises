def line(length, character):
    print(character * length)


def spruce(size):
    print("a spruce!")

    # Print tree branches
    for i in range(1, size + 1):
        spaces = size - i
        stars = 2 * i - 1
        print(" " * spaces + "*" * stars)

    # Print trunk
    trunk_spaces = size - 1
    print(" " * trunk_spaces + "*")

spruce(3)
print()
spruce(5)