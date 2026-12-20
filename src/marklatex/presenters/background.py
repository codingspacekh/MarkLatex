"""Slow work (the internet) on another thread, so the window doesn't freeze.

tkinter may only be used from its own thread. So the work never touches a view: its
answer (and how far it has got) waits in a queue, and the window's thread picks it up
every 100 ms, and hands it to done() (and progress()) there.
"""
import queue
import threading

POLL = 100                                   # ms between looks at the queue


class Background:
    def __init__(self, window):
        self.window = window                 # anything with schedule()
        self.answers = queue.Queue()
        self.running = 0                     # works started and not yet done
        self.polling = False

    def run(self, work, done, progress=None):
        """work(report) runs on its own thread; report(percent) says how far it is.
        Then done(result, error) runs on the window's thread: error is None, or what
        went wrong (and result is None)."""
        def report(percent):
            if progress is not None:
                self.answers.put((progress, (percent,)))

        def thread():
            try:
                result, error = work(report), None
            except Exception as problem:     # any failure is shown, not lost on the thread
                result, error = None, problem
            self.answers.put((done, (result, error)))

        self.running += 1
        threading.Thread(target=thread, daemon=True).start()
        if not self.polling:
            self.polling = True
            self.window.schedule(POLL, self.poll)

    def poll(self):
        try:
            while True:
                function, arguments = self.answers.get_nowait()
                if len(arguments) == 2:              # done(result, error): one work less
                    self.running -= 1
                function(*arguments)
        except queue.Empty:
            pass
        if self.running > 0:
            self.window.schedule(POLL, self.poll)
        else:
            self.polling = False
