def line(length):
    print("#" * length)

def triangle(size):
    for i in range(1, size + 1):
        line(i)

triangle(6)
print()
triangle(3)
