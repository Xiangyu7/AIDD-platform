"""
Simple test script to verify each module separately
"""

print("Testing AIDD Platform Modules...")
print("=" * 50)

# Test 1: Basic imports
print("\n1. Testing basic imports...")
try:
    import sys
    import os
    import numpy as np
    import pandas as pd
    print("✓ Basic libraries imported successfully")
except Exception as e:
    print(f"✗ Error importing basic libraries: {e}")

# Test 2: RDKit
print("\n2. Testing RDKit...")
try:
    from rdkit import Chem
    from rdkit.Chem import AllChem
    print("✓ RDKit imported successfully")
    
    # Test molecule creation
    test_smiles = "CC(=O)OC1=CC=CC=C1C(=O)O"
    mol = Chem.MolFromSmiles(test_smiles)
    if mol:
        print(f"✓ Successfully created molecule: {Chem.MolToSmiles(mol)}")
    else:
        print("✗ Failed to create molecule")
except Exception as e:
    print(f"✗ Error importing RDKit: {e}")

# Test 3: Ligand preprocessor
print("\n3. Testing ligand preprocessor...")
try:
    from ligand_preprocessor import LigandPreprocessor
    preprocessor = LigandPreprocessor()
    print("✓ Ligand preprocessor imported successfully")
    
    # Test with a simple molecule
    test_smiles = "CC(=O)OC1=CC=CC=C1C(=O)O"
    mol = Chem.MolFromSmiles(test_smiles)
    if mol:
        prepared = preprocessor.prepare_molecule(mol)
        if prepared:
            print(f"✓ Successfully prepared molecule: {len(prepared)} conformers")
        else:
            print("✗ Failed to prepare molecule")
except Exception as e:
    print(f"✗ Error with ligand preprocessor: {e}")

# Test 4: Protein pocket preparer
print("\n4. Testing protein pocket preparer...")
try:
    from protein_pocket_preparer import ProteinPocketPreparer
    preparer = ProteinPocketPreparer()
    print("✓ Protein pocket preparer imported successfully")
except Exception as e:
    print(f"✗ Error with protein pocket preparer: {e}")

# Test 5: ADMET predictor
print("\n5. Testing ADMET predictor...")
try:
    from admet_predictor import ADMETPredictorWrapper
    admet = ADMETPredictorWrapper()
    print("✓ ADMET predictor imported successfully")
    
    # Test with a simple molecule
    test_smiles = "CC(=O)OC1=CC=CC=C1C(=O)O"
    mol = Chem.MolFromSmiles(test_smiles)
    if mol:
        results = admet.predict([mol])
        print(f"✓ Successfully predicted ADMET properties: {list(results.keys())}")
    else:
        print("✗ Failed to create test molecule")
except Exception as e:
    print(f"✗ Error with ADMET predictor: {e}")

# Test 6: Affinity predictor
print("\n6. Testing affinity predictor...")
try:
    from affinity_predictor import AffinityPredictor
    affinity = AffinityPredictor()
    print("✓ Affinity predictor imported successfully")
except Exception as e:
    print(f"✗ Error with affinity predictor: {e}")

# Test 7: SMILES generator
print("\n7. Testing SMILES generator...")
try:
    from smiles_generator import SMILESGeneratorWrapper
    generator = SMILESGeneratorWrapper()
    print("✓ SMILES generator imported successfully")
    
    # Test generation
    smiles_list = generator.generate(2)
    if smiles_list:
        print(f"✓ Successfully generated SMILES: {smiles_list[:2]}")
    else:
        print("✗ Failed to generate SMILES")
except Exception as e:
    print(f"✗ Error with SMILES generator: {e}")

print("\n" + "=" * 50)
print("Module testing completed!")
