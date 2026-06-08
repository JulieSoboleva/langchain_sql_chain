# LangChain SQL Chain

Цепочка из 4 этапов на LangChain для генерации SQL-запроса по текстовому описанию на русском языке. LLM подключается через [ProxyAPI](https://proxyapi.ru/) — OpenAI-совместимый прокси без VPN.

## Логика цепочки

| Этап | Роль | Результат |
|------|------|-----------|
| 1. Анализ задачи | Аналитик данных | JSON: таблицы, поля, фильтры, группировка, сортировка |
| 2. Подбор инструментов | Инженер данных | SQL-диалект и гипотетическая схема таблиц |
| 3. Реализация | SQL-эксперт | Безопасный `SELECT` с комментариями и плейсхолдерами |
| 4. Проверка / ревью | Senior-разработчик | Аудит безопасности, синтаксиса и соответствия задаче |

## Требования

- Python 3.10+
- Ключ API на [proxyapi.ru](https://proxyapi.ru/)

## Установка

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Создайте файл `.env` в корне проекта:

```env
OPENAI_API_KEY=ваш-ключ-proxyapi
OPENAI_BASE_URL=https://openai.api.proxyapi.ru/v1
```

## Запуск

```powershell
python langchain_sql_chain.py
```

Скрипт выполнит демонстрационный запрос и выведет результат каждого этапа.

### Использование в коде

```python
from langchain_sql_chain import chain

result = chain.invoke({
    "query": "Покажи топ-10 товаров по выручке за последний месяц"
})

print(result["analysis"])
print(result["tools"])
print(result["sql"])
print(result["review"])
```

## Структура проекта

```
LangChains/
├── langchain_sql_chain.py   # цепочка и точка входа
├── requirements.txt
├── .env                     # ключи (не коммитить)
├── .gitignore
└── README.md
```

## Стек

- [LangChain](https://python.langchain.com/) — `RunnablePassthrough`, промпты, парсеры
- [langchain-openai](https://python.langchain.com/docs/integrations/chat/openai/) — `ChatOpenAI`
- [ProxyAPI](https://proxyapi.ru/docs/overview) — прокси к OpenAI API
