import webbrowser
import threading
from flask import Flask, render_template, session, redirect, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_babel import Babel
from functools import wraps

app = Flask(__name__)
app.config['SECRET_KEY'] = 'sueños2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///sueños.db'
app.config['LANGUAGES'] = ['es','en']

db = SQLAlchemy(app)

def get_locale():
    return session.get('lang','es')

babel = Babel(app, locale_selector=get_locale)

# CONFIGURACIÓN DE ROLES
ADMIN_CORREO = "irene@suenossports.com"
EDITORAS = ["ariana@suenossports.com", "veronica@suenossports.com", "maleni@suenossports.com"]

class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))
    rol = db.Column(db.String(20), default='Usuario')
    deportes = db.Column(db.String(200), default='')

# INFO EDITABLE DE DEPORTES, HORARIOS Y EVENTOS
class DeporteInfo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), unique=True)
    titulo = db.Column(db.String(100))
    descripcion = db.Column(db.Text)
    imagen = db.Column(db.String(200), default='')

class Horario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    deporte = db.Column(db.String(50))
    dia = db.Column(db.String(100))
    coach = db.Column(db.String(100))
    precio = db.Column(db.String(20))

# EVENTO YA CORREGIDO - CON PRECIO, CUPOS Y PREMIOS
class Evento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(100))
    fecha = db.Column(db.String(50))
    lugar = db.Column(db.String(100), default='')
    categoria = db.Column(db.String(50), default='')
    descripcion = db.Column(db.Text)
    precio = db.Column(db.String(20), default='Gratis')
    cupos = db.Column(db.String(20), default='32 equipos')
    premio1 = db.Column(db.String(200), default='Trofeo + medallas para campeón y subcampeón')
    premio2 = db.Column(db.String(200), default='Premio MVP del torneo')
    premio3 = db.Column(db.String(200), default='Kit deportivo para el equipo ganador')

def es_admin(): return session.get('correo') == ADMIN_CORREO
def es_equipo(): return session.get('correo') in [ADMIN_CORREO] + EDITORAS

def solo_equipo(f):
    @wraps(f)
    def decorada(*args, **kwargs):
        if 'correo' not in session: return redirect('/login')
        if not es_equipo():
            flash("Acceso denegado - Solo equipo autorizado")
            return redirect('/suenos')
        return f(*args, **kwargs)
    return decorada

def solo_admin(f):
    @wraps(f)
    def decorada(*args, **kwargs):
        if 'correo' not in session: return redirect('/login')
        if not es_admin(): return "Solo Irene", 403
        return f(*args, **kwargs)
    return decorada

# RUTAS GENERALES
@app.route('/lang/<lang>')
def set_lang(lang):
    session['lang']=lang
    return redirect(request.referrer or '/')

@app.route('/')
def index(): return render_template('bienvenida.html')

@app.route('/suenos')
def suenos(): return render_template('suenos.html')

@app.route('/deporte/<nombre>')
def deporte(nombre):
    info = DeporteInfo.query.filter_by(nombre=nombre).first()
    return render_template('deportes_detalle.html', nombre=nombre, info=info, puede_editar=es_equipo())

@app.route('/horarios')
def horarios():
    lista = Horario.query.all()
    return render_template('horarios.html', horarios=lista, puede_editar=es_equipo())

# 1. EVENTOS - LA LISTA
@app.route('/eventos')
def eventos():
    lista = Evento.query.all()
    return render_template('eventos.html', eventos=lista, puede_editar=es_equipo())

# 2. EVENTOS DETALLADOS - EL DETALLE
@app.route('/evento/<int:id>')
def evento_detalle(id):
    e = Evento.query.get_or_404(id)
    return render_template('evento_detalle.html', evento=e, puede_editar=es_equipo())

@app.route('/register', methods=['GET','POST'])
def registro():
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        email = request.form.get('email')
        password = request.form.get('password')
        if Usuario.query.filter_by(email=email).first():
            flash("Ese correo ya está registrado")
            return redirect('/register')
        nuevo = Usuario(nombre=nombre, email=email, password=password, rol="Usuario", deportes="Sin asignar")
        db.session.add(nuevo)
        db.session.commit()
        flash("Cuenta creada, ahora inicia sesión")
        return redirect('/login')
    return render_template('registro.html')

# LOGIN
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        correo = request.form.get('correo')
        contrasena = request.form.get('contrasena')
        user = Usuario.query.filter_by(email=correo, password=contrasena).first()
        if user:
            session['correo'] = user.email
            session['nombre'] = user.nombre
            session['rol'] = user.rol
            if es_equipo(): return redirect('/admin')
            return redirect('/suenos')
        else:
            flash("Correo o contraseña incorrectos")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# ADMIN - RUTAS PROTEGIDAS
@app.route('/admin')
@solo_equipo
def admin():
    usuarios = Usuario.query.all()
    return render_template('admin.html', usuarios=usuarios, admin_email=ADMIN_CORREO, mi_correo=session.get('correo'))

@app.route('/admin/editar/<int:id>', methods=['GET','POST'])
@solo_equipo
def editar_deportes(id):
    user = Usuario.query.get_or_404(id)
    if request.method == 'POST':
        user.deportes = request.form['deportes']
        db.session.commit()
        return redirect('/admin')
    return render_template('editar_deportes.html', user=user)

@app.route('/admin/agregar', methods=['POST'])
@solo_admin
def agregar_usuario():
    nuevo = Usuario(nombre=request.form['nombre'], email=request.form['email'], deportes=request.form['deportes'], password="1234", rol="Usuario")
    db.session.add(nuevo)
    db.session.commit()
    return redirect('/admin')

@app.route('/admin/eliminar/<int:id>')
@solo_admin
def eliminar_usuario(id):
    user = Usuario.query.get_or_404(id)
    if user.email == ADMIN_CORREO: return "No puedes eliminar a Irene"
    db.session.delete(user)
    db.session.commit()
    return redirect('/admin')

# EDITAR DESDE ADENTRO - SOLO EQUIPO (Irene, Ariana, Veronica, Maleni)
@app.route('/deporte/<nombre>/editar', methods=['GET','POST'])
@solo_equipo
def editar_deporte(nombre):
    info = DeporteInfo.query.filter_by(nombre=nombre).first()
    if not info:
        info = DeporteInfo(nombre=nombre, titulo=nombre.capitalize(), descripcion="Escribe aquí la descripción de " + nombre)
        db.session.add(info)
        db.session.commit()
    if request.method == 'POST':
        info.titulo = request.form['titulo']
        info.descripcion = request.form['descripcion']
        db.session.commit()
        return redirect(f'/deporte/{nombre}')
    return render_template('editar.html', info=info, titulo_pagina=info.titulo, volver=f'/deporte/{nombre}')

@app.route('/horarios/editar/<int:id>', methods=['GET','POST'])
@solo_equipo
def editar_horario(id):
    h = Horario.query.get_or_404(id)
    if request.method == 'POST':
        h.dia = request.form['dia']
        h.coach = request.form['coach']
        h.precio = request.form['precio']
        db.session.commit()
        return redirect('/horarios')
    return render_template('editar.html', h=h, titulo_pagina="Horario de " + h.deporte, volver='/horarios')

@app.route('/eventos/editar/<int:id>', methods=['GET','POST'])
@solo_equipo
def editar_evento(id):
    e = Evento.query.get_or_404(id)
    if request.method == 'POST':
        e.titulo = request.form['titulo']
        e.fecha = request.form['fecha']
        e.lugar = request.form['lugar']
        e.categoria = request.form['categoria']
        e.descripcion = request.form['descripcion']
        e.precio = request.form['precio']
        e.cupos = request.form['cupos']
        e.premio1 = request.form['premio1']
        e.premio2 = request.form['premio2']
        e.premio3 = request.form['premio3']
        db.session.commit()
        return redirect(f'/evento/{e.id}')
    return render_template('editar.html', e=e, titulo_pagina=e.titulo, volver=f'/evento/{e.id}')

# CREAR BD
with app.app_context():
    db.create_all()
    iniciales = [
        {"nombre": "Irene", "email": "irene@suenossports.com", "rol": "Admin", "deportes": "Todos", "password": "irene2010"},
        {"nombre": "Ariana", "email": "ariana@suenossports.com", "rol": "Editora", "deportes": "Vóley, Tenis", "password": "ari123"},
        {"nombre": "Veronica", "email": "veronica@suenossports.com", "rol": "Editora", "deportes": "Fútbol, Natación", "password": "vero456"},
        {"nombre": "Maleni", "email": "maleni@suenossports.com", "rol": "Editora", "deportes": "Básquet, Tenis", "password": "1234"},
    ]
    for u in iniciales:
        if not Usuario.query.filter_by(email=u["email"]).first():
            db.session.add(Usuario(**u))
            db.session.commit()

    deportes_iniciales = [
        {"nombre": "basquetbol", "titulo": "Básquetbol", "descripcion": "El básquet se juega con 5 jugadores por equipo. El objetivo es encestar el balón en la canasta rival."},
        {"nombre": "futbol", "titulo": "Fútbol", "descripcion": "El fútbol se juega con 11 jugadores por equipo. Gana quien meta más goles."},
        {"nombre": "voleibol", "titulo": "Voleibol", "descripcion": "El voleibol se juega en equipo, pasando el balón por encima de la red."},
        {"nombre": "taekwondo", "titulo": "taekwondo", "descripcion": "Disciplina, respeto y defensa personal."},
        {"nombre": "natacion", "titulo": "Natación", "descripcion": "La natación es un deporte completo que se practica en piscina."},
    ]
    for d in deportes_iniciales:
        if not DeporteInfo.query.filter_by(nombre=d["nombre"]).first():
            db.session.add(DeporteInfo(**d))
            db.session.commit()
            
with app.app_context():
    db.create_all()

    if not Horario.query.first():
        db.session.add(Horario(deporte="futbol", dia="Lunes y Miércoles - 17:00-18:30", coach="Javier Morales", precio="$120 MXN"))
        db.session.add(Horario(deporte="basquetbol", dia="Martes y Jueves - 16:00-17:30", coach="Mariana López", precio="$130 MXN"))
        db.session.add(Horario(deporte="natacion", dia="Lunes y Miércoles - 18:00-19:00", coach="Carlos Ruiz", precio="$150 MXN"))
        db.session.add(Horario(deporte="taekwondo", dia="Martes y Jueves - 17:30-18:30", coach="Sofía Kang", precio="$140 MXN"))
        db.session.add(Horario(deporte="voleibol", dia="Viernes y Sábado - 10:00-11:30", coach="Andrea Torres", precio="$110 MXN"))
        db.session.commit()

    if not Evento.query.first():
        db.session.add(Evento(titulo="Torneo de Futbol Primavera", fecha="15 Mar 2026 • 10:00 AM", lugar="Estadio Central • Cancha 1", categoria="⚽ FÚTBOL", descripcion="Competencia amistosa para celebrar la llegada de la primavera. Equipos mixtos, categorías sub-18 y adulto.", precio="Gratis", cupos="32 equipos"))
        db.session.add(Evento(titulo="Liga de Basquetbol Juvenil", fecha="22 Mar 2026 • 4:00 PM", lugar="Polideportivo Norte • Pista 2", categoria="🏀 BÁSQUETBOL", descripcion="Liga juvenil de 6 semanas. Equipos sub-16 competirán cada sábado.", precio="$50 MXN", cupos="16 equipos"))
        db.session.add(Evento(titulo="Competencia de Natacion Anual", fecha="05 Abr 2026 • 9:00 AM", lugar="Complejo Acuático • Piscina Olímpica", categoria="🏊 NATACIÓN", descripcion="Evento anual de natación con categorías desde juvenil hasta adulto. Carreras de 50m, 100m y relevo 4x50m.", precio="$60 MXN", cupos="50 nadadores"))
        db.session.commit()

def abrir_navegador():
    webbrowser.open_new("http://127.0.0.1:5000")


if __name__ == "__main__":
    threading.Timer(1.0, abrir_navegador).start()
    app.run(debug=False)
