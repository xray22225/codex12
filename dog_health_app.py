"""Dog Health Management App.

This module provides a small command-line application that helps
pet owners keep track of their dog's health.  Information is stored
in a JSON file so that it can be reused between runs without
requiring a dedicated database.

Key features
============
* Register multiple dogs.
* Record weight measurements, vaccinations, medications and vet visits.
* Generate a quick health summary with reminders for upcoming tasks.

Usage
=====
Run the module with ``python dog_health_app.py``.  The application
will present a text based menu that guides you through the available
operations.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


DEFAULT_STORAGE = Path("dog_health_data.json")


def _today() -> _dt.date:
    """Return today's date.

    This helper exists to make it easier to test time sensitive logic.
    """

    return _dt.date.today()


def parse_date(date_text: str) -> _dt.date:
    """Parse an ISO formatted date string.

    Args:
        date_text: A string in ``YYYY-MM-DD`` format.

    Returns:
        A :class:`datetime.date` instance.

    Raises:
        ValueError: If the provided text cannot be parsed.
    """

    return _dt.date.fromisoformat(date_text)


def date_to_str(value: _dt.date) -> str:
    """Return a ISO string for ``value``."""

    return value.isoformat()


@dataclass
class VaccinationRecord:
    vaccine: str
    date: _dt.date
    next_due: Optional[_dt.date] = None

    @classmethod
    def from_dict(cls, payload: Dict[str, str]) -> "VaccinationRecord":
        return cls(
            vaccine=payload["vaccine"],
            date=parse_date(payload["date"]),
            next_due=parse_date(payload["next_due"]) if payload.get("next_due") else None,
        )

    def to_dict(self) -> Dict[str, Optional[str]]:
        return {
            "vaccine": self.vaccine,
            "date": date_to_str(self.date),
            "next_due": date_to_str(self.next_due) if self.next_due else None,
        }


@dataclass
class MedicationRecord:
    name: str
    dosage: str
    start_date: _dt.date
    end_date: Optional[_dt.date] = None

    @classmethod
    def from_dict(cls, payload: Dict[str, str]) -> "MedicationRecord":
        return cls(
            name=payload["name"],
            dosage=payload["dosage"],
            start_date=parse_date(payload["start_date"]),
            end_date=parse_date(payload["end_date"]) if payload.get("end_date") else None,
        )

    def to_dict(self) -> Dict[str, Optional[str]]:
        return {
            "name": self.name,
            "dosage": self.dosage,
            "start_date": date_to_str(self.start_date),
            "end_date": date_to_str(self.end_date) if self.end_date else None,
        }


@dataclass
class VetVisit:
    date: _dt.date
    reason: str
    notes: str = ""

    @classmethod
    def from_dict(cls, payload: Dict[str, str]) -> "VetVisit":
        return cls(
            date=parse_date(payload["date"]),
            reason=payload["reason"],
            notes=payload.get("notes", ""),
        )

    def to_dict(self) -> Dict[str, str]:
        return {
            "date": date_to_str(self.date),
            "reason": self.reason,
            "notes": self.notes,
        }


@dataclass
class WeightEntry:
    date: _dt.date
    weight_kg: float

    @classmethod
    def from_dict(cls, payload: Dict[str, str]) -> "WeightEntry":
        return cls(
            date=parse_date(payload["date"]),
            weight_kg=float(payload["weight_kg"]),
        )

    def to_dict(self) -> Dict[str, str]:
        return {
            "date": date_to_str(self.date),
            "weight_kg": f"{self.weight_kg:.2f}",
        }


@dataclass
class DogProfile:
    name: str
    breed: Optional[str] = None
    birthdate: Optional[_dt.date] = None
    notes: str = ""
    weight_history: List[WeightEntry] = field(default_factory=list)
    vaccinations: List[VaccinationRecord] = field(default_factory=list)
    medications: List[MedicationRecord] = field(default_factory=list)
    vet_visits: List[VetVisit] = field(default_factory=list)

    @classmethod
    def from_dict(cls, payload: Dict[str, object]) -> "DogProfile":
        birthdate = payload.get("birthdate")
        return cls(
            name=payload["name"],
            breed=payload.get("breed"),
            birthdate=parse_date(birthdate) if birthdate else None,
            notes=payload.get("notes", ""),
            weight_history=[WeightEntry.from_dict(item) for item in payload.get("weight_history", [])],
            vaccinations=[VaccinationRecord.from_dict(item) for item in payload.get("vaccinations", [])],
            medications=[MedicationRecord.from_dict(item) for item in payload.get("medications", [])],
            vet_visits=[VetVisit.from_dict(item) for item in payload.get("vet_visits", [])],
        )

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "breed": self.breed,
            "birthdate": date_to_str(self.birthdate) if self.birthdate else None,
            "notes": self.notes,
            "weight_history": [entry.to_dict() for entry in self.weight_history],
            "vaccinations": [record.to_dict() for record in self.vaccinations],
            "medications": [record.to_dict() for record in self.medications],
            "vet_visits": [visit.to_dict() for visit in self.vet_visits],
        }


class DogHealthManager:
    """Main class responsible for storing and retrieving dog health data."""

    def __init__(self, storage_path: Path = DEFAULT_STORAGE):
        self.storage_path = Path(storage_path)
        self.dogs: Dict[str, DogProfile] = {}
        self._load()

    # ------------------------------------------------------------------
    # Storage handling
    def _load(self) -> None:
        if not self.storage_path.exists():
            self.dogs = {}
            return

        with self.storage_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        self.dogs = {name: DogProfile.from_dict(info) for name, info in payload.items()}

    def save(self) -> None:
        data = {name: profile.to_dict() for name, profile in self.dogs.items()}
        with self.storage_path.open("w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)

    # ------------------------------------------------------------------
    # CRUD operations
    def register_dog(
        self,
        name: str,
        breed: Optional[str] = None,
        birthdate: Optional[_dt.date] = None,
        notes: str = "",
    ) -> None:
        if name in self.dogs:
            raise ValueError(f"Dog '{name}' already registered.")
        self.dogs[name] = DogProfile(name=name, breed=breed, birthdate=birthdate, notes=notes)
        self.save()

    def _get_dog(self, name: str) -> DogProfile:
        if name not in self.dogs:
            raise KeyError(f"Dog '{name}' is not registered.")
        return self.dogs[name]

    def record_weight(self, name: str, date: _dt.date, weight_kg: float) -> None:
        dog = self._get_dog(name)
        dog.weight_history.append(WeightEntry(date=date, weight_kg=weight_kg))
        dog.weight_history.sort(key=lambda entry: entry.date)
        self.save()

    def record_vaccination(
        self,
        name: str,
        vaccine: str,
        date: _dt.date,
        next_due: Optional[_dt.date] = None,
    ) -> None:
        dog = self._get_dog(name)
        dog.vaccinations.append(VaccinationRecord(vaccine=vaccine, date=date, next_due=next_due))
        dog.vaccinations.sort(key=lambda record: record.date)
        self.save()

    def record_medication(
        self,
        name: str,
        medication: str,
        dosage: str,
        start_date: _dt.date,
        end_date: Optional[_dt.date] = None,
    ) -> None:
        dog = self._get_dog(name)
        dog.medications.append(
            MedicationRecord(name=medication, dosage=dosage, start_date=start_date, end_date=end_date)
        )
        dog.medications.sort(key=lambda record: record.start_date)
        self.save()

    def record_vet_visit(self, name: str, date: _dt.date, reason: str, notes: str = "") -> None:
        dog = self._get_dog(name)
        dog.vet_visits.append(VetVisit(date=date, reason=reason, notes=notes))
        dog.vet_visits.sort(key=lambda visit: visit.date)
        self.save()

    # ------------------------------------------------------------------
    # Reporting
    def list_dogs(self) -> List[str]:
        return sorted(self.dogs)

    def health_summary(self, name: str) -> str:
        dog = self._get_dog(name)
        lines = [f"Health summary for {dog.name}"]
        if dog.breed:
            lines.append(f"Breed: {dog.breed}")
        if dog.birthdate:
            age = (_today() - dog.birthdate).days // 365
            lines.append(f"Age: {age} years")
        if dog.notes:
            lines.append(f"Notes: {dog.notes}")

        lines.append("\nWeight history:")
        if dog.weight_history:
            for entry in dog.weight_history[-5:]:
                lines.append(f"  - {entry.date:%Y-%m-%d}: {entry.weight_kg:.1f} kg")
        else:
            lines.append("  No weight entries recorded.")

        lines.append("\nVaccinations:")
        if dog.vaccinations:
            for record in dog.vaccinations:
                next_due = f", next due {record.next_due:%Y-%m-%d}" if record.next_due else ""
                lines.append(f"  - {record.vaccine} on {record.date:%Y-%m-%d}{next_due}")
        else:
            lines.append("  No vaccinations recorded.")

        lines.append("\nMedications:")
        if dog.medications:
            for record in dog.medications:
                period = f" until {record.end_date:%Y-%m-%d}" if record.end_date else " (ongoing)"
                lines.append(f"  - {record.name} ({record.dosage}) starting {record.start_date:%Y-%m-%d}{period}")
        else:
            lines.append("  No medications recorded.")

        lines.append("\nVet visits:")
        if dog.vet_visits:
            for visit in dog.vet_visits[-5:]:
                note = f" - {visit.notes}" if visit.notes else ""
                lines.append(f"  - {visit.date:%Y-%m-%d}: {visit.reason}{note}")
        else:
            lines.append("  No vet visits recorded.")

        reminders = self.upcoming_tasks(dog)
        if reminders:
            lines.append("\nUpcoming reminders:")
            lines.extend(f"  - {reminder}" for reminder in reminders)

        return "\n".join(lines)

    def upcoming_tasks(self, dog: DogProfile, window_days: int = 30) -> List[str]:
        today = _today()
        future_limit = today + _dt.timedelta(days=window_days)
        reminders: List[str] = []

        for record in dog.vaccinations:
            if record.next_due and today <= record.next_due <= future_limit:
                reminders.append(
                    f"Vaccine '{record.vaccine}' due on {record.next_due:%Y-%m-%d}."
                )

        # Highlight weight changes larger than 10% over the most recent two entries.
        if len(dog.weight_history) >= 2:
            last_weight = dog.weight_history[-1].weight_kg
            previous_weight = dog.weight_history[-2].weight_kg
            change = last_weight - previous_weight
            if previous_weight > 0:
                change_percentage = abs(change) / previous_weight
                if change_percentage >= 0.1:
                    direction = "gain" if change > 0 else "loss"
                    reminders.append(
                        f"Weight {direction} of {abs(change):.1f} kg detected between the last two measurements."
                    )

        # Flag medications that are about to end.
        for medication in dog.medications:
            if medication.end_date and today <= medication.end_date <= future_limit:
                reminders.append(
                    f"Medication '{medication.name}' ends on {medication.end_date:%Y-%m-%d}."
                )

        return reminders


def clear_screen() -> None:
    """Clear the terminal screen for better readability."""

    command = "cls" if os.name == "nt" else "clear"
    os.system(command)


def prompt(prompt_text: str) -> str:
    """Input wrapper to allow unit tests to patch easily."""

    return input(prompt_text)


def prompt_date(prompt_text: str) -> Optional[_dt.date]:
    while True:
        date_text = prompt(prompt_text + " (YYYY-MM-DD or leave blank): ")
        if not date_text:
            return None
        try:
            return parse_date(date_text)
        except ValueError:
            print("Invalid date format. Please use YYYY-MM-DD.")


def prompt_float(prompt_text: str) -> float:
    while True:
        text = prompt(prompt_text + ": ")
        try:
            return float(text)
        except ValueError:
            print("Please enter a valid number.")


def main() -> None:
    manager = DogHealthManager()

    while True:
        clear_screen()
        print("Dog Health Manager")
        print("===================\n")
        print("1. Register a dog")
        print("2. Record weight")
        print("3. Record vaccination")
        print("4. Record medication")
        print("5. Record vet visit")
        print("6. Show health summary")
        print("7. List registered dogs")
        print("0. Exit")

        choice = prompt("\nChoose an option: ")

        try:
            if choice == "1":
                name = prompt("Dog's name: ")
                breed = prompt("Breed (optional): ") or None
                birthdate = prompt_date("Birthdate")
                notes = prompt("Notes (optional): ")
                manager.register_dog(name=name, breed=breed, birthdate=birthdate, notes=notes)
                print(f"Registered {name}.")
            elif choice == "2":
                name = prompt("Dog's name: ")
                date = prompt_date("Date") or _today()
                weight = prompt_float("Weight in kg")
                manager.record_weight(name=name, date=date, weight_kg=weight)
                print("Weight recorded.")
            elif choice == "3":
                name = prompt("Dog's name: ")
                vaccine = prompt("Vaccine name: ")
                date = prompt_date("Date") or _today()
                next_due = prompt_date("Next due date")
                manager.record_vaccination(name=name, vaccine=vaccine, date=date, next_due=next_due)
                print("Vaccination recorded.")
            elif choice == "4":
                name = prompt("Dog's name: ")
                medication = prompt("Medication name: ")
                dosage = prompt("Dosage instructions: ")
                start_date = prompt_date("Start date") or _today()
                end_date = prompt_date("End date")
                manager.record_medication(
                    name=name,
                    medication=medication,
                    dosage=dosage,
                    start_date=start_date,
                    end_date=end_date,
                )
                print("Medication recorded.")
            elif choice == "5":
                name = prompt("Dog's name: ")
                date = prompt_date("Visit date") or _today()
                reason = prompt("Reason for visit: ")
                notes = prompt("Notes (optional): ")
                manager.record_vet_visit(name=name, date=date, reason=reason, notes=notes)
                print("Vet visit recorded.")
            elif choice == "6":
                name = prompt("Dog's name: ")
                print("\n" + manager.health_summary(name))
            elif choice == "7":
                dogs = manager.list_dogs()
                if dogs:
                    print("Registered dogs:")
                    for dog_name in dogs:
                        print(f"  - {dog_name}")
                else:
                    print("No dogs registered yet.")
            elif choice == "0":
                print("Goodbye!")
                break
            else:
                print("Unknown option. Please try again.")
        except (ValueError, KeyError) as exc:
            print(f"Error: {exc}")

        input("\nPress Enter to continue...")


if __name__ == "__main__":
    main()

