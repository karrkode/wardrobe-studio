#!/bin/bash
PORT=8766
PIDS=$(lsof -nP -iTCP:$PORT -sTCP:LISTEN -t 2>/dev/null)
for PID in $PIDS; do
  CMD=$(ps -p "$PID" -o command=)
  case "$CMD" in *'python'*'app.py'*) kill "$PID" && echo "Wardrobe Studio stopped on port $PORT.";; *) echo "Port $PORT is used by another application; not stopped.";; esac
done
[ -n "$PIDS" ] || echo "Wardrobe Studio is not running on port $PORT."
