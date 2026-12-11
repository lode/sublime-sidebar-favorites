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

    def test_prefix_is_recalculated_in_destination(self):
        self.mark_command.run(files=[self.create_project_file("other/x.php")])

        self.change_to_new_group([self.favorite_link("other › x.php")], "Config")

        self.assertEqual(self.favorites_tree(), ["Config/", "Config/x.php", "x.php"])

    def test_conflict_in_destination_adds_prefix(self):
        self.change_to_new_group([self.favorite_link("x.php")], "Config")
        self.mark_command.run(files=[self.create_project_file("other/x.php")])

        self.change_command.run(files=[self.favorite_link("x.php")])
        self.choose_in_quick_panel("Config")

        self.assertEqual(self.favorites_tree(), ["Config/", "Config/other › x.php", "Config/x.php"])

    def test_link_already_in_destination_stays(self):
        self.change_command.run(files=[self.favorite_link("x.php")])
        self.choose_in_quick_panel("(no group)")

        self.assertEqual(self.favorites_tree(), ["x.php"])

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
