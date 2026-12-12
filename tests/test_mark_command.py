import os
import unittest
from unittest import mock

from support import sidebar_favorites
from support.fakes import FakeView, FakeWindow
from support.sidebar_favorites_test_case import SidebarFavoritesTestCase


class MarkCommandTest(SidebarFavoritesTestCase):

    def test_without_project_shows_status_message_and_creates_nothing(self):
        window = FakeWindow(None, None)
        mark_command = sidebar_favorites.SidebarFavoritesMarkCommand(window)

        mark_command.run(files=[self.create_project_file("x.php")])

        self.assertEqual(self.last_status_message(), "SidebarFavorites: save this window as a project first")
        self.assertFalse(os.path.exists(os.path.dirname(self.favorites_directory)))

    def test_first_mark_puts_favorites_folder_on_top_of_project(self):
        self.mark_command.run(files=[self.create_project_file("x.php")])

        sublime_project_folders = self.window.sublime_project_data["folders"]
        favorites_folder = {
            "name": "★ Favorites",
            "path": self.favorites_directory,
            "follow_symlinks": True,
            "index_exclude_patterns": ["*"],
        }
        self.assertEqual(sublime_project_folders, [favorites_folder, {"path": "."}])

    def test_mark_creates_absolute_link_to_project_file(self):
        project_file = self.create_project_file("app/x.php")

        self.mark_command.run(files=[project_file])

        self.assertEqual(self.favorites_tree(), ["x.php"])
        self.assertEqual(os.readlink(self.favorite_link("x.php")), project_file)
        self.assertEqual(self.last_status_message(), "SidebarFavorites: marked as favorite")

    def test_refresh_is_off_by_default(self):
        self.mark_command.run(files=[self.create_project_file("x.php")])

        self.assertEqual(self.favorites_tree(), ["x.php"])
        self.assertEqual(self.window.commands, [])

    def test_refresh_when_turned_on(self):
        self.turn_on_refresh()

        self.mark_command.run(files=[self.create_project_file("x.php")])

        self.assertEqual(self.window.commands, ["refresh_folder_list"])

    def test_refresh_waits_for_a_conflict_name(self):
        self.turn_on_refresh()

        self.mark_command.run(files=[self.create_project_file("app/index.php"), self.create_project_file("web/index.php")])
        self.assertEqual(self.window.commands, [])

        self.window.input_panel["on_done"]("web-index.php")
        self.assertEqual(self.window.commands, ["refresh_folder_list"])

    def test_refresh_after_cancelled_conflict(self):
        self.turn_on_refresh()

        self.mark_command.run(files=[self.create_project_file("app/index.php"), self.create_project_file("web/index.php")])
        self.window.input_panel["on_cancel"]()

        self.assertEqual(self.window.commands, ["refresh_folder_list"])

    def test_conflict_asks_for_a_name(self):
        project_files = [self.create_project_file("app/admin/index.php"), self.create_project_file("web/admin/index.php")]

        self.mark_command.run(files=project_files)

        self.assertEqual(self.favorites_tree(), ["index.php"])
        self.assertEqual(self.window.input_panel["caption"], "Name taken in (no group), new name:")
        self.assertEqual(self.window.input_panel["initial_text"], "index.php")

    def test_conflict_with_own_name(self):
        web_project_file = self.create_project_file("web/admin/index.php")
        self.mark_command.run(files=[self.create_project_file("app/admin/index.php"), web_project_file])

        self.window.input_panel["on_done"]("index (web).php")

        self.assertEqual(self.favorites_tree(), ["index (web).php", "index.php"])
        self.assertEqual(os.readlink(self.favorite_link("index (web).php")), web_project_file)
        self.assertEqual(self.last_status_message(), "SidebarFavorites: marked as favorite")

    def test_conflict_with_taken_name_asks_again(self):
        self.mark_command.run(files=[self.create_project_file("app/index.php"), self.create_project_file("web/index.php")])

        self.window.input_panel["on_done"]("index.php")

        self.assertEqual(self.window.input_panel["caption"], "Invalid or taken name in (no group), new name:")
        self.assertEqual(self.favorites_tree(), ["index.php"])

    def test_conflict_with_broken_link_asks_for_a_name(self):
        self.mark_command.run(files=[self.create_project_file("app/index.php")])
        os.remove(os.path.join(self.project_directory, "app/index.php"))

        self.mark_command.run(files=[self.create_project_file("web/index.php")])

        self.assertEqual(self.window.input_panel["caption"], "Name taken in (no group), new name:")

    def test_conflict_cancelled_leaves_remaining_files_unmarked(self):
        self.mark_command.run(files=[
            self.create_project_file("app/index.php"), self.create_project_file("web/index.php"), self.create_project_file("y.php"),
        ])

        self.window.input_panel["on_cancel"]()

        self.assertEqual(self.favorites_tree(), ["index.php"])
        self.assertEqual(self.last_status_message(), "SidebarFavorites: cancelled, the remaining files are unchanged")

    def test_mark_active_file(self):
        self.window.active_view_instance = FakeView(self.create_project_file("x.php"))

        self.mark_command.run()

        self.assertEqual(self.favorites_tree(), ["x.php"])

    def test_already_favorite_is_not_marked_again(self):
        project_file = self.create_project_file("x.php")
        self.mark_command.run(files=[project_file])

        self.mark_command.run(files=[project_file])

        self.assertEqual(self.favorites_tree(), ["x.php"])
        self.assertEqual(self.last_status_message(), "SidebarFavorites: no file to mark, or already a favorite")

    def test_directory_is_not_marked(self):
        os.makedirs(os.path.join(self.project_directory, "app"))

        self.mark_command.run(files=[os.path.join(self.project_directory, "app")])

        self.assertFalse(os.path.exists(self.favorites_directory))

    def test_favorites_folder_is_added_once(self):
        self.mark_command.run(files=[self.create_project_file("a.php")])
        self.mark_command.run(files=[self.create_project_file("b.php")])

        self.assertEqual(len(self.window.sublime_project_data["folders"]), 2)

    def test_relative_favorites_folder_path_is_not_added_again(self):
        self.mark_command.run(files=[self.create_project_file("a.php")])
        favorites_folder = self.window.sublime_project_data["folders"][0]
        favorites_folder["path"] = os.path.relpath(self.favorites_directory, self.project_directory)

        self.mark_command.run(files=[self.create_project_file("b.php")])

        self.assertEqual(len(self.window.sublime_project_data["folders"]), 2)

    def test_home_relative_favorites_folder_path_is_not_added_again(self):
        self.mark_command.run(files=[self.create_project_file("a.php")])
        favorites_folder = self.window.sublime_project_data["folders"][0]
        favorites_folder["path"] = "~" + self.favorites_directory[len(self.root_directory):]

        # `expanduser` reads `HOME`: point it at the temporary root directory
        with mock.patch.dict(os.environ, {"HOME": self.root_directory}):
            self.mark_command.run(files=[self.create_project_file("b.php")])

        self.assertEqual(len(self.window.sublime_project_data["folders"]), 2)

    def test_visible_for_project_file_not_yet_favorite(self):
        self.assertTrue(self.mark_command.is_visible(files=[self.create_project_file("x.php")]))

    def test_hidden_for_favorite_project_file(self):
        project_file = self.create_project_file("x.php")
        self.mark_command.run(files=[project_file])

        self.assertFalse(self.mark_command.is_visible(files=[project_file]))

    def test_hidden_for_favorite_link(self):
        self.mark_command.run(files=[self.create_project_file("x.php")])

        self.assertFalse(self.mark_command.is_visible(files=[self.favorite_link("x.php")]))

    def test_visible_without_project_to_explain_why(self):
        mark_command = sidebar_favorites.SidebarFavoritesMarkCommand(FakeWindow(None, None))

        self.assertTrue(mark_command.is_visible(files=[self.create_project_file("x.php")]))

    def test_hidden_without_selected_file(self):
        self.assertFalse(self.mark_command.is_visible())

if __name__ == "__main__":
    unittest.main()
