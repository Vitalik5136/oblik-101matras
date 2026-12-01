# -*- coding: utf-8 -*-
# Усі сторінки програми (щоб не було окремих папок — один файл).

BASE = r"""<!doctype html><html lang="uk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Облік 101matras</title>
<style>
*{box-sizing:border-box}body{margin:0;font:15px/1.45 -apple-system,Segoe UI,Roboto,sans-serif;background:#f4f5f7;color:#1d2330}
a{color:#1f5fbf;text-decoration:none}
header{background:#1d2a44;color:#fff;padding:10px 14px;display:flex;flex-wrap:wrap;gap:8px;align-items:center}
header a{color:#cfe0ff}header b{margin-right:8px}
nav{display:flex;flex-wrap:wrap;gap:4px;padding:8px 10px;background:#fff;border-bottom:1px solid #e3e6eb}
nav a{padding:6px 10px;border-radius:8px}nav a:hover,nav a.on{background:#e8effc}
.orgs{margin-left:auto;display:flex;gap:4px;flex-wrap:wrap}
.orgs a{padding:4px 10px;border-radius:14px;background:#33415f;color:#fff;font-size:13px}
.orgs a.on{background:#f0b429;color:#1d2330;font-weight:600}
main{max-width:1100px;margin:0 auto;padding:14px}
.card{background:#fff;border-radius:12px;padding:14px;margin-bottom:14px;box-shadow:0 1px 2px #0001}
h1{font-size:20px;margin:4px 0 12px}h2{font-size:17px;margin:0 0 10px}
table{width:100%;border-collapse:collapse}th,td{padding:7px 6px;border-bottom:1px solid #eceef2;text-align:left;vertical-align:top}
th{font-size:13px;color:#667;font-weight:600}td.n,th.n{text-align:right;white-space:nowrap}
input,select,textarea{font:inherit;padding:8px;border:1px solid #cfd4dc;border-radius:8px;width:100%;background:#fff}
input[type=checkbox]{width:auto}
label{display:block;font-size:13px;color:#556;margin:8px 0 3px}
.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}
.btn{display:inline-block;background:#1f5fbf;color:#fff;border:0;border-radius:8px;padding:9px 14px;font:inherit;cursor:pointer}
.btn.sec{background:#e8effc;color:#1f5fbf}.btn.red{background:#d64545}.btn.sm{padding:5px 9px;font-size:13px}
.flash{padding:10px 12px;border-radius:8px;margin-bottom:10px}.ok{background:#e3f6e8}.err{background:#fde8e8}
.muted{color:#778;font-size:13px}.tot{font-weight:700}
.badge{font-size:12px;padding:2px 7px;border-radius:10px;background:#eef}.badge.y{background:#e3f6e8}.badge.n{background:#fde8e8}
.lines td{padding:4px}.lines input{padding:6px}
.sugg{position:absolute;background:#fff;border:1px solid #cfd4dc;border-radius:8px;z-index:9;max-height:260px;overflow:auto;width:100%}
.sugg div{padding:7px 9px;cursor:pointer;border-bottom:1px solid #f0f0f0}.sugg div:hover{background:#e8effc}
.big{font-size:22px;font-weight:700}
@media(max-width:640px){.hide-m{display:none}}
</style></head><body>
{% if g.user %}
<header><b>Облік 101matras</b><span class="muted" style="color:#9fb0cc">{{ g.user.name or g.user.login }}{% if g.user.store %} · {{ g.user.store.name }}{% endif %}</span>
<div class="orgs">{% for o in g.orgs %}<a href="{{ url_for('switch_org', oid=o.id) }}" class="{{ 'on' if g.org and o.id==g.org.id }}">{{ o.name }}</a>{% endfor %}</div></header>
<nav>
<a href="{{ url_for('home') }}">Головна</a>
<a href="{{ url_for('sale_new') }}"><b>+ Продаж</b></a>
<a href="{{ url_for('sales') }}">Продажі</a>
<a href="{{ url_for('stock') }}">Залишки</a>
<a href="{{ url_for('products') }}">Товари</a>
{% if g.user.is_admin %}
<a href="{{ url_for('purchase_new') }}">+ Прихід</a>
<a href="{{ url_for('purchases') }}">Закупівлі</a>
<a href="{{ url_for('vat') }}">ПДВ і накладні</a>
<a href="{{ url_for('keycrm') }}">KeyCRM</a>
<a href="{{ url_for('import_1c') }}">Імпорт з 1С</a>
<a href="{{ url_for('admin_orgs') }}">Фірми</a>
<a href="{{ url_for('admin_stores') }}">Магазини</a>
<a href="{{ url_for('admin_users') }}">Користувачі</a>
{% endif %}
<a href="{{ url_for('change_password') }}">Пароль</a>
<a href="{{ url_for('logout') }}">Вийти</a>
</nav>{% endif %}
<main>
{% with m = get_flashed_messages(with_categories=true) %}{% for c, t in m %}<div class="flash {{ c }}">{{ t }}</div>{% endfor %}{% endwith %}
{% block content %}{% endblock %}
</main></body></html>"""

T = {}
T["base.html"] = BASE

T["msg.html"] = """{% extends 'base.html' %}{% block content %}<div class="card">{{ msg }}</div>{% endblock %}"""

T["login.html"] = """{% extends 'base.html' %}{% block content %}
<div class="card" style="max-width:380px;margin:40px auto"><h1>Вхід</h1>
<form method="post"><label>Логін</label><input name="login" autofocus autocapitalize="off">
<label>Пароль</label><input name="password" type="password">
<p><button class="btn" style="width:100%">Увійти</button></p></form></div>{% endblock %}"""

T["password.html"] = """{% extends 'base.html' %}{% block content %}
<div class="card" style="max-width:420px"><h1>Змінити пароль</h1><form method="post">
<label>Старий пароль</label><input name="old" type="password"><label>Новий пароль (мін. 6 символів)</label>
<input name="new" type="password"><p><button class="btn">Зберегти</button></p></form></div>{% endblock %}"""

T["home.html"] = """{% extends 'base.html' %}{% block content %}
<h1>{{ g.org.name }} {% if g.org.vat_payer %}<span class="badge y">платник ПДВ</span>{% else %}<span class="badge">без ПДВ</span>{% endif %}</h1>
<div class="row"><div class="card"><div class="muted">Сьогодні</div><div class="big">{{ '{:,.2f}'.format(tot_day).replace(',', ' ') }} грн</div></div>
<div class="card"><div class="muted">З початку місяця</div><div class="big">{{ '{:,.2f}'.format(tot_month).replace(',', ' ') }} грн</div></div></div>
<div class="card"><h2>По магазинах</h2><table><tr><th>Магазин</th><th class="n">Сьогодні</th><th class="n">Місяць</th></tr>
{% for s, d, m in rows %}<tr><td>{{ s.name }}</td><td class="n">{{ '%.2f'|format(d) }}</td><td class="n">{{ '%.2f'|format(m) }}</td></tr>{% endfor %}
</table></div>
<p><a class="btn" href="{{ url_for('sale_new') }}">+ Записати продаж</a></p>{% endblock %}"""

T["products.html"] = """{% extends 'base.html' %}{% block content %}
<h1>Товари</h1><div class="card"><form><div class="row"><input name="q" value="{{ q }}" placeholder="Пошук за назвою або кодом">
<div><button class="btn">Знайти</button>{% if g.user.is_admin %} <a class="btn sec" href="{{ url_for('product_edit', pid=0) }}">+ Новий товар</a>{% endif %}</div></div></form></div>
<div class="card"><table><tr><th>Код</th><th>Назва</th><th class="n">Ціна</th><th class="hide-m">УКТЗЕД</th></tr>
{% for p in items %}<tr><td>{{ p.code }}</td><td>{% if g.user.is_admin %}<a href="{{ url_for('product_edit', pid=p.id) }}">{{ p.name }}</a>{% else %}{{ p.name }}{% endif %}{% if not p.active %} <span class="badge n">прихований</span>{% endif %}</td>
<td class="n">{{ '%.2f'|format(p.price or 0) }}</td><td class="hide-m">{{ p.uktzed }}</td></tr>{% endfor %}</table>
<p class="muted">Показано до 500 товарів — користуйтеся пошуком.</p></div>{% endblock %}"""

T["product_edit.html"] = """{% extends 'base.html' %}{% block content %}
<h1>{{ 'Товар' if p.id else 'Новий товар' }}</h1><div class="card" style="max-width:600px"><form method="post">
<label>Код / артикул</label><input name="code" value="{{ p.code or '' }}">
<label>Назва</label><input name="name" value="{{ p.name or '' }}" required>
<div class="row"><div><label>Од. виміру</label><input name="unit" value="{{ p.unit or 'шт' }}"></div>
<div><label>Роздрібна ціна з ПДВ</label><input name="price" value="{{ p.price or 0 }}" inputmode="decimal"></div>
<div><label>Код УКТЗЕД (для накладних)</label><input name="uktzed" value="{{ p.uktzed or '' }}" placeholder="напр. 9404"></div></div>
<label><input type="checkbox" name="active" {{ 'checked' if p.active != False }}> Активний</label>
<p><button class="btn">Зберегти</button></p></form></div>{% endblock %}"""

T["stock.html"] = """{% extends 'base.html' %}{% block content %}
<h1>Залишки — {{ g.org.name }}</h1><div class="card"><form><div class="row">
<select name="store" onchange="this.form.submit()">{% for s in stores %}<option value="{{ s.id }}" {{ 'selected' if s.id==store_id }}>{{ s.name }}</option>{% endfor %}</select>
<input name="q" value="{{ q }}" placeholder="Пошук товару"><label style="margin:0"><input type="checkbox" name="zero" value="1" {{ 'checked' if request.args.get('zero') }}> показати нульові</label>
<div><button class="btn">Показати</button></div></div></form></div>
<div class="card"><table><tr><th>Товар</th><th class="n">К-сть</th><th class="n hide-m">Ціна</th>{% if g.user.is_admin %}<th class="hide-m">Виправити</th>{% endif %}</tr>
{% for i in items %}<tr><td>{{ i.product.name }} <span class="muted">{{ i.product.code }}</span></td>
<td class="n" style="{{ 'color:#d64545' if i.qty<0 }}">{{ '%g'|format(i.qty) }}</td><td class="n hide-m">{{ '%.2f'|format(i.product.price or 0) }}</td>
{% if g.user.is_admin %}<td class="hide-m"><form method="post" action="{{ url_for('stock_adjust') }}" style="display:flex;gap:4px">
<input type="hidden" name="id" value="{{ i.id }}"><input name="qty" value="{{ '%g'|format(i.qty) }}" style="width:80px"><button class="btn sm sec">OK</button></form></td>{% endif %}</tr>{% endfor %}
<tr class="tot"><td>Разом</td><td class="n">{{ '%g'|format(total_qty) }}</td><td class="n hide-m">{{ '%.2f'|format(total_sum) }}</td>{% if g.user.is_admin %}<td class="hide-m"></td>{% endif %}</tr></table></div>{% endblock %}"""

T["sale_form.html"] = """{% extends 'base.html' %}{% block content %}
<h1>{{ title }} — {{ g.org.name }}</h1>
<form method="post" id="f"><div class="card"><div class="row">
<div><label>{{ 'Магазин' if kind=='sale' else 'На який магазин / склад' }}</label><select name="store" id="store">{% for s in stores %}<option value="{{ s.id }}">{{ s.name }}</option>{% endfor %}</select></div>
<div><label>Дата</label><input type="date" name="date" value="{{ today }}" {{ 'readonly' if kind=='sale' and not g.user.is_admin }}></div>
{% if kind=='sale' %}<div><label>Оплата</label><select name="payment"><option>картка</option><option>готівка</option><option>частинами</option><option>онлайн</option><option>безготівка (рахунок)</option></select></div>
{% else %}<div><label>Постачальник</label><input name="supplier" required></div>
<div><label>ЄДРПОУ / ІПН постачальника</label><input name="supplier_code"></div>
<div><label>Документ</label><select name="doc_kind"><option value="ПН">Податкова накладна</option><option value="МД">Митна декларація (імпорт)</option></select></div>
<div><label>№ документа</label><input name="doc_no"></div>{% endif %}
</div>
{% if kind=='purchase' %}<label><input type="checkbox" name="supplier_vat" checked> Постачальник — платник ПДВ (є податковий кредит)</label>
<label><input type="checkbox" name="doc_received"> ПН вже зареєстрована / МД є на руках</label>{% endif %}
</div>
<div class="card"><h2>Товари</h2>
<table class="lines"><thead><tr><th>Товар (почніть вводити назву або код)</th><th style="width:80px">К-сть</th><th style="width:110px">{{ 'Ціна' if kind=='sale' else 'Ціна закуп. з ПДВ' }}</th><th style="width:100px" class="n">Сума</th><th style="width:30px"></th></tr></thead>
<tbody id="lines"></tbody></table>
<p><button type="button" class="btn sec sm" onclick="addLine()">+ ще товар</button></p>
<p class="big" style="text-align:right">Разом: <span id="tot">0.00</span> грн</p>
<label>Коментар</label><input name="comment">
<p><button class="btn" style="width:100%;padding:12px">Зберегти</button></p></div></form>
<script>
const KIND="{{ kind }}";
function addLine(){const tr=document.createElement('tr');tr.innerHTML=`<td style="position:relative"><input type="hidden" name="pid"><input name="pname" autocomplete="off" placeholder="Матрац..."><div class="sugg" style="display:none"></div><div class="muted st"></div></td>
<td><input name="qty" value="1" inputmode="decimal"></td><td><input name="price" inputmode="decimal"></td><td class="n sm">0.00</td><td><button type="button" class="btn sm red" onclick="this.closest('tr').remove();calc()">×</button></td>`;
document.getElementById('lines').appendChild(tr);const nm=tr.querySelector('[name=pname]'),sg=tr.querySelector('.sugg');let tm;
nm.addEventListener('input',()=>{tr.querySelector('[name=pid]').value='';clearTimeout(tm);tm=setTimeout(async()=>{const q=nm.value.trim();if(q.length<2){sg.style.display='none';return}
const r=await fetch('{{ url_for("api_products") }}?q='+encodeURIComponent(q)+'&store='+document.getElementById('store').value);const d=await r.json();
sg.innerHTML='';d.items.forEach(p=>{const el=document.createElement('div');el.innerHTML=`${p.name} <span class="muted">${p.code||''} · ${p.price} грн${p.stock!==null?' · залишок '+p.stock:''}</span>`;
el.onclick=()=>{tr.querySelector('[name=pid]').value=p.id;nm.value=p.name;if(KIND=='sale')tr.querySelector('[name=price]').value=p.price;tr.querySelector('.st').textContent=p.stock!==null?'залишок: '+p.stock:'';sg.style.display='none';calc()};sg.appendChild(el)});
sg.style.display=d.items.length?'block':'none'},250)});
tr.querySelectorAll('[name=qty],[name=price]').forEach(i=>i.addEventListener('input',calc));}
function n(v){return parseFloat(String(v).replace(',','.'))||0}
function calc(){let t=0;document.querySelectorAll('#lines tr').forEach(tr=>{const s=n(tr.querySelector('[name=qty]').value)*n(tr.querySelector('[name=price]').value);tr.children[3].textContent=s.toFixed(2);t+=s});document.getElementById('tot').textContent=t.toFixed(2)}
addLine();
</script>{% endblock %}"""

T["sales.html"] = """{% extends 'base.html' %}{% block content %}
<h1>Продажі — {{ g.org.name }}</h1><div class="card"><form><div class="row">
<div><label>З</label><input type="date" name="d1" value="{{ d1 }}"></div><div><label>По</label><input type="date" name="d2" value="{{ d2 }}"></div>
<div><label>Магазин</label><select name="store"><option value="">усі</option>{% for s in stores %}<option value="{{ s.id }}" {{ 'selected' if s.id==store_id }}>{{ s.name }}</option>{% endfor %}</select></div>
<div><label>&nbsp;</label><button class="btn">Показати</button> <button class="btn sec" name="csv" value="1">Excel (CSV)</button></div></div></form></div>
<div class="card"><p class="big">Разом: {{ '{:,.2f}'.format(total).replace(',', ' ') }} грн{% if g.org.vat_payer %} <span class="muted">(у т.ч. ПДВ {{ '%.2f'|format(total/6) }})</span>{% endif %}</p>
<table><tr><th>Дата</th><th>Магазин</th><th>Товари</th><th class="n">Сума</th><th class="hide-m">Хто</th>{% if g.user.is_admin %}<th></th>{% endif %}</tr>
{% for s in items %}<tr><td>{{ s.date.strftime('%d.%m') }}</td><td>{{ s.store.name }}{% if s.source=='keycrm' %} <span class="badge">KeyCRM #{{ s.ext_id }}</span>{% endif %}</td>
<td>{% for i in s.items %}{{ i.name }} × {{ '%g'|format(i.qty) }}{% if not i.product_id %} <span class="badge n">нема в довіднику</span>{% endif %}<br>{% endfor %}<span class="muted">{{ s.payment }}{% if s.comment %} · {{ s.comment }}{% endif %}</span></td>
<td class="n">{{ '%.2f'|format(s.total) }}</td><td class="hide-m muted">{{ s.user.name if s.user else '' }}</td>
{% if g.user.is_admin %}<td><form method="post" action="{{ url_for('sale_delete', sid=s.id) }}" onsubmit="return confirm('Видалити продаж і повернути залишки?')"><button class="btn sm red">×</button></form></td>{% endif %}</tr>{% endfor %}</table></div>{% endblock %}"""

T["purchases.html"] = """{% extends 'base.html' %}{% block content %}
<h1>Закупівлі — {{ g.org.name }}</h1><div class="card"><form><div class="row">
<div><label>З</label><input type="date" name="d1" value="{{ d1 }}"></div><div><label>По</label><input type="date" name="d2" value="{{ d2 }}"></div>
<div><label>&nbsp;</label><button class="btn">Показати</button> <a class="btn sec" href="{{ url_for('purchase_new') }}">+ Прихід</a></div></div></form></div>
<div class="card"><p>Разом закуплено: <b>{{ '%.2f'|format(total) }}</b> грн, вхідний ПДВ: <b>{{ '%.2f'|format(vat) }}</b> грн</p>
<table><tr><th>Дата</th><th>Постачальник</th><th>Документ</th><th class="n">Сума</th><th class="n">ПДВ</th><th>Стан</th><th></th></tr>
{% for p in items %}<tr><td>{{ p.date.strftime('%d.%m') }}</td><td>{{ p.supplier }}<div class="muted">{{ p.store.name }}</div></td><td>{{ p.doc_kind }} {{ p.doc_no }}</td>
<td class="n">{{ '%.2f'|format(p.total) }}</td><td class="n">{{ '%.2f'|format(p.vat) }}</td>
<td>{% if not p.supplier_vat %}<span class="badge">без ПДВ</span>{% else %}<form method="post" action="{{ url_for('purchase_toggle', pid=p.id) }}"><button class="btn sm {{ 'sec' if p.doc_received else 'red' }}">{{ 'ПН є ✓' if p.doc_received else 'ПН немає' }}</button></form>{% endif %}</td>
<td><form method="post" action="{{ url_for('purchase_delete', pid=p.id) }}" onsubmit="return confirm('Видалити прихід і зменшити залишки?')"><button class="btn sm red">×</button></form></td></tr>{% endfor %}</table></div>{% endblock %}"""

T["vat.html"] = """{% extends 'base.html' %}{% block content %}
<h1>ПДВ і податкові накладні — {{ g.org.name }}</h1>
{% if not g.org.vat_payer %}<div class="flash err">Ця фірма позначена як НЕ платник ПДВ — накладні не формуються. Перемкніть фірму вгорі.</div>{% endif %}
<div class="card"><form class="row"><div><label>Місяць</label><input type="month" name="m" value="{{ ym }}"></div><div><label>&nbsp;</label><button class="btn">Показати</button></div></form></div>
<div class="row"><div class="card"><div class="muted">ПДВ з продажів (зобов'язання)</div><div class="big">{{ '%.2f'|format(out_vat) }}</div></div>
<div class="card"><div class="muted">Вхідний ПДВ (кредит, документи є)</div><div class="big">{{ '%.2f'|format(in_vat_ok) }}</div></div>
<div class="card"><div class="muted">До сплати (орієнтовно)</div><div class="big">{{ '%.2f'|format(out_vat - in_vat_ok) }}</div></div></div>
<div class="card"><h2>Зведені накладні за днями (неплатник, тип причини 02)</h2>
<p class="muted">Натисніть «XML» → файл завантажиться → у M.E.Doc: Файл → Імпорт → оберіть файл → підпишіть і відправте.</p>
<table><tr><th>Дата</th><th class="n">Продажів</th><th class="n">Сума</th><th class="n">ПДВ</th><th>№ ПН</th><th></th></tr>
{% for r in rows %}<tr><td>{{ r.date.strftime('%d.%m.%Y') }}</td><td class="n">{{ r.count }}</td><td class="n">{{ '%.2f'|format(r.total) }}</td><td class="n">{{ '%.2f'|format(r.vat) }}</td>
<td>{{ r.nn or '—' }}</td><td>{% if g.org.vat_payer %}<a class="btn sm" href="{{ url_for('vat_nn', day=r.date.isoformat()) }}">XML</a>{% endif %}</td></tr>{% endfor %}
<tr class="tot"><td>Разом</td><td></td><td class="n">{{ '%.2f'|format(total) }}</td><td class="n">{{ '%.2f'|format(out_vat) }}</td><td></td><td></td></tr></table></div>
<div class="card"><h2>Закупівлі без зареєстрованої ПН — кредит під ризиком ({{ '%.2f'|format(in_vat_missing) }} грн)</h2>
{% if missing %}<table><tr><th>Дата</th><th>Постачальник</th><th>Документ</th><th class="n">ПДВ</th></tr>
{% for p in missing %}<tr><td>{{ p.date.strftime('%d.%m') }}</td><td>{{ p.supplier }} <span class="muted">{{ p.supplier_code }}</span></td><td>{{ p.doc_kind }} {{ p.doc_no }}</td><td class="n">{{ '%.2f'|format(p.vat) }}</td></tr>{% endfor %}</table>
<p class="muted">Нагадайте цим постачальникам зареєструвати ПН. Коли ПН прийде в M.E.Doc — відмітьте «ПН є» у «Закупівлях».</p>{% else %}<p>Усі документи на місці ✓</p>{% endif %}</div>{% endblock %}"""

T["import.html"] = """{% extends 'base.html' %}{% block content %}
<h1>Імпорт товарів і залишків з 1С</h1>
<div class="card"><p>Фірма, на яку запишуться залишки: <b>{{ g.org.name }}</b> (перемкніть угорі, якщо треба іншу).</p>
<p class="muted">Файл Excel (.xlsx) або CSV зі звіту 1С «Залишки товарів». Програма сама знайде колонки:
<b>Код/Артикул</b>, <b>Номенклатура/Назва</b>, <b>Ціна</b>, <b>Кількість/Залишок</b>, <b>Склад</b> (необов'язково). Рядки «Итого/Разом» пропускаються.</p>
<form method="post" enctype="multipart/form-data"><label>Файл</label><input type="file" name="file" accept=".xlsx,.csv">
<label>Магазин (якщо у файлі немає колонки «Склад»)</label><select name="store">{% for s in stores %}<option value="{{ s.id }}">{{ s.name }}</option>{% endfor %}</select>
<label>Як записати залишки</label><select name="mode"><option value="set">Замінити (залишок = як у файлі)</option><option value="add">Додати до наявного</option></select>
<p><button class="btn">Завантажити</button></p></form></div>
{% if report %}<div class="card"><h2>Готово ({{ report.org }})</h2><p>Нових товарів: <b>{{ report.created }}</b>, оновлено: <b>{{ report.updated }}</b>, рядків залишків: <b>{{ report.stock_rows }}</b>, пропущено: {{ report.skipped }}.</p>
{% if report.new_stores %}<p>Створено нові магазини зі складів 1С: {{ report.new_stores|join(', ') }} — перевірте в «Магазинах».</p>{% endif %}
<p class="muted">Знайдені колонки (номер з 0): {{ report.cols }}</p></div>{% endif %}{% endblock %}"""

T["keycrm.html"] = """{% extends 'base.html' %}{% block content %}
<h1>Замовлення з KeyCRM</h1>
{% if not has_key %}<div class="flash err">Не задано ключ KeyCRM. Додайте змінну KEYCRM_API_KEY у налаштуваннях сервера (див. інструкцію).</div>{% endif %}
<div class="card"><h2>1. Налаштування</h2>
<p><a class="btn sec sm" href="?statuses=1">Показати статуси з KeyCRM</a></p>
{% if statuses %}<table><tr><th>ID</th><th>Назва статусу</th></tr>{% for s in statuses %}<tr><td><b>{{ s.id }}</b></td><td>{{ s.name }}</td></tr>{% endfor %}</table>{% endif %}
<form method="post"><input type="hidden" name="action" value="save"><div class="row">
<div><label>ID статусу «Виконано» (кілька — через кому)</label><input name="status_ids" value="{{ status_ids }}"></div>
<div><label>Фірма для інтернет-продажів</label><select name="org">{% for o in g.orgs %}<option value="{{ o.id }}" {{ 'selected' if o.id|string==org_id }}>{{ o.name }}</option>{% endfor %}</select></div>
<div><label>Списувати залишки з</label><select name="store">{% for s in stores %}<option value="{{ s.id }}" {{ 'selected' if s.id|string==store_id }}>{{ s.name }}</option>{% endfor %}</select></div>
</div><p><button class="btn">Зберегти</button></p></form></div>
<div class="card"><h2>2. Завантажити замовлення</h2><form method="post"><input type="hidden" name="action" value="import"><div class="row">
<div><label>З</label><input type="date" name="d1" value="{{ today }}"></div><div><label>По</label><input type="date" name="d2" value="{{ today }}"></div>
<div><label>&nbsp;</label><button class="btn">Завантажити</button></div></div></form>
<p class="muted">Повторне завантаження безпечне — замовлення, які вже є, пропускаються.</p>
{% if result %}<div class="flash ok">Додано: {{ result.added }}, вже були: {{ result.skipped }}, товарів не знайдено в довіднику: {{ result.unmatched }}</div>{% endif %}</div>{% endblock %}"""

T["admin_orgs.html"] = """{% extends 'base.html' %}{% block content %}
<h1>Фірми (ТОВ / ФОП)</h1>
{% for o in orgs + [None] %}<div class="card"><h2>{{ o.name if o else '+ Нова фірма' }}</h2><form method="post"><input type="hidden" name="id" value="{{ o.id if o else '' }}"><div class="row">
<div><label>Назва (як у ПН)</label><input name="name" value="{{ o.name if o else '' }}"></div>
<div><label>Тип</label><select name="kind">{% for k in ['ТОВ','ФОП'] %}<option {{ 'selected' if o and o.kind==k }}>{{ k }}</option>{% endfor %}</select></div>
<div><label>ЄДРПОУ (ФОП — РНОКПП)</label><input name="edrpou" value="{{ o.edrpou if o else '' }}"></div>
<div><label>ІПН платника ПДВ (12 цифр)</label><input name="vat_ipn" value="{{ o.vat_ipn if o else '' }}"></div>
<div><label>Підписант (ПІБ директора)</label><input name="director" value="{{ o.director if o else '' }}"></div>
<div><label>РНОКПП підписанта</label><input name="director_inn" value="{{ o.director_inn if o else '' }}"></div></div>
<label><input type="checkbox" name="vat_payer" {{ 'checked' if o and o.vat_payer }}> Платник ПДВ</label>
<label><input type="checkbox" name="active" {{ 'checked' if not o or o.active }}> Активна</label>
<p><button class="btn">Зберегти</button></p></form></div>{% endfor %}
<div class="card"><h2>Код форми податкової накладної в M.E.Doc</h2><form method="post" action="{{ url_for('admin_charcode') }}" class="row">
<input name="charcode" value="{{ charcode }}"><button class="btn sec">Зберегти</button></form>
<p class="muted">Береться з вашого зразка експорту ПН з M.E.Doc (рядок CHARCODE).</p></div>{% endblock %}"""

T["admin_stores.html"] = """{% extends 'base.html' %}{% block content %}
<h1>Магазини</h1><div class="card"><table><tr><th>Назва</th><th>Активний</th><th></th></tr>
{% for s in stores + [None] %}<tr><form method="post"><input type="hidden" name="id" value="{{ s.id if s else '' }}">
<td><input name="name" value="{{ s.name if s else '' }}" placeholder="+ новий магазин"></td>
<td><input type="checkbox" name="active" {{ 'checked' if not s or s.active }}></td><td><button class="btn sm">Зберегти</button></td></form></tr>{% endfor %}</table></div>{% endblock %}"""

T["admin_users.html"] = """{% extends 'base.html' %}{% block content %}
<h1>Користувачі</h1><p class="muted">Менеджер бачить і записує продажі лише свого магазину. Адміністратор бачить усе.</p>
{% for u in users + [None] %}<div class="card"><form method="post"><input type="hidden" name="id" value="{{ u.id if u else '' }}">
<h2>{{ (u.name or u.login) if u else '+ Новий менеджер' }}</h2><div class="row">
<div><label>Логін</label><input name="login" value="{{ u.login if u else '' }}" autocapitalize="off"></div>
<div><label>Ім'я</label><input name="name" value="{{ u.name if u else '' }}"></div>
<div><label>{{ 'Новий пароль (порожньо — без змін)' if u else 'Пароль' }}</label><input name="password" type="text" autocomplete="off"></div>
<div><label>Роль</label><select name="role"><option value="manager" {{ 'selected' if not u or u.role=='manager' }}>Менеджер магазину</option><option value="admin" {{ 'selected' if u and u.role=='admin' }}>Адміністратор</option></select></div>
<div><label>Магазин</label><select name="store"><option value="">—</option>{% for s in stores %}<option value="{{ s.id }}" {{ 'selected' if u and u.store_id==s.id }}>{{ s.name }}</option>{% endfor %}</select></div></div>
<label><input type="checkbox" name="active" {{ 'checked' if not u or u.active }}> Активний (зніміть, щоб заблокувати доступ)</label>
<p><button class="btn">Зберегти</button></p></form></div>{% endfor %}{% endblock %}"""

TEMPLATES = T
