#!/usr/bin/env python3
"""Regroup KeePassXC entries using their custom property 'Category'.

For each distinct Category value, entries are moved directly into a root-level
KeePassXC group of that name. The Category property is then removed. The source
KDBX is never modified; output is written to a new file. Run --dry-run first.

This reconstructs group names only, not former nested group paths.
Dependency: python -m pip install pykeepass
"""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

try:
    from pykeepass import PyKeePass
except ImportError:
    print("Fehler: pykeepass ist nicht installiert. Installiere es mit: python -m pip install pykeepass", file=sys.stderr)
    raise SystemExit(2)

PROPERTY = "Category"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gruppiert Einträge anhand ihrer benutzerdefinierten Eigenschaft 'Category' neu."
    )
    parser.add_argument("database", help="Pfad zur KDBX-Quelldatei")
    parser.add_argument("output", help="Pfad für die neu gruppierte KDBX-Datei (darf noch nicht existieren)")
    parser.add_argument("--keyfile", help="Optionaler Pfad zur Schlüsseldatei")
    parser.add_argument("--dry-run", action="store_true", help="Nur Änderungen anzeigen; keine Ausgabedatei erzeugen")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    source = Path(args.database).expanduser().resolve()
    output = Path(args.output).expanduser().resolve()
    keyfile = Path(args.keyfile).expanduser().resolve() if args.keyfile else None

    if not source.is_file():
        print(f"Fehler: Quelldatei nicht gefunden: {source}", file=sys.stderr)
        return 2
    if source == output:
        print("Fehler: Ausgabe muss eine andere Datei als die Quelldatei sein.", file=sys.stderr)
        return 2
    if output.exists():
        print(f"Fehler: Ausgabedatei existiert bereits: {output}", file=sys.stderr)
        return 2
    if keyfile and not keyfile.is_file():
        print(f"Fehler: Schlüsseldatei nicht gefunden: {keyfile}", file=sys.stderr)
        return 2

    password = getpass.getpass("KeePassXC-Datenbankpasswort: ")
    try:
        kp = PyKeePass(str(source), password=password, keyfile=str(keyfile) if keyfile else None)
    except Exception as exc:
        print(f"Datenbank konnte nicht geöffnet werden: {exc}", file=sys.stderr)
        return 1

    # Fail closed if any entry lacks a usable Category. This avoids silently
    # leaving some entries in the flattened catch-all group or at the root.
    entries_by_category: dict[str, list] = {}
    missing = []
    for entry in kp.entries:
        props = entry.custom_properties
        value = props.get(PROPERTY)
        if value is None or not str(value).strip():
            missing.append(entry.title or "(ohne Titel)")
            continue
        category = str(value)
        entries_by_category.setdefault(category, []).append(entry)

    if missing:
        print(f"Abbruch: Bei {len(missing)} Einträgen fehlt eine nichtleere Eigenschaft {PROPERTY!r}:", file=sys.stderr)
        for title in missing:
            print(f"  {title}", file=sys.stderr)
        print("Es wurde nichts gespeichert. Ergänze Category oder entferne diese Einträge bewusst aus der Quelldatei.", file=sys.stderr)
        return 2

    root = kp.root_group
    # Reuse only matching direct children of the root. Names are treated as
    # literal group names; a slash in a value does not create nested groups.
    root_groups: dict[str, list] = {}
    for group in kp.groups:
        if group != root and group.parentgroup == root:
            root_groups.setdefault(group.name, []).append(group)

    duplicates = [name for name, groups in root_groups.items() if len(groups) > 1 and name in entries_by_category]
    if duplicates:
        print("Abbruch: Mehrere gleichnamige Root-Gruppen für diese Kategorien gefunden:", file=sys.stderr)
        for name in duplicates:
            print(f"  {name}", file=sys.stderr)
        print("Bitte diese Gruppen in KeePassXC zuerst eindeutig benennen.", file=sys.stderr)
        return 2

    print(f"Einträge insgesamt und neu zu gruppieren: {sum(map(len, entries_by_category.values()))}")
    print(f"Verschiedene Kategorien: {len(entries_by_category)}")
    print("Geplante Zuordnung:")
    for category in sorted(entries_by_category, key=str.casefold):
        group_state = "vorhandene Gruppe verwenden" if root_groups.get(category) else "Gruppe neu anlegen"
        print(f"  {category!r} ({len(entries_by_category[category])} Einträge; {group_state})")
        for entry in entries_by_category[category]:
            print(f"    - {entry.title or '(ohne Titel)'}")

    if args.dry_run:
        print("\nPrüflauf beendet; es wurde nichts geändert und keine Datei geschrieben.")
        return 0

    try:
        destinations = {}
        for category in entries_by_category:
            existing = root_groups.get(category, [])
            if existing:
                destinations[category] = existing[0]
            else:
                destinations[category] = kp.add_group(destination_group=root, group_name=category)

        for category, entries in entries_by_category.items():
            destination = destinations[category]
            for entry in entries:
                kp.move_entry(entry, destination)
                entry.delete_custom_property(PROPERTY)

        kp.save(str(output))
    except Exception as exc:
        try:
            if output.exists():
                output.unlink()
        except OSError:
            pass
        print(f"Fehler beim Neu-Gruppieren/Speichern: {exc}", file=sys.stderr)
        print("Die Quelldatei wurde nicht verändert.", file=sys.stderr)
        return 1

    print(f"Fertig. Neu gruppierte Datenbank: {output}")
    print("Öffne die Ausgabedatei in KeePassXC und prüfe die Gruppen und Einträge; das Original bleibt unverändert.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
