# polza-outreach

Тестовое задание на позицию **Вайбкодер-аутричер** — Polza Agency.

Автоматизированный пайплайн для B2B холодного аутрича: генерация базы компаний → скрапинг сайтов → ИИ-персонализация → валидация.

---

## Стек

- **Python 3.10+**
- **DeepSeek V4 Flash Free** через OpenCode Zen API
- `requests`, `BeautifulSoup4`, `python-dotenv`

---

## Файлы

| Файл | Описание |
|---|---|
| `generate_base.py` | Генерирует список из 50 российских B2B-компаний через LLM |
| `personalizer.py` | Парсит сайт каждой компании и пишет персонализацию через API |
| `validate_task4.py` | Проверяет базу на ошибки: несовпадение email/домен, дубли, личные ящики |
| `companies.csv` | Результат: 50 компаний с именами ЛПР и email |
| `ready_outreach_base.csv` | Результат: те же 50 компаний + поле «Персонализация» |
| `test_base_task4.csv` | Исходная база от работодателя (15 компаний) |
| `task4_report.txt` | Отчёт: найденные ошибки с пояснениями |
| `task4_ready.csv` | Та же база после валидации + персонализация |
| `task5_vibestack.txt` | Ответы на 6 вопросов про инструменты и подход к работе |
| `requirements.txt` | Зависимости |
| `.env.example` | Шаблон для API-ключей |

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
