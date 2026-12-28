# fakes for the Sublime objects the plugin uses: windows and views

import copy


class FakeSheet:

    def __init__(self, view=None):
        self.sheet_view = view

    def view(self):
        return self.sheet_view

    def file_name(self):
        return self.sheet_view.file_name()


class FakeView:

    def __init__(self, file_name, dirty=False):
        self.view_file_name = file_name
        self.dirty = dirty
        self.closed = False
        self.view_sheet = FakeSheet(self)

    def file_name(self):
        return self.view_file_name

    def sheet(self):
        return self.view_sheet

    def is_dirty(self):
        return self.dirty

    def close(self):
        self.closed = True


class FakeWindow:
    # like `sublime.Window`, `project_data()` returns a copy: changes only count after `set_project_data()`

    def __init__(self, sublime_project_file, sublime_project_data):
        self.sublime_project_file = sublime_project_file
        self.sublime_project_data = sublime_project_data
        self.active_view_instance = None
        self.layout_groups = [[]]
        self.opened_files = []
        self.opened_in_layout_groups = []
        self.commands = []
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

    def open_file(self, file_name, group=-1):
        # like Sublime, the opened file becomes the active view
        self.opened_files.append(file_name)
        self.opened_in_layout_groups.append(group)
        self.active_view_instance = FakeView(file_name)

    def sheets_in_group(self, group):
        sheets = [view.sheet() for view in self.layout_groups[group]]

        return sheets

    def run_command(self, command, args=None):
        self.commands.append(command)

    def show_quick_panel(self, items, on_done, placeholder=None):
        self.quick_panel = {"items": items, "on_done": on_done}

    def show_input_panel(self, caption, initial_text, on_done, on_change, on_cancel):
        self.input_panel = {
            "caption": caption,
            "initial_text": initial_text,
            "on_done": on_done,
            "on_cancel": on_cancel,
        }
