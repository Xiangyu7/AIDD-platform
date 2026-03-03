import requests
import json
import time

print("=" * 60)
print("测试 EGFR L250R 突变 + 药物设计参数约束 + 薛定谔对接")
print("=" * 60)

url = "http://localhost:8004/precision_medicine/analyze"
payload = {
    "gene_name": "EGFR",
    "mutations": [{"position": 250, "wild_type": "L", "mutant": "R"}],
    "design_params": {
        "min_qed": 0.5,
        "max_toxicity": 0.3,
        "min_solubility": -5,
        "min_logp": 0,
        "max_logp": 5,
        "min_mw": 200,
        "max_mw": 600,
        "max_binding_energy": -7,
        "check_pains": True,
        "check_toxicophores": True,
        "check_herg": True,
        "max_iterations": 5
    }
}

print("\nSending request with design params...")
print(f"Payload: {json.dumps(payload, indent=2)}")

response = requests.post(url, json=payload)
print(f"\nResponse: {response.status_code}")

job_id = response.json().get("job_id")
print(f"Job ID: {job_id}")

print("\nWaiting for completion...")
for i in range(60):
    time.sleep(2)
    status_response = requests.get(f"http://localhost:8004/precision_medicine/status/{job_id}")
    status = status_response.json()
    print(f"[{i*2}s] Status: {status.get('status')}, Progress: {status.get('progress')}%, Stage: {status.get('stage')}")
    
    if status.get("status") == "completed":
        print("\n" + "=" * 60)
        print("FINAL RESULTS")
        print("=" * 60)
        result_response = requests.get(f"http://localhost:8004/precision_medicine/result/{job_id}")
        result = result_response.json()
        
        print(f"\nDrug Recommendation Mode: {result.get('drug_recommendation_mode')}")
        print(f"Schrodinger Used: {result.get('schrodinger_used')}")
        print(f"Iterations: {result.get('iterations')}")
        
        if result.get('generated_drugs'):
            print(f"\nGenerated Drugs ({len(result.get('generated_drugs'))} candidates):")
            for i, drug in enumerate(result.get('generated_drugs', [])[:5]):
                print(f"\n  Candidate #{i+1}:")
                print(f"    SMILES: {drug.get('smiles', 'N/A')[:50]}...")
                print(f"    MW: {drug.get('mw', 'N/A')}")
                print(f"    LogP: {drug.get('logp', 'N/A')}")
                print(f"    QED: {drug.get('qed', 'N/A')}")
                print(f"    Source: {drug.get('source', 'N/A')}")
                print(f"    Passed Filters: {drug.get('passed_filters', 'N/A')}")
                if drug.get('docking'):
                    print(f"    Docking: {drug.get('docking')}")
        
        print("\n" + "=" * 60)
        break
    elif status.get("status") == "error":
        print(f"Error: {status.get('error')}")
        break
