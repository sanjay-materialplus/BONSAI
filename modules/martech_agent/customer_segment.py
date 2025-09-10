import pandas as pd
import numpy as np
import json
import argparse
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
import matplotlib.pyplot as plt

DISPLAY_PLOT = __name__ == "__main__"

def analyze_columns_for_segmentation(df, unique_threshold=20):
    candidate_columns = []
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            if df[col].nunique() > 1:
                candidate_columns.append(col)
        elif pd.api.types.is_categorical_dtype(df[col]) or df[col].dtype == object:
            if 1 < df[col].nunique() <= unique_threshold:
                candidate_columns.append(col)
    return candidate_columns

def auto_detect_id_column(df):
    possible_id_cols = ["CustomerID", "customer_for", "customer_id", "id"]
    for c in possible_id_cols:
        if c in df.columns:
            return c
    
    for col in df.columns:
        if df[col].nunique() == len(df):
            return col
    return None

def prepare_segmentation_data(df, columns, id_column=None):
    print(f"🔹 Selected columns for segmentation: {columns}")
    df_segment = df[columns].copy()

    if id_column and id_column in df_segment.columns:
        print(f"🔹 Excluding ID column '{id_column}' from feature processing")
        df_segment.drop(columns=[id_column], inplace=True)

    numeric_cols = [col for col in df_segment.columns if pd.api.types.is_numeric_dtype(df_segment[col])]
    categorical_cols = [col for col in df_segment.columns if col not in numeric_cols]

    for col in numeric_cols:
        df_segment[col] = pd.to_numeric(df_segment[col], errors='coerce')

    for col in categorical_cols:
        df_segment[col] = df_segment[col].astype(str).fillna("Missing")
    if categorical_cols:
        df_segment = pd.get_dummies(df_segment, columns=categorical_cols, drop_first=True)

    df_segment.fillna(df_segment.mean(), inplace=True)

    if df_segment.empty:
        raise ValueError("❌ No data left after preprocessing. Check for missing values or incorrect column types.")

    return df_segment

def optimal_cluster_count(data_scaled, min_clusters=3, max_clusters=5):
    best_n = min_clusters
    best_score = -1
    for n in range(min_clusters, min(max_clusters, len(data_scaled)) + 1):
        kmeans = KMeans(n_clusters=n, random_state=42)
        labels = kmeans.fit_predict(data_scaled)
        score = silhouette_score(data_scaled, labels)
        if score > best_score:
            best_score = score
            best_n = n
    return best_n, best_score

def generate_insights(df, cluster_col, id_col_name="customerid"):
    insights_main = {}
    all_segment_ids = {}
    ignored_cols = ["Segment", "CustomerID", "customerid", "id"]

    for seg in sorted(df[cluster_col].unique()):
        seg_df = df[df[cluster_col] == seg]
        desc = seg_df.describe(include='all').replace([np.inf, -np.inf], np.nan).fillna(0)

        numeric_cols = desc.columns.intersection(seg_df.select_dtypes(include=np.number).columns)
        
        if not seg_df.empty:
            std_series = desc.loc['std', numeric_cols]
            std_series = std_series[std_series != 0.0]
            std_series = std_series.drop(ignored_cols, errors='ignore')
            sorted_by_std = std_series.sort_values(ascending=False)
            top_cols = sorted_by_std.index[:15]
        else:
            top_cols = numeric_cols

        desc_reduced = desc.loc[:, top_cols].to_dict()

        if id_col_name and id_col_name in seg_df.columns:
            cust_ids = seg_df[id_col_name].tolist()
        else:
            cust_ids = seg_df.index.tolist()

        sample_ids = cust_ids[:5]
        all_segment_ids[f"{seg}"] = cust_ids

        insights_main[f"{seg}"] = {
            "count": seg_df.shape[0],
            "stats": desc_reduced,
            "customer_ids_sample": sample_ids
        }

    final_output = {
        "number_of_segments": len(df[cluster_col].unique()),
        "segments": insights_main,
        "all_ids": all_segment_ids
    }
    return final_output

def auto_segmentation(df):
    id_column = auto_detect_id_column(df)
    # id_column = "customerid"
    if id_column:
        print(f"🔎 Detected ID column: {id_column}")

    candidate_columns = analyze_columns_for_segmentation(df)
    if id_column in candidate_columns:
        candidate_columns.remove(id_column)

    if not candidate_columns:
        raise ValueError("❌ No suitable columns found for segmentation.")

    df_prepared = prepare_segmentation_data(df, candidate_columns, id_column=id_column)

    scaler = StandardScaler()
    data_scaled = scaler.fit_transform(df_prepared)
    n_clusters, sil = optimal_cluster_count(data_scaled)
    print(f"Auto segmentation: Optimal clusters: {n_clusters} (Silhouette Score: {sil:.3f})")

    kmeans = KMeans(n_clusters=n_clusters, random_state=42)
    labels = kmeans.fit_predict(data_scaled)
    
    # Add the Segment column with segment_ prefix
    df_prepared['segment_name'] = ['segment_' + str(label) for label in labels]

    # Save the DataFrame to the shared folder
    output_path = "/app/data/segmented_data.csv"
    df_prepared.to_csv(output_path, index=False)
    print(f"🔹 Segmented data saved to {output_path}")

    insights_dict = generate_insights(df_prepared, 'segment_name', id_col_name=id_column)
    insights_json = json.dumps(insights_dict, indent=4)
    print(f"Segmentation Insights (JSON Format):\n{insights_json}")
    return insights_json


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Customer Segmentation with Full + Sample IDs")
    parser.add_argument("csv_file", help="Path to CSV file containing customer data")
    args = parser.parse_args()

    try:
        df = pd.read_csv(args.csv_file)
    except Exception as e:
        print(f"Failed to read CSV file: {e}")
        exit(1)

    auto_segmentation(df)