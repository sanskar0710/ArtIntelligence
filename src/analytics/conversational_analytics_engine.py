
import json
import time
import requests

from analytics.query_interpreter import interpret_question
from analytics.query_executor import execute_query


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"


# --------------------------------------------------
# FORMAT NUMERICAL VALUES
# --------------------------------------------------

def format_value(value):

    if value is None:
        return "N/A"

    if isinstance(value, bool):
        return str(value)

    if isinstance(value, int):
        return f"{value:,}"

    if isinstance(value, float):
        return f"{value:,.2f}"

    return str(value)


def format_currency(value):

    if value is None:
        return "N/A"

    return f"${float(value):,.2f}"


# --------------------------------------------------
# GENERATE DETERMINISTIC ANSWERS
# --------------------------------------------------

def generate_deterministic_answer(question, query, execution):

    """
    Generate answers directly from verified Python results.

    Avoids unnecessary Ollama requests for straightforward
    analytical queries.
    """

    if not execution.get("success"):
        return (
            execution.get(
                "message",
                "I could not execute this analytics query."
            ),
            "python"
        )

    results = execution.get("result")

    if results is None:
        return "No matching records were found."

    operation = query.get("operation")
    metric_column = query.get("metric_column")

    # --------------------------------------------------
    # ROW COUNT
    # --------------------------------------------------

    if operation == "count_rows":

        if not isinstance(results, dict):
            return None

        count = results.get("count")

        if count is None:
            return None

        return (
            f"The platform has a total of "
            f"**{format_value(count)}** registered records."
        )

    # --------------------------------------------------
    # SUM AND MEAN
    # --------------------------------------------------

    if operation in ("sum", "mean"):

        if not isinstance(results, dict):
            return None

        value = results.get("value")

        if value is None:
            return "No matching records were found."

        if metric_column is None:
            return None

        # Revenue metrics are displayed as currency.

        revenue_metrics = {
            "gross_revenue",
            "platform_revenue",
            "owner_earnings",
            "subscription_fees",
            "historical_platform_revenue",
            "forecast_platform_revenue"
        }

        is_currency = metric_column in revenue_metrics

        formatted_value = (
            format_currency(value)
            if is_currency
            else format_value(value)
        )

        # Total gross playback revenue.

        if operation == "sum" and metric_column == "gross_revenue":

            return (
                f"The total gross playback revenue is "
                f"**{formatted_value}**."
            )

        # Total platform revenue.

        if operation == "sum" and metric_column == "platform_revenue":

            return (
                f"The platform earned a total revenue of "
                f"**{formatted_value}** from playback activities."
            )

        # Total artwork owner earnings.

        if operation == "sum" and metric_column == "owner_earnings":

            return (
                f"Artwork owners earned a total of "
                f"**{formatted_value}**."
            )

        # Average gross revenue per playback.

        if operation == "mean" and metric_column == "gross_revenue":

            return (
                f"The average revenue per playback is "
                f"**{formatted_value}**. "
                f"This is the mean gross revenue across "
                f"all individual playback records."
            )

        # Generic sum.

        if operation == "sum":

            metric_label = metric_column.replace(
                "_", " "
            )

            return (
                f"The total {metric_label} is "
                f"**{formatted_value}**."
            )

        # Generic mean.

        if operation == "mean":

            metric_label = metric_column.replace(
                "_", " "
            )

            return (
                f"The average {metric_label} is "
                f"**{formatted_value}**."
            )

    # --------------------------------------------------
    # GROUP-BY RESULTS
    # --------------------------------------------------

    if operation == "group_by":

        if not isinstance(results, list) or not results:
            return "No matching records were found."

        group_columns = query.get(
            "group_by_columns",
            []
        )

        aggregation = query.get("aggregation")

        if not group_columns:
            return None

        metric_column = query.get("metric_column")

        if aggregation == "count":

            value_column = "count"
            metric_label = "Number of records"

        elif aggregation == "ratio":

            value_column = query.get(
                "result_column",
                "ratio"
            )

            metric_label = value_column.replace(
                "_", " "
            ).title()

        else:

            value_column = metric_column

            if not value_column:
                return None

            metric_label = (
                f"{aggregation.title()} of "
                f"{value_column.replace('_', ' ')}"
            )

        if not all(
            value_column in row for row in results
        ):
            return None

        group_label = ", ".join(
            column.replace("_", " ").title()
            for column in group_columns
        )

        lines = [
            f"Here are the results for "
            f"{question.lower().rstrip('?')}:",
            "",
            f"| {group_label} | {metric_label} |",
            "|---|---:|"
        ]

        for row in results:

            group_value = " / ".join(
                str(row.get(column, "N/A"))
                for column in group_columns
            )

            value = format_value(
                row.get(value_column)
            )

            lines.append(
                f"| {group_value} | {value} |"
            )

        return "\n".join(lines)

    return None


# --------------------------------------------------
# GENERATE AI NATURAL-LANGUAGE ANSWER
# --------------------------------------------------

def generate_answer(question, query, execution):

    if not execution.get("success"):
        return execution.get(
            "message",
            "I could not execute this analytics query."
        )

    # First try deterministic Python-based formatting.

    deterministic_answer = generate_deterministic_answer(
        question,
        query,
        execution
    )

    if deterministic_answer is not None:
        return deterministic_answer, "python"

    # Use Ollama only when a flexible explanation is required.

    system_prompt = """
You are the reporting assistant for ArtIntelligence.

Your task is to explain analytics results in clear,
professional, easy-to-understand language.

STRICT RULES:

1. Use ONLY the supplied execution results.
2. Never invent, estimate, or change numerical values.
3. Do not claim that a prediction is an actual outcome.
4. Clearly distinguish simulated platform data from real-world facts.
5. Explain percentages using the supplied values.
6. If the result is empty, say that no matching records were found.
7. Keep answers concise but informative.
8. Use readable bullet points or a small table when appropriate.
9. Never mention internal Python code or implementation details.

The execution results are authoritative.
"""

    user_prompt = f"""
USER QUESTION:
{question}

INTERPRETED QUERY:
{json.dumps(query, default=str)}

ACTUAL PYTHON EXECUTION RESULTS:
{json.dumps(execution, default=str)}

Write the answer to the user's question using only these results.
"""

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        "stream": False,
        "options": {
            "temperature": 0,
            "num_predict": 400
        }
    }

    try:

        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=180
        )

        response.raise_for_status()

        answer = response.json()["message"]["content"]

        return answer.strip(), "ollama"

    except (
        requests.exceptions.RequestException,
        KeyError,
        ValueError
    ) as error:

        return (
            "The calculation was successful, but the AI explanation "
            "service is unavailable. The structured execution results "
            "are available below.",
            "python_fallback"
        )

# --------------------------------------------------
# MAIN CONVERSATIONAL ANALYTICS ENGINE
# --------------------------------------------------

def ask_analytics(question):

    if not question or not question.strip():
        return {
            "success": False,
            "message": "Please enter an analytics question."
        }

    try:

        total_start = time.perf_counter()

        # 1. Interpret natural-language question.

        interpretation_start = time.perf_counter()

        query = interpret_question(question)

        interpretation_time = (
            time.perf_counter() - interpretation_start
        )

        # 2. Handle clarification requests.

        if query.get("needs_clarification"):

            return {
                "success": False,
                "needs_clarification": True,
                "message": query.get(
                    "clarification_question",
                    "Please clarify your question."
                ),
                "query": query,
                "performance": {
                    "interpretation_seconds": round(
                        interpretation_time, 3
                    ),
                    "total_seconds": round(
                        time.perf_counter() - total_start, 3
                    )
                }
            }

        # 3. Execute validated query.

        execution_start = time.perf_counter()

        execution = execute_query(query)

        execution_time = (
            time.perf_counter() - execution_start
        )

        # 4. Generate deterministic or AI answer.

        answer_start = time.perf_counter()

        deterministic_answer = generate_deterministic_answer(
            question,
            query,
            execution
        )

        if deterministic_answer is not None:

            answer = deterministic_answer
            answer_method = "python"

        else:

            answer, answer_method = generate_answer(
                question,
                query,
                execution
            )

            answer_method = "ollama"

        answer_time = (
            time.perf_counter() - answer_start
        )

        total_time = time.perf_counter() - total_start

        return {
            "success": execution.get("success", False),
            "question": question,
            "answer": answer,
            "query": query,
            "execution": execution,
            "performance": {
                "interpretation_seconds": round(
                    interpretation_time, 3
                ),
                "execution_seconds": round(
                    execution_time, 3
                ),
                "answer_generation_seconds": round(
                    answer_time, 3
                ),
                "total_seconds": round(
                    total_time, 3
                ),
                "answer_generation_method": answer_method
            }
        }

    except Exception as error:

        return {
            "success": False,
            "question": question,
            "message": str(error)
        }
