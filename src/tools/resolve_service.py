import re
import unicodedata

from tools.lookup_service import lookup_service


def _normalize(text: str) -> str:
    """Lowercase, strip accents and punctuation for name comparison."""
    text = unicodedata.normalize("NFD", text.lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "", text)


def resolve_service(service: str) -> dict:
    """Resolve a free-text service name to a real service_id.

    This is the ONLY supported way to obtain a service_id for
    book_appointment or check_availability. Never invent a
    service_id — call this tool first and use the ID it returns.

    Args:
        service: The service name as the customer said it
            (e.g. "cạo vôi răng", "nhổ răng").

    Returns:
        {"status": "resolved", "service_id", "service_name", ...}
            when exactly one service matches — use that service_id.
        {"status": "ambiguous", "candidates": [...]} when several
            services match — pick the right candidate's service_id
            (or ask the customer to clarify).
        {"status": "not_found"} when nothing matches.
    """
    if not service or not service.strip():
        return {"status": "invalid", "reason": "missing service name"}

    result = lookup_service(service=service.strip())

    if result.get("status") != "success":
        return {"status": "not_found", "query": service.strip()}

    candidates = result.get("candidates") or []
    if not candidates:
        return {"status": "not_found", "query": service.strip()}

    # Exact (normalized) name match wins — a query identical to a
    # service_name resolves straight to its ID without disambiguation.
    norm = _normalize(service)
    exact = [c for c in candidates if _normalize(c.get("service_name", "")) == norm]
    if len(exact) == 1:
        candidates = exact

    if len(candidates) == 1:
        c = candidates[0]
        return {
            "status": "resolved",
            "service_id": c["service_id"],
            "service_name": c["service_name"],
            "category": c["category"],
            "description": c["description"],
            "price_vnd": c.get("price_vnd"),
            "duration_minutes": c.get("duration_minutes"),
        }

    return {"status": "ambiguous", "candidates": candidates}


if __name__ == "__main__":
    for q in ["cạo vôi răng", "nhổ răng", "tẩy trắng", "dịch vụ xyz"]:
        print(f"--- {q} ---")
        print(resolve_service(q))
