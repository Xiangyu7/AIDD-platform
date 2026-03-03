import os
os.environ['SCHRODINGER'] = r'D:\NIUBI666'
os.environ['MMSHARE_EXEC'] = r'D:\NIUBI666\mmshare-v7.1\bin\Windows-x64'
os.environ['MKL_THREADING_LAYER'] = 'sequential'

from schrodinger.application.prepwizard2.tasks import PPWorkflowTask, PPWorkflowInput, PPWorkflowSettings

print("PPWorkflowInput attributes:")
for attr in sorted(dir(PPWorkflowInput)):
    if not attr.startswith('_'):
        print(f"  {attr}")

print("\nPPWorkflowSettings attributes:")
for attr in sorted(dir(PPWorkflowSettings)):
    if not attr.startswith('_'):
        print(f"  {attr}")

print("\nPPWorkflowTask attributes:")
for attr in sorted(dir(PPWorkflowTask)):
    if not attr.startswith('_'):
        print(f"  {attr}")
