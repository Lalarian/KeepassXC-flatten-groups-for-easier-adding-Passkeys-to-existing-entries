#!/usr/bin/env python3
"""Move every KeePassXC entry directly into KeePassXC-Browser Passwords.

The source database is never modified. The transformed database is saved to a
new KDBX file. Run first with --dry-run to inspect the planned changes.

Dependency: pykeepass (python -m pip install pykeepass)
"""

from __future__ import annotations

import argparse
import getpass
import shutil
import sys
from pathlib import Path

try:
    from pykeepass import PyKeePass
except ImportError:
    print("Fehler: pykeepass ist nicht installiert. Installiere es mit: python -m pip install pykeepass", file=sys.stderr)
    raise SystemExit(2)

TARGET_GROUP = "KeePassXC-Browser Passwords"


def group_depth(group) -> int:
    """Return nesting depth using parent references (pykeepass has no .level)."""
    depth = 0
    parent = group.parentgroup
    while parent is not None:
        depth += 1
        parent = parent.parentgroup
    return depth


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            f"Alle Einträge direkt in die Gruppe {TARGET_GROUP!r} verschieben; "
            "die bisherige direkte Gruppe in 'Category' speichern."
        )
    )
    parser.add_argument("database", help="Pfad zur Quelldatei .kdbx")
    parser.add_argument("output", help="Pfad für die neue .kdbx-Datei (darf noch nicht existieren)")
    parser.add_argument("--keyfile", help="Optionaler Pfad zur Schlüsseldatei")
    parser.add_argument("--property", default="Category", help="Eigenschaftsname (Standard: Category)")
    parser.add_argument("--dry-run", action="store_true", help="Nur Änderungen anzeigen; keine Ausgabedatei erzeugen")
    parser.add_argument(
        "--allow-existing-output",
        action="store_true",
        help="Vorhandene Ausgabedatei überschreiben (standardmäßig verboten; vorher wird .bak erstellt)",
    )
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
    if keyfile and not keyfile.is_file():
        print(f"Fehler: Schlüsseldatei nicht gefunden: {keyfile}", file=sys.stderr)
        return 2
    if output.exists() and not args.allow_existing_output:
        print(f"Fehler: Ausgabedatei existiert bereits: {output}\nNutze einen anderen Namen oder --allow-existing-output.", file=sys.stderr)
        return 2

    password = getpass.getpass("KeePassXC-Datenbankpasswort: ")
    try:
        kp = PyKeePass(str(source), password=password, keyfile=str(keyfile) if keyfile else None)
    except Exception as exc:
        print(f"Datenbank konnte nicht geöffnet werden: {exc}", file=sys.stderr)
        return 1

    root = kp.root_group
    matches = [group for group in kp.groups if group != root and group.name == TARGET_GROUP]
    root_matches = [group for group in matches if group.parentgroup == root]
    if len(root_matches) > 1 or (not root_matches and len(matches) > 1):
        print(f"Fehler: Mehrere Gruppen namens {TARGET_GROUP!r} gefunden; bitte erst manuell eindeutig machen.", file=sys.stderr)
        return 2

    target = root_matches[0] if root_matches else (matches[0] if matches else None)
    if target is None:
        # In dry-run, describe the group that would be created without modifying anything.
        print(f"Zielgruppe {TARGET_GROUP!r} ist nicht vorhanden und wird neu angelegt.")

    entries = [(entry, entry.group.name if entry.group != root else root.name) for entry in list(kp.entries)]
    print(f"Einträge insgesamt: {len(entries)}")
    print(f"Eigenschaft: {args.property!r}")
    print(f"Zielgruppe: {TARGET_GROUP!r} (direkt unter Root)")
    print("Geplante Änderungen:")
    for entry, old_group_name in entries:
        print(f"  {entry.title or '(ohne Titel)'} — Kategorie={old_group_name!r} → {TARGET_GROUP}")

    if args.dry_run:
        print("\nPrüflauf beendet; es wurde nichts geändert und keine Datei geschrieben.")
        return 0

    if output.exists() and args.allow_existing_output:
        backup = output.with_name(output.name + ".bak")
        if backup.exists():
            print(f"Fehler: Sicherung existiert bereits: {backup}; breche ab.", file=sys.stderr)
            return 2
        shutil.copy2(output, backup)
        print(f"Vorhandene Ausgabedatei gesichert als: {backup}")

    try:
        if target is None:
            target = kp.add_group(destination_group=root, group_name=TARGET_GROUP)
        elif target.parentgroup != root:
            # Keep the special group but make it a direct child of the database root.
            kp.move_group(target, root)

        for entry, old_group_name in entries:
            entry.set_custom_property(args.property, old_group_name)
            kp.move_entry(entry, target)

        # Remove every other group bottom-up; the target itself is retained.
        groups = [group for group in list(kp.groups) if group != root and group != target]
        groups.sort(key=group_depth, reverse=True)
        for group in groups:
            kp.delete_group(group)

        kp.save(str(output))
    except Exception as exc:
        try:
            if output.exists():
                output.unlink()
        except OSError:
            pass
        print(f"Fehler beim Umstrukturieren/Speichern: {exc}", file=sys.stderr)
        print("Die Quelldatei wurde nicht verändert.", file=sys.stderr)
        return 1

    print(f"Fertig. Neue Datenbank: {output}")
    print("Öffne die neue Datei in KeePassXC und prüfe Stichproben, bevor du die alte Datenbank ersetzt.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
