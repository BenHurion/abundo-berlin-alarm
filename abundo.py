import json
import os
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup

URL = "https://abundolive.de/top-events"
DATEI = Path("bekannte_events.json")


def telegram_nachricht(text):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]

    antwort = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": text},
        timeout=20,
    )
    antwort.raise_for_status()


def veranstaltungen_laden():
    antwort = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30,
    )
    antwort.raise_for_status()

    soup = BeautifulSoup(antwort.text, "html.parser")

    # Auf dieser Seite stehen Berliner Veranstaltungen
    # im Abschnitt "Neue Events in Berlin".
    titel = soup.find(
        string=re.compile(r"Neue Events in Berlin", re.I)
    )

    if not titel:
        raise RuntimeError("Berliner Eventliste nicht gefunden")

    bereich = titel.find_parent(["h1", "h2", "h3", "h4"])

    if not bereich:
        raise RuntimeError("Eventbereich nicht gefunden")

    events = {}

    for element in bereich.find_all_next(["h3"]):
        name = element.get_text(" ", strip=True)

        if not name:
            continue

        # Begrenzung auf die erste Berliner Eventliste
        if len(events) >= 9:
            break

        if name not in events:
            events[name] = name

    if not events:
        raise RuntimeError("Keine Veranstaltungen gefunden")

    return events


def main():
    aktuelle_events = veranstaltungen_laden()

    if not DATEI.exists():
        DATEI.write_text(
            json.dumps(
                list(aktuelle_events),
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        print("Erste Prüfung: Veranstaltungen gespeichert.")
        return

    bekannte = set(
        json.loads(DATEI.read_text(encoding="utf-8"))
    )

    neue = [
        name
        for name in aktuelle_events
        if name not in bekannte
    ]

    for name in neue:
        telegram_nachricht(
            "🎭 Neues Abundo-Angebot in Berlin!\n\n"
            f"{name}\n\n"
            f"🔗 {URL}"
        )
        print("Gemeldet:", name)

    bekannte.update(aktuelle_events)

    DATEI.write_text(
        json.dumps(
            sorted(bekannte),
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"Prüfung abgeschlossen. Neue Angebote: {len(neue)}")


if __name__ == "__main__":
    main()
