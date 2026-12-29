# Sidebar favorites for Sublime Text

Manage favorite files in Sublime Text's sidebar.

This allows to keep files close without keeping them open cluttering the open tabs list.

![Sublime's sidebar with favorites as a regular directory, and a few favorites organized in groups](screenshot.png)


## Installation

Install via `Tools > Command Palette… > Package Control: Install Package` and search for `SidebarFavorites`.

Requires Sublime Text 4 and Linux/Mac and Package Control.


## Usage

Search for 'Sidebar favorites' in the command palette, or right click a file to:
- mark as favorite
- change favorite group… (allows to create new groups as well)
- remove as favorite (only removes the favorite, not the real file)
- open favorite's original (prevents duplicate open files, see limitations)

Some things work without an explicit feature:
- rename or delete a group: right click to rename/delete as a regular directory

Add keyboard shortcuts via `Preferences > Key Bindings`:

```json
[
    { "keys": ["alt+f"], "command": "sidebar_favorites_mark" },
    { "keys": ["alt+shift+f"], "command": "sidebar_favorites_remove" },
    { "keys": ["ctrl+alt+g"], "command": "sidebar_favorites_change" },
    { "keys": ["ctrl+alt+o"], "command": "sidebar_favorites_open_original" }
]
```

Adjust settings via `Preferences > Package Settings > SidebarFavorites > Settings`.

### Limitations

The favorite and the original file stay as separate files.
They can both appear in open tabs, searches, some go-to commands, etc.

To limit the impact a bit, it is best to open the original file (via right click or command).

### Menus

By default commands are added to the sidebar, tab, and file context menus.
The file context menu is used mostly for easy access for users which don't use topbar tabs.
If you use topbar tabs and don't want the file context menu, you can disable it:

- Open the packages directory via `Preferences > Browse Packages…`.
- Create a `SidebarFavorites` directory and a `Context.sublime-menu` file inside of it.
- Fill that file with only `[]` to disable the file context menu.


## Implementation details

As Sublime doesn't allow custom elements in the sidebar, it manages favorites using a real directory with symlinks to the favorite files.
Each project gets its own favorites directory. Inside are symlinks to the real files, organized in directories for grouping favorites.
There is no other storage: this directory is the whole state.

```
~/.config/sublime-text/SidebarFavorites/<project-name>-<hash>/
  Foo.php  ->  /path/to/app/Foo.php  (no group)
  Config/                            (a group)
    .env   ->  /path/to/.env         (inside a group)
```

When two favorites in the same group would use the same name, it prompts for a new name.

The project's settings file is adjusted to add the favorites directory.
And to not index it so some go-to functions exclude the favorites.


## Future improvements

- Currently 'Goto Anything' will show both the favorite and the original
- Currently the favorite file is shown as opened from the favorite location instead of the original location
- Currently favorites break when renamed/moving/deleting the original files
- Currently split layouts are not supported
- Currently Windows is not supported

Contributions welcome.


## Development

- Run tests: `ddev exec python3 -m unittest discover -s tests`
- Release: create a new tag


## References

- [Installing Package Control](https://packagecontrol.io/installation)
- [SidebarFavorites package on packagecontrol.io](https://packagecontrol.io/packages/SidebarFavorites)
- [SidebarFavorites package on packages.sublimetext.com](https://packages.sublimetext.com/packages/SidebarFavorites)
- Alternative package [FavoriteFiles](https://packagecontrol.io/packages/FavoriteFiles) manages favorites in a list inside the command palette
- Alternative package [Favorites](https://packagecontrol.io/packages/Favorites) manages favorites in an extra sidebar on the right
