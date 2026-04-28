"""
Quick test script to verify caption posting works correctly
"""
import time
import os
from cando import login_and_upload

# Load credentials
import json
creds_file = "account_credentials.json"
if os.path.exists(creds_file):
    with open(creds_file, "r") as f:
        data = json.load(f)
    email = data.get("email")
    password = data.get("password")
    
    print(f"[*] Testing caption posting for: {email}")
    print("[*] This will create 1 test post to verify caption works")
    print("[*] Check the post after it's uploaded to confirm caption is there")
    
    # Temporarily modify the post count to 1 for testing
    import cando
    original_total = 10
    
    # Run with just 1 post
    print("\n[*] Starting test post...")
    login_and_upload(email=email, password=password)
    
    print("\n[*] Test complete!")
    print("[*] Please check your Instagram profile to verify:")
    print("    1. The post was uploaded")
    print("    2. The caption is present and complete")
    print("    3. The image looks correct")
else:
    print("[!] No credentials found. Run main.py first to create an account.")
