#!/bin/sh
# Asegura /data escribible por ztrack (volumen Docker suele venir root:root).
set -e
mkdir -p /data
chown -R ztrack:ztrack /data
exec runuser -u ztrack -- "$@"
