import sys

import customtkinter as ctk

from markdown_notes.views.theme import DIVIDER, DIVIDER_HOVER

# The arrow that shows the bar can be dragged left and right.
CURSOR = "resizeleftright" if sys.platform == "darwin" else "sb_h_double_arrow"


class Divider(ctk.CTkFrame):
    """The bar between the editor and the preview. Drag it to give one of them more
    room, double-click it to make them the same width again.

    While dragging it only tells the window, so the panes follow the mouse. When the
    mouse is let go it tells the presenter once, which saves the new place."""

    def __init__(self, parent, window):
        super().__init__(parent, width=6, corner_radius=0, fg_color=DIVIDER, cursor=CURSOR)
        self.window = window                     # the MainWindow: it moves the panes
        self.presenter = None                    # the PreviewPresenter: it saves the place
        self.bind("<B1-Motion>", self.on_drag)
        self.bind("<ButtonRelease-1>", lambda event: self.presenter.split_changed(self.window.split))
        self.bind("<Double-Button-1>", lambda event: self.presenter.split_changed(0.5))
        self.bind("<Enter>", lambda event: self.configure(fg_color=DIVIDER_HOVER))
        self.bind("<Leave>", lambda event: self.configure(fg_color=DIVIDER))

    def on_drag(self, event):
        panes = self.master
        width = panes.winfo_width()
        if width > 1:
            self.window.set_split((event.x_root - panes.winfo_rootx()) / width)
