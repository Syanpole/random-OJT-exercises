def same_chars(string, index1, index2):
    # check if indexes are valid
    if index1 < 0 or index2 < 0:
        return False
    if index1 >= len(string) or index2 >= len(string):
        return False

    # compare characters
    return string[index1] == string[index2]


print(same_chars("programmer", 6, 7)) # SIXXXX SEVEEEENNNN

# different characters p and r
print(same_chars("programmer", 0, 4)) # False

# the second index is not within the string
print(same_chars("programmer", 0, 12)) # False
