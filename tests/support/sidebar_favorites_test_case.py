# base test case: a temporary project, the plugin's commands and helpers to inspect the favorites

import os
import tempfile
import unittest

from support import sidebar_favorites
from support.fakes import FakeWindow

import sublime


class SidebarFavoritesTestCase(unittest.TestCase):

    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)

        # resolve symlinks in the temporary path (e.g. `/tmp` on macOS), as the plugin compares real paths
        self.root_directory = os.path.realpath(temporary_directory.name)

        sublime.packages_directory = os.path.join(self.root_directory, "config", "Packages")
        sublime.status_messages.clear()
        sublime.user_settings.clear()

        self.project_directory = os.path.join(self.root_directory, "project")
        os.makedirs(self.project_directory)
        sublime_project_file = os.path.join(self.project_directory, "test.sublime-project")
        self.window = FakeWindow(sublime_project_file, {"folders": [{"path": "."}]})
        self.favorites_directory = sidebar_favorites.get_favorites_directory(self.window)

        self.mark_command = sidebar_favorites.SidebarFavoritesMarkCommand(self.window)
        self.change_command = sidebar_favorites.SidebarFavoritesChangeCommand(self.window)
        self.remove_command = sidebar_favorites.SidebarFavoritesRemoveCommand(self.window)

    def create_project_file(self, relative_path):
        project_file = os.path.join(self.project_directory, relative_path)
        os.makedirs(os.path.dirname(project_file), exist_ok=True)
        with open(project_file, "w") as file:
            file.write("content")

        return project_file

    def favorite_link(self, relative_path):
        favorite_link = os.path.join(self.favorites_directory, relative_path)

        return favorite_link

    def favorites_tree(self):
        # all entries relative to the favorites directory: `name`, `group/` and `group/name`
        favorites_tree = []
        for entry_name in os.listdir(self.favorites_directory):
            entry = os.path.join(self.favorites_directory, entry_name)
            if os.path.isdir(entry) and not os.path.islink(entry):
                favorites_tree.append(entry_name + "/")
                favorites_tree += [entry_name + "/" + group_entry_name for group_entry_name in os.listdir(entry)]
                continue

            favorites_tree.append(entry_name)

        return sorted(favorites_tree)

    def turn_on_refresh(self):
        sublime.user_settings["SidebarFavorites.sublime-settings"] = {"refresh_folders_after_change": True}

    def last_status_message(self):
        last_status_message = sublime.status_messages[-1] if sublime.status_messages else None

        return last_status_message

    def choose_in_quick_panel(self, label):
        quick_panel_items = self.window.quick_panel["items"]
        self.window.quick_panel["on_done"](quick_panel_items.index(label))
