"""
Цепочка LangChain из 4 этапов для генерации SQL-запроса по текстовому описанию.

Логика шагов:
1. Анализ задачи — разбор запроса пользователя (таблицы, поля, фильтры, группировка).
2. Подбор инструментов — выбор SQL-диалекта и гипотетической схемы таблиц.
3. Реализация — генерация безопасного SELECT-запроса с комментариями.
4. Проверка / ревью — аудит безопасности, синтаксиса и соответствия задаче.

LLM подключается через ProxyAPI (OpenAI-совместимый прокси).
"""

import os

from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_openai import ChatOpenAI

load_dotenv()

# ProxyAPI: ключ и base_url из .env (https://proxyapi.ru/docs/overview)
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_BASE_URL", "https://openai.api.proxyapi.ru/v1"),
)

# ============================================================
# ЭТАП 1: АНАЛИЗ ЗАДАЧИ
# ============================================================
analyze_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "Ты — аналитик данных. Разбери запрос пользователя на русском языке "
        "и выдели ключевые компоненты для SQL.",
    ),
    (
        "user",
        """Запрос пользователя:
{query}

Ответь в формате JSON (только JSON, без других слов):
{{
  "tables": ["список нужных таблиц"],
  "fields": ["поля, которые нужно выбрать"],
  "filters": ["условия фильтрации"],
  "group_by": ["поля для группировки", "или null"],
  "sort": ["поле и направление (ASC/DESC)", "или null"]
}}""",
    ),
])

analyzer = analyze_prompt | llm | StrOutputParser()

# ============================================================
# ЭТАП 2: ПОДБОР ИНСТРУМЕНТОВ (диалект + предположение схемы)
# ============================================================
tools_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "Ты — инженер данных. На основе анализа задачи определи диалект SQL "
        "и предложи гипотетическую структуру таблиц.",
    ),
    (
        "user",
        """Анализ задачи (JSON):
{analysis}

Выбери диалект SQL из: postgresql, sqlite, mysql.
Также предположи, какие колонки могут быть в таблицах.

Ответь в формате JSON:
{{
  "dialect": "postgresql",
  "assumed_schema": {{
    "таблица1": ["колонка1", "колонка2"],
    "таблица2": ["колонка1", "колонка2"]
  }}
}}""",
    ),
])

tool_selector = tools_prompt | llm | StrOutputParser()

# ============================================================
# ЭТАП 3: РЕАЛИЗАЦИЯ — ГЕНЕРАЦИЯ SQL
# ============================================================
sql_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "Ты — эксперт по SQL. Напиши валидный запрос, используя диалект и схему из предыдущего шага.",
    ),
    (
        "user",
        """Исходный запрос пользователя: {original_query}
Анализ: {analysis}
Диалект и схема: {tools}

Требования:
- Только SELECT (без INSERT/UPDATE/DELETE/DROP)
- Добавь комментарии к сложным частям
- Если есть фильтры — используй параметры (плейсхолдеры %s)

Ответь: только SQL-код в блоке ```sql ... ```""",
    ),
])

sql_generator = sql_prompt | llm | StrOutputParser()

# ============================================================
# ЭТАП 4: ПРОВЕРКА / РЕВЬЮ
# ============================================================
review_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "Ты — senior-разработчик. Проверь SQL-запрос на ошибки, уязвимости и соответствие задаче.",
    ),
    (
        "user",
        """Исходная задача: {original_query}
Сгенерированный SQL:
{sql}

Проверь по пунктам:
1. Нет ли опасных команд (DROP, DELETE, UPDATE, INSERT).
2. Синтаксически корректен ли запрос для указанного диалекта.
3. Соответствует ли запрос исходной задаче.
4. Есть ли потенциальные проблемы с производительностью (например, отсутствие WHERE).

Ответь в формате JSON:
{{
  "is_safe": true/false,
  "syntax_ok": true/false,
  "matches_task": true/false,
  "performance_notes": "строка с замечаниями или 'OK'",
  "corrected_sql": "исправленный SQL (если нужен) или null"
}}""",
    ),
])

reviewer = review_prompt | llm | StrOutputParser()

# ============================================================
# СБОРКА ЦЕПОЧКИ (LangChain RunnableSequence)
# ============================================================
chain = (
    RunnablePassthrough()
    | RunnablePassthrough.assign(
        analysis=lambda x: analyzer.invoke({"query": x["query"]}),
    )
    | RunnablePassthrough.assign(
        tools=lambda x: tool_selector.invoke({"analysis": x["analysis"]}),
    )
    | RunnablePassthrough.assign(
        sql=lambda x: sql_generator.invoke({
            "original_query": x["query"],
            "analysis": x["analysis"],
            "tools": x["tools"],
        }),
    )
    | RunnablePassthrough.assign(
        review=lambda x: reviewer.invoke({
            "original_query": x["query"],
            "sql": x["sql"],
        }),
    )
)

# ============================================================
# ЗАПУСК ЦЕПОЧКИ
# ============================================================
if __name__ == "__main__":
    user_query = (
        "Покажи список пользователей, которые зарегистрировались в 2025 году, "
        "и количество их заказов. Отсортируй по убыванию числа заказов."
    )

    print("Запуск цепочки LangChain через ProxyAPI...\n")
    result = chain.invoke({"query": user_query})

    print("=" * 70)
    print("РЕЗУЛЬТАТ ПО ЭТАПАМ:")
    print("=" * 70)

    print("\nЭТАП 1 (Анализ):")
    print(result["analysis"])

    print("\nЭТАП 2 (Инструменты):")
    print(result["tools"])

    print("\nЭТАП 3 (Сгенерированный SQL):")
    print(result["sql"])

    print("\nЭТАП 4 (Проверка):")
    print(result["review"])
