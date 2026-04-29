import pandas as pd

import engine

# Вернуться в главное меню (не завершая программу)
_BACK = frozenset(
    {
        "",
        "м",
        "меню",
        "назад",
        "..",
        "-",
        "0",  # в подрежимах «0» = назад; в главном меню «0» обрабатывается отдельно
    }
)

# Полностью выйти из программы (из главного меню или если явно ввели в запросе)
_QUIT = frozenset({"выход", "exit", "quit", "q"})


def _is_back(s: str) -> bool:
    return s.strip().lower() in _BACK


def _line(prompt: str) -> str:
    return input(prompt).strip()


def _divider() -> None:
    print("-" * 48)


def _print_main_menu() -> None:
    print()
    _divider()
    print("  ГЛАВНОЕ МЕНЮ")
    _divider()
    print("  1  Рекомендация по запросу (топ-5: очки и % от лидера)")
    print("  2  Поиск по имени")
    print("  3  Топ слабых покемонов")
    print("  4  Оставить отзыв")
    print("  5  Фильтр по диапазону характеристики")
    print("  6  Выгрузить статистику в CSV")
    print("  0  Выход из программы")
    _divider()
    print("  Подрежим: пустой Enter, «меню», «назад» или «..» — выход в это меню")
    print("  Веб: python app.py")
    _divider()


def print_recommendation_block(query: str) -> None:
    results = engine.recommend(query, top_k=5)
    if not results:
        print("Нет данных.")
        return
    print(f"\nЗапрос: {query!r}\nТоп-5:")
    if engine.is_vague_recommendation_query(query):
        print("  [!] Я тут слов не распознал / запрос короткий — список почти как рандом\n")
    print(
        "  Очки — то что набралось по if-ам в коде + random в конце как в лекции.\n"
        "  % от лидера — делим на самый большой балл среди всех покемонов в этом прогоне, у первого в таблице 100.\n"
    )
    for i, p in enumerate(results, 1):
        t2 = p["type2"] or ""
        print(f"  {i}. {p['name'].upper()}")
        print(f"     Тип: {p['type1']} {t2}".strip())
        print(
            f"     HP {p['hp']} | Атака {p['attack']} | Защита {p['defense']} | "
            f"Сп.атк {p['sp_attack']} | Сп.защ {p['sp_defense']} | Скорость {p['speed']}"
        )
        print(f"     Очки: {p['score']:.1f}  |  % от лидера: {p['percent']:.1f}%\n")


def loop_recommendations() -> None:
    print("\n>>> Режим рекомендаций")
    print(engine.RECOMMENDATION_INPUT_HELP)
    print("    «случайный» — один случайный покемон")
    print("    Enter / меню / назад — в главное меню\n")
    while True:
        q = _line("Запрос> ")
        if _is_back(q):
            print("Возврат в главное меню.")
            return
        if q.lower() in ("случайный", "random"):
            row = engine.get_df().sample(1).iloc[0]
            t2 = row["type2"] if pd.notna(row.get("type2")) else ""
            print(f"Случайный: {row['name']} | тип {row['type1']} {t2}\n")
            continue
        print_recommendation_block(q)


def loop_search_name() -> None:
    print("\n>>> Поиск по имени (фрагмент латиницей)")
    print("    Enter / меню — в главное меню\n")
    while True:
        frag = _line("Фрагмент имени> ")
        if _is_back(frag):
            print("Возврат в главное меню.")
            return
        sub = engine.search_by_name(frag)
        if sub.empty:
            print("Никого не нашли. Попробуйте другой фрагмент.\n")
            continue
        print(f"Найдено: {len(sub)}")
        cols = ["name", "type1", "type2", "hp", "attack", "speed"]
        print(sub[cols].head(15).to_string(index=False))
        if len(sub) > 15:
            print("(... показаны первые 15)")
        print()


def show_weak_once() -> None:
    weak = engine.top_weak(5)
    print("\nТоп-5 самых слабых (сумма HP+атака+защита+сп.атк+сп.защ+скорость):")
    for i, p in enumerate(weak, 1):
        t2 = p["type2"] or ""
        print(f"  {i}. {p['name']} — сумма {p['total']} | тип {p['type1']} {t2}")
    print()


def loop_weak() -> None:
    print("\n>>> Топ слабых")
    print("    Enter — показать снова | меню / назад / .. — в главное меню\n")
    while True:
        show_weak_once()
        s = _line("> ")
        if s.strip().lower() in ("меню", "назад", "..", "м", "-", "0"):
            print("Возврат в главное меню.")
            return


def loop_review() -> None:
    print("\n>>> Отзыв о покемоне")
    print("    Имя как в базе (например pikachu). На любом шаге: Enter / меню — отмена\n")
    while True:
        name = _line("Имя покемона> ")
        if _is_back(name):
            print("Возврат в главное меню.")
            return
        text = _line("Текст отзыва> ")
        if _is_back(text):
            print("Отзыв не сохранён. Можно ввести имя снова или выйти в меню (Enter).\n")
            continue
        if engine.add_review(name, text):
            print("Отзыв сохранён.\n")
        else:
            print("Покемон не найден. Проверьте имя.\n")
        again = _line("Ещё отзыв? (y/д — да, Enter — в меню)> ").lower()
        if _is_back(again) or again not in ("y", "д", "yes", "да", "+"):
            print("Возврат в главное меню.")
            return


def loop_range() -> None:
    print("\n>>> Диапазон характеристики")
    print("    Оставляем только тех, у кого выбранный столбец CSV между минимумом и максимумом")
    print("    (например атака от 50 до 100 — как в игре, не тысячи).")
    print("    Стат: attack/атака, defense/защита, hp, speed/скорость, sp_attack, sp_defense")
    print("    На любом шаге: Enter / меню — в главное меню\n")
    while True:
        stat_in = _line("Стат> ")
        if _is_back(stat_in):
            print("Возврат в главное меню.")
            return
        stat = engine.resolve_stat_key(stat_in) or (
            stat_in.lower() if stat_in.lower() in engine.NUM_STATS else None
        )
        if not stat:
            print("Неизвестная характеристика. Повторите или выйдите в меню (Enter).\n")
            continue
        vmin = _line("Минимум> ")
        if _is_back(vmin):
            print("Возврат в главное меню.")
            return
        vmax = _line("Максимум> ")
        if _is_back(vmax):
            print("Возврат в главное меню.")
            return
        try:
            a = float(vmin.replace(",", "."))
            b = float(vmax.replace(",", "."))
        except ValueError:
            print("Нужны два числа.\n")
            continue
        lo, hi = (a, b) if a <= b else (b, a)
        res = engine.filter_by_stat_range(stat, lo, hi)
        if res.empty:
            print("Никого в диапазоне.\n")
        else:
            print(res[["name", stat]].head(20).to_string(index=False))
            if len(res) > 20:
                print(f"(всего: {len(res)}, показано 20)")
            print()


def cmd_export() -> None:
    path = engine.export_stats_csv()
    print(f"\nФайл записан: {path}\n")


def main() -> None:
    n = len(engine.get_df())
    print("\n" + "=" * 48)
    print("  Рекомендательная система покемонов")
    print(f"  Загружено записей: {n}")
    print("=" * 48)

    while True:
        _print_main_menu()
        choice = _line("Ваш выбор> ")

        if choice == "0":
            print("До свидания!")
            break
        if _is_back(choice) or not choice:
            print("Укажите номер пункта 0–6.")
            continue
        if choice.lower() in _QUIT:
            print("До свидания!")
            break

        if choice == "1":
            loop_recommendations()
        elif choice == "2":
            loop_search_name()
        elif choice == "3":
            loop_weak()
        elif choice == "4":
            loop_review()
        elif choice == "5":
            loop_range()
        elif choice == "6":
            cmd_export()
        else:
            print("Нет такого пункта. Введите цифру от 0 до 6.")


if __name__ == "__main__":
    main()
