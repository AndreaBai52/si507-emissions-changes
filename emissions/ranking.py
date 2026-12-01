"""Find the k largest emission changes.

Chosen approach -- top_k_heap: keep a min-heap of at most k items while scanning
the n changes once. The smallest of the current top k sits at the root, so each
new item is compared with it in O(1) and replaces it in O(log k).
    Time O(n log k), extra memory O(k).

Alternative -- top_k_sorted: sort all n changes and take the first k.
    Time O(n log n), extra memory O(n).

Both return exactly the same list (tests check this), so the choice only
affects speed. Ordering rule for both: larger score first; on equal scores the
smaller facility_id comes first, so results are deterministic.
"""

import heapq

METRICS = ("absolute", "percent")


def score(change, metric):
    """Magnitude used for ranking, or None if it cannot be computed.

    "absolute": |current - baseline| in metric tons CO2e.
    "percent":  |percent change|; None when the baseline is 0.
    """
    if metric == "absolute":
        return abs(change.abs_change)
    if metric == "percent":
        pct = change.pct_change
        return None if pct is None else abs(pct)
    raise ValueError(f"unknown metric {metric!r}; use one of {METRICS}")


def _order_key(change, metric):
    """(score, -facility_id): bigger is better, so ties favor the smaller id."""
    return (score(change, metric), -change.facility.facility_id)


def top_k_heap(changes, k, metric="absolute"):
    """Return the k changes with the largest score, best first. O(n log k).

    Changes whose score is None are skipped. k <= 0 returns [].
    """
    if k <= 0:
        return []
    heap = []  # min-heap of (order_key, position, change); root = weakest kept
    for position, change in enumerate(changes):
        if score(change, metric) is None:
            continue
        item = (_order_key(change, metric), position, change)
        if len(heap) < k:
            heapq.heappush(heap, item)
        elif item[0] > heap[0][0]:
            heapq.heapreplace(heap, item)
    heap.sort(key=lambda item: item[0], reverse=True)
    return [change for _, _, change in heap]


def top_k_sorted(changes, k, metric="absolute"):
    """Same result as top_k_heap, by sorting everything. O(n log n)."""
    if k <= 0:
        return []
    valid = [c for c in changes if score(c, metric) is not None]
    valid.sort(key=lambda c: _order_key(c, metric), reverse=True)
    return valid[:k]
