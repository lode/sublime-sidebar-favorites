# fakes for the Sublime objects the plugin uses: windows and views

import copy


class FakeView:

    def __init__(self, file_name):
        self.view_file_name = file_name

    def file_name(self):
        return self.view_file_name


class FakeWindow:
    # like `sublime.Window`, `project_data()` returns a copy: changes only count after `set_project_data()`

    def __init__(self, sublime_project_file, sublime_project_data):
        self.sublime_project_file = sublime_project_file
        self.sublime_project_data = sublime_project_data
        self.active_view_instance = None
        self.quick_panel = None
        self.input_panel = None

    def project_file_name(self):
        return self.sublime_project_file

    def project_data(self):
        sublime_project_data = copy.deepcopy(self.sublime_project_data)

        return sublime_project_data

    def set_project_data(self, sublime_project_data):
        self.sublime_project_data = copy.deepcopy(sublime_project_data)

    def active_view(self):
        return self.active_view_instance

    def show_quick_panel(self, items, on_done, placeholder=None):
        self.quick_panel = {"items": items, "on_done": on_done}

    def show_input_panel(self, caption, initial_text, on_done, on_change, on_cancel):
        self.input_panel = {"caption": caption, "on_done": on_done}
