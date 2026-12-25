def legacy_allow(url: str) -> bool:
    return url.startswith("https://hooks.internal.local")
