def get_risk_score(fraud_probability: float) -> int:
    return int(round(max(0.0, min(1.0, fraud_probability)) * 100))


def get_risk_tier(fraud_probability: float, threshold: float = 0.5) -> str:
    if fraud_probability >= max(threshold, 0.7):
        return "High"
    if fraud_probability >= min(0.3, threshold * 0.7):
        return "Medium"
    return "Low"


def get_decision(fraud_probability: float, threshold: float = 0.5) -> str:
    if fraud_probability >= threshold:
        return "BLOCK"
    if fraud_probability >= threshold * 0.5:
        return "FLAG_REVIEW"
    return "ALLOW"
