# naming:
# - `favorite_link`: a symlink inside the favorites directory
# - `project_file`: a real file, the target of a favorite link
# - `selected_file`: a file from the sidebar, a clicked tab or the active view, either of the above
# - `sublime_project_file`: the `.sublime-project` file of the window
# - `group`: a group of favorites, a directory inside the favorites directory
# - `layout_group`: Sublime's own `group`, a pane of the window layout
# - `clicked_tab`: the `group` (layout group) and `index` args Sublime fills in for the tab menu, empty elsewhere

import functools
import hashlib
import os

import sublime
import sublime_plugin

DIRECTORY_NAME = "★ Favorites"
NO_GROUP_LABEL = "(no group)"
NEW_GROUP_LABEL = "+ new group…"


def is_inside_directory(path, directory):
    path = os.path.abspath(path)
    directory = os.path.abspath(directory)

    return path.startswith(directory + os.sep)


def favorite_links_for(favorites_directory, selected_file):
    if not os.path.isdir(favorites_directory):
        return []

    # a selected file inside the favorites directory must be a favorite link itself
    if is_inside_directory(selected_file, favorites_directory):
        if not os.path.islink(selected_file):
            raise ValueError("Not a symlink inside the favorites directory: {}".format(selected_file))

        return [selected_file]

    # collect all entries: at the root and one level down in the groups
    entries = [os.path.join(favorites_directory, entry) for entry in os.listdir(favorites_directory)]
    group_directories = [entry for entry in entries if os.path.isdir(entry) and not os.path.islink(entry)]
    for group_directory in group_directories:
        entries += [os.path.join(group_directory, entry) for entry in os.listdir(group_directory)]

    # a project file can be favorited by any favorite link pointing to it
    real_project_file = os.path.realpath(selected_file)
    favorite_links = [
        entry for entry in entries
        if os.path.islink(entry) and os.path.realpath(entry) == real_project_file
    ]

    return favorite_links


def is_valid_name(name):
    # a single, real file or directory name: nothing that leaves the directory or nests deeper
    valid = bool(name) and name not in (".", "..") and "/" not in name and os.sep not in name

    return valid


def refresh_sidebar(window):
    # experimental: Sublime's file watcher might sometimes miss changes to links, e.g. a link moved into a just created group
    settings = sublime.load_settings("SidebarFavorites.sublime-settings")
    if not settings.get("refresh_folders_after_change"):
        return

    sublime.status_message("SidebarFavorites: refreshing folder list")
    window.run_command("refresh_folder_list")


def place_favorite_links(window, favorite_placements, destination_directory, destination_label, finished_status_message):
    # `favorite_placements`: `(link_name, place_link)` pairs, where `place_link(link_path)` creates or moves the link
    # one at a time: a name conflict waits for the input panel before moving on
    if not favorite_placements:
        refresh_sidebar(window)
        sublime.status_message(finished_status_message)
        return

    link_name, place_link = favorite_placements[0]
    remaining_favorite_placements = favorite_placements[1:]

    def place(link_name):
        place_link(os.path.join(destination_directory, link_name))
        place_favorite_links(
            window, remaining_favorite_placements, destination_directory, destination_label, finished_status_message,
        )

    def ask_link_name(caption, initial_link_name):
        window.show_input_panel(caption, initial_link_name, on_done, None, on_cancel)

    def on_done(typed_link_name):
        # an invalid or taken name asks again, keeping what was typed
        typed_link_name = typed_link_name.strip()
        if not is_valid_name(typed_link_name) or os.path.lexists(os.path.join(destination_directory, typed_link_name)):
            ask_link_name("Invalid or taken name in {}, new name:".format(destination_label), typed_link_name)
            return

        place(typed_link_name)

    def on_cancel():
        # the files placed before the cancel are changed already
        refresh_sidebar(window)
        sublime.status_message("SidebarFavorites: cancelled, the remaining files are unchanged")

    # `lexists` also counts broken links, which would otherwise block creating or moving the link
    if os.path.lexists(os.path.join(destination_directory, link_name)):
        ask_link_name("Name taken in {}, new name:".format(destination_label), link_name)
        return

    place(link_name)


def get_selected_files(window, files, clicked_tab):
    # files from the sidebar menu, the clicked tab from the tab menu,
    # otherwise the active file (editor menu, keybindings, Command Palette)
    if files:
        return files

    if clicked_tab:
        # never fall back to the active file: that is a different file than the clicked one
        clicked_sheet = get_clicked_sheet(window, clicked_tab)
        if not clicked_sheet or not clicked_sheet.file_name():
            return []

        return [clicked_sheet.file_name()]

    active_view = window.active_view()
    if not active_view or not active_view.file_name():
        return []

    active_files = [active_view.file_name()]

    return active_files


def get_clicked_sheet(window, clicked_tab):
    # the right-clicked tab, which is not necessarily the active one
    layout_group = clicked_tab["group"]
    tab_index = clicked_tab["index"]
    sheets = window.sheets_in_group(layout_group) if layout_group >= 0 else []
    if not 0 <= tab_index < len(sheets):
        return None

    return sheets[tab_index]


def get_favorites_directory(window):
    # check if run in a real project
    sublime_project_file = window.project_file_name()
    if not sublime_project_file:
        return None

    # store in `~/.config/sublime-text/SidebarFavorites` (next to `Packages/`)
    package_data_directory = os.path.join(os.path.dirname(sublime.packages_path()), "SidebarFavorites")

    sublime_project_name = os.path.splitext(os.path.basename(sublime_project_file))[0]
    sublime_project_hash = hashlib.sha1(sublime_project_file.encode("utf-8")).hexdigest()[:8]

    return os.path.join(package_data_directory, "{}-{}".format(sublime_project_name, sublime_project_hash))


def require_favorites_directory(window):
    favorites_directory = get_favorites_directory(window)
    if not favorites_directory:
        sublime.status_message("SidebarFavorites: save this window as a project first")

    return favorites_directory


def get_selected_favorite_links(window, files, clicked_tab):
    favorites_directory = get_favorites_directory(window)
    if not favorites_directory:
        return []

    favorite_links = [
        favorite_link
        for selected_file in get_selected_files(window, files, clicked_tab)
        for favorite_link in favorite_links_for(favorites_directory, selected_file)
    ]

    return favorite_links


class SidebarFavoritesMarkCommand(sublime_plugin.WindowCommand):
    # mark project files as favorite, without a group

    def run(self, files=None, **clicked_tab):
        favorites_directory = require_favorites_directory(self.window)
        if not favorites_directory:
            return

        selected_files = get_selected_files(self.window, files, clicked_tab)
        available_project_files = self.available_project_files(selected_files, favorites_directory)
        if not available_project_files:
            sublime.status_message("SidebarFavorites: no file to mark, or already a favorite")
            return

        # on the first favorite, create the directory and put it on top of the project
        os.makedirs(favorites_directory, exist_ok=True)
        sublime_project_data = self.window.project_data()
        sublime_project_folders = sublime_project_data.setdefault("folders", [])

        # folder paths can be relative to the project file (or use `~`) after editing it by hand
        # resolve them before comparing, otherwise every mark adds the directory again
        sublime_project_directory = os.path.dirname(self.window.project_file_name())
        sublime_project_folder_paths = [
            os.path.normpath(os.path.join(sublime_project_directory, os.path.expanduser(folder["path"])))
            for folder in sublime_project_folders
        ]
        # keep the links out of the symbol index (Goto Symbol in Project, Goto Definition):
        # the project files are indexed already, the links would list every symbol twice
        if favorites_directory not in sublime_project_folder_paths:
            favorites_folder = {
                "name": DIRECTORY_NAME,
                "path": favorites_directory,
                "follow_symlinks": True,
                "index_exclude_patterns": ["*"],
            }
            sublime_project_folders.insert(0, favorites_folder)
            self.window.set_project_data(sublime_project_data)

        project_files = [os.path.abspath(available_project_file) for available_project_file in available_project_files]
        favorite_placements = [
            (os.path.basename(project_file), functools.partial(os.symlink, project_file))
            for project_file in project_files
        ]
        place_favorite_links(
            self.window, favorite_placements, favorites_directory, NO_GROUP_LABEL, "SidebarFavorites: marked as favorite",
        )

    def available_project_files(self, selected_files, favorites_directory):
        # real files only: no directories, no favorite links, not favorited yet
        available_project_files = [
            selected_file for selected_file in selected_files
            if os.path.isfile(selected_file)
            and not is_inside_directory(selected_file, favorites_directory)
            and not favorite_links_for(favorites_directory, selected_file)
        ]

        return available_project_files

    def is_visible(self, files=None, **clicked_tab):
        favorites_directory = get_favorites_directory(self.window)
        selected_files = get_selected_files(self.window, files, clicked_tab)

        # without a project, stay visible so the status message can explain why it fails
        if not favorites_directory:
            return bool(selected_files)

        # if not yet favorited
        return bool(self.available_project_files(selected_files, favorites_directory))


class SidebarFavoritesChangeCommand(sublime_plugin.WindowCommand):
    # change the group of a favorite, chosen in a quick panel

    def run(self, files=None, **clicked_tab):
        favorites_directory = require_favorites_directory(self.window)
        if not favorites_directory:
            return

        favorite_links = get_selected_favorite_links(self.window, files, clicked_tab)
        if not favorite_links:
            sublime.status_message("SidebarFavorites: not a favorite")
            return

        entry_names = sorted(os.listdir(favorites_directory), key=str.lower)
        group_names = [
            entry_name for entry_name in entry_names
            if os.path.isdir(os.path.join(favorites_directory, entry_name))
            and not os.path.islink(os.path.join(favorites_directory, entry_name))
        ]
        quick_panel_items = [NO_GROUP_LABEL] + group_names + [NEW_GROUP_LABEL]

        def on_done(index):
            if index < 0:
                return

            if quick_panel_items[index] == NEW_GROUP_LABEL:
                self.window.show_input_panel(
                    "New group name:", "",
                    lambda group_name: self.change(favorite_links, favorites_directory, group_name.strip()),
                    None, None,
                )
                return

            group_name = None if quick_panel_items[index] == NO_GROUP_LABEL else quick_panel_items[index]
            self.change(favorite_links, favorites_directory, group_name)

        self.window.show_quick_panel(quick_panel_items, on_done, placeholder="Change group")

    def change(self, favorite_links, favorites_directory, group_name):
        if group_name is not None and not is_valid_name(group_name):
            sublime.status_message("SidebarFavorites: invalid group name")
            return

        destination_directory = favorites_directory
        if group_name:
            destination_directory = os.path.join(favorites_directory, group_name)
            if not is_inside_directory(destination_directory, favorites_directory):
                raise ValueError("Group outside the favorites directory: {}".format(destination_directory))

        os.makedirs(destination_directory, exist_ok=True)

        # keep the current name: the file's own name or a hand-written one
        # a favorite link already in the destination stays as it is
        favorite_placements = [
            (os.path.basename(favorite_link), functools.partial(os.rename, favorite_link))
            for favorite_link in favorite_links
            if os.path.dirname(favorite_link) != destination_directory
        ]
        place_favorite_links(
            self.window, favorite_placements, destination_directory, group_name or NO_GROUP_LABEL,
            "SidebarFavorites: changed to {}".format(group_name or NO_GROUP_LABEL),
        )

    def is_visible(self, files=None, **clicked_tab):
        # if currently marked as favorite
        return bool(get_selected_favorite_links(self.window, files, clicked_tab))


class SidebarFavoritesRemoveCommand(sublime_plugin.WindowCommand):
    # remove favorites: delete only the favorite links, never the project files

    def run(self, files=None, **clicked_tab):
        favorites_directory = require_favorites_directory(self.window)
        if not favorites_directory:
            return

        favorite_links = get_selected_favorite_links(self.window, files, clicked_tab)
        if not favorite_links:
            sublime.status_message("SidebarFavorites: not a favorite")
            return

        for favorite_link in favorite_links:
            # guard: never delete anything that is not a symlink
            if not os.path.islink(favorite_link):
                raise ValueError("Refusing to remove a non-symlink: {}".format(favorite_link))

            if not is_inside_directory(favorite_link, favorites_directory):
                raise ValueError("Refusing to remove a non-favorite: {}".format(favorite_link))

            os.remove(favorite_link)

        refresh_sidebar(self.window)
        sublime.status_message("SidebarFavorites: removed as favorite")

    def is_visible(self, files=None, **clicked_tab):
        # if currently marked as favorite
        return bool(get_selected_favorite_links(self.window, files, clicked_tab))


class SidebarFavoritesOpenOriginalCommand(sublime_plugin.WindowCommand):
    # open the project file of a favorite link, instead of the link itself

    def run(self, files=None, **clicked_tab):
        favorites_directory = require_favorites_directory(self.window)
        if not favorites_directory:
            return

        favorite_links = self.selected_favorite_links(files, clicked_tab, favorites_directory)
        if not favorite_links:
            sublime.status_message("SidebarFavorites: not opened via a favorite")
            return

        # outside the sidebar it acts on the view of the clicked tab or the active view,
        # which has to be remembered before opening the original changes the tabs and the active view
        link_view = None
        layout_group = -1
        if clicked_tab:
            # open the original in the same pane as the clicked tab
            link_view = get_clicked_sheet(self.window, clicked_tab).view()
            layout_group = clicked_tab["group"]
        elif not files:
            link_view = self.window.active_view()

        opened_project_files = []
        for favorite_link in favorite_links:
            # a broken link: the project file was renamed or deleted
            project_file = os.path.realpath(favorite_link)
            if not os.path.isfile(project_file):
                sublime.status_message("SidebarFavorites: original no longer exists: {}".format(project_file))
                continue

            self.window.open_file(project_file, group=layout_group)
            opened_project_files.append(project_file)

        if not link_view or not opened_project_files:
            return

        # replace the link's tab by the original, unless closing it would lose unsaved changes
        if link_view.is_dirty():
            sublime.status_message("SidebarFavorites: kept the link's tab, it has unsaved changes")
            return

        link_view.close()

    def selected_favorite_links(self, files, clicked_tab, favorites_directory):
        # only favorite links themselves: a project file already is the original
        favorite_links = [
            selected_file for selected_file in get_selected_files(self.window, files, clicked_tab)
            if is_inside_directory(selected_file, favorites_directory) and os.path.islink(selected_file)
        ]

        return favorite_links

    def is_visible(self, files=None, **clicked_tab):
        favorites_directory = get_favorites_directory(self.window)
        if not favorites_directory:
            return False

        # if opened via a favorite link
        return bool(self.selected_favorite_links(files, clicked_tab, favorites_directory))
