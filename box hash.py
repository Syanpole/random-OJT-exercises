def line(length):
    print("#" * length)

def box_of_hashes(height):
    for i in range(height):
        line(10)

box_of_hashes(5)
print()
box_of_hashes(2)