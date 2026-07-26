"""
validate_task4.py — Задача №4
Валидация и персонализация тестовой базы от работодателя.
Находит несоответствия email/сайт, дубли, некорпоративные адреса.
Результат: task4_report.txt + task4_ready.csv
"""

import os
import csv
import re
import json
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("OPENCODE_API_KEY")
INPUT_FILE = "test_base_task4.csv"
OUTPUT_FILE = "task4_ready.csv"
REPORT_FILE = "task4_report.txt"

FREEMAIL_DOMAINS = {"gmail.com", "yahoo.com", "hotmail.com", "126.com",
                    "163.com", "qq.com", "mail.ru", "yandex.ru", "bk.ru"}


def normalize_domain(raw: str) -> str:
    """Убирает www., http://, https:// и возвращает чистый домен."""
    raw = raw.lower().strip()
    raw = re.sub(r"^https?://", "", raw)
    raw = re.sub(r"^www\.", "", raw)
    return raw.split("/")[0]


def email_domain(email: str) -> str:
    """Извлекает домен из email."""
    return email.strip().lower().split("@")[-1] if "@" in email else ""


def fetch_site_text(site: str) -> str | None:
    """Скрапинг главной страницы."""
    url = f"https://{site}" if not site.startswith("http") else site
    try:
        resp = requests.get(url, timeout=8,
                            headers={"User-Agent": "Mozilla/5.0"}, allow_redirects=True)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        parts = []
        for sel in ["h1", "h2", "p"]:
            for el in soup.find_all(sel)[:4]:
                t = el.get_text(" ", strip=True)
                if len(t) > 20:
                    parts.append(t)
        text = " | ".join(parts)
        return text[:1200] if text else None
    except Exception:
        return None


def call_llm(prompt: str) -> str:
    """Запрос к DeepSeek через OpenCode Zen API."""
    if not API_KEY:
        return ""
    try:
        resp = requests.post(
            "https://opencode.ai/zen/v1/chat/completions",
            json={"model": "deepseek-v4-flash-free",
                  "messages": [{"role": "user", "content": prompt}],
                  "temperature": 0.4, "stream": True},
            headers={"Authorization": f"Bearer {API_KEY}",
                     "Accept": "text/event-stream"},
            stream=True, timeout=120,
        )
        resp.raise_for_status()
        buf = ""
        for line in resp.iter_lines(decode_unicode=True):
            if not line or line == "data: [DONE]":
                continue
            if line.startswith("data: "):
                try:
                    content = json.loads(line[6:]).get("choices", [{}])[0]\
                                  .get("delta", {}).get("content", "")
                    buf += content
                except json.JSONDecodeError:
                    pass
        return buf.strip()
    except Exception:
        return ""


def personalize(name: str, site: str, site_text: str) -> str:
    if not site_text:
        site_text = f"{name} — производитель оборудования."
    prompt = (f"На основе текста с сайта компании «{name}»:\n{site_text}\n\n"
              f"Напиши 1–2 предложения персонализации для холодного письма. "
              f"Конкретный факт о продукте или направлении. Без воды.")
    result = call_llm(prompt)
    return result or f"Компания «{name}» специализируется на поставке промышленного оборудования."


def main():
    with open(INPUT_FILE, newline="", encoding="utf-8-sig") as f:
        companies = list(csv.DictReader(f))

    errors = []
    seen_sites: dict[str, int] = {}  # site → first row number
    results = []

    print(f"\n{'='*55}")
    print("ВАЛИДАЦИЯ БАЗЫ — ЗАДАЧА №4")
    print(f"{'='*55}\n")

    for i, row in enumerate(companies, start=1):
        name    = row.get("name", "").strip()
        site    = normalize_domain(row.get("site", "").strip())
        email   = row.get("email", "").strip()
        edomain = email_domain(email)
        row_errors = []

        # ── 1. Несоответствие домена email и сайта ──────────────────────
        site_core  = site.replace("-", "").split(".")[0]
        email_core = edomain.replace("-", "").replace(".com", "").replace(".ru", "").replace(".cn", "").split(".")[0]
        if edomain and edomain not in FREEMAIL_DOMAINS and site_core not in email_core and email_core not in site_core:
            msg = f"⚠️  Домен email [{edomain}] не совпадает с сайтом [{site}]"
            row_errors.append(msg)

        # ── 2. Некорпоративный email ─────────────────────────────────────
        if edomain in FREEMAIL_DOMAINS:
            msg = f"❌ Некорпоративный email [{email}] — личный/бесплатный ящик"
            row_errors.append(msg)

        # ── 3. Дубликат сайта ────────────────────────────────────────────
        if site in seen_sites:
            msg = (f"❌ Дубликат сайта [{site}] — уже встречался в строке "
                   f"{seen_sites[site]} ({companies[seen_sites[site]-1]['name']})")
            row_errors.append(msg)
        else:
            seen_sites[site] = i

        if row_errors:
            errors.append((i, name, row_errors))
            for e in row_errors:
                print(f"Строка {i:02d} | {name:30s} | {e}")

        # ── Скрапинг + персонализация ────────────────────────────────────
        print(f"[{i:02d}/15] Обрабатываю: {name}...", flush=True)
        site_text = fetch_site_text(site)
        person    = personalize(name, site, site_text)
        results.append({**row, "site_normalized": site, "Персонализация": person})

    # ── Отчёт ────────────────────────────────────────────────────────────
    report_lines = [
        "ОТЧЁТ ВАЛИДАЦИИ — ЗАДАЧА №4",
        "=" * 55,
        f"Всего строк проверено: {len(companies)}",
        f"Строк с ошибками:      {len(errors)}",
        "",
        "НАЙДЕННЫЕ ПРОБЛЕМЫ:",
        "-" * 55,
    ]
    if errors:
        for row_num, name, row_errors in errors:
            report_lines.append(f"\nСтрока {row_num}: {name}")
            for e in row_errors:
                report_lines.append(f"  {e}")
    else:
        report_lines.append("Ошибок не найдено.")

    report_lines += [
        "",
        "-" * 55,
        "ВЫВОД:",
        "• Строки с несовпадением домена email/сайта требуют проверки.",
        "• Некорпоративные email (126.com) — скорее всего ошибка при сборе.",
        "• Дубли сайтов указывают на перепутанные строки в базе.",
    ]

    report = "\n".join(report_lines)
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(report)

    # ── Сохранение результата ────────────────────────────────────────────
    fieldnames = ["name", "site", "site_normalized", "email", "Персонализация"]
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)

    print(f"\n{'='*55}")
    print(report)
    print(f"\n✅ Готово: {OUTPUT_FILE} + {REPORT_FILE}")


if __name__ == "__main__":
    main()
