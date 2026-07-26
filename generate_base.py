"""
generate_base.py — Задача №1
Генерация базы из 50 целевых российских B2B-компаний через LLM (DeepSeek V4 Flash).
Результат: companies.csv с полями name, site, contact_name, email
"""

import os
import csv
import json
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("OPENCODE_API_KEY")
if not API_KEY:
    raise EnvironmentError("Переменная окружения OPENCODE_API_KEY не задана. Проверьте файл .env")

BASE_URL = "https://opencode.ai/zen/v1/chat/completions"
MODEL = "deepseek-v4-flash-free"
OUTPUT_FILE = "companies.csv"
BATCHES = 5
COMPANIES_PER_BATCH = 10


def call_llm_stream(prompt: str, temperature: float = 0.7) -> str:
    """Стриминг-запрос к DeepSeek V4 Flash через OpenCode Zen API."""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Accept": "text/event-stream",
    }
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "stream": True,
    }

    resp = requests.post(BASE_URL, json=payload, headers=headers, stream=True, timeout=180)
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


def parse_csv_lines(raw: str) -> list[list[str]]:
    """Парсим строки формата: Название;Сайт;Имя ЛПР;Email"""
    rows = []
    for line in raw.strip().splitlines():
        line = line.strip().strip('"').strip("'")
        if not line or line.startswith("```") or ";" not in line:
            continue
        parts = [p.strip() for p in line.split(";")]
        if len(parts) == 4 and "@" in parts[3]:
            rows.append(parts)
    return rows


def main():
    all_companies: list[list[str]] = []
    seen_sites: set[str] = set()

    for batch_idx in range(BATCHES):
        already = ", ".join(r[0] for r in all_companies) if all_companies else "нет"
        prompt = f"""Сгенерируй список из {COMPANIES_PER_BATCH} реальных российских B2B-компаний (пакет {batch_idx + 1} из {BATCHES}).
Выбирай компании из разных отраслей: IT, телеком, промышленность, логистика, финансы, энергетика, химия.
Уже использованы: {already}.

Для каждой компании выдай строго в формате (без заголовков, без лишнего текста, без кода):
Название;Сайт;Имя ЛПР;Email

Правила:
- Сайт — только домен без http/https, например: sberbank.ru
- Имя ЛПР — реальное полное имя (Имя Фамилия)
- Email — корпоративный ящик, не info@
- Не повторяй компании из списка «Уже использованы»"""

        print(f"\n[Пакет {batch_idx + 1}/{BATCHES}] Запрос к API...", flush=True)
        raw = call_llm_stream(prompt, temperature=0.7 + batch_idx * 0.03)
        rows = parse_csv_lines(raw)

        added = 0
        for row in rows:
            site_key = row[1].lower().strip()
            if site_key not in seen_sites:
                all_companies.append(row)
                seen_sites.add(site_key)
                added += 1

        print(f"[Пакет {batch_idx + 1}] Добавлено уникальных: {added} | Всего: {len(all_companies)}", flush=True)

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["name", "site", "contact_name", "email"])
        writer.writerows(all_companies)

    print(f"\n✅ Готово! {len(all_companies)} компаний сохранено в {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
