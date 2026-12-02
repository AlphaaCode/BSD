#!/usr/bin/env bash
# Runs the Python (pytest) and JavaScript (node --test) tests: same as choice 2 of run.sh.
exec bash "$(dirname "$0")/run.sh" 2
