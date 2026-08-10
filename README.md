# B2B AI Outreach Pipeline (polza-outreach)

Автоматизированный пайплайн для холодного B2B-аутрича: генерация базы потенциальных клиентов, скрапинг данных, глубокая ИИ-персонализация сообщений и валидация контактов.

Проект демонстрирует применение LLM для автоматизации рутинных процессов лидогенерации и создания уникальных персонализированных цепочек писем.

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
