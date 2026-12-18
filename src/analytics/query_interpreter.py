
import json
import re
import requests
import streamlit as st

from analytics.dataset_registry import get_dataset_catalog


# --------------------------------------------------
# OPENROUTER CONFIGURATION
# --------------------------------------------------

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL_NAME = "openrouter/free"


# --------------------------------------------------
# ALLOWED ANALYTICAL OPERATIONS
# --------------------------------------------------

ALLOWED_OPERATIONS = {
    "count_rows",
    "count_distinct",
    "sum",
    "mean",
    "median",
    "min",
    "max",
    "group_by",
    "top_n",
    "distribution",
    "trend",
    "describe",
}

ALLOWED_FILTER_OPERATORS = {
    "equals",
    "not_equals",
    "greater_than",
    "greater_equal",
    "less_than",
    "less_equal",
    "contains",
    "in",
}

ALLOWED_AGGREGATIONS = {
    "count",
    "sum",
    "mean",
    "median",
    "min",
    "max",
    "nunique",
    "ratio",
}

NUMERIC_AGGREGATIONS = {
    "sum",
    "mean",
    "median",
    "min",
    "max",
}


# --------------------------------------------------
# JSON RESPONSE STRUCTURE
# --------------------------------------------------

def empty_query():

    return {
        "dataset_id": None,
        "operation": None,
        "metric_column": None,
        "aggregation": "count",
        "group_by_columns": [],
        "filters": [],
        "order_by": None,
        "ascending": False,
        "limit": 10,
        "needs_clarification": False,
        "clarification_question": None,
        "reasoning": "",
    }


# --------------------------------------------------
# LOAD DATASET CATALOGUE
# --------------------------------------------------

def get_catalogue_text():

    catalog = get_dataset_catalog()

    return json.dumps(
        catalog,
        ensure_ascii=False,
        indent=2
    )


# --------------------------------------------------
# DATASET LOOKUP HELPERS
# --------------------------------------------------

def find_dataset(catalog, required_columns, preferred_name=None):

    candidates = []

    for dataset in catalog:

        columns = set(dataset.get("columns", []))

        if not set(required_columns).issubset(columns):
            continue

        name = dataset.get("name", "").lower()
        dataset_id = dataset.get("dataset_id", "").lower()

        score = 0

        if preferred_name:

            if preferred_name.lower() in name:
                score += 10

            if preferred_name.lower() in dataset_id:
                score += 10

        candidates.append((score, dataset))

    if not candidates:
        return None

    candidates.sort(
        key=lambda item: item[0],
        reverse=True
    )

    return candidates[0][1]


# --------------------------------------------------
# NORMALIZE AI QUERY ALIASES
# --------------------------------------------------

def normalize_query_aliases(query):

    if not isinstance(query, dict):
        return query

    operation = query.get("operation")

    if isinstance(operation, str):
        operation = operation.strip().lower()

    if operation == "count":

        query["operation"] = "count_rows"
        query["metric_column"] = None
        query["aggregation"] = "count"

    return query


# --------------------------------------------------
# REVENUE INTENT CORRECTIONS
# --------------------------------------------------

def apply_revenue_intent_corrections(question, query, catalog):

    normalized = question.lower().strip()

    # --------------------------------------------------
    # AVERAGE REVENUE PER PLAYBACK
    # --------------------------------------------------

    average_patterns = [
        r"\baverage\s+(?:gross\s+)?revenue\s+per\s+playback\b",
        r"\baverage\s+playback\s+revenue\b",
        r"\baverage\s+revenue\s+(?:generated\s+)?(?:by|for)\s+(?:each\s+)?playback\b",
        r"\bmean\s+(?:gross\s+)?revenue\s+per\s+playback\b",
        r"\baverage\s+earnings\s+per\s+playback\b",
    ]

    is_average_revenue = any(
        re.search(pattern, normalized)
        for pattern in average_patterns
    )

    if is_average_revenue:

        dataset = find_dataset(
            catalog,
            required_columns=[
                "playback_id",
                "gross_revenue",
            ],
            preferred_name="playback_revenue"
        )

        if dataset:

            query.update({
                "dataset_id": dataset["dataset_id"],
                "operation": "mean",
                "metric_column": "gross_revenue",
                "aggregation": "mean",
                "group_by_columns": [],
                "filters": [],
                "order_by": None,
                "ascending": False,
                "limit": 10,
                "needs_clarification": False,
                "clarification_question": None,
                "reasoning": (
                    "Calculate average gross playback revenue "
                    "by taking the mean of gross_revenue across "
                    "individual playback records."
                ),
            })

            return query

    # --------------------------------------------------
    # TOTAL PLATFORM REVENUE
    # --------------------------------------------------

    platform_patterns = [
        r"\btotal\s+platform\s+revenue\b",
        r"\bplatform\s+revenue\b",
        r"\bhow much\s+(?:revenue\s+)?did\s+the\s+platform\s+earn\b",
        r"\bhow much\s+did\s+the\s+platform\s+make\b",
        r"\bplatform(?:'s)?\s+(?:total\s+)?earnings\b",
        r"\bplatform\s+share\b",
    ]

    is_platform_revenue = any(
        re.search(pattern, normalized)
        for pattern in platform_patterns
    )

    if is_platform_revenue:

        dataset = find_dataset(
            catalog,
            required_columns=[
                "playback_id",
                "platform_revenue",
            ],
            preferred_name="playback_revenue"
        )

        if dataset:

            query.update({
                "dataset_id": dataset["dataset_id"],
                "operation": "sum",
                "metric_column": "platform_revenue",
                "aggregation": "sum",
                "group_by_columns": [],
                "filters": [],
                "order_by": None,
                "ascending": False,
                "limit": 10,
                "needs_clarification": False,
                "clarification_question": None,
                "reasoning": (
                    "Calculate total platform playback revenue "
                    "by summing platform_revenue."
                ),
            })

            return query

    # --------------------------------------------------
    # TOTAL OWNER EARNINGS
    # --------------------------------------------------

    owner_patterns = [
    r"\btotal\s+owner\s+earnings\b",
    r"\bowner\s+earnings\b",
    r"\bhow much\s+(?:money\s+)?did\s+(?:the\s+)?owners?\s+earn\b",
    r"\bhow much\s+(?:money\s+)?did\s+(?:the\s+)?artwork\s+owners?\s+earn\b",
    r"\bhow much\s+(?:money\s+)?went\s+to\s+(?:the\s+)?owners?\b",
    r"\btotal\s+earnings\s+of\s+(?:the\s+)?owners?\b",
    r"\bartwork\s+owner\s+earnings\b",
]

    is_owner_revenue = any(
        re.search(pattern, normalized)
        for pattern in owner_patterns
    )

    if is_owner_revenue:

        dataset = find_dataset(
            catalog,
            required_columns=[
                "playback_id",
                "owner_earnings",
            ],
            preferred_name="playback_revenue"
        )

        if dataset:

            query.update({
                "dataset_id": dataset["dataset_id"],
                "operation": "sum",
                "metric_column": "owner_earnings",
                "aggregation": "sum",
                "group_by_columns": [],
                "filters": [],
                "order_by": None,
                "ascending": False,
                "limit": 10,
                "needs_clarification": False,
                "clarification_question": None,
                "reasoning": (
                    "Calculate total artwork owner earnings "
                    "by summing owner_earnings."
                ),
            })

            return query

    # --------------------------------------------------
    # TOTAL GROSS PLAYBACK REVENUE
    # --------------------------------------------------

    gross_patterns = [
        r"\btotal\s+gross\s+revenue\b",
        r"\bgross\s+playback\s+revenue\b",
        r"\btotal\s+gross\s+playback\s+revenue\b",
        r"\bhow much\s+(?:gross\s+)?revenue\s+(?:was\s+)?generated\b",
        r"\btotal\s+playback\s+revenue\b",
        r"\btotal\s+revenue\s+generated\s+from\s+playbacks?\b",
        r"\btotal\s+revenue\b",
    ]

    is_gross_revenue = any(
        re.search(pattern, normalized)
        for pattern in gross_patterns
    )

    if is_gross_revenue:

        dataset = find_dataset(
            catalog,
            required_columns=[
                "playback_id",
                "gross_revenue",
            ],
            preferred_name="playback_revenue"
        )

        if dataset:

            query.update({
                "dataset_id": dataset["dataset_id"],
                "operation": "sum",
                "metric_column": "gross_revenue",
                "aggregation": "sum",
                "group_by_columns": [],
                "filters": [],
                "order_by": None,
                "ascending": False,
                "limit": 10,
                "needs_clarification": False,
                "clarification_question": None,
                "reasoning": (
                    "Calculate total gross playback revenue "
                    "by summing gross_revenue."
                ),
            })

            return query

    return query


# --------------------------------------------------
# KNOWN INTENT CORRECTIONS
# --------------------------------------------------

def apply_known_intent_corrections(question, query, catalog):

    normalized = question.lower().strip()

    # --------------------------------------------------
    # REVENUE QUESTIONS
    # --------------------------------------------------

    revenue_query = apply_revenue_intent_corrections(
        question,
        query,
        catalog
    )

    if revenue_query.get("dataset_id"):
        return revenue_query

    # --------------------------------------------------
    # TOTAL REGISTERED SUBSCRIBERS
    # --------------------------------------------------

    subscriber_count_patterns = [
        r"\bhow many subscribers\b",
        r"\bnumber of subscribers\b",
        r"\btotal subscribers\b",
        r"\btotal number of subscribers\b",
        r"\bregistered subscribers\b",
        r"\bsubscriber count\b",
        r"\bcount of subscribers\b",
        r"\bhow many registered users\b",
        r"\btotal registered users\b",
    ]

    is_subscriber_count_question = any(
        re.search(pattern, normalized)
        for pattern in subscriber_count_patterns
    )

    # Avoid interpreting qualified subscriber questions as
    # a request for the total registered subscriber count.
    subscriber_qualifiers = [
        "active",
        "inactive",
        "cancelled",
        "canceled",
        "high risk",
        "low risk",
        "medium risk",
        "churn",
        "country",
        "state",
        "city",
        "category",
        "engaged",
        "engagement",
        "premium",
        "basic",
    ]

    if any(word in normalized for word in subscriber_qualifiers):
        is_subscriber_count_question = False

    if is_subscriber_count_question:

        dataset = find_dataset(
            catalog,
            required_columns=["subscriber_id"],
            preferred_name="subscribers"
        )

        if dataset:

            query.update({
                "dataset_id": dataset["dataset_id"],
                "operation": "count_rows",
                "metric_column": None,
                "aggregation": "count",
                "group_by_columns": [],
                "filters": [],
                "order_by": None,
                "ascending": False,
                "limit": 10,
                "needs_clarification": False,
                "clarification_question": None,
                "reasoning": (
                    "Count the records in the registered subscribers "
                    "dataset to determine the total number of subscribers."
                ),
            })

            return query

    # --------------------------------------------------
    # CATEGORY PREFERENCE QUESTIONS
    # --------------------------------------------------

    preference_patterns = [
    r"most preferred categor",
    r"most popular categor.*prefer",
    r"which categor.*prefer",
    r"preferred categor",
    r"category preference",
    r"category preferences",
    r"subscriber.*prefer.*categor",
    r"categor.*subscriber.*prefer",
    r"highest subscriber preference",
    r"highest.*preference.*categor",
    r"why.*categor.*highest.*prefer",
    r"why.*highest.*subscriber.*prefer",
    r"explain.*categor.*prefer",
    r"subscriber preference.*categor",
]

    is_preference_question = any(
        re.search(pattern, normalized)
        for pattern in preference_patterns
    )

    if is_preference_question:

        dataset = find_dataset(
            catalog,
            required_columns=[
                "platform_category",
                "preference_score",
            ],
            preferred_name="subscriber_category_preferences"
        )

        if dataset:

            query.update({
                "dataset_id": dataset["dataset_id"],
                "operation": "group_by",
                "metric_column": "preference_score",
                "aggregation": "mean",
                "group_by_columns": ["platform_category"],
                "filters": [],
                "order_by": "preference_score",
                "ascending": False,
                "needs_clarification": False,
                "clarification_question": None,
                "reasoning": (
                    "Compare categories using their average "
                    "subscriber preference score."
                ),
            })

            return query

    # --------------------------------------------------
    # AVERAGE WATCH TIME ACROSS CATEGORIES
    # --------------------------------------------------

    watch_time_patterns = [
        r"average.*watch.*time.*categor",
        r"average.*watch.*minutes.*categor",
        r"watch.*time.*categor",
        r"categor.*average.*watch",
        r"categor.*watch.*time",
        r"how long.*watch.*categor",
    ]

    is_watch_time_question = any(
        re.search(pattern, normalized)
        for pattern in watch_time_patterns
    )

    if is_watch_time_question:

        dataset = find_dataset(
            catalog,
            required_columns=[
                "platform_category",
                "total_watch_minutes",
                "total_playbacks",
            ],
            preferred_name="category_discovery_analysis"
        )

        if dataset:

            query.update({
                "dataset_id": dataset["dataset_id"],
                "operation": "group_by",
                "metric_column": None,
                "aggregation": "ratio",
                "numerator_column": "total_watch_minutes",
                "denominator_column": "total_playbacks",
                "result_column": "average_watch_minutes",
                "group_by_columns": ["platform_category"],
                "filters": [],
                "order_by": "average_watch_minutes",
                "ascending": False,
                "needs_clarification": False,
                "clarification_question": None,
                "reasoning": (
                    "Calculate average watch minutes per playback "
                    "for each category using total watch minutes "
                    "divided by total playbacks."
                ),
            })

            return query

    # --------------------------------------------------
    # ARTWORK RECOMMENDATION PERFORMANCE
    # --------------------------------------------------

    recommendation_patterns = [
        r"recommendation system",
        r"artwork recommendations?",
        r"personalized recommendations?",
        r"recommendation performance",
        r"recommendation scores?",
    ]

    is_recommendation_question = any(
        re.search(pattern, normalized)
        for pattern in recommendation_patterns
    )

    if is_recommendation_question:

        dataset = find_dataset(
            catalog,
            required_columns=[
                "platform_category",
                "recommendation_score",
            ],
            preferred_name="personalized_recommendations"
        )

        if dataset:

            query.update({
                "dataset_id": dataset["dataset_id"],
                "operation": "group_by",
                "metric_column": "recommendation_score",
                "aggregation": "mean",
                "group_by_columns": ["platform_category"],
                "filters": [],
                "order_by": "recommendation_score",
                "ascending": False,
                "limit": 10,
                "needs_clarification": False,
                "clarification_question": None,
                "reasoning": (
                    "Compare average recommendation scores "
                    "across artwork categories to identify "
                    "which categories receive the highest "
                    "recommendation scores."
                ),
            })

            return query

    return query





# --------------------------------------------------
# DETERMINISTIC FAST-PATH QUERY BUILDER
# --------------------------------------------------

def build_fast_path_query(question, catalog=None):

    if catalog is None:
        catalog = get_dataset_catalog()

    query = empty_query()

    corrected_query = apply_known_intent_corrections(
        question,
        query,
        catalog
    )

    if corrected_query.get("dataset_id"):

        print("\nFAST-PATH INTENT DETECTED:")
        print(corrected_query["reasoning"])

        return validate_query(corrected_query)

    return None


# --------------------------------------------------
# BUILD SYSTEM PROMPT
# --------------------------------------------------

def build_system_prompt():

    catalogue = get_catalogue_text()

    return f"""
You are the natural-language query interpretation engine
for ArtIntelligence, an analytics platform.

Translate the user's question into ONE valid JSON query
that Python can execute against the available datasets.

You do not calculate results.
You do not invent data.
You do not write Python or SQL.
You do not execute commands.

IMPORTANT OUTPUT RULES:

1. Return exactly one JSON object.
2. Never return explanations outside JSON.
3. Never invent an operation.
4. The operation MUST be selected from the allowed list.
5. Never return "available_operations" as an operation.
6. Never return dataset names instead of exact dataset IDs.

DATASET SELECTION:

1. Select the dataset that most directly answers the question.
2. Use only exact dataset IDs from the catalogue.
3. Use only columns that exist in the selected dataset.
4. Read dataset descriptions and column metadata.
5. Prefer dedicated analytical reports over raw datasets.
6. Do not select a dataset merely because its name sounds relevant.
7. Do not combine datasets.

IMPORTANT DISTINCTION:

A category's popularity, playback count, and subscriber
preference are DIFFERENT analytical measurements.

For example:

Question: Which categories are most preferred?

Correct approach:
- Dataset: subscriber_category_preferences
- Group column: platform_category
- Metric: preference_score
- Aggregation: mean
- Operation: group_by
- Sort: preference_score descending

REVENUE INTERPRETATION:

Use reports.revenue.playback_revenue for playback revenue.

- Total gross playback revenue:
  sum of gross_revenue.

- Total platform playback revenue:
  sum of platform_revenue.

- Total artwork owner earnings:
  sum of owner_earnings.

- Average gross revenue per playback:
  mean of gross_revenue.

Do not confuse gross revenue with platform revenue
or owner earnings.

Do not use subscription_fees to answer playback revenue questions.

For subscription revenue questions, select the appropriate
subscription revenue dataset instead.

METRIC INTERPRETATION:

- Total registered subscribers:
  Count rows in data.hybrid.subscribers.

- Most preferred categories:
  Average preference_score grouped by platform_category.

- Categories with the most playbacks:
  Sum the actual playback metric grouped by category.

- Average watch time:
  Mean of the appropriate numerical watch-time column,
  or ratio of total watch minutes to total playbacks
  when those aggregate columns are available.

- Total revenue:
  Sum the appropriate revenue column.

- Number of unique subscribers:
  count_distinct on subscriber_id.

- Percentage distribution:
  Use distribution with the appropriate categorical column.

AVAILABLE OPERATIONS:

count_rows:
Count records.

count_distinct:
Count unique values in metric_column.

sum:
Sum a numerical metric.

mean:
Calculate the average of a numerical metric.

median:
Calculate the median of a numerical metric.

min:
Find the minimum of a numerical metric.

max:
Find the maximum of a numerical metric.

group_by:
Group records using group_by_columns.
The aggregation field determines the calculation.

top_n:
Return the highest-ranking or lowest-ranking records.

distribution:
Calculate group counts and percentages.
Requires group_by_columns.

trend:
Aggregate a numerical metric across grouping columns.

describe:
Provide descriptive statistics.

GROUPED AGGREGATIONS:

For group_by, choose one aggregation:

count:
Count records in each group.
metric_column must be null.

sum:
Sum metric_column in each group.

mean:
Calculate the average of metric_column.

median:
Calculate the median of metric_column.

min:
Calculate the minimum of metric_column.

max:
Calculate the maximum of metric_column.

nunique:
Count unique values of metric_column.

ratio:
Calculate the sum of numerator_column divided by
the sum of denominator_column for each group.

For ratio, include:
- numerator_column
- denominator_column
- result_column

Set metric_column to null for ratio.

For numerical aggregations, metric_column must be numerical.

For nunique, metric_column may be categorical or numerical.

FILTERS:

Use filters only when the user specifies a condition.

Each filter must contain:

{{
    "column": "exact_column_name",
    "operator": "equals",
    "value": "actual_non_null_value"
}}

Supported operators:

equals, not_equals, greater_than, greater_equal,
less_than, less_equal, contains, in.

Never create a filter with a null value.

SORTING:

order_by must be either null or one exact column name.

Never return order_by as a list or dictionary.

ascending must be true for ascending order
and false for descending order.

For grouped numerical aggregations, sort by the
aggregated metric when ranking groups.

For grouped count aggregation, use null for order_by.

LIMIT:

Use 10 by default.

Use the user-requested number when specified.

Maximum permitted limit is 100.

PREDICTIONS AND DATA QUALITY:

- Do not interpret predictions as actual outcomes.
- Do not treat simulated activity as real-world facts.
- Do not invent calculated fields.
- Do not assume that a score is a percentage.
- Do not claim historical churn from predictive risk scores.
- Select only metrics actually available in the catalogue.

CLARIFICATION:

If the question cannot be answered using available
datasets and columns, set needs_clarification to true.

If the meaning is genuinely ambiguous,
ask one concise clarification question.

AVAILABLE DATASET CATALOGUE:

{catalogue}

RETURN EXACTLY THIS JSON STRUCTURE:

{{
    "dataset_id": "exact_dataset_id",
    "operation": "one_allowed_operation",
    "metric_column": null,
    "aggregation": "count",
    "group_by_columns": [],
    "filters": [],
    "order_by": null,
    "ascending": false,
    "limit": 10,
    "needs_clarification": false,
    "clarification_question": null,
    "reasoning": "Brief explanation"
}}

For ratio queries, also include numerator_column,
denominator_column, and result_column.

Do not include Markdown or additional text.
"""


# --------------------------------------------------
# VALIDATE INTERPRETED QUERY
# --------------------------------------------------

def validate_query(query):

    if not isinstance(query, dict):
        raise ValueError("AI response is not a JSON object.")

    required_fields = empty_query()

    for field in required_fields:

        if field not in query:
            raise ValueError(
                f"Missing required query field: {field}"
            )

    if not isinstance(query["needs_clarification"], bool):
        raise ValueError(
            "needs_clarification must be a boolean."
        )

    if query["needs_clarification"]:

        if not query.get("clarification_question"):
            raise ValueError(
                "Clarification question is missing."
            )

        return query

    # --------------------------------------------------
    # DATASET VALIDATION
    # --------------------------------------------------

    catalog = get_dataset_catalog()

    datasets = {
        item["dataset_id"]: item
        for item in catalog
    }

    dataset_id = query["dataset_id"]

    if not isinstance(dataset_id, str) or dataset_id not in datasets:
        raise ValueError(
            f"Unknown dataset ID: {dataset_id}"
        )

    dataset = datasets[dataset_id]

    available_columns = dataset["columns"]

    column_details = dataset.get(
        "column_details",
        {}
    )

    # --------------------------------------------------
    # OPERATION VALIDATION
    # --------------------------------------------------

    operation = query["operation"]

    if operation not in ALLOWED_OPERATIONS:
        raise ValueError(
            f"AI selected an unsupported operation: {operation}"
        )

    # --------------------------------------------------
    # METRIC VALIDATION
    # --------------------------------------------------

    metric_column = query["metric_column"]

    if (
        metric_column is not None
        and (
            not isinstance(metric_column, str)
            or metric_column not in available_columns
        )
    ):
        raise ValueError(
            f"Invalid metric column: {metric_column}"
        )

    # --------------------------------------------------
    # GROUPING VALIDATION
    # --------------------------------------------------

    group_columns = query["group_by_columns"]

    if not isinstance(group_columns, list):
        raise ValueError(
            "Group-by columns must be a list."
        )

    if not all(isinstance(column, str) for column in group_columns):
        raise ValueError(
            "Every grouping column must be a string."
        )

    if len(group_columns) != len(set(group_columns)):
        raise ValueError(
            "Duplicate grouping columns are not allowed."
        )

    for column in group_columns:

        if column not in available_columns:
            raise ValueError(
                f"Invalid grouping column: {column}"
            )

    # --------------------------------------------------
    # FILTER VALIDATION
    # --------------------------------------------------

    filters = query["filters"]

    if not isinstance(filters, list):
        raise ValueError(
            "Filters must be a list."
        )

    for item in filters:

        if not isinstance(item, dict):
            raise ValueError(
                "Invalid filter structure."
            )

        column = item.get("column")
        operator = item.get("operator")

        if column not in available_columns:
            raise ValueError(
                f"Invalid filter column: {column}"
            )

        if operator not in ALLOWED_FILTER_OPERATORS:
            raise ValueError(
                f"Invalid filter operator: {operator}"
            )

        if "value" not in item or item["value"] is None:
            raise ValueError(
                "Filter value is missing or null."
            )

        if operator == "in" and not isinstance(item["value"], list):
            raise ValueError(
                "The 'in' operator requires a list."
            )

    # --------------------------------------------------
    # NUMERICAL COLUMN HELPER
    # --------------------------------------------------

    def is_numeric_column(column):

        if column not in column_details:
            return False

        dtype = column_details[column].get(
            "dtype",
            ""
        )

        return any(
            numeric_type in dtype.lower()
            for numeric_type in [
                "int",
                "float",
                "double",
                "decimal"
            ]
        )

    # --------------------------------------------------
    # AGGREGATION VALIDATION
    # --------------------------------------------------

    aggregation = query["aggregation"]

    if aggregation not in ALLOWED_AGGREGATIONS:
        raise ValueError(
            f"Unsupported aggregation: {aggregation}"
        )

    # --------------------------------------------------
    # SORTING VALIDATION
    # --------------------------------------------------

    order_by = query["order_by"]

    if order_by is not None:

        if not isinstance(order_by, str):
            raise ValueError(
                "order_by must be a column-name string or null."
            )

        is_ratio_result_column = (
            operation == "group_by"
            and aggregation == "ratio"
            and order_by == query.get("result_column")
        )

        if (
            order_by not in available_columns
            and not is_ratio_result_column
        ):
            raise ValueError(
                f"Invalid sorting column: {order_by}"
            )

    # --------------------------------------------------
    # OPERATION-SPECIFIC VALIDATION
    # --------------------------------------------------

    if operation == "count_rows":

        if metric_column is not None:
            raise ValueError(
                "count_rows requires metric_column to be null."
            )

    elif operation == "count_distinct":

        if not metric_column:
            raise ValueError(
                "count_distinct requires metric_column."
            )

    elif operation in NUMERIC_AGGREGATIONS:

        if not metric_column:
            raise ValueError(
                f"{operation} requires metric_column."
            )

        if not is_numeric_column(metric_column):
            raise ValueError(
                f"Metric column {metric_column} must be numerical."
            )

    elif operation == "group_by":

        if not group_columns:
            raise ValueError(
                "group_by requires group_by_columns."
            )

        if aggregation == "count":

            if metric_column is not None:
                raise ValueError(
                    "count aggregation requires metric_column to be null."
                )

        elif aggregation in NUMERIC_AGGREGATIONS:

            if not metric_column:
                raise ValueError(
                    f"{aggregation} requires metric_column."
                )

            if not is_numeric_column(metric_column):
                raise ValueError(
                    f"Metric column {metric_column} must be numerical."
                )

        elif aggregation == "nunique":

            if not metric_column:
                raise ValueError(
                    "nunique requires metric_column."
                )

        elif aggregation == "ratio":

            numerator_column = query.get("numerator_column")
            denominator_column = query.get("denominator_column")
            result_column = query.get("result_column")

            if not numerator_column or not denominator_column:
                raise ValueError(
                    "ratio requires numerator_column and denominator_column."
                )

            if not result_column or not isinstance(result_column, str):
                raise ValueError(
                    "ratio requires a valid result_column."
                )

            if numerator_column not in available_columns:
                raise ValueError(
                    f"Invalid numerator column: {numerator_column}"
                )

            if denominator_column not in available_columns:
                raise ValueError(
                    f"Invalid denominator column: {denominator_column}"
                )

            if not is_numeric_column(numerator_column):
                raise ValueError(
                    "Ratio numerator must be numerical."
                )

            if not is_numeric_column(denominator_column):
                raise ValueError(
                    "Ratio denominator must be numerical."
                )

            if metric_column is not None:
                raise ValueError(
                    "ratio aggregation requires metric_column to be null."
                )

    elif operation == "distribution":

        if not group_columns:
            raise ValueError(
                "distribution requires group_by_columns."
            )

    elif operation == "top_n":

        if not order_by and not metric_column:
            raise ValueError(
                "top_n requires order_by or metric_column."
            )

    elif operation == "trend":

        if not group_columns or not metric_column:
            raise ValueError(
                "trend requires grouping columns and metric_column."
            )

        if not is_numeric_column(metric_column):
            raise ValueError(
                "Trend metric must be numerical."
            )

    # --------------------------------------------------
    # LIMIT VALIDATION
    # --------------------------------------------------

    try:
        limit = int(query["limit"])
    except (TypeError, ValueError):
        raise ValueError(
            "Invalid result limit."
        )

    if not 1 <= limit <= 100:
        raise ValueError(
            "Result limit must be between 1 and 100."
        )

    query["limit"] = limit

    # --------------------------------------------------
    # SORT DIRECTION VALIDATION
    # --------------------------------------------------

    if not isinstance(query["ascending"], bool):
        raise ValueError(
            "ascending must be a boolean."
        )

    return query


# --------------------------------------------------
# INTERPRET NATURAL LANGUAGE
# --------------------------------------------------

def interpret_question(question):

    if not isinstance(question, str) or not question.strip():
        raise ValueError(
            "Please enter a valid question."
        )

    question = question.strip()

    catalog = get_dataset_catalog()

    # --------------------------------------------------
    # STEP 1: TRY DETERMINISTIC FAST PATH
    # --------------------------------------------------

    fast_query = build_fast_path_query(
        question,
        catalog
    )

    if fast_query is not None:

        print("\nINTERPRETATION METHOD: FAST PATH")

        print("\nVALIDATED QUERY:")
        print(json.dumps(fast_query, indent=2))

        return fast_query

    # --------------------------------------------------
    # STEP 2: FALL BACK TO OPENROUTER
    # --------------------------------------------------

    print("\nINTERPRETATION METHOD: OPENROUTER")

    system_prompt = build_system_prompt()

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": question,
            },
        ],
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0,
            "num_predict": 512,
        },
    }

    try:

        api_key = st.secrets.get("OPENROUTER_API_KEY")

        if not api_key:
            raise RuntimeError(
                "OPENROUTER_API_KEY is missing from Streamlit Secrets."
            )

        payload = {
            "model": MODEL_NAME,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": question,
                },
            ],
            "temperature": 0,
            "max_tokens": 4096,
            "response_format": {
                "type": "json_object"
            },
        }

        response = requests.post(
            OPENROUTER_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://artintelligence-skre3e9tb7uycwtgyfaam5.streamlit.app",
                "X-Title": "ArtIntelligence",
            },
            json=payload,
            timeout=180,
        )

        response.raise_for_status()

        response_data = response.json()

        choices = response_data.get("choices", [])

        if not choices:
            raise RuntimeError(
                "OpenRouter returned no response choices."
            )

        message = choices[0].get("message", {})
        content = message.get("content")
        finish_reason = choices[0].get("finish_reason")

        print("OPENROUTER FINISH REASON:", finish_reason)
        print(
            "OPENROUTER RESPONSE LENGTH:",
            len(content) if isinstance(content, str) else 0
        )

        if not content:
            raise RuntimeError(
                "OpenRouter returned an empty response."
            )

        if finish_reason == "length":
            raise RuntimeError(
                "OpenRouter response was truncated because it reached "
                "the token limit. Please retry the query."
            )

        query = json.loads(content)


        print("\nRAW AI RESPONSE:")
        print(json.dumps(query, indent=2))

        query = normalize_query_aliases(query)

        query = apply_known_intent_corrections(
            question,
            query,
            catalog
        )

        print("\nCORRECTED QUERY:")
        print(json.dumps(query, indent=2))

        validated_query = validate_query(query)

        print("\nQUERY VALIDATION: SUCCESS")

        return validated_query

    except requests.exceptions.ConnectionError:

        raise RuntimeError(
            "Unable to connect to OpenRouter. "
            "Check your internet connection and API configuration. "
            "Supported analytics questions can still use Python fast paths."
        )

    except requests.exceptions.Timeout:

        raise RuntimeError(
            "OpenRouter request timed out. Please try again."
        )


    except requests.exceptions.RequestException as error:

        raise RuntimeError(
            f"OpenRouter API request failed: {error}"
        )

    except json.JSONDecodeError as error:

        raise RuntimeError(
            f"OpenRouter returned invalid JSON: {error}"
        )
