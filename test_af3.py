#!/usr/bin/env python3
print("AlphaFold3 OK - Testing import...")
try:
    import alphafold3
    print("SUCCESS: alphafold3 imported!")
except Exception as e:
    print(f"ERROR: {e}")
