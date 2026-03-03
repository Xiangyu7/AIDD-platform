"""
Test script to verify the AIDD platform modules
"""

print("Testing AIDD platform modules...")

try:
    import sys
    print(f"Python version: {sys.version}")
    
    # Test RDKit
    print("\nTesting RDKit...")
    from rdkit import Chem
    from rdkit.Chem import AllChem
    print("RDKit imported successfully")
    
    # Test basic modules
    print("\nTesting basic modules...")
    import numpy as np
    import pandas as pd
    print("Numpy and Pandas imported successfully")
    
    # Test AIDD modules
    print("\nTesting AIDD modules...")
    
    # Test ligand preprocessor
    from ligand_preprocessor import LigandPreprocessor
    preprocessor = LigandPreprocessor()
    print("Ligand preprocessor loaded")
    
    # Test protein preparer
    from protein_pocket_preparer import ProteinPocketPreparer
    preparer = ProteinPocketPreparer()
    print("Protein preparer loaded")
    
    # Test ADMET predictor
    from admet_predictor import ADMETPredictorWrapper
    admet = ADMETPredictorWrapper()
    print("ADMET predictor loaded")
    
    # Test affinity predictor
    from affinity_predictor import AffinityPredictor
    affinity = AffinityPredictor()
    print("Affinity predictor loaded")
    
    # Test SMILES generator
    from smiles_generator import SMILESGeneratorWrapper
    generator = SMILESGeneratorWrapper()
    print("SMILES generator loaded")
    
    # Test basic functionality
    print("\nTesting basic functionality...")
    
    # Test molecule preparation
    test_smiles = "CC(=O)OC1=CC=CC=C1C(=O)O"
    mol = Chem.MolFromSmiles(test_smiles)
    if mol:
        print(f"Successfully created molecule: {Chem.MolToSmiles(mol)}")
    
    # Test SMILES generation
    smiles_list = generator.generate(2)
    if smiles_list:
        print(f"Generated SMILES: {smiles_list[:2]}")
    
    print("\nAll tests passed! The AIDD platform is ready to use.")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
