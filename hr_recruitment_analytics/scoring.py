"""Scorecards, weighted scoring, ranking, and offers."""
from __future__ import annotations

from .config import DEFAULT_WEIGHTS
from .errors import NotFoundError, StateError, ValidationError
from .models import Offer, Scorecard
from .utils import mean, today_iso
from .validation import require_nonempty, validate_recommendation, validate_score

DIMENSIONS = ["skills", "experience", "communication", "culture"]
RECOMMENDATION_POINTS = {"strong_no": -2, "no": -1, "neutral": 0, "yes": 1, "strong_yes": 2}


def weighted_score(card: dict, weights: dict | None = None) -> float:
    weights = weights or DEFAULT_WEIGHTS
    if abs(sum(weights.values()) - 1.0) > 1e-6:
        raise ValidationError("weights must sum to 1.0")
    return round(sum(float(card.get(dim, 0)) * weights.get(dim, 0) for dim in DIMENSIONS), 4)


def aggregate_scorecards(cards: list[dict], weights: dict | None = None) -> dict:
    if not cards:
        return {"count": 0, "weighted": 0.0, "dimensions": {d: 0.0 for d in DIMENSIONS},
                "recommendation_points": 0.0, "verdict": "no_data"}
    weighted = mean([weighted_score(c, weights) for c in cards])
    points = mean([RECOMMENDATION_POINTS.get(c.get("recommendation", "neutral"), 0) for c in cards])
    verdict = "advance" if weighted >= 3.5 and points > 0 else \
        "hold" if weighted >= 2.5 else "reject"
    return {
        "count": len(cards), "weighted": round(weighted, 4),
        "dimensions": {d: round(mean([float(c.get(d, 0)) for c in cards]), 4) for d in DIMENSIONS},
        "recommendation_points": round(points, 4), "verdict": verdict,
    }


class ScoringService:
    def __init__(self, store, weights: dict | None = None):
        self.store = store
        self.weights = weights or dict(DEFAULT_WEIGHTS)

    def add_scorecard(self, application_id, reviewer, **scores) -> dict:
        if application_id not in self.store.collection("applications"):
            raise NotFoundError(f"application not found: {application_id}")
        card = Scorecard(
            application_id=application_id,
            reviewer=require_nonempty(reviewer, "reviewer"),
            recommendation=validate_recommendation(scores.get("recommendation", "neutral")),
            comments=scores.get("comments", ""),
            **{dim: validate_score(scores.get(dim, 0), dim) for dim in DIMENSIONS},
        )
        rows = self.store.collection("scorecards")
        rows[card.id] = card.to_dict()
        return dict(rows[card.id])

    def scorecards_for(self, application_id: str) -> list[dict]:
        return [dict(c) for c in self.store.collection("scorecards").values()
                if c["application_id"] == application_id]

    def summary_for(self, application_id: str) -> dict:
        return aggregate_scorecards(self.scorecards_for(application_id), self.weights)

    def rank_applications(self, job_id: str | None = None) -> list[dict]:
        apps = list(self.store.collection("applications").values())
        if job_id:
            apps = [a for a in apps if a["job_id"] == job_id]
        ranked = []
        for app in apps:
            summary = self.summary_for(app["id"])
            ranked.append({"application_id": app["id"], "candidate_id": app["candidate_id"],
                           "job_id": app["job_id"], "stage": app["stage"], **summary})
        return sorted(ranked, key=lambda r: (-r["weighted"], -r["recommendation_points"]))


class OfferService:
    def __init__(self, store):
        self.store = store

    def extend(self, application_id, salary, **kwargs) -> dict:
        app = self.store.collection("applications").get(application_id)
        if app is None:
            raise NotFoundError(f"application not found: {application_id}")
        if float(salary) <= 0:
            raise ValidationError("offer salary must be positive")
        offer = Offer(application_id=application_id, salary=float(salary),
                      currency=kwargs.get("currency", "USD"),
                      start_date=kwargs.get("start_date", ""),
                      extended_at=kwargs.get("extended_at") or today_iso())
        rows = self.store.collection("offers")
        rows[offer.id] = offer.to_dict()
        return dict(rows[offer.id])

    def decide(self, offer_id: str, accepted: bool, decided_at: str | None = None) -> dict:
        rows = self.store.collection("offers")
        if offer_id not in rows:
            raise NotFoundError(f"offer not found: {offer_id}")
        row = dict(rows[offer_id])
        if row["status"] != "extended":
            raise StateError(f"offer already {row['status']}")
        row["status"] = "accepted" if accepted else "declined"
        row["decided_at"] = decided_at or today_iso()
        rows[offer_id] = row
        return dict(row)

    def list(self, status: str | None = None) -> list[dict]:
        rows = list(self.store.collection("offers").values())
        if status:
            rows = [r for r in rows if r["status"] == status]
        return [dict(r) for r in rows]
