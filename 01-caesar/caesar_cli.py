"""Caesar cipher in the terminal: encrypt or decrypt a message with a whole-number key.

All the cipher logic lives in caesar.py (shared with the desktop app and tested);
this file only asks questions and prints answers.
"""
import caesar


class Quit(Exception):
    """Raised when the user types 'exit' at any prompt."""


def ask(prompt):
    answer = input(prompt)
    if answer.strip().lower() == "exit":
        raise Quit
    return answer


def ask_key():
    """Ask until the key is valid. Returns (what was typed, shift 0-25)."""
    while True:
        typed = ask("Enter the cipher key (any whole number, e.g. 3 or -5): ")
        try:
            return typed, caesar.parse_key(typed)
        except ValueError as err:
            print(err)  # ask again, the message the user already typed is not lost


def ask_mode():
    """Returns True when the user wants to decrypt."""
    while True:
        answer = ask("Encrypt or decrypt? [e/d, Enter = encrypt]: ").strip().lower()
        if answer in ("", "e", "encrypt"):
            return False
        if answer in ("d", "decrypt"):
            return True
        print("Please type e or d.")


def main():
    print("Caesar cipher - type 'exit' at any prompt to quit.")
    try:
        while True:
            message = ask("Enter your message: ")
            if not message.strip():
                print("The message is empty, there is nothing to do.")
                continue
            typed, shift = ask_key()
            decrypting = ask_mode()
            result = (caesar.decrypt if decrypting else caesar.encrypt)(message, shift)
            print(("Decrypted" if decrypting else "Encrypted") + " message:", result)
            notice = caesar.key_notice(typed, shift)
            for note in (notice and notice[1], caesar.kept_note(message)):
                if note:
                    print("  Note:", note)
    except Quit:
        pass
    except (EOFError, KeyboardInterrupt):  # Ctrl+D / Ctrl+C: leave quietly (the original printed a traceback)
        print()


if __name__ == "__main__":
    main()
