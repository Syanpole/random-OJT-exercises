def line(length, character):
    print(character * length)

def square(size, character):
    for i in range(size):
        line(size, character)

square(5, "*")
print()
square(3, "o")