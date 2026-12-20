"""Run something once you've stopped typing: a "debounce".

Every key press calls start(), which pushes the run back again. So the function
runs only once, after milliseconds without a key. The preview, the search, the
autosave and the editor's colours all wait like this.
"""


class Later:
    def __init__(self, window, milliseconds, function):
        self.window = window                 # anything with schedule() and cancel()
        self.milliseconds = milliseconds
        self.function = function
        self.job = None                      # the waiting run, or None

    def start(self):
        """(Re)start the wait: the function runs milliseconds from now."""
        self.stop()
        self.job = self.window.schedule(self.milliseconds, self.run)

    def stop(self):
        if self.job is not None:
            self.window.cancel(self.job)
            self.job = None

    def now(self):
        """Run it straight away, instead of waiting."""
        self.stop()
        self.function()

    @property
    def waiting(self):
        return self.job is not None

    def run(self):
        self.job = None
        self.function()
