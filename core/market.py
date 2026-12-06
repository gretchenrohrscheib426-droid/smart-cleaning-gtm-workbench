"""NumPy 对公开价格参照样本做纯描述性统计，不涉及市场份额推断。"""
import numpy as np


def price_statistics(values) -> dict:
    try:
        array = np.asarray(list(values), dtype=float)
    except (ValueError, TypeError) as exc:
        raise ValueError("价格样本必须为数值") from exc
    array = array[np.isfinite(array)]
    if len(array) == 0:
        return {"n":0,"min":None,"max":None,"mean":None,"median":None,"q25":None,"q75":None}
    if np.any(array < 0):
        raise ValueError("公开价格不可为负")
    return {
        "n":int(len(array)), "min":float(np.min(array)), "max":float(np.max(array)),
        "mean":float(np.mean(array)), "median":float(np.median(array)),
        "q25":float(np.percentile(array,25)), "q75":float(np.percentile(array,75)),
    }
