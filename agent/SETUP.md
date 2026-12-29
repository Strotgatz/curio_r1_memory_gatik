# Agent setup

## Tools
- Agent and model: Claude Code in the Claude desktop app for Windows (Code tab), with Claude Opus 5.6
  (`claude-opus-5-6`).
- Editor and extensions: no separate code editor. The agent edited the files, and I read them in the app.
- Python version: 3.12.10
- Git version: 2.56.1
- Operating system: Windows 11 Home
- Before the agent: I ran the kit once in Google Colab on 28 December.

## Recreate the environment
On Windows, install Python and Git first:

```powershell
winget install -e --id Python.Python.3.12
winget install -e --id Git.Git
```

Open a new terminal, then from a fresh clone:

```bash
git clone https://github.com/Strotgatz/curio_r1_memory_gatik
cd curio_r1_memory_gatik
python -m pip install -r requirements.txt
python smoke_test.py
```

If `git` or `python` isn't recognised after installing, restart the terminal.

## Agent instructions and config
I wrote no instruction, rules or config files: there is no `CLAUDE.md` or `.claude` folder in this
repository or in my user folder. The app adds its own built-in instructions, which I can't export as a file.
Everything I told the agent is in the chat logs.

| file | what it tells the agent |
|---|---|
| none | |

## Logs
The chat logs are in `agent/logs/`, with personal details replaced by `[REDACTED]`. `agent/logs/README.md` lists what was left out.

## Screen recording
[watch on Google Drive](https://drive.google.com/file/d/1KlpWh7lUVUgqXxwfk975NtLk2YK7NfkE/view?usp=sharing)
