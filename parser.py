import base64
import json
import os
import re
import requests

NEW_REMARK = "🇪🇺 LTE"


def decode_if_base64(text: str) -> str:
    # Если текст похож на JSON — не пытаемся декодировать base64
    stripped = text.strip()
    if stripped.startswith("{") or stripped.startswith("["):
        return text
    try:
        cleaned = re.sub(r"\s+", "", text)
        if len(cleaned) % 4 != 0:
            cleaned += "=" * (4 - len(cleaned) % 4)
        decoded = base64.b64decode(cleaned, validate=True).decode("utf-8")
        json.loads(decoded)
        return decoded
    except Exception:
        return text


def replace_remarks(obj, new_remark: str, path: str = "$") -> int:
    """Рекурсивно ищет 'remarks' по всему дереву, меняет ТОЛЬКО его. Логирует путь."""
    count = 0
    if isinstance(obj, dict):
        for key in list(obj.keys()):
            if key == "remarks":
                old = obj[key]
                obj[key] = new_remark
                count += 1
                print(f"  ✓ {path}.remarks: {old!r} -> {new_remark!r}")
            else:
                count += replace_remarks(obj[key], new_remark, f"{path}.{key}")
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            count += replace_remarks(item, new_remark, f"{path}[{i}]")
    return count


def process_subscription(url: str, index: int):
    print(f"\n=== [{index}] {url} ===")
    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
    except Exception as e:
        print(f"[{index}] ❌ Ошибка загрузки: {e}")
        return

    raw = resp.text
    print(f"[{index}] Скачано {len(raw)} байт, первые 80 символов: {raw[:80]!r}")

    content = decode_if_base64(raw)
    if content != raw:
        print(f"[{index}] Было base64, декодировано")

    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        print(f"[{index}] ❌ Не удалось распарсить JSON: {e}")
        return

    print(f"[{index}] Тип верхнего уровня: {type(data).__name__}")
    if isinstance(data, dict):
        print(f"[{index}] Ключи верхнего уровня: {list(data.keys())}")
        print(f"[{index}] До замены remarks = {data.get('remarks')!r}")

    count = replace_remarks(data, NEW_REMARK)
    print(f"[{index}] Всего замен: {count}")

    if isinstance(data, dict):
        print(f"[{index}] После замены remarks = {data.get('remarks')!r}")

    os.makedirs("output", exist_ok=True)
    filename = f"output/subscription_{index}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"[{index}] ✅ Сохранено: {filename}")


def main():
    with open("subscriptions.txt", "r", encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    if not urls:
        print("subscriptions.txt пуст.")
        return
    for i, url in enumerate(urls, start=1):
        process_subscription(url, i)
    print("\nГотово.")


if __name__ == "__main__":
    main()
