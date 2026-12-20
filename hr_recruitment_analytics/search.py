"""Token search and skill matching over candidates and jobs."""
from __future__ import annotations

from .utils import safe_div, tokenize


def _score(query_tokens: list[str], haystack: str) -> int:
    tokens = set(tokenize(haystack))
    return sum(1 for token in query_tokens if token in tokens)


def search_candidates(candidates, query: str) -> list[dict]:
    tokens = tokenize(query)
    if not tokens:
        return [dict(c) for c in candidates]
    scored = []
    for cand in candidates:
        haystack = " ".join([cand.get("name", ""), cand.get("current_title", ""),
                             cand.get("location", ""), " ".join(cand.get("skills", [])),
                             " ".join(cand.get("tags", []))])
        score = _score(tokens, haystack)
        if score:
            scored.append({**cand, "_score": score})
    return sorted(scored, key=lambda r: (-r["_score"], r["name"].lower()))


def search_jobs(jobs, query: str) -> list[dict]:
    tokens = tokenize(query)
    if not tokens:
        return [dict(j) for j in jobs]
    scored = []
    for job in jobs:
        haystack = " ".join([job.get("title", ""), job.get("department", ""),
                             job.get("location", ""), job.get("description", ""),
                             " ".join(job.get("requirements", []))])
        score = _score(tokens, haystack)
        if score:
            scored.append({**job, "_score": score})
    return sorted(scored, key=lambda r: (-r["_score"], r["title"].lower()))


def skill_match(candidate: dict, job: dict) -> dict:
    required = {s.lower() for s in job.get("requirements", [])}
    have = {s.lower() for s in candidate.get("skills", [])}
    matched = sorted(required & have)
    missing = sorted(required - have)
    return {"matched": matched, "missing": missing,
            "match_rate": round(safe_div(len(matched), len(required), default=1.0), 4)}


def best_matches(candidate: dict, jobs, limit: int = 5) -> list[dict]:
    rows = [{"job_id": job["id"], "title": job["title"], **skill_match(candidate, job)}
            for job in jobs if job.get("status") == "open"]
    return sorted(rows, key=lambda r: -r["match_rate"])[:limit]
