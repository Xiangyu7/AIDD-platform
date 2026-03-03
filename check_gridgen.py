import os
os.environ['SCHRODINGER'] = r'D:\NIUBI666'
os.environ['MMSHARE_EXEC'] = r'D:\NIUBI666\mmshare-v7.1\bin\Windows-x64'
os.environ['MKL_THREADING_LAYER'] = 'sequential'

from schrodinger.application.glide import glide

print("Checking main method:")
gg = glide.Gridgen({})
print(f"main type: {type(gg.main)}")
print(f"main: {gg.main}")
