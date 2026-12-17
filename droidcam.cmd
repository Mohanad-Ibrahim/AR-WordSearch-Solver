@echo off
cd /d "%~dp0"
call "%~dp0run.cmd" --source 0 --backend msmf --width 1280 --height 720 --fps 30 --live --debug --words assets/word_lists/challenge/puzzle_a_atlas.txt %*
