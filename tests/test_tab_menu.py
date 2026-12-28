import json
import os
import unittest

from support import PACKAGE_DIRECTORY, sidebar_favorites
from support.fakes import FakeView
from support.sidebar_favorites_test_case import SidebarFavoritesTestCase


class TabMenuTest(SidebarFavoritesTestCase):
    # Sublime passes the clicked tab as `group` (a pane of the layout, not a favorite group) and `index`

    def setUp(self):
        super().setUp()
        self.open_original_command = sidebar_favorites.SidebarFavoritesOpenOriginalCommand(self.window)
        self.active_file = self.create_project_file("active.php")
        self.clicked_file = self.create_project_file("clicked.php")
        self.active_view = FakeView(self.active_file)
        self.window.active_view_instance = self.active_view
        self.window.layout_groups = [[self.active_view], [FakeView(None), FakeView(self.clicked_file)]]

    def test_mark_uses_clicked_tab_instead_of_active_file(self):
        self.mark_command.run(group=1, index=1)

        self.assertEqual(self.favorites_tree(), ["clicked.php"])

    def test_remove_uses_clicked_tab_instead_of_active_file(self):
        self.mark_command.run(files=[self.active_file, self.clicked_file])

        self.remove_command.run(group=1, index=1)

        self.assertEqual(self.favorites_tree(), ["active.php"])

    def test_change_uses_clicked_tab_and_chosen_favorite_group(self):
        self.mark_command.run(files=[self.active_file, self.clicked_file])

        self.change_command.run(group=1, index=1)
        self.choose_in_quick_panel("+ new group…")
        self.window.input_panel["on_done"]("Config")

        self.assertEqual(self.favorites_tree(), ["Config/", "Config/clicked.php", "active.php"])

    def test_open_original_replaces_clicked_tab_in_its_own_pane(self):
        self.mark_command.run(files=[self.clicked_file])
        link_view = FakeView(self.favorite_link("clicked.php"))
        self.window.layout_groups[1].append(link_view)

        self.open_original_command.run(group=1, index=2)

        self.assertEqual(self.window.opened_files, [self.clicked_file])
        self.assertEqual(self.window.opened_in_layout_groups, [1])
        self.assertTrue(link_view.closed)
        self.assertFalse(self.active_view.closed)

    def test_open_original_keeps_clicked_tab_with_unsaved_changes(self):
        self.mark_command.run(files=[self.clicked_file])
        link_view = FakeView(self.favorite_link("clicked.php"), dirty=True)
        self.window.layout_groups[1].append(link_view)

        self.open_original_command.run(group=1, index=2)

        self.assertFalse(link_view.closed)

    def test_visibility_follows_clicked_tab(self):
        self.mark_command.run(files=[self.clicked_file])

        self.assertFalse(self.mark_command.is_visible(group=1, index=1))
        self.assertTrue(self.remove_command.is_visible(group=1, index=1))
        self.assertTrue(self.change_command.is_visible(group=1, index=1))
        self.assertTrue(self.mark_command.is_visible(group=0, index=0))
        self.assertFalse(self.remove_command.is_visible(group=0, index=0))

    def test_hidden_for_unsaved_or_unknown_tab_instead_of_using_active_file(self):
        for layout_group, tab_index in [(1, 0), (1, 9), (-1, -1)]:
            with self.subTest(layout_group=layout_group, tab_index=tab_index):
                self.assertFalse(self.mark_command.is_visible(group=layout_group, index=tab_index))

    def test_menu_has_same_options_as_sidebar_and_asks_for_clicked_tab(self):
        with open(os.path.join(PACKAGE_DIRECTORY, "Tab Context.sublime-menu")) as menu_file:
            tab_items = json.load(menu_file)
        with open(os.path.join(PACKAGE_DIRECTORY, "Side Bar.sublime-menu")) as menu_file:
            sidebar_items = json.load(menu_file)

        self.assertEqual(
            [(item["caption"], item.get("command")) for item in tab_items],
            [(item["caption"], item.get("command")) for item in sidebar_items],
        )
        for item in tab_items[1:]:
            self.assertEqual(item["args"], {"group": -1, "index": -1})


if __name__ == "__main__":
    unittest.main()
