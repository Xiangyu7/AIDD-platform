import requests
import json

print("="*60)
print("Testing AIDD Platform - Real Computation")
print("="*60)

print("\n1. Testing Health Check...")
r = requests.get('http://localhost:8004/health')
print(f"   Status: {r.json()['status']}")

print("\n2. Testing RDKit Calculation...")
r = requests.get('http://localhost:8004/test_rdkit')
result = r.json()
print(f"   Molecule: {result.get('test_molecule')}")
print(f"   MW: {result.get('mw')}, LogP: {result.get('logp')}, QED: {result.get('qed')}")

print("\n3. Testing AlphaFold DB...")
r = requests.get('http://localhost:8004/test_alphafold')
result = r.json()
print(f"   Status: {result.get('status')}")
print(f"   PDB Length: {result.get('pdb_length', 0)} bytes")
print(f"   Confidence: {result.get('confidence', {}).get('mean_plddt', 0)}")

print("\n4. Testing Drug Generation for EGFR...")
data = {
    'seed_smiles': 'COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN1CCOCC1',
    'gene_name': 'EGFR',
    'num_samples': 5
}
r = requests.post('http://localhost:8004/drug_engine/generate', json=data)
result = r.json()
print(f"   Status: {result.get('status')}")
print(f"   Candidates: {result.get('candidates_generated')}")
print(f"   Time: {result.get('time_elapsed')}s")
print(f"   Protein Structure: {result.get('protein_structure', {}).get('available', False)}")

if result.get('best_candidate'):
    best = result['best_candidate']
    print(f"\n   Best Candidate:")
    print(f"     SMILES: {best['smiles'][:60]}...")
    print(f"     Affinity: {best['predicted_affinity']} kcal/mol")
    print(f"     QED: {best['qed_score']}")
    print(f"     Toxicity: {best['toxicity']}")
    print(f"     hERG Risk: {best.get('herg_risk', 'unknown')}")

print("\n5. Testing ADMET Prediction...")
data = {'smiles': 'COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN1CCOCC1'}
r = requests.post('http://localhost:8004/drug_engine/test', json=data)
result = r.json()
print(f"   Test SMILES: {result.get('test_smiles', '')[:50]}...")
admet = result.get('admet_prediction', {})
print(f"   QED: {admet.get('qed')}")
print(f"   Solubility: {admet.get('solubility')}")
print(f"   Lipophilicity: {admet.get('lipophilicity')}")

print("\n6. Testing Gene Analysis...")
r = requests.get('http://localhost:8004/alphagenome/gene/EGFR')
result = r.json()
if 'database_info' in result:
    info = result['database_info']
    print(f"   Gene: {info.get('uniprot_id', 'N/A')}")
    print(f"   Description: {info.get('description', 'N/A')[:50]}...")
    print(f"   Drug Targets: {info.get('drug_targets', [])[:3]}")

print("\n" + "="*60)
print("All tests completed!")
print("="*60)
