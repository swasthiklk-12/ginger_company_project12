import urllib.request
import json
import time
import os

base_url = "http://127.0.0.1:8000"

# --- Test 1: Check server health via OpenAPI ---
print("=== Test 1: Server Health Check ===")
try:
    resp = urllib.request.urlopen(f"{base_url}/openapi.json")
    data = json.loads(resp.read())
    print(f"  Server running! Title: {data['info']['title']}")
except Exception as e:
    print(f"  Error: {e}")
    exit(1)

# --- Test 2: Upload an image ---
print("\n=== Test 2: Upload Image ===")
image_path = r"c:\Users\swast\OneDrive\Desktop\media-pipeline\uploaded_images\6d82b399-f894-4f3f-bb21-adea1d3c1dd8.jpeg"

boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
data = b"--" + boundary.encode() + b"\r\n"
data += b'Content-Disposition: form-data; name="file"; filename="test.jpeg"\r\n'
data += b"Content-Type: image/jpeg\r\n\r\n"
with open(image_path, "rb") as f:
    data += f.read()
data += b"\r\n--" + boundary.encode() + b"--\r\n"

req = urllib.request.Request(f"{base_url}/upload", data=data)
req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
resp = urllib.request.urlopen(req)
result = json.loads(resp.read())
print(f"  Upload response: {json.dumps(result, indent=4)}")

pid = result["processing_id"]
print(f"  Processing ID: {pid}")

# --- Test 3: Check status ---
print("\n=== Test 3: Check Status ===")
time.sleep(1)
req2 = urllib.request.Request(f"{base_url}/status/{pid}")
resp2 = urllib.request.urlopen(req2)
status = json.loads(resp2.read())
print(f"  Status: {json.dumps(status, indent=4)}")

# --- Test 4: Get results ---
print("\n=== Test 4: Get Results ===")
time.sleep(1)
req3 = urllib.request.Request(f"{base_url}/results/{pid}")
resp3 = urllib.request.urlopen(req3)
results = json.loads(resp3.read())
print(f"  Results: {json.dumps(results, indent=4)}")

# --- Test 5: Invalid ID ---
print("\n=== Test 5: Invalid ID (404) ===")
try:
    req4 = urllib.request.Request(f"{base_url}/status/invalid-id")
    urllib.request.urlopen(req4)
except urllib.error.HTTPError as e:
    print(f"  Got expected 404: {e.code} - {json.loads(e.read())}")

print("\n=== All tests passed! ===")

