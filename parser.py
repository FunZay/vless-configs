import base64
import json
import os
import re
import requests

# Новое значение для remarks
NEW_REMARK = "🇪🇺 LTE"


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


def replace_remarks(obj, new_remark: str) -> int:
    """
    Рекурсивно обходит ВСЁ дерево JSON и заменяет значение
    ТОЛЬКО в ключе 'remarks'. Возвращает количество замен.
    """
    count = 0
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key == "remarks" and isinstance(value, str):
                obj[key] = new_remark
                count += 1
            else:
                count += replace_remarks(value, new_remark)
    elif isinstance(obj, list):
        for item in obj:
            count += replace_remarks(item, new_remark)
    return count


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

    count = replace_remarks(data, NEW_REMARK)
    print(f"[{index}] Заменено 'remarks': {count}")

    if count == 0:
        print(f"[{index}] В {url} не найдено ни одного поля 'remarks'")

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
