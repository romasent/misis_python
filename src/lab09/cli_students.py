import argparse
import sys
from pathlib import Path

from src.lab08.models import format_student, make_student
from src.lab09.group import (
    add_student,
    find_students,
    list_students,
    remove_student,
    update_student,
)

DEFAULT_DB_PATH = Path("data/lab09/students.csv")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cli_students",
        description="CLI-утилита для управления базой данных студентов в CSV.",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Путь к CSV-файлу хранилища (по умолчанию: data/lab09/students.csv)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True, help="Доступные команды")

    # Команда add
    add_parser = subparsers.add_parser("add", help="Добавить нового студента")
    add_parser.add_argument("--fio", required=True, help="ФИО студента")
    add_parser.add_argument("--birthdate", required=True, help="Дата рождения (YYYY-MM-DD)")
    add_parser.add_argument("--group", required=True, help="Учебная группа")
    add_parser.add_argument("--gpa", type=float, required=True, help="Средний балл (0..5)")

    # Команда list
    list_parser = subparsers.add_parser("list", help="Вывести список студентов")
    list_parser.add_argument(
        "--sort",
        choices=["fio", "gpa"],
        default=None,
        help="Поле сортировки (fio или gpa)",
    )

    # Команда find
    find_parser = subparsers.add_parser("find", help="Найти студентов по подстроке в ФИО")
    find_parser.add_argument("--q", required=True, help="Подстрока для поиска")

    # Команда remove
    remove_parser = subparsers.add_parser("remove", help="Удалить студента по точному ФИО")
    remove_parser.add_argument("--fio", required=True, help="ФИО студента для удаления")

    # Команда update
    update_parser = subparsers.add_parser("update", help="Обновить данные существующего студента")
    update_parser.add_argument("--fio", required=True, help="ФИО студента для поиска")
    update_parser.add_argument("--gpa", type=float, default=None, help="Новый средний балл")
    update_parser.add_argument("--group", default=None, help="Новая группа")
    update_parser.add_argument("--birthdate", default=None, help="Новая дата рождения (YYYY-MM-DD)")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "add":
            student = make_student(
                fio=args.fio,
                birthdate=args.birthdate,
                group=args.group,
                gpa=args.gpa,
            )
            add_student(args.db, student)
            print(f"Добавлен: {format_student(student)}")

        elif args.command == "list":
            students = list_students(args.db, sort_by=args.sort)
            if not students:
                print("Список студентов пуст.")
            else:
                for student in students:
                    print(format_student(student))

        elif args.command == "find":
            found = find_students(args.db, args.q)
            if not found:
                print("Совпадений не найдено.")
            else:
                for student in found:
                    print(format_student(student))

        elif args.command == "remove":
            deleted = remove_student(args.db, args.fio)
            print(f"Удалено записей: {deleted}")

        elif args.command == "update":
            fields_to_update = {}
            if args.gpa is not None:
                fields_to_update["gpa"] = args.gpa
            if args.group is not None:
                fields_to_update["group"] = args.group
            if args.birthdate is not None:
                fields_to_update["birthdate"] = args.birthdate

            if not fields_to_update:
                raise ValueError(
                    "Не указано ни одного поля для обновления (--gpa, --group или --birthdate)"
                )

            updated = update_student(args.db, args.fio, **fields_to_update)
            if updated:
                print(f"Запись для '{args.fio}' успешно обновлена.")
            else:
                print(f"Студент '{args.fio}' не найден.")

    except (ValueError, KeyError, FileNotFoundError) as err:
        print(f"Ошибка: {err}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())