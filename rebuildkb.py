# import requests

# url = "http://127.0.0.1:8000/rebuild_kb"
# resp = requests.post(url)
# print(resp.json())


import requests

try:
    resp = requests.post("http://127.0.0.1:8000/rebuild_kb")
    resp.raise_for_status()  # Raises HTTPError for bad responses
    print("Raw response:", resp.text)  # Debug print
    print("Parsed JSON:", resp.json())
except requests.exceptions.ConnectionError:
    print("❌ Could not connect to FastAPI server. Is it running?")
except requests.exceptions.JSONDecodeError:
    print("❌ Server did not return valid JSON. Raw response was:")
    print(resp.text)
