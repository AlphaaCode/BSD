"""Caesar cipher desktop app (CustomTkinter).

The cipher itself lives in caesar.py (shared with the CLI and covered by the tests);
this file only draws the window. The colours are the same as in style.css (the web page).
"""
import sys
from string import ascii_letters

import customtkinter as ctk

import caesar

# Same palette as style.css
BG, SURFACE, SURFACE_2, BORDER = "#0b1020", "#121a30", "#1a2440", "#6f86bd"
TEXT, MUTED = "#e8eefb", "#a3b3d1"
CYAN, GREEN, DANGER, WARN, INK = "#22d3ee", "#4ade80", "#ff8a8a", "#fbbf24", "#04121a"
USED_BG = "#164e63"  # background of the letters that appear in the message
NOTE_COLORS = {"error": DANGER, "warn": WARN, "info": CYAN}
MONO = "Consolas" if sys.platform == "win32" else "Menlo" if sys.platform == "darwin" else "DejaVu Sans Mono"

ctk.set_appearance_mode("dark")


class CaesarApp(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=BG)
        self.title("Caesar cipher - TP01")
        self.geometry("780x820")
        self.minsize(640, 560)
        self.decrypting = False
        self.output = ""  # what the Copy button copies

        # A scrollable body, so the window still works on a small screen.
        body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=8, pady=8)
        body.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(body, text="Caesar cipher", text_color=CYAN,
                     font=ctk.CTkFont(size=28, weight="bold")).grid(row=0, column=0, pady=(8, 0))
        ctk.CTkLabel(body, text="TP01 · every letter is shifted by a secret key",
                     text_color=MUTED).grid(row=1, column=0, pady=(0, 14))

        # ---- card 1: mode, message, key, result
        card = self.make_card(body, row=2)
        modes = ctk.CTkFrame(card, fg_color=SURFACE_2, border_color=BORDER, border_width=1, corner_radius=10)
        self.encrypt_button = ctk.CTkButton(modes, text="Encrypt", width=110, corner_radius=7,
                                            command=lambda: self.set_mode(False))
        self.decrypt_button = ctk.CTkButton(modes, text="Decrypt", width=110, corner_radius=7,
                                            command=lambda: self.set_mode(True))
        self.encrypt_button.pack(side="left", padx=3, pady=3)
        self.decrypt_button.pack(side="left", padx=(0, 3), pady=3)
        self.label(card, "Mode", row=0)
        modes.grid(row=1, column=0, sticky="w", padx=16)

        self.message_label = self.label(card, "Message to encrypt", row=2)
        self.message = ctk.CTkTextbox(card, height=90, fg_color=SURFACE_2, border_color=BORDER, border_width=1,
                                      text_color=TEXT, font=ctk.CTkFont(family=MONO, size=14))
        self.message.grid(row=3, column=0, sticky="ew", padx=16)
        # <<Modified>> fires on every change (typing, paste, cut, undo), unlike <KeyRelease>.
        self.message.bind("<<Modified>>", self.on_message_modified)
        self.message_note = self.note(card, row=4)

        self.label(card, "Key (shift)", row=5)
        self.key_var = ctk.StringVar(value="3")
        self.key_var.trace_add("write", lambda *_: self.refresh())
        self.key_entry = ctk.CTkEntry(card, textvariable=self.key_var, height=38, fg_color=SURFACE_2,
                                      border_color=BORDER, text_color=TEXT)
        self.key_entry.grid(row=6, column=0, sticky="ew", padx=16)
        ctk.CTkLabel(card, text="Any whole number: 3, -5, 29... Keys repeat every 26.", text_color=MUTED,
                     anchor="w", font=ctk.CTkFont(size=12)).grid(row=7, column=0, sticky="w", padx=16)
        self.key_note = self.note(card, row=8)

        self.result_label = self.label(card, "Encrypted text", row=9)
        result_row = ctk.CTkFrame(card, fg_color="transparent")
        result_row.grid(row=10, column=0, sticky="ew", padx=16, pady=(0, 16))
        result_row.grid_columnconfigure(0, weight=1)
        self.result_box = ctk.CTkTextbox(result_row, height=80, fg_color="#080c18", border_color="#c4b5fd",
                                         border_width=1, text_color=TEXT, font=ctk.CTkFont(family=MONO, size=14))
        self.result_box.grid(row=0, column=0, sticky="ew")
        self.copy_button = ctk.CTkButton(result_row, text="Copy", width=80, fg_color="transparent", border_width=1,
                                         border_color=CYAN, text_color=CYAN, hover_color=SURFACE_2,
                                         command=self.copy_output)
        self.copy_button.grid(row=0, column=1, sticky="n", padx=(8, 0))

        # ---- card 2: the alphabet strip and the formula
        card2 = self.make_card(body, row=3, pady=(14, 0))
        ctk.CTkLabel(card2, text="How the key moves the alphabet", text_color=CYAN, anchor="w",
                     font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 4))
        self.strip_caption = ctk.CTkLabel(card2, text="", text_color=MUTED, anchor="w", justify="left",
                                          wraplength=520, font=ctk.CTkFont(size=12))
        self.strip_caption.grid(row=1, column=0, sticky="w", padx=16)
        self.strip_box = ctk.CTkTextbox(card2, height=108, fg_color=SURFACE_2, border_width=0, text_color=TEXT,
                                        wrap="none", font=ctk.CTkFont(family=MONO, size=14))
        self.strip_box.grid(row=2, column=0, sticky="ew", padx=16, pady=8)
        self.strip_box.tag_config("out", foreground=GREEN)
        self.strip_box.tag_config("used", foreground=CYAN, background=USED_BG)  # created last = wins over "out"
        self.formula = ctk.CTkLabel(card2, text="", text_color=TEXT, fg_color=SURFACE_2, corner_radius=8,
                                    anchor="w", justify="left", font=ctk.CTkFont(family=MONO, size=14))
        self.formula.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 16))

        ctk.CTkLabel(body, text="Caesar cipher: C = (P + k) mod 26. Only 25 keys are useful, so anyone can try them "
                                "all (brute force): it is a learning tool, not real protection.",
                     text_color=MUTED, wraplength=560, font=ctk.CTkFont(size=12)).grid(row=4, column=0, pady=14)

        self.set_mode(False)
        self.after(100, self.message.focus_set)

    # ---------- small helpers to build the window ----------
    def make_card(self, parent, row, pady=0):
        card = ctk.CTkFrame(parent, fg_color=SURFACE, border_color="#2f4170", border_width=1, corner_radius=12)
        card.grid(row=row, column=0, sticky="ew", padx=8, pady=pady)
        card.grid_columnconfigure(0, weight=1)
        return card

    def label(self, parent, text, row):
        lab = ctk.CTkLabel(parent, text=text, anchor="w", font=ctk.CTkFont(size=14, weight="bold"))
        lab.grid(row=row, column=0, sticky="w", padx=16, pady=(14 if row < 3 else 10, 4))
        return lab

    def note(self, parent, row):
        lab = ctk.CTkLabel(parent, text="", anchor="w", justify="left", wraplength=520)  # fixed: fits even in the smallest window
        lab.grid(row=row, column=0, sticky="w", padx=16, pady=(4, 0))
        lab.grid_remove()  # hidden until there is something to say
        return lab

    @staticmethod
    def show_note(lab, note):
        """note = (level, text) or None."""
        if note:
            lab.configure(text=note[1], text_color=NOTE_COLORS[note[0]])
            lab.grid()
        else:
            lab.grid_remove()

    @staticmethod
    def set_text(box, content):
        box.configure(state="normal")  # a read-only box must be unlocked to change its text
        box.delete("1.0", "end")
        box.insert("1.0", content)
        box.configure(state="disabled")

    # ---------- behaviour ----------
    def set_mode(self, decrypting):
        self.decrypting = decrypting
        for button, active in ((self.encrypt_button, not decrypting), (self.decrypt_button, decrypting)):
            button.configure(fg_color=CYAN if active else SURFACE_2, text_color=INK if active else MUTED,
                             hover_color="#67e8f9" if active else "#243257")
        self.refresh()

    def on_message_modified(self, _event):
        if self.message.edit_modified():
            self.message.edit_modified(False)  # re-arm the flag, otherwise the event only fires once
            self.refresh()

    def refresh(self):
        """Recompute everything from the two inputs. Called after every change, so no Encrypt button is needed."""
        text = self.message.get("1.0", "end-1c")  # not stripped: spaces and line breaks are part of the message
        self.message_label.configure(text="Message to decrypt" if self.decrypting else "Message to encrypt")
        self.result_label.configure(text="Decrypted text" if self.decrypting else "Encrypted text")
        kept = caesar.kept_note(text)
        self.show_note(self.message_note, kept and ("info", kept))

        key = self.key_var.get()
        try:
            shift = caesar.parse_key(key)
        except ValueError as err:
            shift = None
            self.show_note(self.key_note, ("error", str(err)))
            self.key_entry.configure(border_color=DANGER)
        else:
            self.show_note(self.key_note, caesar.key_notice(key, shift))
            self.key_entry.configure(border_color=BORDER)

        self.output = ""
        if shift is None:
            placeholder = "Enter a valid key to see the result."
        else:
            self.output = (caesar.decrypt if self.decrypting else caesar.encrypt)(text, shift)
            placeholder = "Your result appears here."
        self.result_box.configure(text_color=TEXT if self.output else MUTED)
        self.set_text(self.result_box, self.output or placeholder)
        self.copy_button.configure(state="normal" if self.output else "disabled")
        self.draw_strip(shift, text)

    def draw_strip(self, shift, text):
        """Two rows (input letter / output letter) for A-M, then for N-Z. Letters used in the message are highlighted."""
        if shift is None:
            self.strip_caption.configure(text="")
            self.set_text(self.strip_box, "")
            self.formula.configure(text="")
            return
        sign = "-" if self.decrypting else "+"
        self.strip_caption.configure(text=f"Shift {sign}{shift}: every letter on the Input row is replaced by the "
                                          "letter under it. Letters used in your message are highlighted.")
        out = caesar.shifted_alphabet(-shift if self.decrypting else shift)
        used = {c.upper() for c in text if c in ascii_letters}  # test each letter first: 'ß'.upper() is 'SS'
        lines = []
        for start in (0, 13):
            lines.append("Input  " + "  ".join(caesar.ALPHABET[start:start + 13]))
            lines.append("Output " + "  ".join(out[start:start + 13]))
            lines.append("")
        self.set_text(self.strip_box, "\n".join(lines[:-1]))
        self.strip_box.configure(state="normal")
        for block in (0, 1):
            for row in (0, 1):
                line = block * 3 + row + 1  # Tk lines start at 1: lines 1-2, a blank line 3, then lines 4-5
                if row == 1:
                    self.strip_box.tag_add("out", f"{line}.7", f"{line}.end")
                for j in range(13):
                    if caesar.ALPHABET[block * 13 + j] in used:
                        col = 7 + 3 * j  # each cell is 3 characters wide, after the 7-character row title
                        self.strip_box.tag_add("used", f"{line}.{col}", f"{line}.{col + 1}")
        self.strip_box.configure(state="disabled")
        example = caesar.first_letter_example(text, shift, self.decrypting)
        self.formula.configure(text=("  First letter: " + example) if example
                               else "  Type a letter (A-Z) to see the calculation.")

    def copy_output(self):
        if not self.output:
            return
        self.clipboard_clear()
        self.clipboard_append(self.output)
        self.update()  # on Windows, flush now so the text stays in the clipboard after the app is closed
        self.copy_button.configure(text="Copied ✓")
        self.after(1500, lambda: self.copy_button.configure(text="Copy"))


if __name__ == "__main__":
    CaesarApp().mainloop()
