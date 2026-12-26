#!/bin/bash
# Installs all packages in a throwaway Gentoo container, without GNOME, and compares them with the releases.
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
for package in "${packages[@]}"; do
	emerge --pretend --quiet "$package" > /tmp/plan || { cat /tmp/plan; exit 1; }
	grep -E "gnome-base/gnome-shell-[0-9]|$package" /tmp/plan
done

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
