import aiohttp
import json
import os
from config import YANDEX_API_KEY, YANDEX_FOLDER_ID

async def ask_yandex_gpt(system_prompt: str, user_text: str) -> str:
    """
    Асинхронный вызов YandexGPT API для генерации ответа.
    """
    url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Api-Key {YANDEX_API_KEY}" # Или "Bearer {IAM_TOKEN}", если используется IAM токен
    }
    
    data = {
        "modelUri": f"gpt://{YANDEX_FOLDER_ID}/yandexgpt",
        "completionOptions": {
            "stream": False,
            "temperature": 0.6,
            "maxTokens": 2000
        },
        "messages": [
            {
                "role": "system",
                "text": system_prompt
            },
            {
                "role": "user",
                "text": user_text
            }
        ]
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=data, timeout=90) as response:
                if response.status == 200:
                    result = await response.json()
                    return result['result']['alternatives'][0]['message']['text']
                else:
                    text = await response.text()
                    print(f"YandexGPT API Error {response.status}: {text}")
                    return f"Произошла ошибка при обращении к YandexGPT: статус {response.status}"
    except Exception as e:
        print(f"Exception calling YandexGPT: {e}")
        return "Произошла техническая ошибка при обращении к нейросети."
