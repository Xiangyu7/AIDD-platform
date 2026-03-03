@echo off
set SCHRODINGER=D:\NIUBI666
set SCHRODINGER_LICENSE_FILE=D:\NIUBI666\licenses\25-3.lic

echo Stopping jserver...
"%SCHRODINGER%\utilities\jserver.exe" -stop

timeout /t 3 /nobreak > nul

echo Starting jserver...
"%SCHRODINGER%\utilities\jserver.exe" -start

timeout /t 5 /nobreak > nul

echo Checking jserver status...
"%SCHRODINGER%\utilities\jserver.exe" -info

echo Done!
