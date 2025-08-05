# beatoven_api.py
import requests
import time
import os
from django.conf import settings



BEATOVEN_API_KEY = "PrzxIxfI0mj8Iy7A2g2Vxg" 
BASE_URL = "https://public-api.beatoven.ai"

def generate_lyrics(prompt: str):
    import google.generativeai as genai
    import os

    genai.configure(api_key=settings.GEMINI_API)  

    model = genai.GenerativeModel("gemini-2.5-flash")
    try:
        full_prompt = f"Write a song with lyrics based on this idea:\n{prompt}\nMake it structured in verses and a chorus."
        response = model.generate_content(full_prompt)
        return response.text.strip()
    except Exception as e:
        print("Error generating lyrics:", e)
        return "Unable to generate lyrics at the moment."

def compose_track(prompt: str, format: str = "wav", looping: bool = False) -> str:
    # Step 1: Send composition request
    headers = {
        "Authorization": f"Bearer {BEATOVEN_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "prompt": {
            "text": prompt
        },
        "format": format,
        "looping": looping
    }

    response = requests.post(f"{BASE_URL}/api/v1/tracks/compose", json=payload, headers=headers)
    if response.status_code != 200:
        return None

    task_id = response.json().get("task_id")
    if not task_id:
        return None

    for _ in range(30):  
        status_resp = requests.get(f"{BASE_URL}/api/v1/tasks/{task_id}", headers=headers)
        if status_resp.status_code == 200:
            status_data = status_resp.json()
            status = status_data.get("status")
            if status == "composed":
                return status_data["meta"]["track_url"]
            elif status in ["composing", "running"]:
                time.sleep(2)  
            else:
                break

    return None  

def download_audio(track_url, filename) -> str:
    response = requests.get(track_url)
    if response.status_code != 200:
        raise Exception(f"Failed to download audio: {response.status_code}")

    # Ensure media/songs/ directory exists
    media_path = os.path.join(settings.MEDIA_ROOT, 'songs')
    os.makedirs(media_path, exist_ok=True)

    full_path = os.path.join(media_path, filename + '.mp3')
    
    with open(full_path, 'wb') as f:
        f.write(response.content)

    return f'songs/{filename}'

# Example usage
# save_as = "downloaded_audio.mp3"
# prompt = generate_lyrics("Melody song")
# track_url = compose_track(prompt)
# download_audio(track_url, save_as)
