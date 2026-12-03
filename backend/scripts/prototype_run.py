"""Прототипный запуск агента (оценочный режим, PROTOTYPE_MODE=1).

Полный конвейер на демо-данных: сбор -> дедупликация -> балльная оценка (5.6)
-> подбор резюме (5.5) -> dry-run откликов (без реальной отправки) -> отчёт (5.7).

Запуск: PROTOTYPE_MODE=1 python scripts/prototype_run.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json  # noqa: E402

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.models import Base, Application, FreelanceOrder, Vacancy  # noqa: E402
from app.services import analytics  # noqa: E402
from app.services.resume_selector import select_resume  # noqa: E402

DB_PATH = Path(__file__).resolve().parent.parent / "prototype.db"

CATEGORY_BAR = {"excellent": "+++", "good": "++ ", "medium": "+  ", "low": ".  "}


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
    engine = create_engine(f"sqlite:///{DB_PATH}")
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine)()

    from app.agent.orchestrator import apply_to_target, collect_freelance, collect_vacancies

    print("=" * 78)
    print("ПРОТОТИПНЫЙ РЕЖИМ JobHunter AI — демо-данные, без реальных отправок")
    print("=" * 78)

    vacancies = collect_vacancies(db)
    orders = collect_freelance(db)
    print(f"\n[1] Сбор (5.1/5.2): вакансий {len(vacancies)}, фриланс-заказов {len(orders)}")

    print("\n[2] Балльная оценка (5.6) — топ по score_total:")
    print(f"{'Балл':>5} {'Кат':4} {'Работодатель':>7} {'Навыки':>7} {'Формат':>7}  Вакансия")
    ranked = sorted(vacancies, key=lambda v: -float(v.score_total or 0))
    for v in ranked:
        cat = "excellent" if v.score_total >= 80 else "good" if v.score_total >= 60 else "medium" if v.score_total >= 40 else "low"
        print(
            f"{float(v.score_total):5.0f} {CATEGORY_BAR[cat]:4} "
            f"{float(v.score_employer_rating):7.0f} {float(v.score_skill_match):7.0f} "
            f"{float(v.score_location):7.0f}  {v.title} ({v.company.name if v.company else '—'}, "
            f"{v.work_format}, {v.location})"
        )

    print("\n[3] Подбор резюме (5.5) и dry-run откликов (5.8, БЕЗ реальной отправки):")
    for v in ranked:
        choice = select_resume(description=v.description or "")
        if choice.variant is None:
            print(f"  {v.title}: отклик НЕ отправлен — соответствие ниже порога 0.4")
            continue
        result = apply_to_target(db, vacancy_id=v.id)
        status = "отправлен (dry-run)" if result.get("applied") else result.get("reason")
        print(f"  {v.title}: {status}; резюме «{result.get('resume_variant')}» "
              f"(best={result.get('scores', {}).get(result.get('resume_variant', ''), 0):.2f})")

    print("\n[4] Еженедельный отчёт (5.7):")
    data = analytics.build_report(db)
    s = data["summary"]
    print(f"  Найдено: {s['vacancies_found']} вакансий / {s['freelance_orders_found']} заказов; "
          f"откликов: {s['applications_sent']}; средний балл: {s['average_score']}; "
          f"балл > 80: {s['vacancies_above_80']}")
    print(f"  Зарплата: {data['vacancy_analysis']['salary']}")
    print(f"  Формат работы: {data['vacancy_analysis']['by_work_format']}")
    print(f"  Балльные категории: {data['vacancy_analysis']['by_score_category']}")
    print(f"  География: удалёнка {data['geography']['remote_share']:.0%}, "
          f"Самара {data['geography']['samara_share']:.0%}")
    print("  Рекомендации:")
    for r in data["recommendations"]:
        print(f"   - {r}")

    applied = db.query(Application).filter(Application.status == "sent").count()
    skipped = db.query(Application).filter(Application.status == "skipped").count()
    print(f"\nИтог: {applied} откликов записано (dry-run), {skipped} пропущено по порогу соответствия.")
    print(f"БД прототипа: {DB_PATH}")
    db.close()


if __name__ == "__main__":
    main()
