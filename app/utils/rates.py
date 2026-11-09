def valid_rate(value):
    if value is None:
        return None
    if isinstance(value, str) and value.strip() == "":
        return None
    try:
        rate = round(float(str(value)), 2)
    except (TypeError, ValueError):
        return None
    return rate if rate > 0 else None


def resolve_employee_rate(location, employee):
    location_rate = valid_rate(getattr(location, "employee_rate", None))
    if location_rate is not None:
        return location_rate
    return valid_rate(getattr(employee, "hourly_rate", None))
