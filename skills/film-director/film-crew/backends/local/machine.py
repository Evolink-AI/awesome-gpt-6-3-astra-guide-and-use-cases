"""Where the backends run, read from environment variables.

No key is in this file or anywhere in this folder: every model goes through the EvoLink CLI, which signs in with
`evolink auth login` (browser) and keeps its own session. Nothing here reads, writes or prints a key.
"""
import os

# the EvoLink CLI (npm install -g @evolinkai/cli); EVOLINK_BIN points at another copy
EVOLINK = os.environ.get("EVOLINK_BIN", "evolink")

# how many jobs run at once
WORKERS = {"evolink": 3}

# send (optional): the machine that runs a project's video jobs (an ssh host), the folder there that holds the projects
# (relative to the remote home: REMOTE/<project>), one tmux session per project, and the python it runs. HOST and
# REMOTE have no default: send stops with a message when they are not set. That machine needs the EvoLink CLI, logged in.
HOST = os.environ.get("FILM_SEND_HOST", "")
REMOTE = os.environ.get("FILM_SEND_REMOTE", "")
SESSION = os.environ.get("FILM_SEND_SESSION", "film_{project}")
REMOTE_PYTHON = os.environ.get("FILM_SEND_PYTHON", "python3 -I")   # -I keeps the project folder off sys.path
