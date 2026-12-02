#!/usr/bin/env python3
"""Safe script smoke tests: no real sudo, downloads, packages or desktop resets."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ('install-mint-apps', 'installmintdeps', 'install-debian-nerd-fonts',
           'install-brave-flatpak', 'reset-cinnamon-settings')


class Scripts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        self.env = dict(os.environ, PATH=str(self.bin), HOME=str(self.base),
                        OUT=str(self.base / 'calls'), TMPDIR=str(self.base))
        for name in ('dirname', 'grep', 'mktemp', 'rm'):
            (self.bin / name).symlink_to(shutil.which(name))
        # Privileged commands never execute their arguments.
        self.mock('sudo', 'printf "%s\\n" "$*" >> "$OUT"')
        self.mock('curl', 'echo curl >> "$OUT"; exit 99')
        self.mock('gsettings', 'echo gsettings >> "$OUT"; exit 99')

    def mock(self, name, body):
        path = self.bin / name
        path.write_text('#!/bin/sh\n' + body + '\n')
        path.chmod(0o755)

    def run_script(self, name, *args):
        return subprocess.run(['/bin/bash', str(ROOT / name), *args], cwd=self.base,
                              env=self.env, capture_output=True, text=True, timeout=5)

    def test_help_has_no_side_effects(self):
        for name in SCRIPTS:
            with self.subTest(script=name):
                result = self.run_script(name, '--help')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('Usage:', result.stdout)
        self.assertFalse((self.base / 'calls').exists())

    def test_bad_arguments_have_no_side_effects(self):
        for name in SCRIPTS:
            self.assertEqual(self.run_script(name, '--not-an-option').returncode, 2)
        self.assertFalse((self.base / 'calls').exists())

    def test_flatpak_remote_is_explicit(self):
        result = self.run_script('install-brave-flatpak')
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = (self.base / 'calls').read_text()
        self.assertIn('flatpak remote-add --system --if-not-exists flathub', calls)
        self.assertIn('flatpak install --system flathub com.brave.Browser', calls)

    def test_focused_dependencies(self):
        result = self.run_script('installmintdeps')
        if os.geteuid() == 0 or 'ID=linuxmint\n' not in Path('/etc/os-release').read_text():
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((self.base / 'calls').exists())
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = (self.base / 'calls').read_text().splitlines()
        self.assertEqual(calls[0], 'apt-get update')
        packages = calls[1].split()[3:]
        self.assertIn('libxcb-res0-dev', packages)
        self.assertIn('brightnessctl', packages)
        self.assertEqual(len(packages), len(set(packages)))
        self.assertEqual(len(calls), 2)

    def run_fd_function(self):
        # Only extract this existing function; never source the provisioning body.
        text = (ROOT / 'install-mint-apps').read_text()
        function = 'update_fdfind() {' + text.split('update_fdfind() {', 1)[1].split('\ninstall_tealdeer() {', 1)[0]
        return subprocess.run(['/bin/bash', '-c', 'set -euo pipefail\n' + function + '\nupdate_fdfind'],
                              env=self.env, capture_output=True, text=True, timeout=5)

    def test_fd_and_fdfind_names(self):
        self.mock('dpkg', '[ "$1" = --compare-versions ]')
        for name in ('fd', 'fdfind'):
            self.mock(name, 'echo "fd 10.3.0"')
            self.assertEqual(self.run_fd_function().returncode, 0)
            (self.bin / name).unlink()
        self.assertFalse((self.base / 'calls').exists())

    def test_fd_download_is_temporary(self):
        self.mock('dpkg', 'case $1 in --compare-versions) exit 1;; --print-architecture) echo amd64;; esac')
        self.mock('curl', 'printf fake-package > "$3"')
        result = self.run_fd_function()
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = (self.base / 'calls').read_text()
        self.assertIn('apt-get install -y ' + str(self.base), calls)
        self.assertFalse(list(self.base.rglob('*.deb')))
        self.assertNotIn('remove', calls)

    def test_tealdeer_migration(self):
        text = (ROOT / 'install-mint-apps').read_text()
        function = 'install_tealdeer() {' + text.split('install_tealdeer() {', 1)[1].split('\n# Check before', 1)[0]
        for installed in (False, True):
            with self.subTest(pipx_installed=installed):
                self.mock('cargo', 'printf "cargo %s\\n" "$*" >> "$OUT"')
                self.mock('pipx', 'if [ "$1" = list ]; then ' +
                          ('echo "tldr 3.4.0"' if installed else ':') +
                          '; else echo "pipx $*" >> "$OUT"; fi')
                self.mock('ln', 'echo "ln $*" >> "$OUT"')
                target = self.base / '.local/bin/tldr'
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text('#!/bin/sh\necho "tldr $*" >> "$OUT"\n')
                target.chmod(0o755)
                (self.base / 'calls').write_text('')
                result = subprocess.run(
                    ['/bin/bash', '-c', 'set -euo pipefail\nCARGO=cargo\n' + function + '\ninstall_tealdeer'],
                    env=self.env, capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 0, result.stderr)
                calls = (self.base / 'calls').read_text()
                self.assertIn('cargo install tealdeer --locked --root ', calls)
                self.assertEqual('pipx uninstall tldr' in calls, installed)
                self.assertIn('apt remove -y tldr tealdeer', calls)
                self.assertIn('tldr --update', calls)
                self.assertNotIn('pipx install', calls)

    def test_checkout_wiring(self):
        text = (ROOT / 'install-mint-apps').read_text()
        self.assertIn('"$SCRIPT_DIR/installmintdeps"', text)
        self.assertIn('$HOME/.local/src/configure-sl', text)
        self.assertIn('install-launcher', text)
        self.assertNotIn('mint-void-suckless', text)
        self.assertNotIn('make install-session', text)
        for name in SCRIPTS + ('installmintdeps',):
            self.assertTrue(os.access(ROOT / name, os.X_OK), name)
            self.assertTrue((ROOT / name).read_text().startswith('#!'), name)


if __name__ == '__main__':
    unittest.main()
