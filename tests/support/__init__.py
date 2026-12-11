# test support: makes `import sublime` and `import sublime_plugin` find the stand-ins in this
# directory, and the plugin in the package directory
# the plugin can only be imported after that, so the import is not at the top

import os
import sys

SUPPORT_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
PACKAGE_DIRECTORY = os.path.dirname(os.path.dirname(SUPPORT_DIRECTORY))

sys.path.insert(0, SUPPORT_DIRECTORY)
sys.path.insert(0, PACKAGE_DIRECTORY)

import sidebar_favorites
