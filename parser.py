import base64
import json
import os
import re
import requests

# Эмодзи флага Евросоюза + LTE
NEW_REMARK = "🇪🇺 LTE"

# Меняем ТОЛЬКО поле "remarks"
REMARK_KEYS = {"remarks"}


def decode_if_base64(text: str) -> str:
    """Пытается декодировать строку из Base64. Если не получается — возвращает исходную."""
    try:
        cleaned = re.sub(r"\s+", "", text)
        if len(cleaned) % 4 != 0:
            cleaned += "=" * (4 - len(cleaned) % 4)
        decoded = base64.b64decode(cleaned).decode("utf-8")
        json.loads(decoded)  # проверяем, что это валидный JSON
        return decoded
    except Exception:
        return text


def replace_remarks(obj, new_remark: str):
    """Рекурсивно обходит JSON и заменяет значение ТОЛЬКО в ключе 'remarks'."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key.lower() in REMARK_KEYS and isinstance(value, str):
                obj[key] = new_remark
            else:
                replace_remarks(value, new_remark)
    elif isinstance(obj, list):
        for item in obj:
            replace_remarks(item, new_remark)


def process_subscription(url: str, index: int):
    """Скачивает подписку, парсит и сохраняет результат в output/."""
    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
    except Exception as e:
        print(f"[{index}] Ошибка загрузки {url}: {e}")
        return

    content = resp.text.strip()
    content = decode_if_base64(content)

    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        print(f"[{index}] Не удалось распарсить JSON из {url}")
        return

    replace_remarks(data, NEW_REMARK)

    os.makedirs("output", exist_ok=True)
    filename = f"output/subscription_{index}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"[{index}] Сохранено: {filename}")


def main():
    with open("subscriptions.txt", "r", encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip() and not line.startswith("#")]

    if not urls:
        print("subscriptions.txt пуст.")
        return

    for i, url in enumerate(urls, start=1):
        process_subscription(url, i)

    print("Готово.")


if __name__ == "__main__":
    main()
