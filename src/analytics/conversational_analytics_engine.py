
import json
import time
import requests
import streamlit as st

from analytics.query_interpreter import interpret_question
from analytics.query_executor import execute_query


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL_NAME = "openrouter/free"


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

    Avoids unnecessary OpenRouter requests for straightforward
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

        if metric_column == "recommendation_score":
            opening_line = (
                "Here is a category-wise breakdown "
                "of the recommendation scores:"
            )
        else:
            opening_line = (
                f"Here are the results for "
                f"{question.lower().rstrip('?')}:"
            )

        lines = [
            opening_line,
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

        numeric_rows = [
            row for row in results
            if isinstance(row.get(value_column), (int, float))
            and not isinstance(row.get(value_column), bool)
        ]

        if numeric_rows:

            highest_row = max(
                numeric_rows,
                key=lambda row: float(row[value_column])
            )

            highest_group = " / ".join(
                str(highest_row.get(column, "N/A"))
                for column in group_columns
            )

            highest_value = format_value(
                highest_row[value_column]
            )

            lines.extend([
                "",
                f"**Highest {metric_label.lower()}:** "
                f"{highest_group} ({highest_value})."
            ])

            if metric_column == "recommendation_score":
                lines.append(
                    "This identifies the highest average "
                    "recommendation score, not recommendation "
                    "accuracy or user satisfaction."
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

    # Identify questions that require an AI-generated explanation.

    question_lower = question.lower()

    explanatory_keywords = [
        "why",
        "explain",
        "insight",
        "recommend",
        "interpret",
        "what does this mean",
        "what can we learn"
    ]

    requires_explanation = any(
        keyword in question_lower
        for keyword in explanatory_keywords
    )

    # Use deterministic Python formatting for factual questions.

    if not requires_explanation:

        deterministic_answer = generate_deterministic_answer(
            question,
            query,
            execution
        )

        if deterministic_answer is not None:
            return deterministic_answer, "python"

    # Use OpenRouter for explanatory questions.


    system_prompt = """
You are the analytics assistant for ArtIntelligence.

Explain analytical results in concise, professional language.

STRICT RULES:

1. Use ONLY the supplied Python execution results.
2. Never invent or modify numerical values.
3. Never present predictions as actual outcomes.
4. Distinguish simulated platform data from real-world facts.
5. Answer the user's exact question.
6. Explain WHY only when the supplied data supports the explanation.
7. If causation cannot be established, explicitly say so.
8. Treat recommendation scores as internal algorithmic ranking scores, not actual user ratings, satisfaction, engagement, or recommendation accuracy. Never infer user interest or satisfaction from these scores alone.
9. Do not repeat the entire dataset.
10. Use at most 3 key observations.
11. Use a small table only when it improves clarity.
12. Keep the complete answer under 120 words.
13. Never mention internal Python code or implementation details.

The execution results are authoritative.
Always finish your answer with a complete sentence.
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


    api_key = st.secrets.get("OPENROUTER_API_KEY")

    if not api_key:
        return (
            "The calculation was successful, but the OpenRouter API key "
            "is not configured. The structured execution results "
            "are available below.",
            "python_fallback"
        )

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
        "temperature": 0,
        "max_tokens": 1200
    }

    try:

        response = requests.post(
            OPENROUTER_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://artintelligence-skre3e9tb7uycwtgyfaam5.streamlit.app",
                "X-Title": "ArtIntelligence",
            },
            json=payload,
            timeout=180
        )

        response.raise_for_status()

        response_data = response.json()
        choices = response_data.get("choices", [])

        if not choices:
            raise ValueError("OpenRouter returned no response choices.")

        message = choices[0].get("message", {})
        content = message.get("content")
        finish_reason = choices[0].get("finish_reason")

        print("ANSWER FINISH REASON:", finish_reason)
        print(
            "ANSWER RESPONSE LENGTH:",
            len(content) if isinstance(content, str) else 0
        )
        if finish_reason == "length":
            raise ValueError(
                "OpenRouter answer was truncated because it reached "
                "the token limit."
            )

        if not content or not isinstance(content, str):
            raise ValueError("OpenRouter returned empty answer content.")

        return content.strip(), "openrouter"

    except (
        requests.exceptions.RequestException,
        KeyError,
        ValueError,
        TypeError
    ) as error:

        print(
            "OPENROUTER ANSWER ERROR:",
            type(error).__name__,
            str(error)
        )

        if isinstance(error, requests.exceptions.HTTPError):
            print(
                "HTTP STATUS:",
                error.response.status_code
                if error.response is not None
                else "Unknown"
            )

        deterministic_answer = generate_deterministic_answer(
            question,
            query,
            execution
        )

        if deterministic_answer is not None:
            return deterministic_answer, "python_fallback"

        return (
            "The calculation was successful, but an explanation "
            "could not be generated. The structured execution "
            "results are available below.",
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

        answer, answer_method = generate_answer(
            question,
            query,
            execution
        )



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
