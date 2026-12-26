import hashlib
import importlib.util
import io
import json
import re
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("update", Path(__file__).with_name("update.py"))
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)

FREON = "gnome-extra/gnome-shell-extension-freon-tiagosantosvdl"


class GitHub:
    """Stands in for the releases of all extensions."""

    def __init__(self, version=5):
        self.pages = {}
        for name in script.EXTENSIONS:
            self.release(name, version)

    def release(self, name, version, tag=None, sums=None, **metadata):
        repository = f"tiagosantosvdl/gnome-shell-extension-{name}"
        tag = tag or f"v{version}"
        archive = f"gnome-shell-extension-{name}-tiagosantosvdl_{version}.zip"
        content = {"uuid": f"{name}@tiagosantosvdl.github.io", "version": version, "shell-version": ["46", "47", "48"]}
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as contents:
            contents.writestr("metadata.json", json.dumps(content | metadata))
        data = data.getvalue()
        sums = sums or f"{'0' * 64}  other.deb\n{hashlib.sha256(data).hexdigest()}  {archive}\n"
        files = f"https://github.com/{repository}/releases/download/{tag}"
        self.pages[f"https://api.github.com/repos/{repository}/releases/latest"] = \
            json.dumps({"tag_name": tag}).encode()
        self.pages[f"{files}/{archive}"] = data
        self.pages[f"{files}/SHA256SUMS"] = sums.encode()
        return data

    def __call__(self, url):
        if url not in self.pages:
            raise OSError(f"404 {url}")
        return self.pages[url]


class Update(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.github = GitHub()

    def files(self):
        return {str(path.relative_to(self.root)): path.read_text()
                for path in self.root.rglob("*") if path.is_file()}

    def test_every_extension_gets_a_package(self):
        script.update(self.root, self.github)
        names = {f"gnome-extra/gnome-shell-extension-{name}-tiagosantosvdl" for name in (
            "arcmenu", "brightness-restore", "caffeine", "dash-to-panel", "forge", "freon",
            "notification-configurator", "topbar-weather")}
        self.assertEqual({str(Path(path).parent) for path in self.files()}, names)
        self.assertEqual(len(self.files()), 24)

    def test_descriptions_fit_gentoos_limit(self):
        self.assertEqual([name for name, details in script.EXTENSIONS.items() if len(details[0]) > 80], [])

    def test_ebuild(self):
        script.update(self.root, self.github)
        ebuild = self.files()[f"{FREON}/gnome-shell-extension-freon-tiagosantosvdl-5.ebuild"]
        for line in (
                'MY_UUID="freon@tiagosantosvdl.github.io"',
                'HOMEPAGE="https://github.com/tiagosantosvdl/gnome-shell-extension-freon"',
                'LICENSE="GPL-2 OFL-1.1"',
                "\t>=gnome-base/gnome-shell-46",
                "\t<gnome-base/gnome-shell-49_alpha",
                "\tsys-apps/lm-sensors",
                'S="${WORKDIR}"',
                "src_install() {",
                '\tinsinto "/usr/share/gnome-shell/extensions/${MY_UUID}"'):
            self.assertIn(line, ebuild.splitlines())
        self.assertIn("/releases/download/v${PV}/${PN}_${PV}.zip", ebuild)

    def test_manifest_names_the_archive(self):
        data = self.github.release("freon", 5)
        script.update(self.root, self.github)
        kind, name, size, *hashes = self.files()[f"{FREON}/Manifest"].split()
        self.assertEqual((kind, name, size),
                         ("DIST", "gnome-shell-extension-freon-tiagosantosvdl_5.zip", str(len(data))))
        self.assertEqual(hashes, ["BLAKE2B", hashlib.blake2b(data).hexdigest(),
                                  "SHA512", hashlib.sha512(data).hexdigest()])

    def test_a_new_release_replaces_the_old_ebuild(self):
        script.update(self.root, self.github)
        self.github.release("freon", 6)
        script.update(self.root, self.github)
        self.assertEqual([path.name for path in (self.root / FREON).glob("*.ebuild")],
                         ["gnome-shell-extension-freon-tiagosantosvdl-6.ebuild"])
        self.assertIn("_6.zip", self.files()[f"{FREON}/Manifest"])

    def test_nothing_changes_without_a_new_release(self):
        script.update(self.root, self.github)
        self.assertEqual(script.update(self.root, self.github), [])

    def test_an_unusable_release_changes_nothing(self):
        script.update(self.root, self.github)
        before = self.files()
        cases = {
            "checksum": {"sums": f"{'0' * 64}  gnome-shell-extension-topbar-weather-tiagosantosvdl_6.zip\n"},
            "tag": {"tag": "v6-beta"},
            "UUID": {"uuid": "topbar-weather@example.org"},
            "version": {"version": 6, "tag": "v7"},
            "GNOME Shell versions": {"shell-version": ["46", "48"]},
        }
        for name, change in cases.items():
            with self.subTest(name):
                github = GitHub(6)
                # The last extension, so that all others are ready to be written.
                github.release("topbar-weather", **{"version": 6} | change)
                if name == "version":
                    pages = github.pages
                    folder = "https://github.com/tiagosantosvdl/gnome-shell-extension-topbar-weather/releases/download/v7"
                    archive = pages[f"{folder}/gnome-shell-extension-topbar-weather-tiagosantosvdl_6.zip"]
                    new_name = "gnome-shell-extension-topbar-weather-tiagosantosvdl_7.zip"
                    pages[f"{folder}/{new_name}"] = archive
                    pages[f"{folder}/SHA256SUMS"] = f"{hashlib.sha256(archive).hexdigest()}  {new_name}\n".encode()
                with self.assertRaises(script.Stop):
                    script.update(self.root, github)
                self.assertEqual(self.files(), before)

    def test_an_interrupted_update_can_be_repeated(self):
        github = GitHub(6)
        script.update(self.root, github)
        expected = self.files()
        write = Path.write_text
        # A new release changes the ebuild and the Manifest of each of the eight.
        for stop in range(1, 17):
            with self.subTest(stop), tempfile.TemporaryDirectory() as folder:
                self.root = Path(folder)
                script.update(self.root, self.github)
                writes = iter(range(1, 100))

                def failing(path, text):
                    if next(writes) == stop:
                        raise OSError("disk full")
                    return write(path, text)

                with mock.patch.object(Path, "write_text", failing), self.assertRaisesRegex(OSError, "disk full"):
                    script.update(self.root, github)
                script.update(self.root, github)
                self.assertEqual(self.files(), expected)


class Readme(unittest.TestCase):
    def test_the_table_agrees_with_the_ebuilds(self):
        table = re.findall(r"^\| \[(\S+?)\].*\| (\d+)–(\d+) \|$", (ROOT / "README.md").read_text(), re.MULTILINE)
        ebuilds = []
        for path in sorted((ROOT / "gnome-extra").glob("*/*.ebuild")):
            text = path.read_text()
            first = re.search(r">=gnome-base/gnome-shell-(\d+)", text)[1]
            after = re.search(r"<gnome-base/gnome-shell-(\d+)", text)[1]
            ebuilds.append((path.parent.name, first, str(int(after) - 1)))
        self.assertEqual(sorted(table), ebuilds)
        self.assertEqual(len(table), 8)


if __name__ == "__main__":
    unittest.main()
