#!/usr/bin/env python3
"""Keep Oaklane Gym's pre-launch status explicit on every home page.

This is deliberately a small, text-level guard.  It prevents the known
pre-launch contradictions from returning through copied FAQ or JSON-LD text:
claims that the network already operates clubs or that the opportunity is a
passive investment.  It is not a legal review; commercial claims still need
human approval before publication.
"""

from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

# Each public locale needs to say that the first pilot is still in preparation.
# This makes the production constraint observable in CI rather than relying on
# a one-off editorial edit.
PAGES: dict[str, dict[str, list[str] | str]] = {
    "index.html": {
        "marker": "Klub pilotażowy w przygotowaniu",
        "forbidden": [
            "Czy to naprawdę pasywna inwestycja?",
            "Tak. Klub prowadzą system i sieć:",
            "Sieć prowadzi też kluby własne.",
            "Własne kluby Oaklane Gym pracują",
            "Klub pracuje sam",
            "Pełny autopilot",
            "Wszystko, czego potrzebuje klub, w jednym pakiecie",
            "Automatyczne płatności, przelewy, faktury KSeF i rozliczenia",
            "Aplikację dla członków i panel inwestora",
            "Szybkie uruchomienie klubu z managerem rozwoju sieci",
            "biznes, który działa bez Twojej codziennej pracy",
            "Klientów pozyskuje sieć",
            "Członkowie zostają dłużej",
            "Umowa franczyzowa z 10-letnim",
            '"@type":"Service"',
        ],
    },
    "en/index.html": {
        "marker": "Pilot club in preparation",
        "forbidden": [
            "Is it really a passive investment?",
            "Yes. The system and network run the club:",
            "The network also runs its own clubs.",
            "Oaklane Gym's own clubs operate",
            "The club runs itself",
            "Full autopilot",
            "Everything a club needs, in one package",
            "A member app and an investor dashboard",
            "A fast launch with a network development manager",
            "a business that runs without your daily work",
            "The network acquires customers",
            "Members stay longer",
            "10-year equipment rental",
            '"@type":"Service"',
        ],
    },
    "de/index.html": {
        "marker": "Pilotstudio in Vorbereitung",
        "forbidden": [
            "Ist das wirklich eine passive Investition?",
            "Ja. System und Netzwerk führen das Studio:",
            "Das Netzwerk betreibt auch eigene Studios.",
            "Eigene Oaklane-Gym-Studios arbeiten",
            "Das Studio arbeitet selbstständig",
            "Vollständiger Autopilot",
            "Alles, was ein Studio braucht, in einem Paket",
            "<span>Mitglieder-App und Investoren-Dashboard</span>",
            "Schneller Start mit einem Expansionsmanager",
            "ein Geschäft investieren, das ohne Ihre tägliche Arbeit läuft",
            "ab ca. Budget investieren",
            "Das Netzwerk gewinnt Kunden",
            "Mitglieder bleiben länger",
            "10-jährige Gerätemiete",
            '"@type":"Service"',
        ],
    },
    "fr/index.html": {
        "marker": "Club pilote en préparation",
        "forbidden": [
            "Est-ce vraiment un investissement passif ?",
            "Oui. Le système et le réseau gèrent le club",
            "Le réseau exploite aussi ses propres salles.",
            "Les propres salles Oaklane Gym",
            "La salle fonctionne seule",
            "Pilote automatique complet",
            "Tout ce dont une salle a besoin, en un seul pack",
            "Paiements, virements, facturation et règlements automatisés",
            "L’application adhérents et le tableau de bord investisseur",
            "Un lancement rapide avec un responsable développement",
            "une activité qui tourne sans votre travail quotidien",
            "environ Budget ou plus",
            "Le réseau acquiert les clients",
            "Les adhérents restent plus longtemps",
            "location des équipements pendant 10 ans",
            '"@type":"Service"',
        ],
    },
    "ua/index.html": {
        "marker": "Пілотний клуб готується",
        "forbidden": [
            "Це справді пасивна інвестиція?",
            "Так. Клубом керують система й мережа:",
            "Мережа також веде власні клуби.",
            "Власні клуби Oaklane Gym працюють",
            "Клуб працює сам",
            "Повний автопілот",
            "Усе, що потрібно клубу, в одному пакеті",
            "Застосунок для клієнтів і панель інвестора",
            "Швидкий запуск клубу з менеджером з розвитку мережі",
            "бізнес, який працює без вашої щоденної участі",
            "Мережа залучає клієнтів",
            "Учасники залишаються довше",
            "оренда обладнання на 10 років",
            '"@type":"Service"',
        ],
    },
}


def main() -> int:
    errors: list[str] = []
    for relative, rules in PAGES.items():
        path = ROOT / relative
        content = path.read_text(encoding="utf-8")
        marker = str(rules["marker"])
        if marker not in content:
            errors.append(f"{relative}: missing pre-launch marker: {marker!r}")
        for phrase in rules["forbidden"]:  # type: ignore[index]
            if phrase in content:
                errors.append(f"{relative}: prohibited pre-launch claim: {phrase!r}")

    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print(f"OK: pre-launch claim guard passed for {len(PAGES)} locale home pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
