$env:PYTHONHOME = "D:\Anaconda"
$env:PATH = "$env:PYTHONHOME;$env:PYTHONHOME\Scripts;$env:PYTHONHOME\Library\bin;$env:PATH"
Set-Location "G:\AIDD-advanced"
python services\service_orchestration.py
