# stand-in for Sublime's `sublime` module, with only what the plugin uses

import json
import os

PACKAGE_DIRECTORY = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

packages_directory = None
status_messages = []

# user settings on top of the package's defaults, per settings file name
user_settings = {}


def packages_path():
    return packages_directory


def status_message(message):
    status_messages.append(message)


def load_settings(settings_file_name):
    # the package's own settings file, so the tests use its real defaults: a plain dict has the same `get()`
    with open(os.path.join(PACKAGE_DIRECTORY, settings_file_name)) as settings_file:
        json_lines = [line for line in settings_file if not line.strip().startswith("//")]

    settings = json.loads("".join(json_lines))
    settings.update(user_settings.get(settings_file_name, {}))

    return settings
