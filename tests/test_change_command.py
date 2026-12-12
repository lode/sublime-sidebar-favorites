import os
import unittest
from unittest import mock

from support import sidebar_favorites
from support.fakes import FakeView
from support.sidebar_favorites_test_case import SidebarFavoritesTestCase


class ChangeCommandTest(SidebarFavoritesTestCase):

    def setUp(self):
        super().setUp()
        self.project_file = self.create_project_file("app/x.php")
        self.mark_command.run(files=[self.project_file])

    def change_to_new_group(self, files, typed_group_name):
        self.change_command.run(files=files)
        self.choose_in_quick_panel("+ new group…")
        self.window.input_panel["on_done"](typed_group_name)

    def test_quick_panel_lists_no_group_sorted_groups_and_new_group(self):
        os.makedirs(self.favorite_link("beta"))
        os.makedirs(self.favorite_link("Alpha"))

        self.change_command.run(files=[self.favorite_link("x.php")])

        self.assertEqual(self.window.quick_panel["items"], ["(no group)", "Alpha", "beta", "+ new group…"])

    def test_change_to_new_group(self):
        self.change_to_new_group([self.favorite_link("x.php")], "  Config ")

        self.assertEqual(self.favorites_tree(), ["Config/", "Config/x.php"])
        self.assertEqual(os.readlink(self.favorite_link("Config/x.php")), self.project_file)
        self.assertEqual(self.last_status_message(), "SidebarFavorites: changed to Config")

    def test_change_to_existing_group(self):
        os.makedirs(self.favorite_link("Config"))

        self.change_command.run(files=[self.favorite_link("x.php")])
        self.choose_in_quick_panel("Config")

        self.assertEqual(self.favorites_tree(), ["Config/", "Config/x.php"])

    def test_change_back_to_no_group(self):
        self.change_to_new_group([self.favorite_link("x.php")], "Config")

        self.change_command.run(files=[self.favorite_link("Config/x.php")])
        self.choose_in_quick_panel("(no group)")

        self.assertEqual(self.favorites_tree(), ["Config/", "x.php"])

    def test_change_via_project_file(self):
        self.change_to_new_group([self.project_file], "Config")

        self.assertEqual(self.favorites_tree(), ["Config/", "Config/x.php"])

    def test_change_via_active_file(self):
        self.window.active_view_instance = FakeView(self.project_file)

        self.change_to_new_group(None, "Config")

        self.assertEqual(self.favorites_tree(), ["Config/", "Config/x.php"])

    def create_conflict(self):
        # `Config/x.php` exists, and another `x.php` at the root is about to move to `Config`
        self.change_to_new_group([self.favorite_link("x.php")], "Config")
        self.mark_command.run(files=[self.create_project_file("other/x.php")])

        self.change_command.run(files=[self.favorite_link("x.php")])
        self.choose_in_quick_panel("Config")

    def test_without_conflict_does_not_ask_for_a_name(self):
        os.makedirs(self.favorite_link("Config"))
        self.window.input_panel = None

        self.change_command.run(files=[self.favorite_link("x.php")])
        self.choose_in_quick_panel("Config")

        self.assertIsNone(self.window.input_panel)
        self.assertEqual(self.favorites_tree(), ["Config/", "Config/x.php"])

    def test_conflict_asks_for_a_name_starting_from_the_current_name(self):
        self.create_conflict()

        self.assertEqual(self.window.input_panel["caption"], "Name taken in Config, new name:")
        self.assertEqual(self.window.input_panel["initial_text"], "x.php")
        self.assertEqual(self.favorites_tree(), ["Config/", "Config/x.php", "x.php"])

    def test_conflict_with_own_name(self):
        self.create_conflict()

        self.window.input_panel["on_done"]("  x (other).php ")

        self.assertEqual(self.favorites_tree(), ["Config/", "Config/x (other).php", "Config/x.php"])
        self.assertEqual(
            os.readlink(self.favorite_link("Config/x (other).php")),
            os.path.join(self.project_directory, "other/x.php"),
        )
        self.assertEqual(self.last_status_message(), "SidebarFavorites: changed to Config")

    def test_conflict_with_taken_name_asks_again(self):
        self.create_conflict()

        self.window.input_panel["on_done"]("x.php")

        self.assertEqual(self.window.input_panel["caption"], "Invalid or taken name in Config, new name:")
        self.assertEqual(self.window.input_panel["initial_text"], "x.php")
        self.assertEqual(self.favorites_tree(), ["Config/", "Config/x.php", "x.php"])

    def test_conflict_with_invalid_names_asks_again(self):
        self.create_conflict()

        for typed_link_name in ["", "  ", ".", "..", "a/b", "/tmp/x.php"]:
            with self.subTest(typed_link_name=typed_link_name):
                self.window.input_panel["on_done"](typed_link_name)

                self.assertEqual(self.window.input_panel["caption"], "Invalid or taken name in Config, new name:")
                self.assertEqual(self.favorites_tree(), ["Config/", "Config/x.php", "x.php"])

    def test_conflict_cancelled_keeps_remaining_favorites_in_place(self):
        self.change_to_new_group([self.favorite_link("x.php")], "Config")
        self.mark_command.run(files=[self.create_project_file("other/x.php"), self.create_project_file("y.php")])

        self.change_command.run(files=[self.favorite_link("x.php"), self.favorite_link("y.php")])
        self.choose_in_quick_panel("Config")
        self.window.input_panel["on_cancel"]()

        self.assertEqual(self.favorites_tree(), ["Config/", "Config/x.php", "x.php", "y.php"])
        self.assertEqual(self.last_status_message(), "SidebarFavorites: cancelled, the remaining files are unchanged")

    def test_conflict_halfway_moves_the_rest_after_the_name(self):
        self.change_to_new_group([self.favorite_link("x.php")], "Config")
        self.mark_command.run(files=[
            self.create_project_file("y.php"), self.create_project_file("other/x.php"), self.create_project_file("z.php"),
        ])

        self.change_command.run(files=[self.favorite_link("y.php"), self.favorite_link("x.php"), self.favorite_link("z.php")])
        self.choose_in_quick_panel("Config")

        # `y.php` moved before the conflict, `z.php` waits for the name
        self.assertEqual(self.favorites_tree(), ["Config/", "Config/x.php", "Config/y.php", "x.php", "z.php"])

        self.window.input_panel["on_done"]("x (other).php")

        self.assertEqual(
            self.favorites_tree(),
            ["Config/", "Config/x (other).php", "Config/x.php", "Config/y.php", "Config/z.php"],
        )

    def test_hand_written_name_is_kept(self):
        self.create_conflict()
        self.window.input_panel["on_done"]("x (other).php")

        self.change_to_new_group([self.favorite_link("Config/x (other).php")], "Archive")

        self.assertEqual(self.favorites_tree(), ["Archive/", "Archive/x (other).php", "Config/", "Config/x.php"])

    def test_link_already_in_destination_stays(self):
        self.window.input_panel = None

        self.change_command.run(files=[self.favorite_link("x.php")])
        self.choose_in_quick_panel("(no group)")

        # its own name is taken by itself: that is no conflict to ask about
        self.assertIsNone(self.window.input_panel)
        self.assertEqual(self.favorites_tree(), ["x.php"])
        self.assertEqual(self.last_status_message(), "SidebarFavorites: changed to (no group)")

    def test_invalid_group_names_are_refused(self):
        for typed_group_name in ["", "  ", ".", "..", "a/b", "/tmp"]:
            with self.subTest(typed_group_name=typed_group_name):
                self.change_to_new_group([self.favorite_link("x.php")], typed_group_name)

                self.assertEqual(self.favorites_tree(), ["x.php"])
                self.assertEqual(self.last_status_message(), "SidebarFavorites: invalid group name")

    def test_guard_refuses_group_outside_favorites_directory(self):
        # a backstop: the group name check already stops this, so call `change()` directly
        # with a name that passes it, and fake that it resolves outside the favorites directory
        with mock.patch.object(sidebar_favorites, "is_inside_directory", return_value=False):
            with self.assertRaises(ValueError):
                self.change_command.change([self.favorite_link("x.php")], self.favorites_directory, "Config")

        self.assertEqual(self.favorites_tree(), ["x.php"])

    def test_cancelled_quick_panel_changes_nothing(self):
        self.change_command.run(files=[self.favorite_link("x.php")])
        self.window.quick_panel["on_done"](-1)

        self.assertEqual(self.favorites_tree(), ["x.php"])

    def test_refresh_when_turned_on(self):
        self.turn_on_refresh()

        self.change_to_new_group([self.favorite_link("x.php")], "Config")

        self.assertEqual(self.window.commands, ["refresh_folder_list"])

    def test_not_a_favorite_shows_status_message(self):
        self.change_command.run(files=[self.create_project_file("other.php")])

        self.assertIsNone(self.window.quick_panel)
        self.assertEqual(self.last_status_message(), "SidebarFavorites: not a favorite")

    def test_visible_for_favorite_link_and_project_file(self):
        self.assertTrue(self.change_command.is_visible(files=[self.favorite_link("x.php")]))
        self.assertTrue(self.change_command.is_visible(files=[self.project_file]))

    def test_hidden_for_non_favorite(self):
        self.assertFalse(self.change_command.is_visible(files=[self.create_project_file("other.php")]))

if __name__ == "__main__":
    unittest.main()
