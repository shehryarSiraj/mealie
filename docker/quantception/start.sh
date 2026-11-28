#!/bin/bash
# Run the one-time demo seed in the background as the same user Mealie runs as
# (so SQLite files stay owned by it), then hand over to Mealie's own entrypoint.
gosu "${PUID:-911}:${PGID:-911}" /opt/mealie/bin/python /app/demo_seed.py &
exec /app/run.sh "$@"
