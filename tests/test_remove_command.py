import os
import unittest
from unittest import mock

from support import sidebar_favorites
from support.fakes import FakeView
from support.sidebar_favorites_test_case import SidebarFavoritesTestCase


class RemoveCommandTest(SidebarFavoritesTestCase):

    def setUp(self):
        super().setUp()
        self.project_file = self.create_project_file("app/x.php")
        self.mark_command.run(files=[self.project_file])

    def test_remove_via_favorite_link_keeps_project_file(self):
        self.remove_command.run(files=[self.favorite_link("x.php")])

        self.assertEqual(self.favorites_tree(), [])
        self.assertTrue(os.path.isfile(self.project_file))
        self.assertEqual(self.last_status_message(), "SidebarFavorites: removed as favorite")

    def test_remove_via_project_file_removes_all_its_links(self):
        os.makedirs(self.favorite_link("Config"))
        os.symlink(self.project_file, self.favorite_link("Config/x.php"))

        self.remove_command.run(files=[self.project_file])

        self.assertEqual(self.favorites_tree(), ["Config/"])
        self.assertTrue(os.path.isfile(self.project_file))

    def test_remove_via_active_file(self):
        self.window.active_view_instance = FakeView(self.project_file)

        self.remove_command.run()

        self.assertEqual(self.favorites_tree(), [])

    def test_refresh_when_turned_on(self):
        self.turn_on_refresh()

        self.remove_command.run(files=[self.favorite_link("x.php")])

        self.assertEqual(self.window.commands, ["refresh_folder_list"])

    def test_not_a_favorite_shows_status_message(self):
        self.remove_command.run(files=[self.create_project_file("other.php")])

        self.assertEqual(self.favorites_tree(), ["x.php"])
        self.assertEqual(self.last_status_message(), "SidebarFavorites: not a favorite")

    def test_regular_file_inside_favorites_directory_raises(self):
        with open(self.favorite_link("stray.txt"), "w") as file:
            file.write("content")

        with self.assertRaises(ValueError):
            self.remove_command.run(files=[self.favorite_link("stray.txt")])

        self.assertTrue(os.path.isfile(self.favorite_link("stray.txt")))

    # the guards below are backstops: earlier checks already stop these cases,
    # so the selected favorite links are replaced to reach them

    def test_guard_refuses_to_remove_non_symlink(self):
        stray_file = self.favorite_link("stray.txt")
        with open(stray_file, "w") as file:
            file.write("content")

        with mock.patch.object(sidebar_favorites, "get_selected_favorite_links", return_value=[stray_file]):
            with self.assertRaises(ValueError):
                self.remove_command.run(files=[stray_file])

        self.assertTrue(os.path.isfile(stray_file))

    def test_guard_refuses_to_remove_symlink_outside_favorites_directory(self):
        project_symlink = os.path.join(self.project_directory, "current.php")
        os.symlink(self.project_file, project_symlink)

        with mock.patch.object(sidebar_favorites, "get_selected_favorite_links", return_value=[project_symlink]):
            with self.assertRaises(ValueError):
                self.remove_command.run(files=[project_symlink])

        self.assertTrue(os.path.islink(project_symlink))

    def test_visible_for_favorite_link_and_project_file(self):
        self.assertTrue(self.remove_command.is_visible(files=[self.favorite_link("x.php")]))
        self.assertTrue(self.remove_command.is_visible(files=[self.project_file]))

    def test_hidden_for_non_favorite(self):
        self.assertFalse(self.remove_command.is_visible(files=[self.create_project_file("other.php")]))

if __name__ == "__main__":
    unittest.main()
