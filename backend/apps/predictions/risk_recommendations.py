"""Risk tier classification and operational mitigation guidance."""


def classify_delay_risk(probability: float, low_max: float = 0.25, high_min: float = 0.55) -> tuple[str, str]:
    if probability >= high_min:
        return (
            "High Risk",
            "Escalate to Operations Manager, pre-assign Express backup carrier or reroute around congested hub.",
        )
    if probability >= low_max:
        return ("Medium Risk", "Prioritize warehouse dock processing and monitor dispatch window closely.")
    return ("Low Risk", "Proceed with standard scheduled dispatch plan.")
