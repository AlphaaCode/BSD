import customtkinter as ctk
from tkinter import messagebox

# Set appearance mode and theme
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class CaesarCipherApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window configuration
        self.title("Caesar Cipher - Cybersecurity Tool")
        self.geometry("700x650")
        self.resizable(False, False)

        # Configure grid
        self.grid_columnconfigure(0, weight=1)

        # Create UI elements
        self.create_widgets()

    def create_widgets(self):
        # Header Frame
        header_frame = ctk.CTkFrame(self, fg_color="#0a0e27", corner_radius=0)
        header_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=0)

        # Title with cybersecurity styling
        title_label = ctk.CTkLabel(
            header_frame,
            text="🔒 CAESAR CIPHER TOOL",
            font=ctk.CTkFont(family="Courier New", size=32, weight="bold"),
            text_color="#00d9ff"
        )
        title_label.pack(pady=20)

        # Subtitle
        subtitle_label = ctk.CTkLabel(
            header_frame,
            text="Secure Encryption & Decryption System",
            font=ctk.CTkFont(size=14),
            text_color="#39ff14"
        )
        subtitle_label.pack(pady=(0, 20))

        # Main content frame
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.grid(row=1, column=0, sticky="nsew", padx=30, pady=20)
        main_frame.grid_columnconfigure(0, weight=1)

        # Message Input Section
        message_label = ctk.CTkLabel(
            main_frame,
            text="📝 Enter Your Message:",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#00d9ff"
        )
        message_label.grid(row=0, column=0, sticky="w", pady=(10, 5))

        self.message_textbox = ctk.CTkTextbox(
            main_frame,
            height=120,
            font=ctk.CTkFont(size=14),
            border_width=2,
            border_color="#00d9ff",
            fg_color="#1a1f3a"
        )
        self.message_textbox.grid(row=1, column=0, sticky="ew", pady=(0, 20))

        # Shift Key Input Section
        key_label = ctk.CTkLabel(
            main_frame,
            text="🔑 Shift Key (1-25):",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#00d9ff"
        )
        key_label.grid(row=2, column=0, sticky="w", pady=(10, 5))

        self.key_entry = ctk.CTkEntry(
            main_frame,
            height=40,
            font=ctk.CTkFont(size=14),
            border_width=2,
            border_color="#39ff14",
            fg_color="#1a1f3a",
            placeholder_text="Enter a number between 1 and 25"
        )
        self.key_entry.grid(row=3, column=0, sticky="ew", pady=(0, 20))

        # Buttons Frame
        buttons_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        buttons_frame.grid(row=4, column=0, pady=20)
        buttons_frame.grid_columnconfigure((0, 1), weight=1)

        # Encrypt Button
        self.encrypt_button = ctk.CTkButton(
            buttons_frame,
            text="🔐 ENCRYPT",
            font=ctk.CTkFont(size=16, weight="bold"),
            height=50,
            width=200,
            fg_color="#39ff14",
            hover_color="#2dd10f",
            text_color="#000000",
            command=self.encrypt_message
        )
        self.encrypt_button.grid(row=0, column=0, padx=10)

        # Decrypt Button
        self.decrypt_button = ctk.CTkButton(
            buttons_frame,
            text="🔓 DECRYPT",
            font=ctk.CTkFont(size=16, weight="bold"),
            height=50,
            width=200,
            fg_color="#00d9ff",
            hover_color="#00b8d4",
            text_color="#000000",
            command=self.decrypt_message
        )
        self.decrypt_button.grid(row=0, column=1, padx=10)

        # Output Section
        output_label = ctk.CTkLabel(
            main_frame,
            text="📤 Result:",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#b829ff"
        )
        output_label.grid(row=5, column=0, sticky="w", pady=(20, 5))

        self.output_textbox = ctk.CTkTextbox(
            main_frame,
            height=100,
            font=ctk.CTkFont(size=14),
            border_width=2,
            border_color="#b829ff",
            fg_color="#1a1f3a",
            state="disabled"
        )
        self.output_textbox.grid(row=6, column=0, sticky="ew", pady=(0, 10))

        # Footer
        footer_label = ctk.CTkLabel(
            self,
            text="Caesar Cipher • Shift-based substitution cipher • Educational Tool",
            font=ctk.CTkFont(size=11),
            text_color="#6b7280"
        )
        footer_label.grid(row=2, column=0, pady=10)

    def caesar_cipher(self, text, shift, mode='encrypt'):
        """
        Perform Caesar cipher encryption or decryption
        """
        result = ""

        # Adjust shift for decryption
        if mode == 'decrypt':
            shift = -shift

        for char in text:
            if char.isalpha():
                # Determine if uppercase or lowercase
                ascii_offset = 65 if char.isupper() else 97

                # Shift the character
                shifted = (ord(char) - ascii_offset + shift) % 26
                result += chr(shifted + ascii_offset)
            else:
                # Keep non-alphabetic characters unchanged
                result += char

        return result

    def validate_inputs(self):
        """
        Validate user inputs
        """
        # Get message
        message = self.message_textbox.get("1.0", "end-1c").strip()
        if not message:
            messagebox.showerror("Error", "Please enter a message!")
            return None, None

        # Get and validate shift key
        try:
            shift = int(self.key_entry.get().strip())
            if shift < 1 or shift > 25:
                messagebox.showerror("Error", "Shift key must be between 1 and 25!")
                return None, None
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid number for the shift key!")
            return None, None

        return message, shift

    def encrypt_message(self):
        """
        Encrypt the message
        """
        message, shift = self.validate_inputs()
        if message is None:
            return

        encrypted = self.caesar_cipher(message, shift, mode='encrypt')
        self.display_result(encrypted)

    def decrypt_message(self):
        """
        Decrypt the message
        """
        message, shift = self.validate_inputs()
        if message is None:
            return

        decrypted = self.caesar_cipher(message, shift, mode='decrypt')
        self.display_result(decrypted)

    def display_result(self, result):
        """
        Display the result in the output textbox
        """
        self.output_textbox.configure(state="normal")
        self.output_textbox.delete("1.0", "end")
        self.output_textbox.insert("1.0", result)
        self.output_textbox.configure(state="disabled")

# Run the application
if __name__ == "__main__":
    app = CaesarCipherApp()
    app.mainloop()
