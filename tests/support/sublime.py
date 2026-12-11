# stand-in for Sublime's `sublime` module, with only what the plugin uses

packages_directory = None
status_messages = []


def packages_path():
    return packages_directory


def status_message(message):
    status_messages.append(message)
