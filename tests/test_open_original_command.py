import os
import unittest

from support import sidebar_favorites
from support.fakes import FakeView, FakeWindow
from support.sidebar_favorites_test_case import SidebarFavoritesTestCase


class OpenOriginalCommandTest(SidebarFavoritesTestCase):

    def setUp(self):
        super().setUp()
        self.project_file = self.create_project_file("app/x.php")
        self.mark_command.run(files=[self.project_file])
        self.open_original_command = sidebar_favorites.SidebarFavoritesOpenOriginalCommand(self.window)

    def test_favorite_link_opens_project_file(self):
        self.open_original_command.run(files=[self.favorite_link("x.php")])

        self.assertEqual(self.window.opened_files, [self.project_file])

    def test_favorite_link_in_group_opens_project_file(self):
        self.change_command.run(files=[self.favorite_link("x.php")])
        self.choose_in_quick_panel("+ new group…")
        self.window.input_panel["on_done"]("Config")

        self.open_original_command.run(files=[self.favorite_link("Config/x.php")])

        self.assertEqual(self.window.opened_files, [self.project_file])

    def test_multiple_favorite_links_open_their_project_files(self):
        other_project_file = self.create_project_file("other.php")
        self.mark_command.run(files=[other_project_file])

        self.open_original_command.run(files=[self.favorite_link("x.php"), self.favorite_link("other.php")])

        self.assertEqual(self.window.opened_files, [self.project_file, other_project_file])

    def test_project_symlink_opens_final_target(self):
        project_symlink = os.path.join(self.project_directory, "current.php")
        final_project_file = self.create_project_file("releases/2/current.php")
        os.symlink(final_project_file, project_symlink)
        self.mark_command.run(files=[project_symlink])

        self.open_original_command.run(files=[self.favorite_link("current.php")])

        self.assertEqual(self.window.opened_files, [final_project_file])

    def test_project_file_shows_status_message(self):
        self.open_original_command.run(files=[self.project_file])

        self.assertEqual(self.window.opened_files, [])
        self.assertEqual(self.last_status_message(), "SidebarFavorites: not opened via a favorite")

    def test_broken_link_shows_status_message(self):
        os.remove(self.project_file)

        self.open_original_command.run(files=[self.favorite_link("x.php")])

        self.assertEqual(self.window.opened_files, [])
        self.assertEqual(
            self.last_status_message(),
            "SidebarFavorites: original no longer exists: {}".format(self.project_file),
        )

    def test_without_project_shows_status_message(self):
        window = FakeWindow(None, None)
        open_original_command = sidebar_favorites.SidebarFavoritesOpenOriginalCommand(window)

        open_original_command.run(files=[self.favorite_link("x.php")])

        self.assertEqual(window.opened_files, [])
        self.assertEqual(self.last_status_message(), "SidebarFavorites: save this window as a project first")

    def test_sidebar_leaves_active_view_open(self):
        active_view = FakeView(self.favorite_link("x.php"))
        self.window.active_view_instance = active_view

        self.open_original_command.run(files=[self.favorite_link("x.php")])

        self.assertFalse(active_view.closed)

    def test_active_link_view_is_replaced_by_project_file(self):
        link_view = FakeView(self.favorite_link("x.php"))
        self.window.active_view_instance = link_view

        self.open_original_command.run()

        self.assertEqual(self.window.opened_files, [self.project_file])
        self.assertTrue(link_view.closed)

    def test_active_link_view_with_unsaved_changes_is_kept(self):
        link_view = FakeView(self.favorite_link("x.php"), dirty=True)
        self.window.active_view_instance = link_view

        self.open_original_command.run()

        self.assertEqual(self.window.opened_files, [self.project_file])
        self.assertFalse(link_view.closed)
        self.assertEqual(self.last_status_message(), "SidebarFavorites: kept the link's tab, it has unsaved changes")

    def test_active_link_view_of_broken_link_is_kept(self):
        link_view = FakeView(self.favorite_link("x.php"))
        self.window.active_view_instance = link_view
        os.remove(self.project_file)

        self.open_original_command.run()

        self.assertFalse(link_view.closed)

    def test_active_project_file_view_shows_status_message(self):
        project_view = FakeView(self.project_file)
        self.window.active_view_instance = project_view

        self.open_original_command.run()

        self.assertEqual(self.window.opened_files, [])
        self.assertFalse(project_view.closed)

    def test_visible_for_favorite_link(self):
        self.assertTrue(self.open_original_command.is_visible(files=[self.favorite_link("x.php")]))

    def test_hidden_for_project_file(self):
        self.assertFalse(self.open_original_command.is_visible(files=[self.project_file]))

    def test_hidden_without_project(self):
        open_original_command = sidebar_favorites.SidebarFavoritesOpenOriginalCommand(FakeWindow(None, None))

        self.assertFalse(open_original_command.is_visible(files=[self.favorite_link("x.php")]))


if __name__ == "__main__":
    unittest.main()
