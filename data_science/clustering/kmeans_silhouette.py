"""Cluster count bounding and silhouette helper for K-Means zones."""


def choose_safe_cluster_count(row_count: int, requested_k: int = 12) -> int:
    if row_count < 4:
        return 1
    return min(requested_k, max(2, row_count // 20))
