"""
personalizer.py — Задача №2
Веб-скрапинг сайтов компаний + ИИ-персонализация через DeepSeek V4 Flash.
Читает companies.csv, добавляет колонку «Персонализация», сохраняет в ready_outreach_base.csv
"""

import os
import csv
import json
import requests
import concurrent.futures
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("OPENCODE_API_KEY")
if not API_KEY:
    raise EnvironmentError("Переменная окружения OPENCODE_API_KEY не задана. Проверьте файл .env")

BASE_URL = "https://opencode.ai/zen/v1/chat/completions"
MODEL = "deepseek-v4-flash-free"
INPUT_FILE = "companies.csv"
OUTPUT_FILE = "ready_outreach_base.csv"
MAX_WORKERS = 5
SCRAPE_TIMEOUT = 8
SCRAPE_MAX_CHARS = 1500


def normalize_url(raw: str) -> str:
    """Добавляет https:// если схема отсутствует."""
    raw = raw.strip()
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw
    return raw


def fetch_site_text(url: str) -> str | None:
    """Скрапинг главной страницы: возвращает текст тегов h1/h2/p, до SCRAPE_MAX_CHARS символов."""
    url = normalize_url(url)
    headers = {"User-Agent": "Mozilla/5.0 (compatible; OutreachBot/1.0)"}
    try:
        resp = requests.get(url, timeout=SCRAPE_TIMEOUT, headers=headers, allow_redirects=True)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        # Удаляем шум
        for tag in soup(["script", "style", "nav", "footer", "header", "form", "iframe"]):
            tag.decompose()
        # Приоритет: заголовки + первые абзацы
        parts = []
        for selector in ["h1", "h2", "p"]:
            for el in soup.find_all(selector)[:5]:
                text = el.get_text(separator=" ", strip=True)
                if len(text) > 20:
                    parts.append(text)
        result = " | ".join(parts)
        return result[:SCRAPE_MAX_CHARS] if result else None
    except Exception:
        return None


def call_llm_stream(prompt: str) -> str:
    """Стриминг-запрос к DeepSeek V4 Flash через OpenCode Zen API."""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Accept": "text/event-stream",
    }
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.4,
        "stream": True,
    }
    resp = requests.post(BASE_URL, json=payload, headers=headers, stream=True, timeout=120)
    resp.raise_for_status()

    buf = ""
    for line in resp.iter_lines(decode_unicode=True):
        if not line or line == "data: [DONE]":
            continue
        if line.startswith("data: "):
            try:
                data = json.loads(line[6:])
                content = data.get("choices", [{}])[0].get("delta", {}).get("content", "")
                buf += content
            except json.JSONDecodeError:
                continue
    return buf.strip()


def generate_personalization(company_name: str, site_text: str) -> str:
    """Генерирует персонализированный факт о компании на основе текста сайта."""
    prompt = f"""Ты — эксперт по B2B-аутричу. На основе текста с сайта компании «{company_name}» напиши ровно 1–2 предложения персонализации для холодного письма.

Требования:
- Укажи конкретный факт: продукт, инициатива, фокус, технология, рынок или кейс
- Без общих фраз типа «является лидером» или «успешно работает»
- Без упоминания слова «B2B»
- Тон: деловой, дружелюбный, без лести
- Длина: максимум 2 предложения

Текст с сайта:
{site_text}

Персонализация:"""

    result = call_llm_stream(prompt)
    return result if result else f"Компания «{company_name}» активно развивает своё направление."


def process_company(company: dict) -> dict:
    """Обрабатывает одну компанию: скрапинг + персонализация."""
    name = company.get("name", "").strip()
    site = company.get("site", "").strip()

    site_text = fetch_site_text(site) if site else None
    if not site_text:
        # Фоллбэк: используем название компании как контекст
        site_text = f"Компания {name} — российский B2B-поставщик услуг и продуктов."

    personalization = generate_personalization(name, site_text)
    return {**company, "Персонализация": personalization}


def main():
    with open(INPUT_FILE, newline="", encoding="utf-8-sig") as f:
        companies = list(csv.DictReader(f))

    print(f"📂 Загружено {len(companies)} компаний из {INPUT_FILE}", flush=True)

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_map = {executor.submit(process_company, c): c for c in companies}
        for i, future in enumerate(concurrent.futures.as_completed(future_map), start=1):
            try:
                result = future.result()
                results.append(result)
                name = result.get("name", "?")
                preview = result["Персонализация"][:80].replace("\n", " ")
                print(f"[{i:02d}/{len(companies)}] ✅ {name} → {preview}…", flush=True)
            except Exception as e:
                company = future_map[future]
                print(f"[{i:02d}/{len(companies)}] ❌ {company.get('name', '?')}: {e}", flush=True)

    if not results:
        print("❌ Нет данных для сохранения.")
        return

    fieldnames = ["name", "site", "contact_name", "email", "Персонализация"]
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)

    print(f"\n✅ Готово! {len(results)} записей сохранено в {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
