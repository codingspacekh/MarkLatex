"""The icons, the drop-down list and the collapsed sidebar."""
import unittest

from tests.screen import ROOT

if ROOT is not None:
    import customtkinter as ctk

    from marklatex.views.dropdown import Dropdown
    from marklatex.views.icons import DRAWINGS, icon, mask


@unittest.skipIf(ROOT is None, "needs a screen")
class IconTest(unittest.TestCase):

    def test_every_icon_has_ink_inside_its_square(self):
        for name in DRAWINGS:
            with self.subTest(name):
                ink = mask(name)
                left, top, right, bottom = ink.getbbox()
                self.assertGreater(right - left, ink.width // 4)        # not a speck
                self.assertTrue(0 <= left and right <= ink.width and bottom <= ink.height)

    def test_the_same_icon_is_made_once(self):
        self.assertIs(icon("trash", 18), icon("trash", 18))
        self.assertIsNot(icon("trash", 18), icon("trash", 16))


@unittest.skipIf(ROOT is None, "needs a screen")
class DropdownTest(unittest.TestCase):

    def setUp(self):
        self.window = ctk.CTkToplevel(ROOT)
        self.window.withdraw()
        self.chosen = []
        self.box = Dropdown(self.window, values=["All notes", "#maths (2)"], command=self.chosen.append)
        self.box.pack()

    def tearDown(self):
        self.box.close()
        self.window.destroy()

    def test_like_an_option_menu(self):
        self.assertEqual(self.box.get(), "All notes")
        self.box.configure(values=["All notes", "#maths (2)", "#physics (1)"])
        self.box.set("#physics (1)")
        self.assertEqual(self.box.get(), "#physics (1)")
        self.assertEqual(self.box.cget("text"), "#physics (1)")
        self.assertEqual(self.chosen, [])                  # set() is quiet, like CTkOptionMenu's

    def test_choosing_from_the_list(self):
        self.box.open()
        self.assertIsNotNone(self.box.popup)
        self.box.choose("#maths (2)")
        self.assertIsNone(self.box.popup)                  # closed again
        self.assertEqual(self.box.get(), "#maths (2)")
        self.assertEqual(self.chosen, ["#maths (2)"])

    def test_clicking_the_box_again_closes_it(self):
        self.box.toggle()
        self.assertIsNotNone(self.box.popup)
        self.box.toggle()
        self.assertIsNone(self.box.popup)

    def test_a_long_list_scrolls(self):
        def scrolls():
            return any(isinstance(widget, ctk.CTkScrollableFrame) for widget in everything(self.box.popup))
        self.box.open()
        self.assertFalse(scrolls())                        # 2: all of them show
        self.box.close()
        self.box.configure(values=[f"#tag{number}" for number in range(30)])
        self.box.open()
        self.assertTrue(scrolls())


def showing(window):
    """Wait (2 s at most) until the window is on the screen: on Windows CustomTkinter
    hides a new window for a moment, to colour its title bar."""
    import time
    give_up = time.monotonic() + 2
    window.update()
    while not window.winfo_ismapped() and time.monotonic() < give_up:
        time.sleep(0.02)
        window.update()


def everything(widget):
    for child in widget.winfo_children():
        yield child
        yield from everything(child)


@unittest.skipIf(ROOT is None, "needs a screen")
class ExportListTest(unittest.TestCase):

    def test_export_opens_the_apps_own_list(self):
        from marklatex.views.toolbar import Toolbar
        window = ctk.CTkToplevel(ROOT)
        window.withdraw()
        done = []
        try:
            toolbar = Toolbar(window)
            toolbar.pack()
            items = [("PDF document", "Cmd+E", lambda: done.append("pdf"), "pdf"),
                     ("Web page (HTML)", "", lambda: done.append("html"), "globe")]
            button = toolbar.add_menu_button("Export", "Export", items, icon_name="export")
            button.invoke()
            menu = toolbar.menus["Export"]
            words = [widget.cget("text") for widget in everything(menu.window)
                     if isinstance(widget, ctk.CTkButton)]
            self.assertEqual(words, ["PDF document", "Web page (HTML)"])
            shortcuts = [widget.cget("text") for widget in everything(menu.window)
                         if isinstance(widget, ctk.CTkLabel) and widget.cget("text")]
            self.assertIn("Cmd+E", shortcuts)
            rows = [widget for widget in everything(menu.window) if isinstance(widget, ctk.CTkButton)]
            rows[1].invoke()
            self.assertEqual(done, ["html"])
            self.assertIsNone(menu.window)                 # closed after the choice
        finally:
            window.destroy()


@unittest.skipIf(ROOT is None, "needs a screen")
class NameBoxTest(unittest.TestCase):

    def test_new_note_and_rename_open_in_the_middle_of_the_app(self):
        import tkinter

        from marklatex.views.dialogs import TextDialog
        app = ctk.CTkToplevel(ROOT)
        tkinter.Wm.wm_geometry(app, "900x600+40+60")      # not in the middle of the screen
        showing(app)
        try:
            for title, name in (("New note", "Untitled"), ("Rename note", "Welcome")):
                with self.subTest(title):
                    dialog = TextDialog(app, title, "Note name:", name)
                    box = dialog.window
                    box.update()
                    self.assertAlmostEqual(box.winfo_x() + box.winfo_width() / 2,
                                           app.winfo_x() + app.winfo_width() / 2, delta=2)
                    self.assertAlmostEqual(box.winfo_y() + box.winfo_height() / 2,
                                           app.winfo_y() + app.winfo_height() / 2, delta=2)
                    self.assertEqual(dialog.entry.get(), name)
                    box.destroy()
        finally:
            app.destroy()


@unittest.skipIf(ROOT is None, "needs a screen")
class QuestionTest(unittest.TestCase):
    """Delete's question, Save changes? and History: in the middle of the app's window."""

    def setUp(self):
        import tkinter
        self.app = ctk.CTkToplevel(ROOT)
        tkinter.Wm.wm_geometry(self.app, "900x600+40+60")
        showing(self.app)

    def tearDown(self):
        self.app.destroy()

    def assert_in_the_middle(self, box):
        box.update()
        self.assertAlmostEqual(box.winfo_x() + box.winfo_width() / 2,
                               self.app.winfo_x() + self.app.winfo_width() / 2, delta=2)
        self.assertAlmostEqual(box.winfo_y() + box.winfo_height() / 2,
                               self.app.winfo_y() + self.app.winfo_height() / 2, delta=2)

    def test_over_a_window_not_showing_yet(self):
        """Tk doesn't know its size yet: the box goes in the middle of the screen."""
        import tkinter

        from marklatex.views.dialogs import center_on_screen, small_window
        hidden = ctk.CTkToplevel(ROOT)
        hidden.withdraw()
        tkinter.Wm.wm_geometry(hidden, "900x600+40+60")
        box = small_window(hidden, "Box")
        try:
            x, y = center_on_screen(box, over=hidden, size=(300, 200))
            middle = ((box.winfo_screenwidth() - 300) // 2, (box.winfo_screenheight() - 200) // 2)
            self.assertEqual((x, y), middle)
        finally:
            box.destroy()
            hidden.destroy()

    def test_delete_asks_with_a_red_delete_button(self):
        from marklatex.views.dialogs import DANGER_FILL, ChoiceDialog
        dialog = ChoiceDialog(self.app, "Delete note", 'Delete "Welcome"?',
                              [("Cancel", False, "second"), ("Delete", True, "danger")], cancel=False)
        self.assert_in_the_middle(dialog.window)
        buttons = {widget.cget("text"): widget for widget in everything(dialog.window)
                   if isinstance(widget, ctk.CTkButton)}
        self.assertEqual(set(buttons), {"Cancel", "Delete"})
        self.assertEqual(tuple(buttons["Delete"].cget("fg_color")), DANGER_FILL)
        buttons["Delete"].invoke()
        self.assertIs(dialog.answer, True)

    def test_escape_cancels(self):
        from marklatex.views.dialogs import ChoiceDialog
        dialog = ChoiceDialog(self.app, "Save changes?", "Save them first?",
                              [("Don't save", "discard", "second"), ("Cancel", "cancel", "second"),
                               ("Save", "save", "primary")], cancel="cancel")
        dialog.window.event_generate("<Escape>")
        self.assertEqual(dialog.answer, "cancel")

    def test_history_opens_in_the_middle(self):
        from types import SimpleNamespace

        from marklatex.views.history_dialog import HistoryDialog
        versions = [SimpleNamespace(label="Today, 10:42"), SimpleNamespace(label="Yesterday, 16:03")]
        restored = []
        presenter = SimpleNamespace(text_of=lambda version: version.label, restore=restored.append)
        dialog = HistoryDialog(self.app, "Welcome", versions, presenter)
        self.assert_in_the_middle(dialog)
        dialog.choose(versions[1])
        self.assertEqual(dialog.text.get("1.0", "end-1c"), "Yesterday, 16:03")
        dialog.restore()
        self.assertEqual(restored, [versions[1]])


@unittest.skipIf(ROOT is None, "needs a screen")
class TabTest(unittest.TestCase):

    def test_close_sits_at_the_tabs_right_edge(self):
        import tkinter

        from marklatex.views.tab_bar import TabBar
        window = ctk.CTkToplevel(ROOT)
        tkinter.Wm.wm_geometry(window, "900x80+40+60")
        try:
            bar = TabBar(window)
            bar.pack(fill="x")
            for name in ("Welcome", "Ideas", "Cheat sheet - Worksheets and books"):
                bar.add_tab(name)
            window.update()
            widths = {}
            for name, (frame, button, close, _) in bar.tabs.items():
                with self.subTest(name):
                    gap = close.winfo_x() - (button.winfo_x() + button.winfo_width())
                    self.assertGreaterEqual(gap, 10)                               # apart from the name
                    self.assertLessEqual(frame.winfo_width() - (close.winfo_x() + close.winfo_width()), 8)
                    widths[name] = frame.winfo_width()
            self.assertEqual(widths["Welcome"], widths["Ideas"])            # short names: one width
            self.assertLess(widths["Welcome"], 200)                         # not CustomTkinter's 200
            self.assertGreater(widths["Cheat sheet - Worksheets and books"], widths["Welcome"])
        finally:
            window.destroy()


@unittest.skipIf(ROOT is None, "needs a screen")
class ManyTabsTest(unittest.TestCase):
    """More tabs than room: the row scrolls sideways, and the chosen tab is in view."""

    def setUp(self):
        import tkinter

        from marklatex.views.tab_bar import TabBar
        self.window = ctk.CTkToplevel(ROOT)
        tkinter.Wm.wm_geometry(self.window, "600x60+40+60")
        self.bar = TabBar(self.window)
        self.bar.pack(fill="x")
        self.names = [f"Note {number}" for number in range(10)]
        for name in self.names:
            self.bar.add_tab(name)
        self.window.update()
        self.bar.fit()
        self.window.update()

    def tearDown(self):
        self.window.destroy()

    def seen(self, name):
        frame = self.bar.tabs[name][0]
        left = self.bar.canvas.canvasx(0)
        right = left + self.bar.canvas.winfo_width()
        return left <= frame.winfo_x() and frame.winfo_x() + frame.winfo_width() <= right

    def test_the_chosen_tab_scrolls_into_view(self):
        self.assertGreater(self.bar.overflow(), 0)
        self.assertTrue(self.bar.scrollbar.winfo_ismapped())      # the scrollbar shows
        self.assertFalse(self.seen("Note 9"))
        self.bar.select("Note 9")
        self.bar.show("Note 9")
        self.assertTrue(self.seen("Note 9"))
        self.bar.select("Note 0")
        self.bar.show("Note 0")
        self.assertTrue(self.seen("Note 0"))

    def test_the_wheel_and_the_trackpad_scroll(self):
        start = self.bar.canvas.canvasx(0)
        self.bar.scroll_by(150)
        self.assertGreater(self.bar.canvas.canvasx(0), start)
        moved = self.bar.canvas.canvasx(0)
        self.bar.on_wheel(type("Event", (), {"num": 5, "delta": 0})())     # one step on (Linux's way)
        self.assertGreater(self.bar.canvas.canvasx(0), moved)
        moved = self.bar.canvas.canvasx(0)
        across = 30                                                    # Tk 9: across in the top half
        self.bar.on_trackpad(type("Event", (), {"delta": -across << 16})())   # (and 0 down)
        self.assertEqual(self.bar.canvas.canvasx(0), moved + across)   # fingers left: later tabs

    def test_the_trackpad_numbers_come_apart_as_tk_9_does_it(self):
        from marklatex.views.tab_bar import trackpad_deltas
        for across, down in ((30, 0), (-30, 0), (0, -12), (5, 7), (-4, -9)):
            self.assertEqual(trackpad_deltas((across << 16) | (down & 0xFFFF)), (across, down))

    def test_with_room_again_the_scrollbar_goes(self):
        self.bar.scroll_by(200)
        for name in self.names[2:]:
            self.bar.remove_tab(name)
        self.window.update()
        self.bar.fit()
        self.assertEqual(self.bar.overflow(), 0)
        self.assertFalse(self.bar.scrollbar.winfo_ismapped())
        self.assertEqual(self.bar.canvas.canvasx(0), 0)            # back at the start


@unittest.skipIf(ROOT is None, "needs a screen")
class RailTest(unittest.TestCase):

    def test_hiding_the_sidebar_leaves_the_logo_strip(self):
        from marklatex.views.sidebar import Rail, Sidebar
        window = ctk.CTkToplevel(ROOT)
        window.withdraw()
        try:
            sidebar = Sidebar(window)
            sidebar.grid(row=0, column=0, sticky="ns")
            sidebar.set_visible(False)
            self.assertIsInstance(sidebar.rail, Rail)
            self.assertFalse(sidebar.grid_info())          # the list is gone ...
            self.assertTrue(sidebar.rail.grid_info())      # ... and the strip is there
            sidebar.set_visible(True)
            self.assertTrue(sidebar.grid_info())
            self.assertFalse(sidebar.rail.grid_info())
        finally:
            window.destroy()


if __name__ == "__main__":
    unittest.main()
