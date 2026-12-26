#!/bin/bash
# In a throwaway Gentoo container: looks up the dependencies of all packages, installs the packages without them
# and compares the files with the releases.
# Run by .github/workflows/check.yml with the repository mounted at /overlay.
set -euo pipefail

export FEATURES="-ipc-sandbox -mount-sandbox -network-sandbox -pid-sandbox" NOCOLOR=true

emerge-webrsync --quiet
mkdir -p /etc/portage/{repos.conf,package.accept_keywords}
printf '[tiagosantosvdl]\nlocation = /overlay\n' > /etc/portage/repos.conf/tiagosantosvdl.conf
echo '*/*::tiagosantosvdl' > /etc/portage/package.accept_keywords/tiagosantosvdl
eselect profile set default/linux/amd64/23.0/desktop/gnome/systemd

mapfile -t packages < <(cd /overlay && printf '%s\n' gnome-extra/*)

echo "== Dependencies"
# Each must have a version that a stable system accepts.
python3 - "${packages[@]}" <<'E'
import sys
import portage

tree = portage.db[portage.root]["porttree"].dbapi
complete = True
for package in sys.argv[1:]:
    ebuild = portage.best(tree.match(package))
    found = {}
    for word in " ".join(tree.aux_get(ebuild, ["RDEPEND", "BDEPEND"])).split():
        name = portage.dep.Atom(word).cp
        versions = set(tree.match(word))
        found[name] = found.get(name, versions) & versions
    print(ebuild, *(portage.best(list(versions)) or f"MISSING:{name}" for name, versions in found.items()))
    complete = complete and all(found.values())
sys.exit(not complete)
E

echo "== Installation"
emerge --quiet --oneshot app-arch/unzip
emerge --quiet --nodeps "${packages[@]}"
for package in "${packages[@]}"; do
	name=${package#gnome-extra/gnome-shell-extension-}
	name=${name%-tiagosantosvdl}
	mkdir "/tmp/$name"
	unzip -q "$(portageq envvar DISTDIR)/${package#gnome-extra/}"_*.zip -d "/tmp/$name"
	diff --recursive "/tmp/$name" "/usr/share/gnome-shell/extensions/$name@tiagosantosvdl.github.io"
	echo "$name: $(find "/tmp/$name" -type f | wc -l) files, the same as in the release"
done
