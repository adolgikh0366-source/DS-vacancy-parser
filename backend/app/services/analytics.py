"""Аналитические отчёты — раздел 5.7 ТЗ.

Периодичность: 1 раз в неделю (понедельник, 9:00) — настраивается в Celery beat.
"""

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AnalyticsReport, Application, FreelanceOrder, Vacancy


def _score_category(score: float) -> str:
    if score >= 80:
        return "80-100"
    if score >= 60:
        return "60-79"
    if score >= 40:
        return "40-59"
    return "0-39"


def build_report(db: Session, period_start: date | None = None, period_end: date | None = None) -> dict:
    period_end = period_end or date.today()
    period_start = period_start or period_end - timedelta(days=7)

    vacancies = (
        db.execute(
            select(Vacancy).where(
                func.date(Vacancy.created_at).between(period_start, period_end)
            )
        )
        .scalars()
        .all()
    )
    orders = (
        db.execute(
            select(FreelanceOrder).where(
                func.date(FreelanceOrder.created_at).between(period_start, period_end)
            )
        )
        .scalars()
        .all()
    )
    applications = (
        db.execute(
            select(Application).where(
                func.date(Application.sent_at).between(period_start, period_end)
            )
        )
        .scalars()
        .all()
    )

    scores = [float(v.score_total or 0) for v in vacancies]
    answered = sum(1 for a in applications if a.response_at is not None)

    by_source: dict[str, int] = {}
    by_work_format: dict[str, int] = {}
    by_category: dict[str, int] = {}
    by_company: dict[str, int] = {}
    salaries: list[float] = []
    cities: dict[str, int] = {}

    for v in vacancies:
        by_source[v.source or "unknown"] = by_source.get(v.source or "unknown", 0) + 1
        by_work_format[v.work_format or "unknown"] = by_work_format.get(v.work_format or "unknown", 0) + 1
        by_category[_score_category(float(v.score_total or 0))] = (
            by_category.get(_score_category(float(v.score_total or 0)), 0) + 1
        )
        company_name = v.company.name if v.company else "—"
        by_company[company_name] = by_company.get(company_name, 0) + 1
        if v.salary_from or v.salary_to:
            salaries.append(float(v.salary_to or v.salary_from or 0))
        if v.location:
            cities[v.location] = cities.get(v.location, 0) + 1

    remote_count = sum(1 for v in vacancies if v.work_format == "remote")
    samara_count = sum(1 for c, n in cities.items() if "самара" in c.lower()) if cities else 0

    conversion_by_variant: dict[str, dict[str, int]] = {}
    for a in applications:
        variant = a.resume_variant or "unknown"
        stats = conversion_by_variant.setdefault(variant, {"sent": 0, "responded": 0})
        stats["sent"] += 1
        if a.response_at is not None:
            stats["responded"] += 1

    conversion_by_category: dict[str, dict[str, int]] = {}
    vacancy_by_id = {v.id: v for v in vacancies}
    for a in applications:
        vacancy = vacancy_by_id.get(a.vacancy_id)
        if not vacancy:
            continue
        cat = _score_category(float(vacancy.score_total or 0))
        stats = conversion_by_category.setdefault(cat, {"sent": 0, "responded": 0})
        stats["sent"] += 1
        if a.response_at is not None:
            stats["responded"] += 1

    by_platform: dict[str, int] = {}
    budgets: list[float] = []
    for o in orders:
        by_platform[o.source or "unknown"] = by_platform.get(o.source or "unknown", 0) + 1
        if o.budget_from or o.budget_to:
            budgets.append(float(o.budget_to or o.budget_from or 0))

    data = {
        "period": {"start": str(period_start), "end": str(period_end)},
        "summary": {
            "vacancies_found": len(vacancies),
            "freelance_orders_found": len(orders),
            "applications_sent": len(applications),
            "responses_received": answered,
            "average_score": round(sum(scores) / len(scores), 2) if scores else 0,
            "vacancies_above_80": sum(1 for s in scores if s > 80),
        },
        "vacancy_analysis": {
            "top_companies": sorted(by_company.items(), key=lambda x: -x[1])[:5],
            "salary": {
                "min": min(salaries) if salaries else None,
                "max": max(salaries) if salaries else None,
                "avg": round(sum(salaries) / len(salaries), 2) if salaries else None,
            },
            "by_work_format": by_work_format,
            "by_source": by_source,
            "by_score_category": by_category,
        },
        "freelance_analysis": {
            "by_platform": by_platform,
            "average_budget": round(sum(budgets) / len(budgets), 2) if budgets else None,
        },
        "application_efficiency": {
            "overall_conversion": round(answered / len(applications), 3) if applications else 0,
            "by_resume_variant": conversion_by_variant,
            "by_score_category": conversion_by_category,
        },
        "geography": {
            "by_city": cities,
            "remote_share": round(remote_count / len(vacancies), 3) if vacancies else 0,
            "samara_share": round(samara_count / len(vacancies), 3) if vacancies else 0,
        },
        "recommendations": _recommendations(by_source, by_category, conversion_by_category),
    }
    return data


def _recommendations(
    by_source: dict[str, int],
    by_category: dict[str, int],
    conversion_by_category: dict[str, dict[str, int]],
) -> list[str]:
    recs: list[str] = []
    if by_source:
        best_source = max(by_source, key=by_source.get)  # type: ignore[arg-type]
        recs.append(f"Лучший источник по объёму вакансий: {best_source}")
    if conversion_by_category:
        best_cat = max(
            conversion_by_category,
            key=lambda c: conversion_by_category[c]["responded"],
        )
        recs.append(f"Лучшая конверсия у вакансий с баллом в диапазоне {best_cat}")
        recs.append(f"Рекомендуемый порог отклика: {best_cat.split('-')[0]}+ баллов")
    if by_category.get("0-39", 0) > 0:
        recs.append("Много вакансий с низким баллом — стоит сузить ключевые слова")
    if not recs:
        recs.append("Недостаточно данных за период — продолжайте сбор")
    return recs


def save_report(db: Session, data: dict, period_start: date, period_end: date) -> AnalyticsReport:
    report = AnalyticsReport(
        report_date=date.today(),
        period_start=period_start,
        period_end=period_end,
        data=data,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report
