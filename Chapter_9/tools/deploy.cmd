@echo off
rem Copy Chapter_9\game onto the board from Windows: runs deploy.py (cd-342.81).
rem   Chapter_9\tools\deploy.cmd [--art-set NAME] [--demo NAME] [D:\]
rem See Chapter_9\doc\DEPLOY.md, "Updating a board from Windows".
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%~dp0deploy.py" %*
) else (
  python "%~dp0deploy.py" %*
)
exit /b %errorlevel%
