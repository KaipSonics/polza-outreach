# polza-outreach

Тестовое задание на позицию **Вайбкодер-аутричер** — Polza Agency.

Автоматизированный пайплайн для B2B холодного аутрича: генерация базы компаний → скрапинг сайтов → ИИ-персонализация → валидация.

---

## Стек

- **Python 3.10+**
- **DeepSeek V4 Flash Free** через OpenCode Zen API
- `requests`, `BeautifulSoup4`, `python-dotenv`

---


## Запуск

```bash
# Установить зависимости
pip install -r requirements.txt

# Скопировать шаблон и вставить свой OPENCODE_API_KEY
cp .env.example .env

# Задача 1 — сгенерировать базу компаний
python generate_base.py

# Задача 2 — персонализировать базу
python personalizer.py

# Задача 4 — проверить базу работодателя на ошибки
python validate_task4.py
