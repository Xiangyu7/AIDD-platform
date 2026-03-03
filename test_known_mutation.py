import requests
import json
import time

print("=" * 60)
print("测试 EGFR L858R 突变 (已知突变)")
print("预期结果: 应该返回 FDA 批准药物")
print("=" * 60)

url = "http://localhost:8004/precision_medicine/analyze"
payload = {
    "gene_name": "EGFR",
    "mutations": [{"position": 858, "wild_type": "L", "mutant": "R"}]
}

print("\nSending request...")
response = requests.post(url, json=payload)
print(f"Response: {response.status_code}")

job_id = response.json().get("job_id")
print(f"Job ID: {job_id}")

print("\nWaiting for completion...")
for i in range(30):
    time.sleep(2)
    status_response = requests.get(f"http://localhost:8004/precision_medicine/status/{job_id}")
    status = status_response.json()
    print(f"Status: {status.get('status')}, Progress: {status.get('progress')}%, Stage: {status.get('stage')}")
    
    if status.get("status") == "completed":
        print("\n" + "=" * 60)
        print("FINAL RESULTS")
        print("=" * 60)
        result_response = requests.get(f"http://localhost:8004/precision_medicine/result/{job_id}")
        result = result_response.json()
        
        print(f"\nDrug Recommendation Mode: {result.get('drug_recommendation_mode')}")
        print(f"\nRecommended Drugs (FDA Approved): {result.get('recommended_drugs')}")
        
        if result.get('recommended_drugs'):
            expected_drugs = ['Gefitinib', 'Erlotinib', 'Afatinib', 'Icotinib']
            found_drugs = result.get('recommended_drugs', [])
            
            print(f"\nExpected drugs for L858R: Gefitinib, Erlotinib, Afatinib")
            print(f"Found drugs: {found_drugs}")
            
            matches = [d for d in found_drugs if any(e in d for e in expected_drugs)]
            if matches:
                print(f"\n✅ CORRECT! Found matching drugs: {matches}")
            else:
                print(f"\n⚠️ No direct match found")
        
        print("\n" + "=" * 60)
        break
    elif status.get("status") == "error":
        print(f"Error: {status.get('error')}")
        break
