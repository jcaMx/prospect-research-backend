import requests
import json
from pathlib import Path
from dotenv import load_dotenv
import os
load_dotenv()


# 🔑 Replace with your API key
ENRICH_API_KEY = os.getenv("ENRICH_API_KEY")


def test_enrich_profile():

    url = "https://api.enrich.so/v1/person"

    headers = {
        "Authorization": f"Bearer {ENRICH_API_KEY}",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Accept": "application/json",
        "Origin": "https://app.enrich.so",
        "Referer": "https://app.enrich.so/"
    }

    # 🔥 IMPORTANT: Use JSON body, not params
    payload = {
        "linkedin_url": "https://www.linkedin.com/in/lvasquez/"
        # You can also try:
        # "email": "test@example.com"
        # "name": "Lisa Vasquez",
        # "company": "Kaiser Permanente"
    }

    try:
        response = requests.post(url, headers=headers, json=payload)

        print("Status Code:", response.status_code)
        print("Raw Response:", response.text)  # 👈 DEBUG THIS

        response.raise_for_status()

        data = response.json()

        # ---------- SAVE ----------
        output_path = Path("output/enrich_sample.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

        print(f"\n✅ Saved to: {output_path}")

        return data

    except requests.exceptions.RequestException as e:
        print(f"\n❌ Request failed: {e}")
        return None


if __name__ == "__main__":
    test_enrich_profile()
