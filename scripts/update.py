#!/usr/bin/env python3
"""Write an ebuild for the latest GitHub release of each extension, and remove the previous one."""
import hashlib
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

ACCOUNT = "tiagosantosvdl"
MAINTAINER = ("Tiago Santos", "7319608+tiagosantosvdl@users.noreply.github.com")

# Description, original extension, licenses of all parts (see NOTICE in each package), dependencies besides GNOME Shell.
EXTENSIONS = {
    "arcmenu": (
        "Application menu for GNOME Shell (modified version of ArcMenu)",
        "arcmenu@arcmenu.com", "GPL-2+ GPL-3 CC-BY-4.0 CC-BY-SA-4.0", ["gnome-base/gnome-menus:3[introspection]"]),
    "brightness-restore": (
        "Restore the brightness of each monitor (modified version of Brightness Restore)",
        "brightness-restore@DarkPhilosophy", "GPL-3+", []),
    "caffeine": (
        "Keep the computer and the screen on (modified version of Caffeine)",
        "caffeine@patapon.info", "GPL-2+ GPL-3+", []),
    "dash-to-panel": (
        "Taskbar for GNOME Shell (modified version of Dash to Panel)",
        "dash-to-panel@jderose9.github.com", "GPL-2+ BSD-1", []),
    "forge": (
        "Tiling window manager for GNOME Shell (modified version of Forge)",
        "forge@jmmaranan.com", "GPL-3 GPL-3+ MIT CC-BY-SA-4.0", []),
    "freon": (
        "Show temperatures and fan speeds in the panel (modified version of Freon)",
        "freon@UshakovVasilii_Github.yahoo.com", "GPL-2 OFL-1.1", ["sys-apps/lm-sensors"]),
    "notification-configurator": (
        "Place and filter notifications (modified version of Notification Configurator)",
        "notification-configurator@exposedcat", "GPL-3+", []),
    "topbar-weather": (
        "Show the weather next to the clock (modified version of Topbar Weather)",
        "topbar-weather@datamares.netlify.app", "GPL-3+", ["dev-libs/libgweather:4[introspection]"]),
}

EBUILD = """\
# Copyright 2026 Tiago Santos
# Distributed under the terms of the GNU General Public License v2

# Written by scripts/update.py

EAPI=8

MY_UUID="{uuid}"

DESCRIPTION="{description}"
HOMEPAGE="{project}"
SRC_URI="{project}/releases/download/v${{PV}}/${{PN}}_${{PV}}.zip"
S="${{WORKDIR}}"

LICENSE="{licenses}"
SLOT="0"
KEYWORDS="~amd64 ~arm64"

RDEPEND="
{depends}
"
BDEPEND="app-arch/unzip"

src_install() {{
	insinto "/usr/share/gnome-shell/extensions/${{MY_UUID}}"
	doins -r .
}}

pkg_postinst() {{
	if [[ -n ${{REPLACING_VERSIONS}} ]]; then
		elog "Log out and back in to load the new version."
	else
		elog "This version uses the settings of the original extension."
		elog "Log out and back in, then disable the original and enable this one:"
		elog "  gnome-extensions disable {original}"
		elog "  gnome-extensions enable ${{MY_UUID}}"
	fi
}}
"""

METADATA = """\
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE pkgmetadata SYSTEM "https://www.gentoo.org/dtd/metadata.dtd">
<pkgmetadata>
	<maintainer type="person">
		<email>{email}</email>
		<name>{maintainer}</name>
	</maintainer>
	<upstream>
		<remote-id type="github">{repository}</remote-id>
	</upstream>
</pkgmetadata>
"""


class Stop(Exception):
    """A release cannot be used."""


def fetch(url):
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read()


def package(name, fetch):
    """The files of the package for the latest release of an extension, by path."""
    description, original, licenses, dependencies = EXTENSIONS[name]
    repository = f"{ACCOUNT}/gnome-shell-extension-{name}"
    project = f"https://github.com/{repository}"
    package_name = f"gnome-shell-extension-{name}-{ACCOUNT}"
    uuid = f"{name}@{ACCOUNT}.github.io"

    tag = json.loads(fetch(f"https://api.github.com/repos/{repository}/releases/latest"))["tag_name"]
    if not re.fullmatch(r"v[1-9][0-9]*", tag):
        raise Stop(f"{name}: unexpected tag {tag!r}")
    version = tag[1:]
    archive = f"{package_name}_{version}.zip"
    data = fetch(f"{project}/releases/download/{tag}/{archive}")
    sums = fetch(f"{project}/releases/download/{tag}/SHA256SUMS").decode()
    if f"{hashlib.sha256(data).hexdigest()}  {archive}" not in sums.splitlines():
        raise Stop(f"{name}: {archive} does not match SHA256SUMS")

    with zipfile.ZipFile(io.BytesIO(data)) as contents:
        metadata = json.loads(contents.read("metadata.json"))
    if (metadata["uuid"], str(metadata["version"])) != (uuid, version):
        raise Stop(f"{name}: {archive} holds {metadata['uuid']} {metadata['version']}")
    shells = [int(shell) for shell in metadata["shell-version"]]
    if shells != list(range(shells[0], shells[-1] + 1)):
        raise Stop(f"{name}: the GNOME Shell versions have a gap: {shells}")

    # Before the first test version of the next GNOME Shell.
    depends = [f">=gnome-base/gnome-shell-{shells[0]}", f"<gnome-base/gnome-shell-{shells[-1] + 1}_alpha", *dependencies]
    folder = Path("gnome-extra") / package_name
    return folder, {
        f"{package_name}-{version}.ebuild": EBUILD.format(
            uuid=uuid, description=description, project=project, licenses=licenses, original=original,
            depends="\n".join("\t" + dependency for dependency in depends)),
        "Manifest": f"DIST {archive} {len(data)} BLAKE2B {hashlib.blake2b(data).hexdigest()}"
                    f" SHA512 {hashlib.sha512(data).hexdigest()}\n",
        "metadata.xml": METADATA.format(maintainer=MAINTAINER[0], email=MAINTAINER[1], repository=repository),
    }


def update(root, fetch=fetch):
    """Returns the names of the files that were written or removed."""
    # Everything is read and checked before the first change.
    packages = [package(name, fetch) for name in EXTENSIONS]
    changed = []
    for folder, files in packages:
        target = root / folder
        target.mkdir(parents=True, exist_ok=True)
        for name, text in files.items():
            path = target / name
            if not path.exists() or path.read_text() != text:
                path.write_text(text)
                changed.append(str(folder / name))
        for path in sorted(target.glob("*.ebuild")):
            if path.name not in files:
                path.unlink()
                changed.append(f"{folder / path.name} (removed)")
    return changed


if __name__ == "__main__":
    try:
        print("\n".join(update(Path(__file__).resolve().parents[1])) or "Everything is up to date.")
    except (Stop, OSError) as error:
        sys.exit(f"Stopped, run it again when this is solved: {error}")
