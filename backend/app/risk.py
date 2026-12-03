"""Transparent project-defined privacy risk prioritization (not a legal or scientific scale)."""

METHODOLOGY_VERSION = "privacyops-risk-v1"

# Weights total 100. Each factor is normalized to [0, 5] before weighting.
WEIGHTS = {
    "data_sensitivity": 25,
    "affected_individuals": 20,
    "external_recipients": 15,
    "retention_duration": 10,
    "access_control": 10,
    "security_safeguards": 10,
    "sharing_arrangements": 5,
    "incident_history": 5,
}


def _band(value: int, bands: tuple[tuple[int, int], ...]) -> int:
    return next((score for maximum, score in bands if value <= maximum), bands[-1][1])


def score_activity(activity, inputs: dict) -> dict:
    """Score an activity and return an auditable factor breakdown and limitations."""
    categories = [str(value).casefold() for value in (activity.data_categories or [])]
    sensitive_terms = ("health", "biometric", "financial", "payment", "credential", "location")
    child_data = bool(activity.includes_children_data)
    sensitivity = 5 if child_data or any(
        term in category for category in categories for term in sensitive_terms
    ) else (3 if categories else 1)

    people = inputs.get("affected_individuals")
    recipient_count = len(activity.recipients or [])
    retention_days = activity.retention_days
    access_control = inputs.get("access_control_maturity")
    encrypted = inputs.get("encrypted_at_rest")
    sharing = inputs.get("sharing_arrangement_risk")
    incidents = inputs.get("incident_history")

    unknown = []
    if people is None:
        people_score = 2
        unknown.append("affected_individuals")
    else:
        people_score = _band(people, ((100, 1), (1000, 2), (10000, 3), (100000, 4), (10**18, 5)))
    retention_score = 2 if retention_days is None else _band(
        retention_days, ((30, 1), (180, 2), (365, 3), (1095, 4), (10**18, 5))
    )
    if retention_days is None:
        unknown.append("retention_duration")
    recipient_score = _band(recipient_count, ((0, 0), (1, 2), (3, 3), (8, 4), (10**6, 5)))

    # Low maturity and unknown safeguards increase the risk contribution.
    access_score = 3 if access_control is None else 5 - access_control
    safeguard_score = 3 if encrypted is None else (0 if encrypted else 5)
    sharing_score = 3 if sharing is None else sharing
    incident_score = 2 if incidents is None else incidents
    if access_control is None:
        unknown.append("access_control_maturity")
    if encrypted is None:
        unknown.append("encrypted_at_rest")
    if sharing is None:
        unknown.append("sharing_arrangement_risk")
    if incidents is None:
        unknown.append("incident_history")

    raw = {
        "data_sensitivity": sensitivity,
        "affected_individuals": people_score,
        "external_recipients": recipient_score,
        "retention_duration": retention_score,
        "access_control": access_score,
        "security_safeguards": safeguard_score,
        "sharing_arrangements": sharing_score,
        "incident_history": incident_score,
    }
    factors = []
    total = 0.0
    for name, weight in WEIGHTS.items():
        points = round(raw[name] * weight / 5, 2)
        total += points
        factors.append({
            "factor": name,
            "rating_0_to_5": raw[name],
            "weight_percent": weight,
            "contribution_points": points,
            "explanation": _explanation(name, raw[name], activity, inputs),
        })
    score = round(total)
    category = "LOW" if score < 25 else "MODERATE" if score < 50 else "HIGH" if score < 75 else "CRITICAL"
    return {
        "methodology_version": METHODOLOGY_VERSION,
        "score": score,
        "category": category,
        "factors": factors,
        "inputs": inputs,
        "limitations": [
            "Project-defined prioritization heuristic; scores are not scientifically validated measurements or legal findings.",
            "Missing inputs use conservative defaults and lower confidence; verify the underlying inventory and safeguards.",
        ],
        "unknown_factors": unknown,
        "confidence": "LOW" if len(unknown) >= 4 else "MEDIUM" if unknown else "HIGH",
    }


def _explanation(name, rating, activity, inputs):
    explanations = {
        "data_sensitivity": f"Based on recorded categories and children-data flag ({len(activity.data_categories or [])} categories).",
        "affected_individuals": f"Estimate supplied: {inputs.get('affected_individuals', 'unknown')}; missing estimates use a cautious default.",
        "external_recipients": f"Inventory records {len(activity.recipients or [])} recipient(s); recipient count is only a proxy.",
        "retention_duration": f"Configured period: {activity.retention_days if activity.retention_days is not None else 'unknown'} days.",
        "access_control": f"User-rated maturity: {inputs.get('access_control_maturity', 'unknown')} of 5; lower maturity raises risk.",
        "security_safeguards": f"Encryption at rest: {inputs.get('encrypted_at_rest', 'unknown')}; unknown controls are not credited as safeguards.",
        "sharing_arrangements": f"User-rated sharing arrangement risk: {inputs.get('sharing_arrangement_risk', 'unknown')} of 5.",
        "incident_history": f"User-reported incident history rating: {inputs.get('incident_history', 'unknown')} of 5; unknown history uses a cautious default.",
    }
    return explanations[name]


def validate_inputs(inputs: dict) -> dict:
    allowed = {"affected_individuals", "access_control_maturity", "encrypted_at_rest", "sharing_arrangement_risk", "incident_history"}
    if set(inputs) - allowed:
        raise ValueError("Unknown risk assessment input")
    for key in ("affected_individuals",):
        if key in inputs and (not isinstance(inputs[key], int) or isinstance(inputs[key], bool) or inputs[key] < 0):
            raise ValueError(f"{key} must be a non-negative integer")
    for key in ("access_control_maturity", "sharing_arrangement_risk", "incident_history"):
        if key in inputs and (not isinstance(inputs[key], int) or isinstance(inputs[key], bool) or not 0 <= inputs[key] <= 5):
            raise ValueError(f"{key} must be an integer from 0 to 5")
    if "encrypted_at_rest" in inputs and not isinstance(inputs["encrypted_at_rest"], bool):
        raise ValueError("encrypted_at_rest must be a boolean")
    return inputs
