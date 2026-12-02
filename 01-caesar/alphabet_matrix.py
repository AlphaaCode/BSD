def generate_alphabet_matrix():
    letters = [chr(i) for i in range(ord('A'), ord('Z')+1)]
    values = list(range(26))
    matrix = []

    # First row: A-M (0-12)
    row1 = [(letters[i], values[i]) for i in range(13)]
    # Second row: N-Z (13-25)
    row2 = [(letters[i], values[i]) for i in range(13, 26)]

    matrix.append(row1)
    matrix.append(row2)
    return matrix

# Usage example:
matrix = generate_alphabet_matrix()



# Print it so running the TP shows the mapping (A=0 ... Z=25).
for row in matrix:
    print("  ".join(f"{letter}={value:>2}" for letter, value in row))
