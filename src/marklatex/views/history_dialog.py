import customtkinter as ctk

from marklatex.views.icon import set_dialog_icon
from marklatex.views.theme import QUIET, SELECTED, code_family


class HistoryDialog(ctk.CTkToplevel):
    """Older versions on the left, the chosen one on the right, and Restore."""

    def __init__(self, parent, name, versions, presenter):
        super().__init__(parent)
        self.title(f"History of {name}")
        self.geometry("760x480")
        self.transient(parent)
        set_dialog_icon(self)
        self.presenter = presenter
        self.chosen = None
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        column = ctk.CTkFrame(self, width=200)
        column.grid(row=0, column=0, sticky="ns", padx=(12, 6), pady=12)
        ctk.CTkLabel(column, text="Saved versions", font=ctk.CTkFont(weight="bold")
                     ).pack(padx=12, pady=(10, 6))
        self.buttons = []
        for version in versions:
            button = ctk.CTkButton(column, text=version.label, **QUIET,
                                   command=lambda v=version: self.choose(v))
            button.pack(fill="x", padx=6, pady=1)
            self.buttons.append((version, button))

        self.text = ctk.CTkTextbox(self, wrap="word", font=ctk.CTkFont(family=code_family(), size=14))
        self.text.grid(row=0, column=1, sticky="nsew", padx=(6, 12), pady=12)
        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.grid(row=1, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 12))
        ctk.CTkButton(bottom, text="Close", width=90, fg_color="gray40",
                      command=self.destroy).pack(side="right")
        ctk.CTkButton(bottom, text="Restore this version", command=self.restore
                      ).pack(side="right", padx=8)
        self.choose(versions[0])

    def choose(self, version):
        self.chosen = version
        for other, button in self.buttons:
            button.configure(fg_color=SELECTED if other == version else "transparent")
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", self.presenter.text_of(version))
        self.text.configure(state="disabled")

    def restore(self):
        self.presenter.restore(self.chosen)
        self.destroy()
