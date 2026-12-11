# stand-in for Sublime's `sublime_plugin` module, with only what the plugin uses


class WindowCommand:

    def __init__(self, window):
        self.window = window
