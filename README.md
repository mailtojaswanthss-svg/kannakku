# Kannakku

A voice maths notebook for blind students, in Tamil, English and Tanglish. It is being built now for the Sarvam Year-End Hackathon. The features are not ready yet.

## Set up on Windows

You need Git, Python 3.12 and ffmpeg. If you don't have them:

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.12 -e
winget install --id Gyan.FFmpeg -e
```

Open a new PowerShell window, then run these one at a time:

```powershell
git clone https://github.com/mailtojaswanthss-svg/kannakku.git
cd kannakku
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
copy .env.example .env
notepad .env
```

In Notepad, paste your own Sarvam API key straight after `SARVAM_API_KEY=` and save. Never share this file or commit it.

## Run

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m flask --app app run
```

Then open http://127.0.0.1:5000.

## Work on your part

Read `CLAUDE.md` first. It has the rules, who owns what, and the build order. Use your own branch and open a pull request:

```powershell
git switch main
git pull
git switch -c your-branch-name
```
