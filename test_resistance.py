import requests
import json
import time

print("=" * 60)
print("测试 EGFR T790M 突变 (耐药突变)")
print("预期结果: 应该返回 Osimertinib (第三代TKI)")
print("=" * 60)

url = "http://localhost:8004/precision_medicine/analyze"
payload = {
    "gene_name": "EGFR",
    "mutations": [{"position": 790, "wild_type": "T", "mutant": "M"}]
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
        print(f"\nRecommended Drugs: {result.get('recommended_drugs')}")
        
        expected_drug = "Osimertinib"
        found_drugs = result.get('recommended_drugs', [])
        
        print(f"\nExpected drug for T790M: {expected_drug}")
        print(f"Found drugs: {found_drugs}")
        
        if expected_drug in found_drugs:
            print(f"\n✅ CORRECT! Osimertinib found for T790M mutation")
        else:
            print(f"\n⚠️ Osimertinib not found")
        
        print("\n" + "=" * 60)
        break
    elif status.get("status") == "error":
        print(f"Error: {status.get('error')}")
        break
