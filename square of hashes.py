def line(length):
    print("#" * length)

def square_of_hashes(height):
    for i in range(height):
        line(height)

square_of_hashes(6)
print()
square_of_hashes(3)