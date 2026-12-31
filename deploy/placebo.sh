#!/bin/sh
# The placebo command on a server: always as the ordinary user placebo, with its data. Needs sudo.
[ "$(id -u)" = 0 ] || { echo "use: sudo placebo ..." >&2; exit 1; }
umask 077
exec runuser -u placebo -- env HOME=/var/lib/placebo PLACEBO_HOME=/var/lib/placebo PYTHONPATH=/opt/placebo \
    PATH=/opt/placebo/.venv/bin:/usr/bin:/bin /opt/placebo/.venv/bin/python -m placebo.cli "$@"
