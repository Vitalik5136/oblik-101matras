# -*- coding: utf-8 -*-
"""
Облік 101matras — продажі, залишки, закупівлі з ПДВ, податкові накладні для M.E.Doc.
Кілька фірм (ТОВ / ФОП) з перемикачем, окремі акаунти менеджерів по магазинах.
"""
import os, io, csv, uuid, datetime as dt
from functools import wraps

import requests
from flask import (Flask, request, redirect, url_for, session, flash, abort,
                   render_template, Response, g)
from flask_sqlalchemy import SQLAlchemy
from jinja2 import DictLoader
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import func, UniqueConstraint

# ---------------------------------------------------------------- налаштування
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-me-please")
db_url = (os.environ.get("DATABASE_URL") or "").strip() or "sqlite:///oblik.db"
if "${{" in db_url:   # змінна не підставилась — працюємо на локальній базі, щоб не падати
    print("WARNING: DATABASE_URL is not resolved, using sqlite", flush=True)
    db_url = "sqlite:///oblik.db"
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)
if db_url.startswith("postgresql://"):   # явно вказуємо драйвер psycopg2 (новий SQLAlchemy шукає інший)
    db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
db = SQLAlchemy(app)

KEYCRM_API = "https://openapi.keycrm.app/v1"
DEFAULT_STORES = ["Харків — ТЦ Маршал", "Харків — ТЦ Феромон", "Люботин",
                  "Львів", "Івано-Франківськ", "Інтернет-магазин"]


def r2(x):
    return round(float(x or 0) + 1e-9, 2)


def today():
    return dt.date.today()


# ---------------------------------------------------------------- моделі
class Org(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)          # «ТОВ "Сто один матрац"»
    kind = db.Column(db.String(10), default="ТОВ")            # ТОВ / ФОП
    edrpou = db.Column(db.String(12), default="")             # ЄДРПОУ або ІПН ФОП
    vat_ipn = db.Column(db.String(12), default="")            # ІПН платника ПДВ (12 цифр)
    vat_payer = db.Column(db.Boolean, default=False)
    director = db.Column(db.String(200), default="")          # ПІБ підписанта
    director_inn = db.Column(db.String(12), default="")       # РНОКПП підписанта
    active = db.Column(db.Boolean, default=True)


class Store(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), unique=True, nullable=False)
    active = db.Column(db.Boolean, default=True)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    login = db.Column(db.String(80), unique=True, nullable=False)
    name = db.Column(db.String(200), default="")
    pw = db.Column(db.String(300), nullable=False)
    role = db.Column(db.String(20), default="manager")         # admin / manager
    store_id = db.Column(db.Integer, db.ForeignKey("store.id"))
    active = db.Column(db.Boolean, default=True)
    store = db.relationship("Store")

    @property
    def is_admin(self):
        return self.role == "admin"


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(100), index=True, default="")   # код / артикул з 1С
    name = db.Column(db.String(400), nullable=False)
    unit = db.Column(db.String(20), default="шт")
    price = db.Column(db.Float, default=0)                     # роздрібна ціна з ПДВ
    uktzed = db.Column(db.String(20), default="")              # код УКТЗЕД для ПН
    active = db.Column(db.Boolean, default=True)


class Stock(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("org.id"), nullable=False)
    store_id = db.Column(db.Integer, db.ForeignKey("store.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    qty = db.Column(db.Float, default=0)
    product = db.relationship("Product")
    store = db.relationship("Store")
    __table_args__ = (UniqueConstraint("org_id", "store_id", "product_id"),)


class Sale(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("org.id"), nullable=False)
    store_id = db.Column(db.Integer, db.ForeignKey("store.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    date = db.Column(db.Date, default=today, index=True)
    source = db.Column(db.String(20), default="manual")        # manual / keycrm
    ext_id = db.Column(db.String(50), index=True)              # № замовлення KeyCRM
    payment = db.Column(db.String(30), default="картка")
    comment = db.Column(db.String(500), default="")
    total = db.Column(db.Float, default=0)
    created = db.Column(db.DateTime, default=dt.datetime.now)
    items = db.relationship("SaleItem", cascade="all, delete-orphan")
    store = db.relationship("Store")
    user = db.relationship("User")


class SaleItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey("sale.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"))
    name = db.Column(db.String(400))
    qty = db.Column(db.Float, default=1)
    price = db.Column(db.Float, default=0)
    sum = db.Column(db.Float, default=0)


class Purchase(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("org.id"), nullable=False)
    store_id = db.Column(db.Integer, db.ForeignKey("store.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    date = db.Column(db.Date, default=today, index=True)
    supplier = db.Column(db.String(300), default="")
    supplier_code = db.Column(db.String(20), default="")       # ЄДРПОУ / ІПН постачальника
    supplier_vat = db.Column(db.Boolean, default=True)         # постачальник — платник ПДВ
    doc_kind = db.Column(db.String(10), default="ПН")          # ПН / МД (митна декларація)
    doc_no = db.Column(db.String(100), default="")
    doc_received = db.Column(db.Boolean, default=False)        # ПН зареєстрована / МД є
    total = db.Column(db.Float, default=0)
    vat = db.Column(db.Float, default=0)
    comment = db.Column(db.String(500), default="")
    items = db.relationship("PurchaseItem", cascade="all, delete-orphan")
    store = db.relationship("Store")


class PurchaseItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    purchase_id = db.Column(db.Integer, db.ForeignKey("purchase.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"))
    name = db.Column(db.String(400))
    qty = db.Column(db.Float, default=1)
    price = db.Column(db.Float, default=0)                     # закупівельна ціна з ПДВ
    sum = db.Column(db.Float, default=0)


class TaxInvoice(db.Model):
    """Зведена ПН за денним підсумком (неплатнику) — щоб номер не змінювався."""
    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(db.Integer, db.ForeignKey("org.id"), nullable=False)
    date = db.Column(db.Date, nullable=False)
    number = db.Column(db.Integer, nullable=False)
    __table_args__ = (UniqueConstraint("org_id", "date"),)


class Setting(db.Model):
    key = db.Column(db.String(80), primary_key=True)
    value = db.Column(db.String(500), default="")


def get_setting(key, default=""):
    s = db.session.get(Setting, key)
    return s.value if s and s.value is not None else default


def set_setting(key, value):
    s = db.session.get(Setting, key) or Setting(key=key)
    s.value = value
    db.session.add(s)


# ---------------------------------------------------------------- початкові дані
def init_db():
    db.create_all()
    if not Store.query.first():
        for n in DEFAULT_STORES:
            db.session.add(Store(name=n))
    if not Org.query.first():
        db.session.add(Org(name='ТОВ (заповніть назву)', kind="ТОВ", vat_payer=True))
        db.session.add(Org(name='ФОП (заповніть ПІБ)', kind="ФОП", vat_payer=False))
    if not User.query.filter_by(role="admin").first():
        db.session.add(User(login=os.environ.get("ADMIN_LOGIN", "admin"), name="Адміністратор",
                            pw=generate_password_hash(os.environ.get("ADMIN_PASSWORD", "admin123")),
                            role="admin"))
    db.session.commit()


# ---------------------------------------------------------------- доступ
@app.before_request
def load_user():
    g.user = db.session.get(User, session["uid"]) if session.get("uid") else None
    if g.user and not g.user.active:
        session.clear(); g.user = None
    g.orgs = Org.query.filter_by(active=True).order_by(Org.id).all() if g.user else []
    g.org = None
    if g.user and g.orgs:
        oid = session.get("org_id")
        g.org = next((o for o in g.orgs if o.id == oid), g.orgs[0])
        session["org_id"] = g.org.id


def login_required(f):
    @wraps(f)
    def w(*a, **k):
        if not g.user:
            return redirect(url_for("login", next=request.path))
        return f(*a, **k)
    return w


def admin_required(f):
    @wraps(f)
    @login_required
    def w(*a, **k):
        if not g.user.is_admin:
            abort(403)
        return f(*a, **k)
    return w


def allowed_store_ids():
    """Менеджер бачить лише свій магазин, адмін — усі."""
    if g.user.is_admin:
        return [s.id for s in Store.query.all()]
    return [g.user.store_id] if g.user.store_id else []


def user_stores():
    q = Store.query.filter_by(active=True).order_by(Store.id)
    if not g.user.is_admin:
        q = q.filter(Store.id == g.user.store_id)
    return q.all()


def change_stock(org_id, store_id, product_id, delta):
    if not product_id:
        return
    st = Stock.query.filter_by(org_id=org_id, store_id=store_id, product_id=product_id).first()
    if not st:
        st = Stock(org_id=org_id, store_id=store_id, product_id=product_id, qty=0)
        db.session.add(st)
    st.qty = r2((st.qty or 0) + delta)


def parse_date(s, default=None):
    try:
        return dt.datetime.strptime(s, "%Y-%m-%d").date()
    except Exception:
        return default


def num(s, default=0.0):
    try:
        return float(str(s).replace(" ", "").replace("\xa0", "").replace(",", "."))
    except Exception:
        return default


# ---------------------------------------------------------------- вхід / фірма
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = User.query.filter_by(login=request.form.get("login", "").strip()).first()
        if u and u.active and check_password_hash(u.pw, request.form.get("password", "")):
            session.clear(); session["uid"] = u.id
            return redirect(request.args.get("next") or url_for("home"))
        flash("Невірний логін або пароль", "err")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/org/<int:oid>")
@login_required
def switch_org(oid):
    if db.session.get(Org, oid):
        session["org_id"] = oid
    return redirect(request.referrer or url_for("home"))


@app.route("/password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        if not check_password_hash(g.user.pw, request.form.get("old", "")):
            flash("Старий пароль невірний", "err")
        elif len(request.form.get("new", "")) < 6:
            flash("Новий пароль — мінімум 6 символів", "err")
        else:
            g.user.pw = generate_password_hash(request.form["new"]); db.session.commit()
            flash("Пароль змінено", "ok"); return redirect(url_for("home"))
    return render_template("password.html")


# ---------------------------------------------------------------- головна
@app.route("/")
@login_required
def home():
    if not g.org:
        return "Немає жодної фірми. Зверніться до адміністратора."
    sids = allowed_store_ids()
    d = today()
    rows = []
    for s in Store.query.filter(Store.id.in_(sids)).order_by(Store.id):
        day = db.session.query(func.coalesce(func.sum(Sale.total), 0)).filter(
            Sale.org_id == g.org.id, Sale.store_id == s.id, Sale.date == d).scalar()
        month = db.session.query(func.coalesce(func.sum(Sale.total), 0)).filter(
            Sale.org_id == g.org.id, Sale.store_id == s.id,
            Sale.date >= d.replace(day=1), Sale.date <= d).scalar()
        rows.append((s, r2(day), r2(month)))
    return render_template("home.html", rows=rows,
                           tot_day=r2(sum(r[1] for r in rows)), tot_month=r2(sum(r[2] for r in rows)))


# ---------------------------------------------------------------- товари (пошук для форм)
@app.route("/api/products")
@login_required
def api_products():
    q = request.args.get("q", "").strip()
    store_id = request.args.get("store", type=int)
    qry = Product.query.filter_by(active=True)
    if q:
        like = f"%{q}%"
        qry = qry.filter((Product.name.ilike(like)) | (Product.code.ilike(like)))
    res = []
    for p in qry.order_by(Product.name).limit(30):
        st = None
        if store_id:
            s = Stock.query.filter_by(org_id=g.org.id, store_id=store_id, product_id=p.id).first()
            st = s.qty if s else 0
        res.append({"id": p.id, "code": p.code, "name": p.name, "price": p.price, "stock": st})
    return {"items": res}


@app.route("/products")
@login_required
def products():
    q = request.args.get("q", "").strip()
    qry = Product.query
    if q:
        qry = qry.filter((Product.name.ilike(f"%{q}%")) | (Product.code.ilike(f"%{q}%")))
    return render_template("products.html", items=qry.order_by(Product.name).limit(500).all(), q=q)


@app.route("/products/<int:pid>", methods=["GET", "POST"])
@admin_required
def product_edit(pid):
    p = db.session.get(Product, pid) if pid else Product(name="")
    if request.method == "POST":
        p.code = request.form.get("code", "").strip()
        p.name = request.form.get("name", "").strip()
        p.unit = request.form.get("unit", "шт").strip() or "шт"
        p.price = num(request.form.get("price"))
        p.uktzed = request.form.get("uktzed", "").strip()
        p.active = bool(request.form.get("active"))
        if not p.name:
            flash("Вкажіть назву", "err")
        else:
            db.session.add(p); db.session.commit(); flash("Збережено", "ok")
            return redirect(url_for("products"))
    return render_template("product_edit.html", p=p)


# ---------------------------------------------------------------- залишки
@app.route("/stock")
@login_required
def stock():
    stores = user_stores()
    store_id = request.args.get("store", type=int) or (stores[0].id if stores else None)
    if store_id not in [s.id for s in stores]:
        store_id = stores[0].id if stores else None
    q = request.args.get("q", "").strip()
    qry = Stock.query.join(Product).filter(Stock.org_id == g.org.id, Stock.store_id == store_id)
    if q:
        qry = qry.filter((Product.name.ilike(f"%{q}%")) | (Product.code.ilike(f"%{q}%")))
    if not request.args.get("zero"):
        qry = qry.filter(Stock.qty != 0)
    items = qry.order_by(Product.name).all()
    return render_template("stock.html", items=items, stores=stores, store_id=store_id, q=q,
                           total_qty=r2(sum(i.qty for i in items)),
                           total_sum=r2(sum(i.qty * (i.product.price or 0) for i in items)))


@app.route("/stock/adjust", methods=["POST"])
@admin_required
def stock_adjust():
    st = db.session.get(Stock, request.form.get("id", type=int))
    if st and st.org_id == g.org.id:
        st.qty = num(request.form.get("qty"), st.qty); db.session.commit()
        flash("Залишок виправлено", "ok")
    return redirect(request.referrer or url_for("stock"))


# ---------------------------------------------------------------- продажі
def read_lines(form):
    pids, names = form.getlist("pid"), form.getlist("pname")
    qtys, prices = form.getlist("qty"), form.getlist("price")
    lines = []
    for i in range(len(names)):
        name = (names[i] or "").strip()
        if not name:
            continue
        pid = int(pids[i]) if i < len(pids) and str(pids[i]).isdigit() else None
        q, p = num(qtys[i] if i < len(qtys) else 1, 1), num(prices[i] if i < len(prices) else 0)
        if q <= 0:
            continue
        lines.append({"pid": pid, "name": name, "qty": q, "price": p, "sum": r2(q * p)})
    return lines


@app.route("/sales/new", methods=["GET", "POST"])
@login_required
def sale_new():
    stores = user_stores()
    if request.method == "POST":
        store_id = request.form.get("store", type=int)
        if store_id not in [s.id for s in stores]:
            abort(403)
        lines = read_lines(request.form)
        if not lines:
            flash("Додайте хоча б один товар", "err")
            return redirect(url_for("sale_new"))
        d = parse_date(request.form.get("date"), today())
        if not g.user.is_admin and d != today():
            d = today()   # менеджер записує лише сьогоднішні продажі
        s = Sale(org_id=g.org.id, store_id=store_id, user_id=g.user.id, date=d,
                 payment=request.form.get("payment", "картка"),
                 comment=request.form.get("comment", "")[:500])
        warn = []
        for ln in lines:
            s.items.append(SaleItem(product_id=ln["pid"], name=ln["name"], qty=ln["qty"],
                                    price=ln["price"], sum=ln["sum"]))
            if ln["pid"]:
                st = Stock.query.filter_by(org_id=g.org.id, store_id=store_id, product_id=ln["pid"]).first()
                if not st or (st.qty or 0) < ln["qty"]:
                    warn.append(ln["name"])
                change_stock(g.org.id, store_id, ln["pid"], -ln["qty"])
        s.total = r2(sum(l["sum"] for l in lines))
        db.session.add(s); db.session.commit()
        flash(f"Продаж на {s.total:,.2f} грн записано ({g.org.name})".replace(",", " "), "ok")
        if warn:
            flash("Увага: залишку не вистачало — " + "; ".join(warn) + ". Залишок пішов у мінус.", "err")
        return redirect(url_for("sale_new"))
    return render_template("sale_form.html", stores=stores, today=today().isoformat(),
                           kind="sale", title="Новий продаж")


@app.route("/sales")
@login_required
def sales():
    d1 = parse_date(request.args.get("d1"), today().replace(day=1))
    d2 = parse_date(request.args.get("d2"), today())
    stores = user_stores()
    store_id = request.args.get("store", type=int)
    qry = Sale.query.filter(Sale.org_id == g.org.id, Sale.date >= d1, Sale.date <= d2,
                            Sale.store_id.in_([s.id for s in stores]))
    if store_id:
        qry = qry.filter(Sale.store_id == store_id)
    items = qry.order_by(Sale.date.desc(), Sale.id.desc()).all()
    if request.args.get("csv"):
        out = io.StringIO(); w = csv.writer(out, delimiter=";")
        w.writerow(["Дата", "Магазин", "Джерело", "№", "Оплата", "Товар", "К-сть", "Ціна", "Сума", "ПДВ"])
        for s in items:
            for it in s.items:
                w.writerow([s.date.strftime("%d.%m.%Y"), s.store.name, s.source, s.ext_id or s.id,
                            s.payment, it.name, it.qty, it.price, it.sum,
                            r2(it.sum / 6) if g.org.vat_payer else 0])
        return Response("﻿" + out.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": f"attachment; filename=sales_{d1}_{d2}.csv"})
    return render_template("sales.html", items=items, d1=d1, d2=d2, stores=stores, store_id=store_id,
                           total=r2(sum(s.total for s in items)))


@app.route("/sales/<int:sid>/delete", methods=["POST"])
@admin_required
def sale_delete(sid):
    s = db.session.get(Sale, sid)
    if s and s.org_id == g.org.id:
        for it in s.items:
            change_stock(s.org_id, s.store_id, it.product_id, it.qty)
        db.session.delete(s); db.session.commit()
        flash("Продаж видалено, залишки повернуто", "ok")
    return redirect(request.referrer or url_for("sales"))


# ---------------------------------------------------------------- закупівлі (прихід)
@app.route("/purchases/new", methods=["GET", "POST"])
@admin_required
def purchase_new():
    stores = Store.query.filter_by(active=True).order_by(Store.id).all()
    if request.method == "POST":
        lines = read_lines(request.form)
        if not lines:
            flash("Додайте хоча б один товар", "err")
            return redirect(url_for("purchase_new"))
        store_id = request.form.get("store", type=int)
        p = Purchase(org_id=g.org.id, store_id=store_id, user_id=g.user.id,
                     date=parse_date(request.form.get("date"), today()),
                     supplier=request.form.get("supplier", "").strip(),
                     supplier_code=request.form.get("supplier_code", "").strip(),
                     supplier_vat=bool(request.form.get("supplier_vat")),
                     doc_kind=request.form.get("doc_kind", "ПН"),
                     doc_no=request.form.get("doc_no", "").strip(),
                     doc_received=bool(request.form.get("doc_received")),
                     comment=request.form.get("comment", "")[:500])
        for ln in lines:
            pid = ln["pid"]
            if not pid:   # новий товар — заводимо в довідник
                prod = Product.query.filter_by(name=ln["name"]).first()
                if not prod:
                    prod = Product(name=ln["name"], price=0); db.session.add(prod); db.session.flush()
                pid = prod.id
            p.items.append(PurchaseItem(product_id=pid, name=ln["name"], qty=ln["qty"],
                                        price=ln["price"], sum=ln["sum"]))
            change_stock(g.org.id, store_id, pid, ln["qty"])
        p.total = r2(sum(l["sum"] for l in lines))
        p.vat = r2(p.total / 6) if p.supplier_vat else 0
        db.session.add(p); db.session.commit()
        flash(f"Прихід на {p.total:.2f} грн записано, залишки збільшено", "ok")
        return redirect(url_for("purchases"))
    return render_template("sale_form.html", stores=stores, today=today().isoformat(),
                           kind="purchase", title="Новий прихід (закупівля)")


@app.route("/purchases")
@admin_required
def purchases():
    d1 = parse_date(request.args.get("d1"), today().replace(day=1))
    d2 = parse_date(request.args.get("d2"), today())
    items = Purchase.query.filter(Purchase.org_id == g.org.id, Purchase.date >= d1,
                                  Purchase.date <= d2).order_by(Purchase.date.desc()).all()
    return render_template("purchases.html", items=items, d1=d1, d2=d2,
                           total=r2(sum(p.total for p in items)), vat=r2(sum(p.vat for p in items)))


@app.route("/purchases/<int:pid>/toggle", methods=["POST"])
@admin_required
def purchase_toggle(pid):
    p = db.session.get(Purchase, pid)
    if p and p.org_id == g.org.id:
        p.doc_received = not p.doc_received; db.session.commit()
    return redirect(request.referrer or url_for("purchases"))


@app.route("/purchases/<int:pid>/delete", methods=["POST"])
@admin_required
def purchase_delete(pid):
    p = db.session.get(Purchase, pid)
    if p and p.org_id == g.org.id:
        for it in p.items:
            change_stock(p.org_id, p.store_id, it.product_id, -it.qty)
        db.session.delete(p); db.session.commit(); flash("Прихід видалено, залишки зменшено", "ok")
    return redirect(request.referrer or url_for("purchases"))


# ---------------------------------------------------------------- ПДВ і податкові накладні
def month_bounds(ym):
    try:
        y, m = map(int, ym.split("-"))
    except Exception:
        y, m = today().year, today().month
    d1 = dt.date(y, m, 1)
    d2 = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))
    return d1, d2


@app.route("/vat")
@admin_required
def vat():
    ym = request.args.get("m", today().strftime("%Y-%m"))
    d1, d2 = month_bounds(ym)
    days = db.session.query(Sale.date, func.sum(Sale.total), func.count(Sale.id)).filter(
        Sale.org_id == g.org.id, Sale.date >= d1, Sale.date <= d2).group_by(Sale.date).order_by(Sale.date).all()
    nn = {t.date: t.number for t in TaxInvoice.query.filter(
        TaxInvoice.org_id == g.org.id, TaxInvoice.date >= d1, TaxInvoice.date <= d2)}
    rows = [{"date": d, "total": r2(t), "count": c, "vat": r2(t / 6), "nn": nn.get(d)} for d, t, c in days]
    out_vat = r2(sum(r["vat"] for r in rows))
    purch = Purchase.query.filter(Purchase.org_id == g.org.id, Purchase.date >= d1,
                                  Purchase.date <= d2, Purchase.supplier_vat == True).all()  # noqa
    in_vat_ok = r2(sum(p.vat for p in purch if p.doc_received))
    missing = [p for p in purch if not p.doc_received]
    return render_template("vat.html", ym=ym, rows=rows, out_vat=out_vat, in_vat_ok=in_vat_ok,
                           missing=missing, in_vat_missing=r2(sum(p.vat for p in missing)),
                           total=r2(sum(r["total"] for r in rows)))


def build_nn_xml(org, date, number, lines):
    """XML зведеної ПН за денним підсумком (неплатник) у форматі «для обміну звітністю» M.E.Doc.
    ЧЕРНЕТКА: назви полів звіряємо з вашим зразком експорту з M.E.Doc."""
    charcode = get_setting("nn_charcode", "J1201016")
    sum_novat = r2(sum(r2(l["sum"] / 1.2) for l in lines))
    total = r2(sum(l["sum"] for l in lines))
    vat_sum = r2(total - sum_novat)
    rows = []

    def row(name, value, line=0, tab=0):
        if value is None or value == "":
            return  # порожні ROW M.E.Doc не приймає
        v = str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        rows.append(f'        <ROW LINE="{line}" TAB="{tab}" NAME="{name}"><VALUE>{v}</VALUE></ROW>')

    row("FIRM_EDRPOU", org.edrpou)
    row("FIRM_INN", org.vat_ipn)
    row("FIRM_NAME", org.name)
    row("N13", "1")            # не видається покупцю
    row("N14", "02")           # тип причини 02 — постачання неплатнику
    row("N11", date.strftime("%d.%m.%Y"))
    row("N2_11", number)
    row("N3", "Неплатник")
    row("N4", "100000000000")
    row("A5_7", f"{sum_novat:.2f}")
    row("A6_7", f"{vat_sum:.2f}")
    row("A6_11", f"{vat_sum:.2f}")
    row("A7_11", f"{total:.2f}")
    row("N10", org.director)
    row("INN", org.director_inn)
    for i, l in enumerate(lines):
        s_nv = r2(l["sum"] / 1.2)
        price_nv = round(s_nv / l["qty"], 2) if l["qty"] else s_nv
        row("TAB1_A1", i + 1, i, 1)                  # № з/п
        row("TAB1_A13", l["name"], i, 1)             # опис товару
        row("TAB1_A131", l.get("uktzed"), i, 1)      # код УКТЗЕД
        row("TAB1_A14", l.get("unit") or "шт", i, 1)  # одиниця виміру
        row("TAB1_A141", "2009" if (l.get("unit") or "шт") == "шт" else "", i, 1)  # код од. (шт = 2009)
        row("TAB1_A15", f'{l["qty"]:g}', i, 1)       # кількість
        row("TAB1_A16", f"{price_nv:.2f}", i, 1)     # ціна без ПДВ
        row("TAB1_A8", "20", i, 1)                   # код ставки
        row("TAB1_A10", f"{s_nv:.2f}", i, 1)         # обсяг без ПДВ
    xml = ('<?xml version="1.0" encoding="windows-1251"?>\n<ZVIT>\n  <TRANSPORT>\n'
           f'    <CREATEDATE>{today().strftime("%d.%m.%Y")}</CREATEDATE>\n    <VERSION>4.1</VERSION>\n'
           f'  </TRANSPORT>\n  <ORG>\n    <FIELDS>\n      <EDRPOU>{org.edrpou}</EDRPOU>\n    </FIELDS>\n'
           '    <CARD>\n      <FIELDS>\n        <PERTYPE>0</PERTYPE>\n'
           f'        <PERDATE>{date.replace(day=1).strftime("%d.%m.%Y")}</PERDATE>\n'
           f'        <CHARCODE>{charcode}</CHARCODE>\n        <DOCID>{uuid.uuid4()}</DOCID>\n'
           '      </FIELDS>\n      <DOCUMENT>\n' + "\n".join(rows) +
           '\n      </DOCUMENT>\n    </CARD>\n  </ORG>\n</ZVIT>\n')
    return xml.encode("cp1251", errors="replace")


@app.route("/vat/nn/<day>")
@admin_required
def vat_nn(day):
    org = g.org
    d = parse_date(day)
    if not d:
        abort(404)
    if not org.vat_payer:
        flash("Ця фірма не платник ПДВ — податкові накладні не потрібні", "err")
        return redirect(url_for("vat"))
    if not (org.edrpou and org.vat_ipn):
        flash("Заповніть ЄДРПОУ та ІПН платника ПДВ у налаштуваннях фірми", "err")
        return redirect(url_for("admin_orgs"))
    agg = {}
    for s in Sale.query.filter_by(org_id=org.id, date=d):
        for it in s.items:
            prod = db.session.get(Product, it.product_id) if it.product_id else None
            key = (it.product_id or it.name, it.price)
            a = agg.setdefault(key, {"name": it.name, "qty": 0, "sum": 0,
                                     "uktzed": prod.uktzed if prod else "",
                                     "unit": prod.unit if prod else "шт"})
            a["qty"] += it.qty; a["sum"] = r2(a["sum"] + it.sum)
    if not agg:
        flash("За цей день продажів немає", "err"); return redirect(url_for("vat"))
    t = TaxInvoice.query.filter_by(org_id=org.id, date=d).first()
    if not t:
        last = db.session.query(func.max(TaxInvoice.number)).filter(
            TaxInvoice.org_id == org.id,
            func.extract("year", TaxInvoice.date) == d.year).scalar() or 0
        t = TaxInvoice(org_id=org.id, date=d, number=last + 1)
        db.session.add(t); db.session.commit()
    data = build_nn_xml(org, d, t.number, list(agg.values()))
    return Response(data, mimetype="application/xml",
                    headers={"Content-Disposition": f"attachment; filename=PN_{d:%Y%m%d}_{t.number}.xml"})


# ---------------------------------------------------------------- імпорт з 1С (разово)
COLS = {
    "code": ["код", "артикул", "code", "sku"],
    "name": ["номенклатура", "найменування", "наименование", "назва", "товар", "name"],
    "price": ["ціна", "цена", "роздрібна", "розничная", "price"],
    "qty": ["кількість", "количество", "залишок", "остаток", "к-сть", "кол-во", "qty"],
    "store": ["склад", "магазин", "store"],
    "unit": ["од.", "один", "ед.", "unit"],
}


def detect_cols(header):
    res = {}
    for i, h in enumerate(header):
        h = str(h or "").strip().lower()
        for key, words in COLS.items():
            if key not in res and any(w in h for w in words):
                res[key] = i; break
    return res


def read_table(file):
    fn = file.filename.lower()
    data = file.read()
    if fn.endswith((".xlsx", ".xlsm")):
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        return [list(r) for r in wb.active.iter_rows(values_only=True)]
    for enc in ("utf-8-sig", "cp1251"):
        try:
            text = data.decode(enc); break
        except UnicodeDecodeError:
            continue
    delim = ";" if text.count(";") > text.count(",") else ","
    return list(csv.reader(io.StringIO(text), delimiter=delim))


@app.route("/import", methods=["GET", "POST"])
@admin_required
def import_1c():
    stores = Store.query.order_by(Store.id).all()
    report = None
    if request.method == "POST":
        f = request.files.get("file")
        if not f or not f.filename:
            flash("Оберіть файл", "err"); return redirect(url_for("import_1c"))
        try:
            table = read_table(f)
        except Exception as e:
            flash(f"Не вдалося прочитати файл: {e}", "err"); return redirect(url_for("import_1c"))
        hdr_i, cols = None, {}
        for i, r in enumerate(table[:30]):          # шукаємо рядок із заголовками
            c = detect_cols(r)
            if "name" in c and ("qty" in c or "price" in c):
                hdr_i, cols = i, c; break
        if hdr_i is None:
            flash("Не знайшов рядок із заголовками. Потрібні колонки: Номенклатура/Назва + Кількість/Залишок", "err")
            return redirect(url_for("import_1c"))
        default_store = request.form.get("store", type=int)
        mode = request.form.get("mode", "set")
        created = updated = stock_rows = skipped = 0
        new_stores = set()
        store_by_name = {s.name.lower(): s for s in stores}
        for r in table[hdr_i + 1:]:
            def cell(k):
                i = cols.get(k)
                return r[i] if i is not None and i < len(r) else None
            name = str(cell("name") or "").strip()
            if not name or name.lower() in ("итого", "разом", "всього", "итог"):
                skipped += 1; continue
            code = str(cell("code") or "").strip()
            if code.endswith(".0"):
                code = code[:-2]
            prod = (Product.query.filter_by(code=code).first() if code else None) or \
                Product.query.filter_by(name=name).first()
            if not prod:
                prod = Product(code=code, name=name); db.session.add(prod); created += 1
            else:
                updated += 1
            if cell("price") not in (None, ""):
                prod.price = num(cell("price"), prod.price or 0)
            if cell("unit"):
                prod.unit = str(cell("unit")).strip()[:20]
            if code and not prod.code:
                prod.code = code
            db.session.flush()
            if "qty" in cols:
                store = None
                sname = str(cell("store") or "").strip()
                if sname:
                    store = store_by_name.get(sname.lower())
                    if not store:
                        store = Store(name=sname); db.session.add(store); db.session.flush()
                        store_by_name[sname.lower()] = store; new_stores.add(sname)
                else:
                    store = db.session.get(Store, default_store)
                if store:
                    q = num(cell("qty"))
                    st = Stock.query.filter_by(org_id=g.org.id, store_id=store.id, product_id=prod.id).first()
                    if not st:
                        st = Stock(org_id=g.org.id, store_id=store.id, product_id=prod.id, qty=0)
                        db.session.add(st)
                    st.qty = r2(q if mode == "set" else (st.qty or 0) + q)
                    stock_rows += 1
        db.session.commit()
        report = dict(created=created, updated=updated, stock_rows=stock_rows, skipped=skipped,
                      new_stores=sorted(new_stores), cols=cols, org=g.org.name)
    return render_template("import.html", stores=stores, report=report)


# ---------------------------------------------------------------- KeyCRM
def keycrm_get(path, params):
    key = os.environ.get("KEYCRM_API_KEY", "")
    if not key:
        raise RuntimeError("Не задано KEYCRM_API_KEY у змінних сервера")
    r = requests.get(KEYCRM_API + path, params=params, timeout=30,
                     headers={"Authorization": f"Bearer {key}", "Accept": "application/json"})
    r.raise_for_status()
    return r.json()


@app.route("/keycrm", methods=["GET", "POST"])
@admin_required
def keycrm():
    stores = Store.query.order_by(Store.id).all()
    statuses, result = [], None
    if request.method == "POST" and request.form.get("action") == "save":
        set_setting("keycrm_status_ids", request.form.get("status_ids", "").replace(" ", ""))
        set_setting("keycrm_store_id", request.form.get("store", ""))
        set_setting("keycrm_org_id", request.form.get("org", ""))
        db.session.commit(); flash("Налаштування KeyCRM збережено", "ok")
        return redirect(url_for("keycrm"))
    if request.args.get("statuses"):
        try:
            statuses = keycrm_get("/order/status", {"limit": 50}).get("data", [])
        except Exception as e:
            flash(f"KeyCRM: {e}", "err")
    if request.method == "POST" and request.form.get("action") == "import":
        d1 = parse_date(request.form.get("d1"), today())
        d2 = parse_date(request.form.get("d2"), today())
        try:
            result = keycrm_import(d1, d2)
        except Exception as e:
            flash(f"Помилка KeyCRM: {e}", "err")
    return render_template("keycrm.html", stores=stores, statuses=statuses, result=result,
                           status_ids=get_setting("keycrm_status_ids"),
                           store_id=get_setting("keycrm_store_id"), org_id=get_setting("keycrm_org_id"),
                           has_key=bool(os.environ.get("KEYCRM_API_KEY")), today=today().isoformat())


def keycrm_import(d1, d2):
    status_ids = [s for s in get_setting("keycrm_status_ids").split(",") if s]
    store_id = int(get_setting("keycrm_store_id") or 0)
    org_id = int(get_setting("keycrm_org_id") or 0)
    if not (status_ids and store_id and org_id):
        raise RuntimeError("Спочатку збережіть налаштування: статус «Виконано», магазин і фірму")
    added = skipped = unmatched = 0
    page = 1
    while True:
        params = {"limit": 50, "page": page, "include": "products",
                  "filter[created_between]": f"{d1} 00:00:00,{d2} 23:59:59",
                  "filter[status_id]": ",".join(status_ids)}
        data = keycrm_get("/order", params)
        orders = data.get("data", [])
        for o in orders:
            if str(o.get("status_id")) not in status_ids:
                continue
            ext = str(o.get("id"))
            if Sale.query.filter_by(source="keycrm", ext_id=ext).first():
                skipped += 1; continue
            od = (o.get("ordered_at") or o.get("created_at") or str(d1))[:10]
            s = Sale(org_id=org_id, store_id=store_id, date=parse_date(od, d1), source="keycrm",
                     ext_id=ext, payment="онлайн", comment=f"KeyCRM #{ext}")
            for p in o.get("products") or []:
                sku = str(p.get("sku") or "").strip()
                name = p.get("name") or sku or "Товар"
                prod = (Product.query.filter_by(code=sku).first() if sku else None) or \
                    Product.query.filter_by(name=name).first()
                if not prod:
                    unmatched += 1
                q = num(p.get("quantity"), 1)
                pr = num(p.get("price_sold") if p.get("price_sold") is not None else p.get("price"))
                s.items.append(SaleItem(product_id=prod.id if prod else None, name=name,
                                        qty=q, price=pr, sum=r2(q * pr)))
                if prod:
                    change_stock(org_id, store_id, prod.id, -q)
            s.total = r2(sum(i.sum for i in s.items))
            if s.items:
                db.session.add(s); added += 1
        db.session.commit()
        last = (data.get("last_page") or data.get("meta", {}).get("last_page") or 1)
        if page >= int(last) or not orders:
            break
        page += 1
    return {"added": added, "skipped": skipped, "unmatched": unmatched}


# ---------------------------------------------------------------- адмінка
@app.route("/admin/orgs", methods=["GET", "POST"])
@admin_required
def admin_orgs():
    if request.method == "POST":
        oid = request.form.get("id", type=int)
        o = db.session.get(Org, oid) if oid else Org()
        for f in ("name", "kind", "edrpou", "vat_ipn", "director", "director_inn"):
            setattr(o, f, request.form.get(f, "").strip())
        o.vat_payer = bool(request.form.get("vat_payer"))
        o.active = bool(request.form.get("active"))
        if o.name:
            db.session.add(o); db.session.commit(); flash("Фірму збережено", "ok")
        return redirect(url_for("admin_orgs"))
    return render_template("admin_orgs.html", orgs=Org.query.order_by(Org.id).all(),
                           charcode=get_setting("nn_charcode", "J1201016"))


@app.route("/admin/charcode", methods=["POST"])
@admin_required
def admin_charcode():
    set_setting("nn_charcode", request.form.get("charcode", "J1201016").strip())
    db.session.commit(); flash("Код форми ПН збережено", "ok")
    return redirect(url_for("admin_orgs"))


@app.route("/admin/stores", methods=["GET", "POST"])
@admin_required
def admin_stores():
    if request.method == "POST":
        sid = request.form.get("id", type=int)
        s = db.session.get(Store, sid) if sid else Store()
        s.name = request.form.get("name", "").strip()
        s.active = bool(request.form.get("active"))
        if s.name:
            db.session.add(s); db.session.commit(); flash("Магазин збережено", "ok")
        return redirect(url_for("admin_stores"))
    return render_template("admin_stores.html", stores=Store.query.order_by(Store.id).all())


@app.route("/admin/users", methods=["GET", "POST"])
@admin_required
def admin_users():
    if request.method == "POST":
        uid = request.form.get("id", type=int)
        u = db.session.get(User, uid) if uid else User()
        login_ = request.form.get("login", "").strip()
        other = User.query.filter_by(login=login_).first()
        if not login_ or (other and other.id != u.id):
            flash("Логін порожній або вже зайнятий", "err"); return redirect(url_for("admin_users"))
        u.login = login_
        u.name = request.form.get("name", "").strip()
        u.role = request.form.get("role", "manager")
        u.store_id = request.form.get("store", type=int) or None
        u.active = bool(request.form.get("active"))
        pw = request.form.get("password", "")
        if pw:
            u.pw = generate_password_hash(pw)
        if not u.pw:
            flash("Для нового користувача задайте пароль", "err"); return redirect(url_for("admin_users"))
        if u.role == "manager" and not u.store_id:
            flash("Менеджеру потрібно вибрати магазин", "err"); return redirect(url_for("admin_users"))
        db.session.add(u); db.session.commit(); flash("Користувача збережено", "ok")
        return redirect(url_for("admin_users"))
    return render_template("admin_users.html", users=User.query.order_by(User.id).all(),
                           stores=Store.query.order_by(Store.id).all())


@app.errorhandler(403)
def e403(e):
    return render_template("msg.html", msg="Немає доступу до цієї сторінки"), 403


# ---------------------------------------------------------------- шаблони
from templates import TEMPLATES  # noqa: E402
app.jinja_loader = DictLoader(TEMPLATES)

with app.app_context():
    try:
        init_db()
    except Exception as e:   # дві копії стартують одночасно — друга просто пропускає
        db.session.rollback()
        print("init_db skipped:", e, flush=True)

if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT", 5000)))
