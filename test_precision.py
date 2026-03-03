import requests
import json
import time

url = "http://localhost:8004/precision_medicine/analyze"
payload = {
    "gene_name": "EGFR",
    "mutations": [{"position": 19, "wild_type": "G", "mutant": "X"}]
}

print("Testing EGFR G19X mutation (unknown mutation)...")
print("Sending request...")
response = requests.post(url, json=payload)
print(f"Response: {response.status_code}")
print(json.dumps(response.json(), indent=2))

job_id = response.json().get("job_id")
print(f"\nJob ID: {job_id}")

print("\nWaiting for completion...")
for i in range(30):
    time.sleep(2)
    status_response = requests.get(f"http://localhost:8004/precision_medicine/status/{job_id}")
    status = status_response.json()
    print(f"Status: {status.get('status')}, Progress: {status.get('progress')}%, Stage: {status.get('stage')}")
    
    if status.get("status") == "completed":
        print("\n=== FINAL RESULTS ===")
        result_response = requests.get(f"http://localhost:8004/precision_medicine/result/{job_id}")
        result = result_response.json()
        print(json.dumps(result, indent=2))
        break
    elif status.get("status") == "error":
        print(f"Error: {status.get('error')}")
        break
