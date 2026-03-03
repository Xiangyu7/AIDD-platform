@echo off
chcp 65001 >nul
set PYTHONHOME=D:\Anaconda
set PATH=%PYTHONHOME%;%PYTHONHOME%\Scripts;%PYTHONHOME%\Library\bin;%PATH%
cd /d G:\AIDD-advanced
python services\service_orchestration.py
