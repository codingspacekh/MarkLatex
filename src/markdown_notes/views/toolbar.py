import customtkinter as ctk

from markdown_notes.views.theme import MUTED, QUIET, SELECTED


class Toolbar(ctk.CTkFrame):
    """A row of buttons above the editor. It is given what each button does, so it
    doesn't need to know which presenter does the work."""

    def __init__(self, parent):
        super().__init__(parent, height=40, corner_radius=0, fg_color="transparent")
        # Each group of buttons has its own frame. The hint goes in the space between them.
        # pack() gives the two groups their room first, so when the hint's text gets
        # longer or shorter, no button moves. (If the buttons moved, the one under the
        # mouse would slide away, the hint would go, the button would slide back ...
        # and the toolbar would flicker.)
        self.groups = {side: ctk.CTkFrame(self, fg_color="transparent")
                       for side in ("left", "right")}
        self.groups["left"].pack(side="left")
        self.groups["right"].pack(side="right")
        self.hint = ctk.CTkLabel(self, text="", text_color=MUTED, anchor="e")
        self.hint.pack(side="left", fill="x", expand=True, padx=8)

    def add_buttons(self, buttons, side="left"):
        """buttons is a list of (label, tooltip, function).
        With side="right" the first button is the one at the right edge."""
        for label, tooltip, function in buttons:
            button = ctk.CTkButton(self.groups[side], text=label, width=36, height=30,
                                   font=ctk.CTkFont(size=14, weight="bold"),
                                   **dict(QUIET, anchor="center", hover_color=SELECTED),
                                   command=function)
            button.pack(side=side, padx=2, pady=4)
            # a simple "tooltip": the hint label says what the button does
            button.bind("<Enter>", lambda event, text=tooltip: self.hint.configure(text=text))
            button.bind("<Leave>", lambda event: self.hint.configure(text=""))
