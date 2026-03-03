import os
os.environ['SCHRODINGER'] = r'D:\NIUBI666'
os.environ['MKL_THREADING_LAYER'] = 'sequential'

from schrodinger import glide
print("Glide attributes:")
for attr in sorted(dir(glide)):
    if not attr.startswith('_'):
        print(f"  {attr}")
