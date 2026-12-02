def caesar_encrypt(message, key):
    result = ""
    for ch in message.upper():
        if 'A' <= ch <= 'Z':
            shifted = chr(((ord(ch) - ord('A') + key) % 26) + ord('A'))
            result += shifted
        else:
            result += ch
    return result

while True:
    text = input("Enter your message (or type 'exit' to quit): ")
    if text.lower() == 'exit':
        break
    key_input = input("Enter the cipher key (integer): ")
    if not key_input.isdigit():
        print("Please enter a valid integer key.")
        continue
    key = int(key_input)
    encrypted = caesar_encrypt(text, key)
    print("Encrypted message:", encrypted)
