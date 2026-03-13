def line(length, character):
    print(character * length)


def shape(triangle_size, triangle_char, rect_height, rect_char):
    # Print triangle
    for i in range(1, triangle_size + 1):
        line(i, triangle_char)

    # Print rectangle
    for i in range(rect_height):
        line(triangle_size, rect_char)

shape(5, "X", 3, "*")
print()
shape(2, "o", 4, "+")
print()
shape(3, ".", 0, ",")