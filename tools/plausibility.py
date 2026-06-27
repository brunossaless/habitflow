"""Plausibility checks for extracted habit metrics."""

from __future__ import annotations

from schemas.schemas import ExtractedMetrics

# Ritmo mínimo plausível ~2,5 min/km (elite mundial ~2,6 min/km nos 5km)
MIN_PACE_MIN_PER_KM = 2.5
# Caminhada muito lenta
MAX_PACE_MIN_PER_KM = 20.0

MIN_SLEEP_HOURS = 2.0
MAX_SLEEP_HOURS = 16.0

MIN_WATER_LITERS = 0.1
MAX_WATER_LITERS = 8.0

MAX_DISTANCE_KM = 100.0
MAX_DURATION_MIN = 480.0


def validate_metrics(metrics: ExtractedMetrics, habit_id: str) -> tuple[list[str], float]:
    """
    Return (warnings, confidence_penalty).
    penalty is multiplied against base confidence (e.g. 0.35 for impossible values).
    """
    warnings: list[str] = []
    penalty = 1.0

    if metrics.distance_km and metrics.duration_min and metrics.distance_km > 0:
        pace = metrics.duration_min / metrics.distance_km
        if pace < MIN_PACE_MIN_PER_KM:
            warnings.append(
                f"Ritmo de {pace:.1f} min/km ({metrics.distance_km:g}km em "
                f"{metrics.duration_min:g} min) é fisicamente improvável — "
                f"recorde mundial dos 5km é ~12 min (~2,4 min/km). "
                f"Confirme se digitou certo."
            )
            penalty = min(penalty, 0.35)
        elif pace > MAX_PACE_MIN_PER_KM:
            warnings.append(
                f"Ritmo de {pace:.1f} min/km parece inconsistente — "
                f"verifique distância e tempo."
            )
            penalty = min(penalty, 0.55)

    if metrics.distance_km and metrics.distance_km > MAX_DISTANCE_KM:
        warnings.append(
            f"Distância de {metrics.distance_km:g}km em um treino é improvável."
        )
        penalty = min(penalty, 0.40)

    if metrics.duration_min and metrics.duration_min > MAX_DURATION_MIN:
        warnings.append(
            f"Duração de {metrics.duration_min:g} min parece exagerada para um registro."
        )
        penalty = min(penalty, 0.50)

    if metrics.water_liters is not None:
        if metrics.water_liters > MAX_WATER_LITERS:
            warnings.append(
                f"{metrics.water_liters:g}L de água em um dia é improvável "
                f"(recomendado: 2–3L)."
            )
            penalty = min(penalty, 0.40)
        elif metrics.water_liters < MIN_WATER_LITERS:
            warnings.append("Volume de água registrado parece muito baixo.")
            penalty = min(penalty, 0.60)

    if metrics.sleep_hours is not None and habit_id == "sleep":
        if metrics.sleep_hours > MAX_SLEEP_HOURS:
            warnings.append(
                f"{metrics.sleep_hours:g}h de sono é improvável em um único período."
            )
            penalty = min(penalty, 0.40)
        elif metrics.sleep_hours < MIN_SLEEP_HOURS:
            warnings.append(
                f"{metrics.sleep_hours:g}h de sono parece inconsistente — confirme."
            )
            penalty = min(penalty, 0.50)

    return warnings, penalty
