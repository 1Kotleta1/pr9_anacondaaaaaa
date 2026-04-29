"""Flask, одна страница, всё из engine."""
from flask import Flask, render_template_string, request, send_file

import engine

app = Flask(__name__)

PAGE = """
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <title>Покемоны — рекомендации</title>
  <style>
    body { margin: 1rem; font-family: sans-serif; }
    .msg { color: #080; } .err { color: #800; }
  </style>
</head>
<body>
  <h1>Покемоны</h1>

  <h2>Топ-5 по запросу</h2>
  <p><small>{{ rec_help }}</small></p>
  <form method="post" action="{{ url_for('do_recommend') }}">
    <input name="query" placeholder="smart psychic, сильный огонь" value="{{ q or '' }}">
    <button type="submit">Подобрать</button>
  </form>
  {% if rec_error %}<p class="err">{{ rec_error }}</p>{% endif %}
  {% if rec_warn %}<p class="err">{{ rec_warn }}</p>{% endif %}
  {% if rec %}
  <table>
    <tr><th>#</th><th>Имя</th><th>Типы</th><th>Статы</th><th>Очки</th><th>%</th></tr>
    {% for p in rec %}
    <tr>
      <td>{{ loop.index }}</td>
      <td>{{ p.name }}</td>
      <td>{{ p.type1 }} {{ p.type2 }}</td>
      <td>HP{{ p.hp }} A{{ p.attack }} D{{ p.defense }} SA{{ p.sp_attack }} SD{{ p.sp_defense }} Sp{{ p.speed }}</td>
      <td>{{ '%.1f'|format(p.score) }}</td>
      <td>{{ '%.1f'|format(p.percent) }}</td>
    </tr>
    {% endfor %}
  </table>
  {% endif %}

  <h2>Поиск по имени</h2>
  <form method="post" action="{{ url_for('do_name') }}">
    <input name="name_frag" placeholder="pika" value="{{ nf or '' }}">
    <button type="submit">Найти</button>
  </form>
  {% if name_rows is not none %}
    {% if name_rows|length == 0 %}<p class="err">Не найдено</p>
    {% else %}
    <table>
      <tr><th>Имя</th><th>Тип</th><th>Атака</th><th>Скорость</th></tr>
      {% for r in name_rows[:20] %}
      <tr><td>{{ r.name }}</td><td>{{ r.type1 }}</td><td>{{ r.attack }}</td><td>{{ r.speed }}</td></tr>
      {% endfor %}
    </table>
    {% endif %}
  {% endif %}

  <h2>Топ слабых (5)</h2>
  <p><a href="{{ url_for('do_weak') }}">Показать</a></p>
  {% if weak %}
  <table>
    <tr><th>Имя</th><th>Сумма</th><th>Тип</th></tr>
    {% for w in weak %}
    <tr><td>{{ w.name }}</td><td>{{ w.total }}</td><td>{{ w.type1 }} {{ w.type2 }}</td></tr>
    {% endfor %}
  </table>
  {% endif %}

  <h2>Диапазон стата</h2>
  <form method="post" action="{{ url_for('do_range') }}">
    <p><small>attack, hp, speed… или атака, скорость</small></p>
    <input name="stat" placeholder="attack" value="{{ rs or '' }}">
    <input name="vmin" placeholder="мин" value="{{ rvmin or '' }}">
    <input name="vmax" placeholder="макс" value="{{ rvmax or '' }}">
    <button type="submit">Фильтр</button>
  </form>
  {% if range_err %}<p class="err">{{ range_err }}</p>{% endif %}
  {% if range_rows is not none %}
    {% if range_rows|length == 0 %}<p>Никого</p>
    {% else %}
    <table><tr><th>Имя</th><th>Значение</th></tr>
    {% for r in range_rows[:25] %}
    <tr><td>{{ r.name }}</td><td>{{ r.val }}</td></tr>
    {% endfor %}
    </table>
    {% endif %}
  {% endif %}

  <h2>Отзыв</h2>
  <form method="post" action="{{ url_for('do_review') }}">
    <input name="pname" placeholder="pikachu" value="{{ rv_name or '' }}">
    <input name="rtext" placeholder="текст" value="{{ rv_text or '' }}">
    <button type="submit">Сохранить</button>
  </form>
  {% if review_msg %}<p class="msg">{{ review_msg }}</p>{% endif %}

  <h2>CSV</h2>
  <p><a href="{{ url_for('download_stats') }}">Скачать</a></p>
</body>
</html>
"""

_PAGE_DEFAULTS = {
    "rec": None,
    "rec_error": None,
    "q": "",
    "name_rows": None,
    "nf": "",
    "weak": None,
    "range_rows": None,
    "range_err": None,
    "rs": "",
    "rvmin": "",
    "rvmax": "",
    "review_msg": None,
    "rv_name": "",
    "rv_text": "",
    "rec_help": engine.RECOMMENDATION_INPUT_HELP,
    "rec_warn": None,
}


def _page(**overrides):
    return render_template_string(PAGE, **{**_PAGE_DEFAULTS, **overrides})


@app.route("/")
def index():
    return _page()


@app.post("/recommend")
def do_recommend():
    q = (request.form.get("query") or "").strip()
    if q:
        warn = "Запрос слишком общий — топ почти случайный" if engine.is_vague_recommendation_query(q) else None
        return _page(rec=engine.recommend(q, 5), q=q, rec_warn=warn)
    return _page(rec_error="Введите запрос", q=q)


@app.post("/name")
def do_name():
    nf = (request.form.get("name_frag") or "").strip()
    df = engine.search_by_name(nf)
    rows = [r for _, r in df.iterrows()] if not df.empty else []
    return _page(name_rows=rows, nf=nf)


@app.get("/weak")
def do_weak():
    return _page(weak=engine.top_weak(5))


@app.post("/range")
def do_range():
    rs = (request.form.get("stat") or "").strip()
    stat = engine.resolve_stat_key(rs) or (rs.lower() if rs.lower() in engine.NUM_STATS else None)
    rvmin = request.form.get("vmin") or ""
    rvmax = request.form.get("vmax") or ""
    if not stat:
        return _page(range_err="Неизвестный стат", rs=rs, rvmin=rvmin, rvmax=rvmax)
    try:
        lo = float(rvmin.replace(",", "."))
        hi = float(rvmax.replace(",", "."))
        if lo > hi:
            lo, hi = hi, lo
        df = engine.filter_by_stat_range(stat, lo, hi)
        range_rows = [{"name": r["name"], "val": int(r[stat])} for _, r in df.iterrows()]
    except ValueError:
        return _page(range_err="Нужны два числа", rs=rs, rvmin=rvmin, rvmax=rvmax)
    return _page(range_rows=range_rows, rs=rs, rvmin=rvmin, rvmax=rvmax, range_err=None)


@app.post("/review")
def do_review():
    pname = (request.form.get("pname") or "").strip()
    rtext = (request.form.get("rtext") or "").strip()
    if not rtext:
        msg = "Пустой отзыв"
    elif engine.add_review(pname, rtext):
        msg = "Сохранено"
    else:
        msg = "Покемон не найден"
    return _page(review_msg=msg, rv_name=pname, rv_text=rtext)


@app.get("/export.csv")
def download_stats():
    path = engine.export_stats_csv()
    return send_file(path, as_attachment=True, download_name="pokemon_stats_export.csv")


if __name__ == "__main__":
    app.run(debug=True, port=5000)
