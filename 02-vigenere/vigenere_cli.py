def vigenere_encrypt(plaintext, key):
    """Encrypt text using Vigenère cipher"""
    result = []
    key = key.upper()
    key_index = 0
    
    for char in plaintext:
        if char.isalpha():
            # Determine if uppercase or lowercase
            is_upper = char.isupper()
            char = char.upper()
            
            # Get the shift value from the key
            shift = ord(key[key_index % len(key)]) - ord('A')
            
            # Encrypt the character
            encrypted_char = chr((ord(char) - ord('A') + shift) % 26 + ord('A'))
            
            # Restore case
            if not is_upper:
                encrypted_char = encrypted_char.lower()
            
            result.append(encrypted_char)
            key_index += 1
        else:
            # Non-alphabetic characters are not encrypted
            result.append(char)
    
    return ''.join(result)


def vigenere_decrypt(ciphertext, key):
    """Decrypt text using Vigenère cipher"""
    result = []
    key = key.upper()
    key_index = 0
    
    for char in ciphertext:
        if char.isalpha():
            # Determine if uppercase or lowercase
            is_upper = char.isupper()
            char = char.upper()
            
            # Get the shift value from the key
            shift = ord(key[key_index % len(key)]) - ord('A')
            
            # Decrypt the character
            decrypted_char = chr((ord(char) - ord('A') - shift) % 26 + ord('A'))
            
            # Restore case
            if not is_upper:
                decrypted_char = decrypted_char.lower()
            
            result.append(decrypted_char)
            key_index += 1
        else:
            # Non-alphabetic characters are not decrypted
            result.append(char)
    
    return ''.join(result)


def main():
    """Main program with user interaction"""
    print("=" * 50)
    print("       VIGENÈRE CIPHER - CRYPTAGE/DÉCRYPTAGE")
    print("=" * 50)
    
    while True:
        print("\nChoisissez une option:")
        print("1. Crypter un message")
        print("2. Décrypter un message")
        print("3. Quitter")
        
        choice = input("\nVotre choix (1/2/3): ").strip()
        
        if choice == '1':
            plaintext = input("\nEntrez le texte à crypter: ")
            key = input("Entrez la clé: ")
            
            if not key.isalpha():
                print("Erreur: La clé doit contenir uniquement des lettres!")
                continue
            
            encrypted = vigenere_encrypt(plaintext, key)
            print(f"\nTexte crypté: {encrypted}")
            
        elif choice == '2':
            ciphertext = input("\nEntrez le texte à décrypter: ")
            key = input("Entrez la clé: ")
            
            if not key.isalpha():
                print("Erreur: La clé doit contenir uniquement des lettres!")
                continue
            
            decrypted = vigenere_decrypt(ciphertext, key)
            print(f"\nTexte décrypté: {decrypted}")
            
        elif choice == '3':
            print("\nAu revoir!")
            break
        else:
            print("\nChoix invalide! Veuillez entrer 1, 2 ou 3.")
        
        print("\n" + "-" * 50)


if __name__ == "__main__":
    main()
