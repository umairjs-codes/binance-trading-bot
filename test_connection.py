import os
import time
import hmac
import hashlib
import requests
from urllib.parse import urlencode

API_KEY = os.getenv("BINANCE_API_KEY", "")
API_SECRET = os.getenv("BINANCE_API_SECRET", "")
BASE_URL = "https://demo-fapi.binance.com"

print(f"API Key   : {API_KEY[:8]}...{API_KEY[-4:]}  (length: {len(API_KEY)})")
print(f"API Secret: {API_SECRET[:4]}...{API_SECRET[-4:]}  (length: {len(API_SECRET)})")

# Test 1: Public endpoint (no auth needed)
print("\n[Test 1] Checking server time (no auth)...")
r = requests.get(f"{BASE_URL}/fapi/v1/time")
print(f"  Status: {r.status_code} | Response: {r.json()}")

# Test 2: Signed endpoint (auth needed)
print("\n[Test 2] Checking account info (requires valid key)...")
params = {
    "timestamp": int(time.time() * 1000),
    "recvWindow": 5000
}
query = urlencode(params)
sig = hmac.new(API_SECRET.encode(), query.encode(), hashlib.sha256).hexdigest()
params["signature"] = sig

r = requests.get(
    f"{BASE_URL}/fapi/v2/account",
    params=params,
    headers={"X-MBX-APIKEY": API_KEY}
)
print(f"  Status: {r.status_code} | Response: {r.text[:300]}")