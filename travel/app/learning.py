"""Learn ranking preferences from what the user picks.
If the user chooses an option that is pricier but shorter than the cheapest one,
their value of time is higher than we assumed — and vice versa."""
from .search import DEFAULT_PREFS
from .storage import Store


def _hours(t: dict) -> float:
    return t["duration_min"] / 60


def learn_from_choice(store: Store, chosen: dict, alternatives: list[dict], user_id: int | None = None) -> dict:
    """chosen/alternatives: {"price", "duration_min", "stops", "self_transfer", "airlines"}"""
    prefs = {**DEFAULT_PREFS, **store.prefs(user_id)}
    tv = prefs["time_value"]
    for alt in alternatives:
        dp = chosen["price"] - alt["price"]
        dh = _hours(alt) - _hours(chosen)
        if dp > 0 and dh > 0.25:  # paid more to save time -> implied value of time
            implied = dp / dh
            tv = 0.8 * tv + 0.2 * max(tv, implied)
        elif dp < 0 and dh < -0.25:  # took the longer, cheaper option
            implied = -dp / -dh
            tv = 0.8 * tv + 0.2 * min(tv, implied)
        if alt["self_transfer"] and not chosen["self_transfer"] and dp > 0:
            prefs["self_transfer_penalty"] = min(400, prefs["self_transfer_penalty"] + 0.3 * dp)
        if alt["stops"] > chosen["stops"] and dp > 0:
            prefs["stop_penalty"] = min(300, prefs["stop_penalty"] + 0.2 * dp)
    prefs["time_value"] = round(max(5, min(tv, 300)), 1)
    for k in ("time_value", "stop_penalty", "self_transfer_penalty"):
        store.set_pref(k, round(prefs[k], 1), user_id)
    return prefs


def dislike_airline(store: Store, code: str, user_id: int | None = None) -> list[str]:
    cur = set(store.prefs(user_id).get("disliked_airlines", []))
    cur.add(code.upper())
    store.set_pref("disliked_airlines", sorted(cur), user_id)
    return sorted(cur)
