def scope(qs, user, field="region"):
    """Regional data stays within assigned regions (Data Entry & Regional officers)."""
    if user.is_region_scoped:
        return qs.filter(**{f"{field}_id": user.region_id}) if user.region_id else qs.none()
    return qs
