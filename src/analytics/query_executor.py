
import pandas as pd

from analytics.dataset_registry import (
    DATASET_REGISTRY,
    load_dataset,
)


# --------------------------------------------------
# SUPPORTED FILTER OPERATIONS
# --------------------------------------------------

def apply_filters(df, filters):
    """Apply validated filters to a dataframe."""

    for condition in filters or []:

        column = condition["column"]
        operator = condition["operator"]
        value = condition["value"]

        if column not in df.columns:
            raise ValueError(f"Unknown filter column: {column}")

        if value is None:
            raise ValueError(
                f"Filter value cannot be null: {column}"
            )

        if operator == "equals":
            df = df[df[column] == value]

        elif operator == "not_equals":
            df = df[df[column] != value]

        elif operator == "greater_than":
            df = df[df[column] > value]

        elif operator == "greater_equal":
            df = df[df[column] >= value]

        elif operator == "less_than":
            df = df[df[column] < value]

        elif operator == "less_equal":
            df = df[df[column] <= value]

        elif operator == "contains":
            df = df[
                df[column].astype(str).str.contains(
                    str(value),
                    case=False,
                    na=False
                )
            ]

        elif operator == "in":
            if not isinstance(value, list):
                raise ValueError(
                    "The 'in' filter requires a list of values."
                )

            df = df[df[column].isin(value)]

        else:
            raise ValueError(
                f"Unsupported filter operator: {operator}"
            )

    return df.copy()


# --------------------------------------------------
# ORDER BY NORMALIZATION
# --------------------------------------------------

def get_order_column(order_by):

    if order_by is None:
        return None

    if isinstance(order_by, str):
        return order_by

    if isinstance(order_by, dict):
        return order_by.get("column")

    if isinstance(order_by, list) and order_by:
        first = order_by[0]

        if isinstance(first, dict):
            return first.get("column")

    return None


# --------------------------------------------------
# QUERY EXECUTION
# --------------------------------------------------

def execute_query(query):

    if not isinstance(query, dict):
        raise ValueError("Query must be a dictionary.")

    if query.get("needs_clarification"):
        return {
            "success": False,
            "needs_clarification": True,
            "message": query.get(
                "clarification_question",
                "Please clarify your question."
            )
        }

    dataset_id = query.get("dataset_id")
    operation = query.get("operation")

    # --------------------------------------------------
    # VALIDATE DATASET
    # --------------------------------------------------

    if dataset_id not in DATASET_REGISTRY:
        raise ValueError(
            f"Unknown dataset: {dataset_id}"
        )

    # --------------------------------------------------
    # LOAD DATA
    # --------------------------------------------------

    df = load_dataset(dataset_id)

    if df is None or df.empty:
        return {
            "success": True,
            "dataset_id": dataset_id,
            "operation": operation,
            "total_records": 0,
            "result": []
        }

    original_count = len(df)

    # --------------------------------------------------
    # APPLY FILTERS
    # --------------------------------------------------

    df = apply_filters(
        df,
        query.get("filters", [])
    )

    filtered_count = len(df)

    metric = query.get("metric_column")
    group_columns = query.get("group_by_columns") or []
    limit = int(query.get("limit", 10))

    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100.")

    # Validate referenced columns.
    for column in group_columns:
        if column not in df.columns:
            raise ValueError(
                f"Unknown grouping column: {column}"
            )

    if metric is not None and metric not in df.columns:
        raise ValueError(
            f"Unknown metric column: {metric}"
        )

    # --------------------------------------------------
    # COUNT ROWS
    # --------------------------------------------------

    if operation == "count_rows":

        result = {
            "count": int(len(df))
        }

    # --------------------------------------------------
    # COUNT DISTINCT
    # --------------------------------------------------

    elif operation == "count_distinct":

        if not metric:
            raise ValueError(
                "count_distinct requires metric_column."
            )

        result = {
            "column": metric,
            "distinct_count": int(df[metric].nunique())
        }

    # --------------------------------------------------
    # NUMERICAL AGGREGATIONS
    # --------------------------------------------------

    elif operation in [
        "sum", "mean", "median", "min", "max"
    ]:

        if not metric:
            raise ValueError(
                f"{operation} requires metric_column."
            )

        if not pd.api.types.is_numeric_dtype(df[metric]):
            raise ValueError(
                f"Column {metric} is not numerical."
            )

        if operation == "sum":
            value = df[metric].sum()

        elif operation == "mean":
            value = df[metric].mean()

        elif operation == "median":
            value = df[metric].median()

        elif operation == "min":
            value = df[metric].min()

        else:
            value = df[metric].max()

        result = {
            "metric": metric,
            "operation": operation,
            "value": (
                float(value)
                if pd.notna(value)
                else None
            )
        }

    # --------------------------------------------------
    # DISTRIBUTION
    # --------------------------------------------------

    elif operation == "distribution":

        if not group_columns:
            raise ValueError(
                "distribution requires group_by_columns."
            )

        grouped = (
            df.groupby(
                group_columns,
                dropna=False
            )
            .size()
            .reset_index(name="count")
        )

        denominator = int(grouped["count"].sum())

        grouped["percentage"] = (
            grouped["count"] / denominator * 100
            if denominator > 0
            else 0
        )

        grouped = grouped.sort_values(
            "count",
            ascending=False
        )

        result = grouped.head(limit).to_dict(
            orient="records"
        )

        result = {
            "total_records": denominator,
            "groups": result
        }


    # --------------------------------------------------
    # GROUP BY WITH AGGREGATIONS
    # --------------------------------------------------


    elif operation == "group_by":

        if not group_columns:
            raise ValueError(
                "group_by requires group_by_columns."
            )

        aggregation = query.get(
            "aggregation",
            "count"
        )

        supported_aggregations = {
            "count",
            "sum",
            "mean",
            "median",
            "min",
            "max",
            "nunique",
            "ratio"
        }

        if aggregation not in supported_aggregations:
            raise ValueError(
                f"Unsupported group aggregation: {aggregation}"
            )

        grouped_data = df.groupby(
            group_columns,
            dropna=False
        )

        if aggregation == "count":

            grouped = (
                grouped_data
                .size()
                .reset_index(name="count")
            )

            sort_column = "count"

        elif aggregation == "ratio":

            numerator_column = query.get("numerator_column")
            denominator_column = query.get("denominator_column")
            result_column = query.get(
                "result_column",
                "ratio"
            )

            if not numerator_column or not denominator_column:
                raise ValueError(
                    "ratio requires numerator_column and denominator_column."
                )

            for column in [numerator_column, denominator_column]:

                if column not in df.columns:
                    raise ValueError(
                        f"Ratio column not found: {column}"
                    )

                if not pd.api.types.is_numeric_dtype(df[column]):
                    raise ValueError(
                        f"Ratio column {column} must be numerical."
                    )

            grouped = grouped_data.agg(
                **{
                    result_column: (
                        numerator_column,
                        "sum"
                    )
                },
                **{
                    "_ratio_denominator": (
                        denominator_column,
                        "sum"
                    )
                }
            ).reset_index()

            grouped[result_column] = (
                grouped[result_column]
                / grouped["_ratio_denominator"].replace(0, pd.NA)
            )

            grouped = grouped.drop(
                columns=["_ratio_denominator"]
            )

            sort_column = result_column

        else:

            if not metric:
                raise ValueError(
                    f"{aggregation} requires metric_column."
                )

            if metric not in df.columns:
                raise ValueError(
                    f"Metric column not found: {metric}"
                )

            if aggregation != "nunique" and not pd.api.types.is_numeric_dtype(df[metric]):
                raise ValueError(
                    f"Metric column {metric} must be numerical."
                )

            if aggregation == "sum":
                grouped = grouped_data[metric].sum()

            elif aggregation == "mean":
                grouped = grouped_data[metric].mean()

            elif aggregation == "median":
                grouped = grouped_data[metric].median()

            elif aggregation == "min":
                grouped = grouped_data[metric].min()

            elif aggregation == "max":
                grouped = grouped_data[metric].max()

            elif aggregation == "nunique":
                grouped = grouped_data[metric].nunique()

            grouped = grouped.reset_index()

            sort_column = metric

        order_column = (
            get_order_column(query.get("order_by"))
            or sort_column
        )

        if order_column not in grouped.columns:
            raise ValueError(
                f"Invalid grouped sorting column: {order_column}"
            )

        grouped = grouped.sort_values(
            order_column,
            ascending=query.get("ascending", False)
        )

        result = grouped.head(limit).to_dict(
            orient="records"
        )



    # --------------------------------------------------
    # TOP N
    # --------------------------------------------------

    elif operation == "top_n":

        order_column = (
            get_order_column(query.get("order_by"))
            or metric
        )

        if not order_column:
            raise ValueError(
                "top_n requires an order_by or metric_column."
            )

        if order_column not in df.columns:
            raise ValueError(
                f"Unknown ordering column: {order_column}"
            )

        ascending = query.get("ascending", False)

        result = (
            df.sort_values(
                order_column,
                ascending=ascending
            )
            .head(limit)
            .to_dict(orient="records")
        )

    # --------------------------------------------------
    # TREND
    # --------------------------------------------------

    elif operation == "trend":

        if not group_columns or not metric:
            raise ValueError(
                "trend requires a time/group column "
                "and a numerical metric."
            )

        if not pd.api.types.is_numeric_dtype(df[metric]):
            raise ValueError(
                f"Trend metric {metric} must be numerical."
            )

        grouped = (
            df.groupby(
                group_columns,
                dropna=False
            )[metric]
            .sum()
            .reset_index()
        )

        result = grouped.head(limit).to_dict(
            orient="records"
        )

    # --------------------------------------------------
    # DESCRIPTIVE STATISTICS
    # --------------------------------------------------

    elif operation == "describe":

        numeric_df = df.select_dtypes(
            include="number"
        )

        if numeric_df.empty:
            raise ValueError(
                "No numerical columns available to describe."
            )

        result = (
            numeric_df.describe()
            .round(3)
            .to_dict()
        )

    else:
        raise ValueError(
            f"Unsupported operation: {operation}"
        )

    # --------------------------------------------------
    # FINAL RESPONSE
    # --------------------------------------------------

    return {
        "success": True,
        "dataset_id": dataset_id,
        "operation": operation,
        "original_records": int(original_count),
        "filtered_records": int(filtered_count),
        "result": result
    }
