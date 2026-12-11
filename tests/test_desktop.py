"""Verify desktop registration and removal using isolated XDG directories."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest


SOURCE = Path(__file__).resolve().parents[1]
DESKTOP_ID = 'local-markdown-viewer.desktop'


@unittest.skipIf(os.geteuid() == 0, 'the per-user installer requires a regular account')
class DesktopRegistrationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        home = Path(temporary.name)
        self.data = home / 'data with spaces'
        self.config = home / 'config'
        self.config.mkdir()
        self.env = dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(self.data),
                        XDG_CONFIG_HOME=str(self.config), XDG_CURRENT_DESKTOP='',
                        XDG_CACHE_HOME=str(home / 'cache'))

    def run_script(self, name, *args, check=True):
        return subprocess.run([str(SOURCE / name), *args], env=self.env, check=check,
                              capture_output=True, text=True)

    def test_registration_and_removal_preserve_other_handlers(self):
        associations = self.config / 'mimeapps.list'
        original = ('[Default Applications]\ntext/markdown=org.kde.okular.desktop;\n\n'
                    '[Added Associations]\ntext/markdown=org.kde.okular.desktop;\n\n'
                    '[Unrelated]\nFoo=bar\n')
        associations.write_text(original)
        self.run_script('install-desktop.sh')
        once = associations.read_text()
        self.run_script('install-desktop.sh')
        self.assertEqual(once, associations.read_text())
        self.assertIn('[Default Applications]\ntext/markdown=org.kde.okular.desktop;', once)
        self.assertIn(f'text/markdown=org.kde.okular.desktop;{DESKTOP_ID};', once)
        self.assertIn('[Unrelated]\nFoo=bar\n', once)

        desktop = self.data / 'applications' / DESKTOP_ID
        entry = desktop.read_text()
        self.assertIn('Name=Md Viewer\n', entry)
        self.assertIn('text/x-python;', entry)
        self.assertIn('application/x-ipynb+json;', entry)
        self.assertIn('text/csv;text/tab-separated-values;', entry)
        self.assertIn('MimeType=text/markdown;text/x-markdown;', entry)
        if shutil.which('desktop-file-validate'):
            subprocess.run(['desktop-file-validate', str(desktop)], check=True, capture_output=True)

        self.run_script('install-desktop.sh', '--uninstall')
        self.run_script('install-desktop.sh', '--uninstall')
        self.assertFalse(desktop.exists())
        self.assertEqual(associations.read_text(), original)

    def test_uninstaller_refuses_unmanaged_application_directory(self):
        root = self.data / 'mdviewer'
        root.mkdir(parents=True)
        existing = root / 'personal-notes.md'
        existing.write_text('Keep this note.')
        result = self.run_script('uninstall.sh', check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unmanaged path', result.stderr)
        self.assertEqual(existing.read_text(), 'Keep this note.')

    @unittest.skipUnless(shutil.which('gio'), 'desktop launching requires gio')
    def test_desktop_entry_launches_with_special_characters_in_paths(self):
        home = Path(self.env['HOME'])
        checkout = home / 'Viewer 50% & 日本語'
        tools = checkout / 'tools'
        tools.mkdir(parents=True)
        shutil.copy2(SOURCE / 'tools/installation.py', tools)
        registration = shutil.copy2(SOURCE / 'install-desktop.sh', checkout)
        launcher = checkout / 'run.sh'
        launcher.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$HOME/received"\n')
        document = home / 'Æ #90%.md'
        document.write_text('# Example')
        subprocess.run([registration], env=self.env, check=True, capture_output=True)

        desktop = self.data / 'applications' / DESKTOP_ID
        subprocess.run(['gio', 'launch', str(desktop), str(document)], env=self.env,
                       check=True, capture_output=True)
        received = home / 'received'
        deadline = time.monotonic() + 3
        while not received.exists() and time.monotonic() < deadline:
            time.sleep(.02)
        self.assertEqual(received.read_text().splitlines(), [str(document)])
