import csv
from pathlib import Path

from src.lab08.models import STUDENT_FIELDS, student_from_dict, validate_student

HEADER = STUDENT_FIELDS


def ensure_storage(path: str | Path) -> None:
    """Создаёт CSV-файл с заголовком и родительские каталоги, если файл ещё не существует."""
    file_path = Path(path)
    if not file_path.exists():
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with file_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=HEADER)
            writer.writeheader()


def load_students(path: str | Path) -> list[dict]:
    """Читает все записи студентов из CSV-файла и валидирует их."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Файл хранилища не найден: {file_path}")

    with file_path.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None or set(reader.fieldnames) != set(HEADER):
            raise ValueError(
                f"Неверный заголовок CSV. Ожидались колонки {HEADER}, получено: {reader.fieldnames}"
            )

        students: list[dict] = []
        for line_num, row in enumerate(reader, start=2):
            if None in row or any(val is None for val in row.values()):
                raise ValueError(
                    f"Строка {line_num}: несоответствие количества колонок заголовку"
                )

            raw_gpa = row["gpa"].strip() if isinstance(row["gpa"], str) else row["gpa"]
            try:
                parsed_gpa = float(raw_gpa)
            except (ValueError, TypeError) as err:
                raise ValueError(
                    f"Строка {line_num}: поле 'gpa' должно быть числом, получено '{row['gpa']}'"
                ) from err

            record_data = {
                "fio": row["fio"],
                "birthdate": row["birthdate"],
                "group": row["group"],
                "gpa": parsed_gpa,
            }
            try:
                student = student_from_dict(record_data)
            except ValueError as err:
                raise ValueError(f"Строка {line_num}: {err}") from err

            students.append(student)

    return students


def save_students(path: str | Path, students: list[dict]) -> None:
    """Полностью перезаписывает CSV-файл валидированным списком студентов."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    validated_rows: list[dict] = []
    for student in students:
        validate_student(student)
        validated_rows.append(
            {
                "fio": student["fio"],
                "birthdate": student["birthdate"],
                "group": student["group"],
                "gpa": float(student["gpa"]),
            }
        )

    with file_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=HEADER)
        writer.writeheader()
        writer.writerows(validated_rows)


def add_student(path: str | Path, student: dict) -> None:
    """Валидирует запись студента и добавляет её в хранилище."""
    validate_student(student)
    ensure_storage(path)
    students = load_students(path)
    students.append(
        {
            "fio": student["fio"].strip(),
            "birthdate": student["birthdate"],
            "group": student["group"].strip(),
            "gpa": float(student["gpa"]),
        }
    )
    save_students(path, students)


def list_students(path: str | Path, sort_by: str | None = None) -> list[dict]:
    """Возвращает список студентов, опционально отсортированный по 'fio' или 'gpa'."""
    if sort_by not in (None, "fio", "gpa"):
        raise ValueError(
            f"Неподдерживаемое поле сортировки: '{sort_by}'. Допустимо: None, 'fio', 'gpa'"
        )

    students = load_students(path)
    if sort_by == "fio":
        return sorted(students, key=lambda s: s["fio"].lower())
    if sort_by == "gpa":
        return sorted(students, key=lambda s: s["gpa"], reverse=True)
    return students


def find_students(path: str | Path, substr: str) -> list[dict]:
    """Ищет всех студентов, у которых substr входит в ФИО без учёта регистра."""
    query = substr.strip().lower()
    students = load_students(path)
    return [student for student in students if query in student["fio"].lower()]


def remove_student(path: str | Path, fio: str) -> int:
    """Удаляет все записи с точным совпадением ФИО и возвращает количество удалённых."""
    target_fio = fio.strip()
    students = load_students(path)
    remaining = [student for student in students if student["fio"] != target_fio]
    removed_count = len(students) - len(remaining)

    if removed_count > 0:
        save_students(path, remaining)

    return removed_count


def update_student(path: str | Path, fio: str, **fields) -> bool:
    """Обновляет поля первой найденной записи с указанным ФИО."""
    unknown_keys = set(fields.keys()) - set(STUDENT_FIELDS)
    if unknown_keys:
        raise KeyError(f"Неизвестные поля для обновления: {unknown_keys}")

    target_fio = fio.strip()
    students = load_students(path)

    for index, student in enumerate(students):
        if student["fio"] == target_fio:
            updated = student.copy()
            for key, value in fields.items():
                if key == "gpa" and isinstance(value, int) and not isinstance(value, bool):
                    updated[key] = float(value)
                elif key in ("fio", "group") and isinstance(value, str):
                    updated[key] = value.strip()
                else:
                    updated[key] = value

            validate_student(updated)
            students[index] = updated
            save_students(path, students)
            return True

    return False