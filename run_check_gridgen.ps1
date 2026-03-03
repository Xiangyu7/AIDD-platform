$env:SCHRODINGER = "D:\NIUBI666"
$env:MMSHARE_EXEC = "D:\NIUBI666\mmshare-v7.1\bin\Windows-x64"
$env:PATH = "D:\NIUBI666\mmshare-v7.1\bin\Windows-x64;" + $env:PATH
$env:MKL_THREADING_LAYER = "sequential"
& "D:\NIUBI666\internal\bin\python.exe" "G:\AIDD-advanced\check_gridgen.py"
