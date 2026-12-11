import os
import unittest

from support import sidebar_favorites
from support.fakes import FakeView, FakeWindow
from support.sidebar_favorites_test_case import SidebarFavoritesTestCase


class IsInsideDirectoryTest(unittest.TestCase):

    def test_file_inside_directory(self):
        self.assertTrue(sidebar_favorites.is_inside_directory("/a/favorites/x.php", "/a/favorites"))

    def test_file_nested_deeper(self):
        self.assertTrue(sidebar_favorites.is_inside_directory("/a/favorites/group/x.php", "/a/favorites"))

    def test_directory_itself_is_not_inside(self):
        self.assertFalse(sidebar_favorites.is_inside_directory("/a/favorites", "/a/favorites"))

    def test_sibling_with_same_prefix_is_not_inside(self):
        self.assertFalse(sidebar_favorites.is_inside_directory("/a/favorites-old/x.php", "/a/favorites"))

    def test_parent_reference_is_resolved(self):
        self.assertFalse(sidebar_favorites.is_inside_directory("/a/favorites/../x.php", "/a/favorites"))


class UniqueLinkNameTest(SidebarFavoritesTestCase):

    def setUp(self):
        super().setUp()
        os.makedirs(self.favorites_directory)

    def create_link(self, link_name, project_file="/nowhere"):
        os.symlink(project_file, self.favorite_link(link_name))

    def test_without_conflict_keeps_file_name(self):
        link_name = sidebar_favorites.unique_link_name(self.favorites_directory, "/app/admin/index.php")

        self.assertEqual(link_name, "index.php")

    def test_conflict_adds_parent_directory(self):
        self.create_link("index.php")

        link_name = sidebar_favorites.unique_link_name(self.favorites_directory, "/app/admin/index.php")

        self.assertEqual(link_name, "admin › index.php")

    def test_second_conflict_adds_two_parent_directories(self):
        self.create_link("index.php")
        self.create_link("admin › index.php")

        link_name = sidebar_favorites.unique_link_name(self.favorites_directory, "/app/admin/index.php")

        self.assertEqual(link_name, "app › admin › index.php")

    def test_broken_link_counts_as_conflict(self):
        self.create_link("index.php", "/does/not/exist")

        link_name = sidebar_favorites.unique_link_name(self.favorites_directory, "/app/admin/index.php")

        self.assertEqual(link_name, "admin › index.php")

    def test_without_parent_directories_left_raises(self):
        self.create_link("index.php")

        with self.assertRaises(FileExistsError):
            sidebar_favorites.unique_link_name(self.favorites_directory, "/index.php")


class GetFavoritesDirectoryTest(SidebarFavoritesTestCase):

    def test_without_project_returns_none(self):
        window = FakeWindow(None, None)

        self.assertIsNone(sidebar_favorites.get_favorites_directory(window))

    def test_stored_next_to_packages_directory(self):
        package_data_directory = os.path.join(self.root_directory, "config", "SidebarFavorites")

        self.assertEqual(os.path.dirname(self.favorites_directory), package_data_directory)

    def test_named_after_project_with_hash(self):
        directory_name = os.path.basename(self.favorites_directory)

        self.assertRegex(directory_name, r"^test-[0-9a-f]{8}$")

    def test_projects_with_same_name_get_different_directories(self):
        other_sublime_project_file = os.path.join(self.root_directory, "other", "test.sublime-project")
        other_window = FakeWindow(other_sublime_project_file, {"folders": []})

        other_favorites_directory = sidebar_favorites.get_favorites_directory(other_window)

        self.assertNotEqual(other_favorites_directory, self.favorites_directory)


class GetSelectedFilesTest(SidebarFavoritesTestCase):

    def test_sidebar_files_win_over_active_view(self):
        self.window.active_view_instance = FakeView("/active.php")

        selected_files = sidebar_favorites.get_selected_files(self.window, ["/a.php", "/b.php"])

        self.assertEqual(selected_files, ["/a.php", "/b.php"])

    def test_active_view_without_sidebar_files(self):
        self.window.active_view_instance = FakeView("/active.php")

        selected_files = sidebar_favorites.get_selected_files(self.window, None)

        self.assertEqual(selected_files, ["/active.php"])

    def test_without_active_view(self):
        self.assertEqual(sidebar_favorites.get_selected_files(self.window, None), [])

    def test_unsaved_active_view(self):
        self.window.active_view_instance = FakeView(None)

        self.assertEqual(sidebar_favorites.get_selected_files(self.window, None), [])


class FavoriteLinksForTest(SidebarFavoritesTestCase):

    def setUp(self):
        super().setUp()
        self.project_file = self.create_project_file("app/x.php")

    def test_without_favorites_directory_returns_nothing(self):
        favorite_links = sidebar_favorites.favorite_links_for(self.favorites_directory, self.project_file)

        self.assertEqual(favorite_links, [])

    def test_favorite_link_returns_itself(self):
        os.makedirs(self.favorites_directory)
        os.symlink(self.project_file, self.favorite_link("x.php"))

        favorite_links = sidebar_favorites.favorite_links_for(self.favorites_directory, self.favorite_link("x.php"))

        self.assertEqual(favorite_links, [self.favorite_link("x.php")])

    def test_regular_file_inside_favorites_directory_raises(self):
        os.makedirs(self.favorites_directory)
        with open(self.favorite_link("stray.txt"), "w") as file:
            file.write("content")

        with self.assertRaises(ValueError):
            sidebar_favorites.favorite_links_for(self.favorites_directory, self.favorite_link("stray.txt"))

    def test_project_file_returns_links_at_root_and_in_groups(self):
        os.makedirs(self.favorite_link("Group"))
        os.symlink(self.project_file, self.favorite_link("x.php"))
        os.symlink(self.project_file, self.favorite_link("Group/x.php"))
        os.symlink(self.create_project_file("other.php"), self.favorite_link("other.php"))

        favorite_links = sidebar_favorites.favorite_links_for(self.favorites_directory, self.project_file)

        self.assertCountEqual(favorite_links, [self.favorite_link("x.php"), self.favorite_link("Group/x.php")])

    def test_project_symlink_counts_as_its_target(self):
        project_symlink = os.path.join(self.project_directory, "current.php")
        os.symlink(self.project_file, project_symlink)
        os.makedirs(self.favorites_directory)
        os.symlink(project_symlink, self.favorite_link("current.php"))

        favorite_links = sidebar_favorites.favorite_links_for(self.favorites_directory, self.project_file)

        self.assertEqual(favorite_links, [self.favorite_link("current.php")])


if __name__ == "__main__":
    unittest.main()
