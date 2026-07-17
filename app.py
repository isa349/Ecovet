"""
====================================================================
 SISTEMA INTEGRAL: MADERERIA + CLINICA VETERINARIA
 Flask + MySQL (XAMPP)
 --------------------------------------------------------------------
 Ejecutar:
   1. Inicia MySQL en XAMPP.
   2. Importa schema.sql (phpMyAdmin o consola).
   3. pip install -r requirements.txt
   4. python app.py
   5. Abre http://127.0.0.1:5000
 Usuarios por defecto (contraseña: 123456):
   admin / madera / vet / caja
====================================================================
"""
import datetime
import functools

from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, jsonify, abort)
from werkzeug.security import generate_password_hash, check_password_hash

import config
import db

app = Flask(__name__)
app.secret_key = config.SECRET_KEY


# ====================================================================
#  ROLES Y PERMISOS
#  Define que modulos puede ver/usar cada rol.
# ====================================================================
ROLES = {
    "admin":       "Administrador General",
    "madereria":   "Encargado de Maderería",
    "veterinario": "Médico Veterinario",
    "cajero":      "Cajero / Recepcionista",
}

# modulo -> roles permitidos
PERMISOS = {
    "dashboard":     {"admin", "madereria", "veterinario", "cajero"},
    "usuarios":      {"admin"},
    "departamentos": {"admin", "madereria"},
    "productos":     {"admin", "madereria"},
    "entradas":      {"admin", "madereria"},
    "salidas":       {"admin", "madereria"},
    "clientes":      {"admin", "veterinario", "cajero"},
    "mascotas":      {"admin", "veterinario", "cajero"},
    "consultas":     {"admin", "veterinario"},
    "citas":         {"admin", "veterinario", "cajero"},
    "pos":           {"admin", "cajero"},
    "ventas":        {"admin", "cajero"},
    "reportes":      {"admin", "madereria"},
    "graficas":      {"admin"},
}

# Menu lateral: (endpoint, etiqueta, icono, modulo)
MENU = [
    ("dashboard",     "Panel Principal",   "grid",       "dashboard"),
    ("usuarios",      "Usuarios",          "users",      "usuarios"),
    ("departamentos", "Departamentos",     "layers",     "departamentos"),
    ("productos",     "Inventario",        "box",        "productos"),
    ("entradas",      "Entradas",          "download",   "entradas"),
    ("salidas",       "Salidas",           "upload",     "salidas"),
    ("pos",           "Punto de Venta",    "cart",       "pos"),
    ("ventas",        "Ventas / Cortes",   "receipt",    "ventas"),
    ("clientes",      "Clientes",          "user",       "clientes"),
    ("mascotas",      "Mascotas",          "paw",        "mascotas"),
    ("consultas",     "Consultas",         "stethoscope","consultas"),
    ("citas",         "Citas",             "calendar",   "citas"),
    ("reportes",      "Reportes",          "file",       "reportes"),
    ("graficas",      "Gráficas y Ganancias", "chart",   "graficas"),
]


def puede(modulo, rol=None):
    rol = rol or session.get("rol")
    return rol in PERMISOS.get(modulo, set())


# ====================================================================
#  DECORADORES DE SEGURIDAD
# ====================================================================
def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def modulo_required(modulo):
    def decorator(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if not puede(modulo):
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


# Inyecta variables comunes a todas las plantillas
@app.context_processor
def inject_globals():
    return {
        "MENU": MENU,
        "ROLES": ROLES,
        "puede": puede,
        "empresa": config.EMPRESA_NOMBRE,
        "lema": config.EMPRESA_LEMA,
        "current_user": {
            "id": session.get("user_id"),
            "nombre": session.get("nombre"),
            "rol": session.get("rol"),
            "rol_nombre": ROLES.get(session.get("rol"), ""),
        },
        "anio": datetime.date.today().year,
    }


# ====================================================================
#  SEED: crea usuarios por defecto si no existen
# ====================================================================
def seed_usuarios():
    try:
        existe = db.query("SELECT COUNT(*) AS n FROM usuarios", one=True)
    except Exception as e:
        print("!! No se pudo conectar a MySQL. Revisa XAMPP y schema.sql:", e)
        return
    if existe and existe["n"] > 0:
        return
    defaults = [
        ("Administrador General", "admin",  "admin",       "555-0001"),
        ("Juan Maderero",         "madera", "madereria",   "555-0002"),
        ("Dra. Ana Veterinaria",  "vet",    "veterinario", "555-0003"),
        ("Caja Recepción",        "caja",   "cajero",      "555-0004"),
    ]
    for nombre, usuario, rol, tel in defaults:
        db.execute(
            "INSERT INTO usuarios (nombre, usuario, password_hash, rol, telefono) "
            "VALUES (%s,%s,%s,%s,%s)",
            (nombre, usuario, generate_password_hash("123456"), rol, tel),
        )
    print(">> Usuarios por defecto creados (contraseña: 123456)")


# ====================================================================
#  AUTENTICACION
# ====================================================================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        password = request.form.get("password", "")
        u = db.query("SELECT * FROM usuarios WHERE usuario=%s AND activo=1",
                     (usuario,), one=True)
        if u and check_password_hash(u["password_hash"], password):
            session.clear()
            session["user_id"] = u["id"]
            session["nombre"] = u["nombre"]
            session["rol"] = u["rol"]
            flash(f"Bienvenido, {u['nombre']}", "success")
            return redirect(url_for("dashboard"))
        flash("Usuario o contraseña incorrectos", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada", "success")
    return redirect(url_for("login"))


# ====================================================================
#  PANEL PRINCIPAL
# ====================================================================
@app.route("/")
@login_required
def dashboard():
    hoy = datetime.date.today()
    # KPIs
    total_productos = db.query("SELECT COUNT(*) n FROM productos WHERE activo=1", one=True)["n"]
    valor_inv = db.query(
        "SELECT COALESCE(SUM(stock*precio_venta),0) v FROM productos WHERE activo=1", one=True)["v"]
    bajo_stock = db.query(
        "SELECT COUNT(*) n FROM productos WHERE activo=1 AND stock<=stock_minimo", one=True)["n"]
    ventas_hoy = db.query(
        "SELECT COALESCE(SUM(total),0) v, COUNT(*) n FROM ventas WHERE DATE(fecha)=%s",
        (hoy,), one=True)
    ganancia_hoy = db.query(
        "SELECT COALESCE(SUM(total-costo_total),0) g FROM ventas WHERE DATE(fecha)=%s",
        (hoy,), one=True)["g"]
    consultas_hoy = db.query(
        "SELECT COUNT(*) n FROM consultas WHERE DATE(fecha)=%s", (hoy,), one=True)["n"]
    citas_pend = db.query(
        "SELECT COUNT(*) n FROM citas WHERE estado='pendiente'", one=True)["n"]
    total_clientes = db.query("SELECT COUNT(*) n FROM clientes", one=True)["n"]

    ultimas_ventas = db.query(
        "SELECT v.*, u.nombre usuario FROM ventas v LEFT JOIN usuarios u ON u.id=v.usuario_id "
        "ORDER BY v.fecha DESC LIMIT 8")
    alertas = db.query(
        "SELECT nombre, stock, stock_minimo FROM productos "
        "WHERE activo=1 AND stock<=stock_minimo ORDER BY stock ASC LIMIT 8")
    proximas_citas = db.query(
        "SELECT c.*, cl.nombre cliente, m.nombre mascota FROM citas c "
        "LEFT JOIN clientes cl ON cl.id=c.cliente_id "
        "LEFT JOIN mascotas m ON m.id=c.mascota_id "
        "WHERE c.estado IN ('pendiente','confirmada') ORDER BY c.fecha, c.hora LIMIT 6")

    kpis = {
        "total_productos": total_productos,
        "valor_inv": valor_inv,
        "bajo_stock": bajo_stock,
        "ventas_hoy_total": ventas_hoy["v"],
        "ventas_hoy_num": ventas_hoy["n"],
        "ganancia_hoy": ganancia_hoy,
        "consultas_hoy": consultas_hoy,
        "citas_pend": citas_pend,
        "total_clientes": total_clientes,
    }
    return render_template("dashboard.html", kpis=kpis, ultimas_ventas=ultimas_ventas,
                           alertas=alertas, proximas_citas=proximas_citas)


# ====================================================================
#  USUARIOS (solo admin)
# ====================================================================
@app.route("/usuarios")
@modulo_required("usuarios")
def usuarios():
    q = request.args.get("q", "").strip()
    if q:
        data = db.query(
            "SELECT * FROM usuarios WHERE nombre LIKE %s OR usuario LIKE %s ORDER BY id DESC",
            (f"%{q}%", f"%{q}%"))
    else:
        data = db.query("SELECT * FROM usuarios ORDER BY id DESC")
    return render_template("usuarios.html", usuarios=data, q=q)


@app.route("/usuarios/guardar", methods=["POST"])
@modulo_required("usuarios")
def usuarios_guardar():
    uid = request.form.get("id")
    nombre = request.form["nombre"].strip()
    usuario = request.form["usuario"].strip()
    rol = request.form["rol"]
    telefono = request.form.get("telefono", "").strip()
    activo = 1 if request.form.get("activo") else 0
    password = request.form.get("password", "")

    if uid:  # editar
        if password:
            db.execute(
                "UPDATE usuarios SET nombre=%s,usuario=%s,rol=%s,telefono=%s,activo=%s,password_hash=%s WHERE id=%s",
                (nombre, usuario, rol, telefono, activo, generate_password_hash(password), uid))
        else:
            db.execute(
                "UPDATE usuarios SET nombre=%s,usuario=%s,rol=%s,telefono=%s,activo=%s WHERE id=%s",
                (nombre, usuario, rol, telefono, activo, uid))
        flash("Usuario actualizado", "success")
    else:  # crear
        if not password:
            password = "123456"
        db.execute(
            "INSERT INTO usuarios (nombre,usuario,password_hash,rol,telefono,activo) VALUES (%s,%s,%s,%s,%s,%s)",
            (nombre, usuario, generate_password_hash(password), rol, telefono, activo))
        flash("Usuario creado", "success")
    return redirect(url_for("usuarios"))


@app.route("/usuarios/eliminar/<int:uid>", methods=["POST"])
@modulo_required("usuarios")
def usuarios_eliminar(uid):
    if uid == session.get("user_id"):
        flash("No puedes eliminar tu propio usuario", "error")
    else:
        db.execute("DELETE FROM usuarios WHERE id=%s", (uid,))
        flash("Usuario eliminado", "success")
    return redirect(url_for("usuarios"))


# ====================================================================
#  DEPARTAMENTOS
# ====================================================================
@app.route("/departamentos")
@modulo_required("departamentos")
def departamentos():
    data = db.query("SELECT * FROM departamentos ORDER BY tipo, nombre")
    return render_template("departamentos.html", departamentos=data)


@app.route("/departamentos/guardar", methods=["POST"])
@modulo_required("departamentos")
def departamentos_guardar():
    did = request.form.get("id")
    nombre = request.form["nombre"].strip()
    tipo = request.form["tipo"]
    desc = request.form.get("descripcion", "").strip()
    if did:
        db.execute("UPDATE departamentos SET nombre=%s,tipo=%s,descripcion=%s WHERE id=%s",
                   (nombre, tipo, desc, did))
        flash("Departamento actualizado", "success")
    else:
        db.execute("INSERT INTO departamentos (nombre,tipo,descripcion) VALUES (%s,%s,%s)",
                   (nombre, tipo, desc))
        flash("Departamento creado", "success")
    return redirect(url_for("departamentos"))


@app.route("/departamentos/eliminar/<int:did>", methods=["POST"])
@modulo_required("departamentos")
def departamentos_eliminar(did):
    db.execute("DELETE FROM departamentos WHERE id=%s", (did,))
    flash("Departamento eliminado", "success")
    return redirect(url_for("departamentos"))


# ====================================================================
#  PRODUCTOS / INVENTARIO
# ====================================================================
@app.route("/productos")
@modulo_required("productos")
def productos():
    q = request.args.get("q", "").strip()
    depto = request.args.get("depto", "").strip()
    sql = ("SELECT p.*, d.nombre depto FROM productos p "
           "LEFT JOIN departamentos d ON d.id=p.departamento_id WHERE p.activo=1")
    params = []
    if q:
        sql += " AND (p.nombre LIKE %s OR p.codigo_barras LIKE %s OR p.tipo_madera LIKE %s)"
        params += [f"%{q}%", f"%{q}%", f"%{q}%"]
    if depto:
        sql += " AND p.departamento_id=%s"
        params.append(depto)
    sql += " ORDER BY p.nombre"
    data = db.query(sql, params)
    deptos = db.query("SELECT * FROM departamentos ORDER BY nombre")
    return render_template("productos.html", productos=data, deptos=deptos, q=q, depto=depto)


@app.route("/productos/guardar", methods=["POST"])
@modulo_required("productos")
def productos_guardar():
    f = request.form
    pid = f.get("id")
    largo = float(f.get("largo") or 0)
    ancho = float(f.get("ancho") or 0)
    grueso = float(f.get("grueso") or 0)
    vals = (
        f.get("codigo_barras", "").strip() or None,
        f["nombre"].strip(),
        f.get("tipo_madera", "").strip() or None,
        f.get("departamento_id") or None,
        largo, ancho, grueso,
        f.get("unidad", "pza"),
        float(f.get("precio_compra") or 0),
        float(f.get("precio_venta") or 0),
        float(f.get("stock") or 0),
        float(f.get("stock_minimo") or 0),
    )
    if pid:
        db.execute(
            "UPDATE productos SET codigo_barras=%s,nombre=%s,tipo_madera=%s,departamento_id=%s,"
            "largo=%s,ancho=%s,grueso=%s,unidad=%s,precio_compra=%s,precio_venta=%s,stock=%s,stock_minimo=%s "
            "WHERE id=%s", vals + (pid,))
        flash("Producto actualizado", "success")
    else:
        db.execute(
            "INSERT INTO productos (codigo_barras,nombre,tipo_madera,departamento_id,largo,ancho,"
            "grueso,unidad,precio_compra,precio_venta,stock,stock_minimo) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", vals)
        flash("Producto creado", "success")
    return redirect(url_for("productos"))


@app.route("/productos/eliminar/<int:pid>", methods=["POST"])
@modulo_required("productos")
def productos_eliminar(pid):
    db.execute("UPDATE productos SET activo=0 WHERE id=%s", (pid,))
    flash("Producto dado de baja", "success")
    return redirect(url_for("productos"))


# ====================================================================
#  ENTRADAS DE INVENTARIO
# ====================================================================
@app.route("/entradas")
@modulo_required("entradas")
def entradas():
    data = db.query(
        "SELECT e.*, p.nombre producto, u.nombre usuario FROM entradas e "
        "JOIN productos p ON p.id=e.producto_id "
        "LEFT JOIN usuarios u ON u.id=e.usuario_id ORDER BY e.fecha DESC LIMIT 200")
    productos_lista = db.query("SELECT id,nombre,largo,ancho,grueso,precio_compra FROM productos WHERE activo=1 ORDER BY nombre")
    return render_template("entradas.html", entradas=data, productos=productos_lista)


@app.route("/entradas/guardar", methods=["POST"])
@modulo_required("entradas")
def entradas_guardar():
    f = request.form
    producto_id = int(f["producto_id"])
    cantidad = float(f["cantidad"])
    costo_unitario = float(f.get("costo_unitario") or 0)
    p = db.query("SELECT largo,ancho,grueso FROM productos WHERE id=%s", (producto_id,), one=True)
    vol_pieza = (p["largo"] or 0) * (p["ancho"] or 0) * (p["grueso"] or 0)
    volumen = round(float(vol_pieza) * cantidad, 4)
    total = round(costo_unitario * cantidad, 2)
    db.execute_many([
        ("INSERT INTO entradas (producto_id,cantidad,volumen,costo_unitario,total,proveedor,usuario_id,nota) "
         "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
         (producto_id, cantidad, volumen, costo_unitario, total,
          f.get("proveedor", "").strip(), session["user_id"], f.get("nota", "").strip())),
        ("UPDATE productos SET stock=stock+%s WHERE id=%s", (cantidad, producto_id)),
    ])
    flash(f"Entrada registrada. Volumen: {volumen} m³", "success")
    return redirect(url_for("entradas"))


@app.route("/entradas/eliminar/<int:eid>", methods=["POST"])
@modulo_required("entradas")
def entradas_eliminar(eid):
    e = db.query("SELECT * FROM entradas WHERE id=%s", (eid,), one=True)
    if e:
        db.execute_many([
            ("UPDATE productos SET stock=stock-%s WHERE id=%s", (e["cantidad"], e["producto_id"])),
            ("DELETE FROM entradas WHERE id=%s", (eid,)),
        ])
        flash("Entrada eliminada y stock ajustado", "success")
    return redirect(url_for("entradas"))


# ====================================================================
#  SALIDAS DE INVENTARIO
# ====================================================================
@app.route("/salidas")
@modulo_required("salidas")
def salidas():
    data = db.query(
        "SELECT s.*, p.nombre producto, u.nombre usuario FROM salidas s "
        "JOIN productos p ON p.id=s.producto_id "
        "LEFT JOIN usuarios u ON u.id=s.usuario_id ORDER BY s.fecha DESC LIMIT 200")
    productos_lista = db.query("SELECT id,nombre,largo,ancho,grueso,stock FROM productos WHERE activo=1 ORDER BY nombre")
    return render_template("salidas.html", salidas=data, productos=productos_lista)


@app.route("/salidas/guardar", methods=["POST"])
@modulo_required("salidas")
def salidas_guardar():
    f = request.form
    producto_id = int(f["producto_id"])
    cantidad = float(f["cantidad"])
    p = db.query("SELECT largo,ancho,grueso,stock FROM productos WHERE id=%s", (producto_id,), one=True)
    if cantidad > float(p["stock"]):
        flash("No hay suficiente stock para esta salida", "error")
        return redirect(url_for("salidas"))
    vol_pieza = (p["largo"] or 0) * (p["ancho"] or 0) * (p["grueso"] or 0)
    volumen = round(float(vol_pieza) * cantidad, 4)
    db.execute_many([
        ("INSERT INTO salidas (producto_id,cantidad,volumen,motivo,usuario_id,nota) "
         "VALUES (%s,%s,%s,%s,%s,%s)",
         (producto_id, cantidad, volumen, f.get("motivo", "").strip(),
          session["user_id"], f.get("nota", "").strip())),
        ("UPDATE productos SET stock=stock-%s WHERE id=%s", (cantidad, producto_id)),
    ])
    flash(f"Salida registrada. Volumen: {volumen} m³", "success")
    return redirect(url_for("salidas"))


@app.route("/salidas/eliminar/<int:sid>", methods=["POST"])
@modulo_required("salidas")
def salidas_eliminar(sid):
    s = db.query("SELECT * FROM salidas WHERE id=%s", (sid,), one=True)
    if s:
        db.execute_many([
            ("UPDATE productos SET stock=stock+%s WHERE id=%s", (s["cantidad"], s["producto_id"])),
            ("DELETE FROM salidas WHERE id=%s", (sid,)),
        ])
        flash("Salida eliminada y stock ajustado", "success")
    return redirect(url_for("salidas"))


# ====================================================================
#  CLIENTES
# ====================================================================
@app.route("/clientes")
@modulo_required("clientes")
def clientes():
    q = request.args.get("q", "").strip()
    if q:
        data = db.query("SELECT * FROM clientes WHERE nombre LIKE %s OR telefono LIKE %s ORDER BY nombre",
                        (f"%{q}%", f"%{q}%"))
    else:
        data = db.query("SELECT * FROM clientes ORDER BY nombre")
    return render_template("clientes.html", clientes=data, q=q)


@app.route("/clientes/guardar", methods=["POST"])
@modulo_required("clientes")
def clientes_guardar():
    f = request.form
    cid = f.get("id")
    vals = (f["nombre"].strip(), f.get("telefono", "").strip(),
            f.get("email", "").strip(), f.get("direccion", "").strip())
    if cid:
        db.execute("UPDATE clientes SET nombre=%s,telefono=%s,email=%s,direccion=%s WHERE id=%s",
                   vals + (cid,))
        flash("Cliente actualizado", "success")
    else:
        db.execute("INSERT INTO clientes (nombre,telefono,email,direccion) VALUES (%s,%s,%s,%s)", vals)
        flash("Cliente creado", "success")
    return redirect(url_for("clientes"))


@app.route("/clientes/eliminar/<int:cid>", methods=["POST"])
@modulo_required("clientes")
def clientes_eliminar(cid):
    db.execute("DELETE FROM clientes WHERE id=%s", (cid,))
    flash("Cliente eliminado", "success")
    return redirect(url_for("clientes"))


# ====================================================================
#  MASCOTAS
# ====================================================================
@app.route("/mascotas")
@modulo_required("mascotas")
def mascotas():
    data = db.query(
        "SELECT m.*, c.nombre dueno FROM mascotas m JOIN clientes c ON c.id=m.cliente_id "
        "ORDER BY m.nombre")
    clientes_lista = db.query("SELECT id,nombre FROM clientes ORDER BY nombre")
    return render_template("mascotas.html", mascotas=data, clientes=clientes_lista)


@app.route("/mascotas/guardar", methods=["POST"])
@modulo_required("mascotas")
def mascotas_guardar():
    f = request.form
    mid = f.get("id")
    vals = (f["cliente_id"], f["nombre"].strip(), f.get("especie", "").strip(),
            f.get("raza", "").strip(), f.get("sexo", "ND"),
            f.get("edad", "").strip(), f.get("color", "").strip())
    if mid:
        db.execute("UPDATE mascotas SET cliente_id=%s,nombre=%s,especie=%s,raza=%s,sexo=%s,edad=%s,color=%s WHERE id=%s",
                   vals + (mid,))
        flash("Mascota actualizada", "success")
    else:
        db.execute("INSERT INTO mascotas (cliente_id,nombre,especie,raza,sexo,edad,color) VALUES (%s,%s,%s,%s,%s,%s,%s)", vals)
        flash("Mascota registrada", "success")
    return redirect(url_for("mascotas"))


@app.route("/mascotas/eliminar/<int:mid>", methods=["POST"])
@modulo_required("mascotas")
def mascotas_eliminar(mid):
    db.execute("DELETE FROM mascotas WHERE id=%s", (mid,))
    flash("Mascota eliminada", "success")
    return redirect(url_for("mascotas"))


# ====================================================================
#  CONSULTAS Y RECETAS
# ====================================================================
@app.route("/consultas")
@modulo_required("consultas")
def consultas():
    data = db.query(
        "SELECT c.*, m.nombre mascota, cl.nombre dueno, u.nombre vet FROM consultas c "
        "JOIN mascotas m ON m.id=c.mascota_id JOIN clientes cl ON cl.id=m.cliente_id "
        "LEFT JOIN usuarios u ON u.id=c.veterinario_id ORDER BY c.fecha DESC LIMIT 200")
    mascotas_lista = db.query(
        "SELECT m.id, CONCAT(m.nombre,' (',c.nombre,')') label FROM mascotas m "
        "JOIN clientes c ON c.id=m.cliente_id ORDER BY m.nombre")
    return render_template("consultas.html", consultas=data, mascotas=mascotas_lista)


@app.route("/consulta/<int:cid>")
@modulo_required("consultas")
def consulta_detalle(cid):
    c = db.query(
        "SELECT c.*, m.nombre mascota, m.especie, m.raza, cl.nombre dueno, u.nombre vet "
        "FROM consultas c JOIN mascotas m ON m.id=c.mascota_id "
        "JOIN clientes cl ON cl.id=m.cliente_id LEFT JOIN usuarios u ON u.id=c.veterinario_id "
        "WHERE c.id=%s", (cid,), one=True)
    if not c:
        abort(404)
    recetas = db.query("SELECT * FROM recetas WHERE consulta_id=%s", (cid,))
    return render_template("consulta_detalle.html", c=c, recetas=recetas)


@app.route("/consultas/guardar", methods=["POST"])
@modulo_required("consultas")
def consultas_guardar():
    f = request.form
    cid = f.get("id")
    vals = (f["mascota_id"], session["user_id"], f.get("motivo", "").strip(),
            f.get("diagnostico", "").strip(), f.get("tratamiento", "").strip(),
            float(f.get("peso") or 0), float(f.get("temperatura") or 0),
            float(f.get("costo") or 0))
    if cid:
        db.execute("UPDATE consultas SET mascota_id=%s,veterinario_id=%s,motivo=%s,diagnostico=%s,"
                   "tratamiento=%s,peso=%s,temperatura=%s,costo=%s WHERE id=%s", vals + (cid,))
        flash("Consulta actualizada", "success")
        return redirect(url_for("consulta_detalle", cid=cid))
    else:
        new_id = db.execute("INSERT INTO consultas (mascota_id,veterinario_id,motivo,diagnostico,"
                            "tratamiento,peso,temperatura,costo) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", vals)
        flash("Consulta registrada. Agrega la receta si es necesario.", "success")
        return redirect(url_for("consulta_detalle", cid=new_id))


@app.route("/consultas/eliminar/<int:cid>", methods=["POST"])
@modulo_required("consultas")
def consultas_eliminar(cid):
    db.execute("DELETE FROM consultas WHERE id=%s", (cid,))
    flash("Consulta eliminada", "success")
    return redirect(url_for("consultas"))


@app.route("/recetas/guardar", methods=["POST"])
@modulo_required("consultas")
def recetas_guardar():
    f = request.form
    cid = f["consulta_id"]
    db.execute("INSERT INTO recetas (consulta_id,medicamento,dosis,frecuencia,indicaciones) "
               "VALUES (%s,%s,%s,%s,%s)",
               (cid, f["medicamento"].strip(), f.get("dosis", "").strip(),
                f.get("frecuencia", "").strip(), f.get("indicaciones", "").strip()))
    flash("Medicamento agregado a la receta", "success")
    return redirect(url_for("consulta_detalle", cid=cid))


@app.route("/recetas/eliminar/<int:rid>", methods=["POST"])
@modulo_required("consultas")
def recetas_eliminar(rid):
    r = db.query("SELECT consulta_id FROM recetas WHERE id=%s", (rid,), one=True)
    db.execute("DELETE FROM recetas WHERE id=%s", (rid,))
    flash("Medicamento eliminado", "success")
    return redirect(url_for("consulta_detalle", cid=r["consulta_id"]))


# ====================================================================
#  CITAS
# ====================================================================
@app.route("/citas")
@modulo_required("citas")
def citas():
    data = db.query(
        "SELECT c.*, cl.nombre cliente, m.nombre mascota FROM citas c "
        "LEFT JOIN clientes cl ON cl.id=c.cliente_id "
        "LEFT JOIN mascotas m ON m.id=c.mascota_id ORDER BY c.fecha DESC, c.hora DESC LIMIT 200")
    clientes_lista = db.query("SELECT id,nombre FROM clientes ORDER BY nombre")
    mascotas_lista = db.query("SELECT id,nombre,cliente_id FROM mascotas ORDER BY nombre")
    return render_template("citas.html", citas=data, clientes=clientes_lista, mascotas=mascotas_lista)


@app.route("/citas/guardar", methods=["POST"])
@modulo_required("citas")
def citas_guardar():
    f = request.form
    cid = f.get("id")
    vals = (f.get("cliente_id") or None, f.get("mascota_id") or None,
            f["fecha"], f["hora"], f.get("motivo", "").strip(), f.get("estado", "pendiente"))
    if cid:
        db.execute("UPDATE citas SET cliente_id=%s,mascota_id=%s,fecha=%s,hora=%s,motivo=%s,estado=%s WHERE id=%s",
                   vals + (cid,))
        flash("Cita actualizada", "success")
    else:
        db.execute("INSERT INTO citas (cliente_id,mascota_id,fecha,hora,motivo,estado) VALUES (%s,%s,%s,%s,%s,%s)", vals)
        flash("Cita agendada", "success")
    return redirect(url_for("citas"))


@app.route("/citas/eliminar/<int:cid>", methods=["POST"])
@modulo_required("citas")
def citas_eliminar(cid):
    db.execute("DELETE FROM citas WHERE id=%s", (cid,))
    flash("Cita eliminada", "success")
    return redirect(url_for("citas"))


# ====================================================================
#  PUNTO DE VENTA + CODIGO DE BARRAS
# ====================================================================
@app.route("/pos")
@modulo_required("pos")
def pos():
    productos_lista = db.query(
        "SELECT id,codigo_barras,nombre,precio_venta,precio_compra,stock,unidad "
        "FROM productos WHERE activo=1 ORDER BY nombre")
    return render_template("pos.html", productos=productos_lista)


@app.route("/api/producto")
@modulo_required("pos")
def api_producto():
    """Busca un producto por codigo de barras (para el lector/escaner)."""
    codigo = request.args.get("codigo", "").strip()
    p = db.query("SELECT id,codigo_barras,nombre,precio_venta,precio_compra,stock,unidad "
                 "FROM productos WHERE codigo_barras=%s AND activo=1", (codigo,), one=True)
    if not p:
        return jsonify({"ok": False})
    return jsonify({"ok": True, "producto": p})


@app.route("/pos/cobrar", methods=["POST"])
@modulo_required("pos")
def pos_cobrar():
    data = request.get_json(force=True)
    items = data.get("items", [])
    if not items:
        return jsonify({"ok": False, "error": "Carrito vacío"}), 400
    tipo = data.get("tipo", "general")
    metodo = data.get("metodo", "efectivo")
    cliente = data.get("cliente", "Publico general").strip() or "Publico general"
    descuento = float(data.get("descuento") or 0)

    subtotal = 0.0
    costo_total = 0.0
    for it in items:
        subtotal += float(it["precio"]) * float(it["cantidad"])
        costo_total += float(it.get("costo") or 0) * float(it["cantidad"])
    total = round(subtotal - descuento, 2)
    folio = "V" + datetime.datetime.now().strftime("%Y%m%d%H%M%S")

    conn = db.get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO ventas (folio,tipo,cliente_nombre,subtotal,descuento,total,costo_total,metodo_pago,usuario_id) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (folio, tipo, cliente, subtotal, descuento, total, costo_total, metodo, session["user_id"]))
            venta_id = cur.lastrowid
            for it in items:
                importe = round(float(it["precio"]) * float(it["cantidad"]), 2)
                cur.execute(
                    "INSERT INTO venta_detalle (venta_id,producto_id,descripcion,cantidad,precio_unitario,costo_unitario,importe) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (venta_id, it.get("id") or None, it["nombre"], it["cantidad"],
                     it["precio"], it.get("costo") or 0, importe))
                if it.get("id"):
                    cur.execute("UPDATE productos SET stock=stock-%s WHERE id=%s",
                                (it["cantidad"], it["id"]))
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"ok": False, "error": str(e)}), 500
    finally:
        conn.close()

    return jsonify({"ok": True, "folio": folio, "venta_id": venta_id, "total": total})


@app.route("/ticket/<int:venta_id>")
@modulo_required("ventas")
def ticket(venta_id):
    v = db.query("SELECT v.*, u.nombre usuario FROM ventas v LEFT JOIN usuarios u ON u.id=v.usuario_id "
                 "WHERE v.id=%s", (venta_id,), one=True)
    if not v:
        abort(404)
    detalle = db.query("SELECT * FROM venta_detalle WHERE venta_id=%s", (venta_id,))
    return render_template("ticket.html", v=v, detalle=detalle)


# ====================================================================
#  VENTAS / CORTES
# ====================================================================
@app.route("/ventas")
@modulo_required("ventas")
def ventas():
    desde = request.args.get("desde") or datetime.date.today().isoformat()
    hasta = request.args.get("hasta") or datetime.date.today().isoformat()
    tipo = request.args.get("tipo", "")
    sql = ("SELECT v.*, u.nombre usuario FROM ventas v LEFT JOIN usuarios u ON u.id=v.usuario_id "
           "WHERE DATE(v.fecha) BETWEEN %s AND %s")
    params = [desde, hasta]
    if tipo:
        sql += " AND v.tipo=%s"
        params.append(tipo)
    sql += " ORDER BY v.fecha DESC"
    data = db.query(sql, params)
    tot = db.query(
        "SELECT COALESCE(SUM(total),0) total, COALESCE(SUM(total-costo_total),0) ganancia, COUNT(*) n "
        "FROM ventas WHERE DATE(fecha) BETWEEN %s AND %s" + (" AND tipo=%s" if tipo else ""),
        params, one=True)
    return render_template("ventas.html", ventas=data, tot=tot, desde=desde, hasta=hasta, tipo=tipo)


# ====================================================================
#  REPORTES
# ====================================================================
@app.route("/reportes")
@modulo_required("reportes")
def reportes():
    desde = request.args.get("desde") or (datetime.date.today() - datetime.timedelta(days=30)).isoformat()
    hasta = request.args.get("hasta") or datetime.date.today().isoformat()

    resumen_ventas = db.query(
        "SELECT tipo, COUNT(*) n, COALESCE(SUM(total),0) total, COALESCE(SUM(total-costo_total),0) ganancia "
        "FROM ventas WHERE DATE(fecha) BETWEEN %s AND %s GROUP BY tipo", (desde, hasta))
    top_productos = db.query(
        "SELECT vd.descripcion, SUM(vd.cantidad) cant, SUM(vd.importe) importe "
        "FROM venta_detalle vd JOIN ventas v ON v.id=vd.venta_id "
        "WHERE DATE(v.fecha) BETWEEN %s AND %s GROUP BY vd.descripcion ORDER BY importe DESC LIMIT 10",
        (desde, hasta))
    entradas_tot = db.query(
        "SELECT COALESCE(SUM(cantidad),0) cant, COALESCE(SUM(volumen),0) vol, COALESCE(SUM(total),0) total "
        "FROM entradas WHERE DATE(fecha) BETWEEN %s AND %s", (desde, hasta), one=True)
    salidas_tot = db.query(
        "SELECT COALESCE(SUM(cantidad),0) cant, COALESCE(SUM(volumen),0) vol "
        "FROM salidas WHERE DATE(fecha) BETWEEN %s AND %s", (desde, hasta), one=True)
    consultas_tot = db.query(
        "SELECT COUNT(*) n, COALESCE(SUM(costo),0) total FROM consultas "
        "WHERE DATE(fecha) BETWEEN %s AND %s", (desde, hasta), one=True)

    return render_template("reportes.html", desde=desde, hasta=hasta,
                           resumen_ventas=resumen_ventas, top_productos=top_productos,
                           entradas_tot=entradas_tot, salidas_tot=salidas_tot,
                           consultas_tot=consultas_tot)


# ====================================================================
#  GRAFICAS Y GANANCIAS (APIs de datos para Chart.js)
# ====================================================================
@app.route("/graficas")
@modulo_required("graficas")
def graficas():
    return render_template("graficas.html")


@app.route("/api/ganancias")
@modulo_required("graficas")
def api_ganancias():
    """Ganancias agrupadas por periodo: dia, semana, mes o anio."""
    periodo = request.args.get("periodo", "dia")
    if periodo == "dia":
        fmt = "%Y-%m-%d"
        sql = ("SELECT DATE_FORMAT(fecha,'%%Y-%%m-%%d') etiqueta, "
               "SUM(total) ventas, SUM(total-costo_total) ganancia "
               "FROM ventas WHERE fecha>=DATE_SUB(CURDATE(), INTERVAL 14 DAY) "
               "GROUP BY etiqueta ORDER BY etiqueta")
    elif periodo == "semana":
        sql = ("SELECT CONCAT(YEAR(fecha),'-S',LPAD(WEEK(fecha,1),2,'0')) etiqueta, "
               "SUM(total) ventas, SUM(total-costo_total) ganancia "
               "FROM ventas WHERE fecha>=DATE_SUB(CURDATE(), INTERVAL 12 WEEK) "
               "GROUP BY etiqueta ORDER BY etiqueta")
    elif periodo == "anio":
        sql = ("SELECT YEAR(fecha) etiqueta, SUM(total) ventas, SUM(total-costo_total) ganancia "
               "FROM ventas GROUP BY etiqueta ORDER BY etiqueta")
    else:  # mes
        sql = ("SELECT DATE_FORMAT(fecha,'%%Y-%%m') etiqueta, "
               "SUM(total) ventas, SUM(total-costo_total) ganancia "
               "FROM ventas WHERE fecha>=DATE_SUB(CURDATE(), INTERVAL 12 MONTH) "
               "GROUP BY etiqueta ORDER BY etiqueta")
    rows = db.query(sql)
    return jsonify({
        "labels": [str(r["etiqueta"]) for r in rows],
        "ventas": [float(r["ventas"] or 0) for r in rows],
        "ganancia": [float(r["ganancia"] or 0) for r in rows],
    })


@app.route("/api/ventas_por_tipo")
@modulo_required("graficas")
def api_ventas_por_tipo():
    rows = db.query(
        "SELECT tipo, COALESCE(SUM(total),0) total FROM ventas "
        "WHERE fecha>=DATE_SUB(CURDATE(), INTERVAL 30 DAY) GROUP BY tipo")
    return jsonify({
        "labels": [r["tipo"] for r in rows],
        "data": [float(r["total"]) for r in rows],
    })


@app.route("/api/top_productos")
@modulo_required("graficas")
def api_top_productos():
    rows = db.query(
        "SELECT vd.descripcion, SUM(vd.importe) importe FROM venta_detalle vd "
        "JOIN ventas v ON v.id=vd.venta_id WHERE v.fecha>=DATE_SUB(CURDATE(), INTERVAL 30 DAY) "
        "GROUP BY vd.descripcion ORDER BY importe DESC LIMIT 7")
    return jsonify({
        "labels": [r["descripcion"] for r in rows],
        "data": [float(r["importe"]) for r in rows],
    })


# ====================================================================
#  MANEJO DE ERRORES
# ====================================================================
@app.errorhandler(403)
def no_autorizado(e):
    return render_template("error.html", code=403,
                           msg="No tienes permiso para acceder a este módulo."), 403


@app.errorhandler(404)
def no_encontrado(e):
    return render_template("error.html", code=404,
                           msg="La página que buscas no existe."), 404


if __name__ == "__main__":
    seed_usuarios()
    app.run(debug=True, host="127.0.0.1", port=5000)
