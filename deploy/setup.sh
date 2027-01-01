#!/bin/sh
# Prepare a server with Ubuntu 24.04 to run Placebo. Run it as root, from a copy of the repository in /opt/placebo.
# Running it again is safe, and is also how to update. The steps around it are in docs/SERVER.md.
set -eu
umask 022
app=/opt/placebo
home=/var/lib/placebo
[ "$(id -u)" = 0 ] || { echo "run this with sudo" >&2; exit 1; }
[ -f $app/deploy/setup.sh ] || { echo "the repository must be in $app" >&2; exit 1; }
cd /

echo "== system packages"
export DEBIAN_FRONTEND=noninteractive
apt-get -qq update
apt-get -qq install -y git bubblewrap python3-venv sqlite3 ca-certificates >/dev/null

echo "== an ordinary user, without a password or a login"
id placebo >/dev/null 2>&1 || useradd --system --create-home --home-dir $home --shell /usr/sbin/nologin placebo
chmod 700 $home

# Ubuntu 24.04 stops ordinary users from making sandboxes unless a profile allows the program. This allows bubblewrap only.
if [ "$(cat /proc/sys/kernel/apparmor_restrict_unprivileged_userns 2>/dev/null || echo 0)" = 1 ]; then
    echo "== allow bubblewrap"
    cp $app/deploy/bwrap.apparmor /etc/apparmor.d/placebo-bwrap
    apparmor_parser -r /etc/apparmor.d/placebo-bwrap
fi

echo "== Python packages, pinned by hash"
[ -x $app/.venv/bin/python ] || python3 -m venv $app/.venv
$app/.venv/bin/pip install --quiet --disable-pip-version-check --require-hashes --only-binary :all: -r $app/deploy/requirements.txt

# Everything belongs to root except the data, so the running program cannot change its own code.
install -m 755 $app/deploy/placebo.sh /usr/local/bin/placebo
install -m 644 $app/deploy/placebo-watch.service $app/deploy/placebo-validator.service \
    $app/deploy/placebo-backup.service $app/deploy/placebo-backup.timer /etc/systemd/system/
[ -f /etc/placebo.env ] || install -m 644 $app/deploy/placebo.env /etc/placebo.env
systemctl daemon-reload

echo "== the projects we follow (a few minutes the first time)"
placebo setup

echo "== judge one real claim in the sandbox"
answer=$(placebo check $app/examples/gate1b/m12_1.json 2>/dev/null) || true
echo "$answer"
case "$answer" in
    *settled*) ;;
    *) echo "the sandbox test failed; see 'When something is wrong' in docs/SERVER.md" >&2; exit 1 ;;
esac

systemctl enable --quiet --now placebo-backup.timer
for s in placebo-watch placebo-validator; do  # after an update, only what was already running
    if systemctl is-active --quiet $s; then systemctl restart $s; fi
done
echo "ready"
