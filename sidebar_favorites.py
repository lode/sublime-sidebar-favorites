# naming:
# - `favorite_link`: a symlink inside the favorites directory
# - `project_file`: a real file, the target of a favorite link
# - `selected_file`: a file from the sidebar or the active view, either of the above
# - `sublime_project_file`: the `.sublime-project` file of the window

import hashlib
import os

import sublime
import sublime_plugin

DIRECTORY_NAME = "★ Favorites"
NO_GROUP_LABEL = "(no group)"
NEW_GROUP_LABEL = "+ new group…"
FILE_CONFLICT_SEPARATOR = " › "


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


def unique_link_name(destination_directory, project_file):
    project_file_name = os.path.basename(project_file)
    parent_directory_names = [part for part in os.path.dirname(project_file).split(os.sep) if part]

    # prefix the fewest parent directories needed
    # keeping the real name (and so its extension, for syntax detection) at the end
    # `lexists` also counts broken links, which would otherwise block the symlink call
    link_name = project_file_name
    prefix_depth = 0
    while os.path.lexists(os.path.join(destination_directory, link_name)):
        prefix_depth += 1
        if prefix_depth > len(parent_directory_names):
            raise FileExistsError("No unique name for {} in {}".format(project_file, destination_directory))

        link_name = FILE_CONFLICT_SEPARATOR.join(parent_directory_names[-prefix_depth:] + [project_file_name])

    return link_name


def get_selected_files(window, files):
    # files from the sidebar menu, otherwise the active file (keybindings, Command Palette)
    if files:
        return files

    active_view = window.active_view()
    if not active_view or not active_view.file_name():
        return []

    active_files = [active_view.file_name()]

    return active_files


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


def get_selected_favorite_links(window, files):
    favorites_directory = get_favorites_directory(window)
    if not favorites_directory:
        return []

    favorite_links = [
        favorite_link
        for selected_file in get_selected_files(window, files)
        for favorite_link in favorite_links_for(favorites_directory, selected_file)
    ]

    return favorite_links


class SidebarFavoritesMarkCommand(sublime_plugin.WindowCommand):
    # mark project files as favorite, without a group

    def run(self, files=None):
        favorites_directory = require_favorites_directory(self.window)
        if not favorites_directory:
            return

        available_project_files = self.available_project_files(get_selected_files(self.window, files), favorites_directory)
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
        if favorites_directory not in sublime_project_folder_paths:
            sublime_project_folders.insert(0, {"name": DIRECTORY_NAME, "path": favorites_directory, "follow_symlinks": True})
            self.window.set_project_data(sublime_project_data)

        for available_project_file in available_project_files:
            project_file = os.path.abspath(available_project_file)
            link_name = unique_link_name(favorites_directory, project_file)
            os.symlink(project_file, os.path.join(favorites_directory, link_name))

        sublime.status_message("SidebarFavorites: marked as favorite")

    def available_project_files(self, selected_files, favorites_directory):
        # real files only: no directories, no favorite links, not favorited yet
        available_project_files = [
            selected_file for selected_file in selected_files
            if os.path.isfile(selected_file)
            and not is_inside_directory(selected_file, favorites_directory)
            and not favorite_links_for(favorites_directory, selected_file)
        ]

        return available_project_files

    def is_visible(self, files=None):
        favorites_directory = get_favorites_directory(self.window)

        # without a project, stay visible so the status message can explain why it fails
        if not favorites_directory:
            return bool(get_selected_files(self.window, files))

        # if not yet favorited
        return bool(self.available_project_files(get_selected_files(self.window, files), favorites_directory))


class SidebarFavoritesChangeCommand(sublime_plugin.WindowCommand):
    # change the group of a favorite, chosen in a quick panel

    def run(self, files=None):
        favorites_directory = require_favorites_directory(self.window)
        if not favorites_directory:
            return

        favorite_links = get_selected_favorite_links(self.window, files)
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
        # a group name must be a single, real directory name
        if group_name is not None and (
            not group_name or group_name in (".", "..") or "/" in group_name or os.sep in group_name
        ):
            sublime.status_message("SidebarFavorites: invalid group name")
            return

        destination_directory = favorites_directory
        if group_name:
            destination_directory = os.path.join(favorites_directory, group_name)
            if not is_inside_directory(destination_directory, favorites_directory):
                raise ValueError("Group outside the favorites directory: {}".format(destination_directory))

        os.makedirs(destination_directory, exist_ok=True)

        # the name is recalculated for the destination, so a prefix may disappear
        # a favorite link already in the destination stays as it is
        for favorite_link in favorite_links:
            if os.path.dirname(favorite_link) == destination_directory:
                continue

            project_file = os.readlink(favorite_link)
            link_name = unique_link_name(destination_directory, project_file)
            os.rename(favorite_link, os.path.join(destination_directory, link_name))

        sublime.status_message("SidebarFavorites: changed to {}".format(group_name or NO_GROUP_LABEL))

    def is_visible(self, files=None):
        # if currently marked as favorite
        return bool(get_selected_favorite_links(self.window, files))


class SidebarFavoritesRemoveCommand(sublime_plugin.WindowCommand):
    # remove favorites: delete only the favorite links, never the project files

    def run(self, files=None):
        favorites_directory = require_favorites_directory(self.window)
        if not favorites_directory:
            return

        favorite_links = get_selected_favorite_links(self.window, files)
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

        sublime.status_message("SidebarFavorites: removed as favorite")

    def is_visible(self, files=None):
        # if currently marked as favorite
        return bool(get_selected_favorite_links(self.window, files))


class SidebarFavoritesOpenOriginalCommand(sublime_plugin.WindowCommand):
    # open the project file of a favorite link, instead of the link itself

    def run(self, files=None):
        favorites_directory = require_favorites_directory(self.window)
        if not favorites_directory:
            return

        favorite_links = self.selected_favorite_links(files, favorites_directory)
        if not favorite_links:
            sublime.status_message("SidebarFavorites: not opened via a favorite")
            return

        # from a keybinding or the Command Palette it acts on the active view,
        # which has to be remembered before opening the original changes the active view
        link_view = None if files else self.window.active_view()

        opened_project_files = []
        for favorite_link in favorite_links:
            # a broken link: the project file was renamed or deleted
            project_file = os.path.realpath(favorite_link)
            if not os.path.isfile(project_file):
                sublime.status_message("SidebarFavorites: original no longer exists: {}".format(project_file))
                continue

            self.window.open_file(project_file)
            opened_project_files.append(project_file)

        if not link_view or not opened_project_files:
            return

        # replace the link's tab by the original, unless closing it would lose unsaved changes
        if link_view.is_dirty():
            sublime.status_message("SidebarFavorites: kept the link's tab, it has unsaved changes")
            return

        link_view.close()

    def selected_favorite_links(self, files, favorites_directory):
        # only favorite links themselves: a project file already is the original
        favorite_links = [
            selected_file for selected_file in get_selected_files(self.window, files)
            if is_inside_directory(selected_file, favorites_directory) and os.path.islink(selected_file)
        ]

        return favorite_links

    def is_visible(self, files=None):
        favorites_directory = get_favorites_directory(self.window)
        if not favorites_directory:
            return False

        # if opened via a favorite link
        return bool(self.selected_favorite_links(files, favorites_directory))
