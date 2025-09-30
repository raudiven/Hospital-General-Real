import os
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user

app = Flask(__name__)
app.config['SECRET_KEY'] = 'seguridad_estado_2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///db_seguridad.sqlite3'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# MODELOS DE BASE DE DATOS

class Usuario(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    usuario = db.Column(db.String(50), unique=True, nullable=False)
    contrasena = db.Column(db.String(100), nullable=False)
    cuerpo = db.Column(db.String(50))      # Policía, Guardia Civil, Militares, etc.
    rango = db.Column(db.String(50))       # Jefe, Oficial, Agente, etc.
    es_admin = db.Column(db.Boolean, default=False)

class Ciudadano(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    dni = db.Column(db.String(20), unique=True, nullable=False)
    nombre = db.Column(db.String(100))
    direccion = db.Column(db.String(100))
    telefono = db.Column(db.String(30))
    historial = db.relationship('Historial', backref='ciudadano', lazy=True)
    licencias = db.relationship('Licencia', backref='ciudadano', lazy=True)
    multas = db.relationship('Multa', backref='ciudadano', lazy=True)

class Historial(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    descripcion = db.Column(db.String(200))
    ciudadano_id = db.Column(db.Integer, db.ForeignKey('ciudadano.id'), nullable=False)

class Licencia(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tipo = db.Column(db.String(50))  # Conducir, armas, etc.
    estado = db.Column(db.String(20))  # Activa, suspendida...
    ciudadano_id = db.Column(db.Integer, db.ForeignKey('ciudadano.id'), nullable=False)

class Multa(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    motivo = db.Column(db.String(100))
    importe = db.Column(db.Float)
    pagada = db.Column(db.Boolean, default=False)
    ciudadano_id = db.Column(db.Integer, db.ForeignKey('ciudadano.id'), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))

# RUTAS DEL SISTEMA

@app.route('/')
@login_required
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        usuario = request.form['usuario']
        contrasena = request.form['contrasena']
        user = Usuario.query.filter_by(usuario=usuario).first()
        if user and user.contrasena == contrasena:
            login_user(user)
            return redirect(url_for('index'))
        flash('Usuario o contraseña incorrectos')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/panel')
@login_required
def panel():
    return render_template('panel.html')

@app.route('/usuarios')
@login_required
def usuarios():
    if not current_user.es_admin and current_user.rango.lower() != 'jefe':
        flash('No tienes permiso para acceder a esta sección.')
        return redirect(url_for('panel'))
    lista = Usuario.query.all()
    return render_template('usuarios.html', usuarios=lista)

@app.route('/usuario/nuevo', methods=['GET', 'POST'])
@login_required
def usuario_nuevo():
    if not current_user.es_admin and current_user.rango.lower() != 'jefe':
        flash('No tienes permiso para crear usuarios.')
        return redirect(url_for('panel'))
    if request.method == 'POST':
        usuario = request.form['usuario']
        contrasena = request.form['contrasena']
        cuerpo = request.form['cuerpo']
        rango = request.form['rango']
        es_admin = 'es_admin' in request.form
        if Usuario.query.filter_by(usuario=usuario).first():
            flash('El usuario ya existe.')
            return redirect(url_for('usuario_nuevo'))
        user = Usuario(usuario=usuario, contrasena=contrasena, cuerpo=cuerpo, rango=rango, es_admin=es_admin)
        db.session.add(user)
        db.session.commit()
        flash('Usuario creado correctamente.')
        return redirect(url_for('usuarios'))
    return render_template('usuario_nuevo.html')

@app.route('/ciudadanos')
@login_required
def ciudadanos():
    lista = Ciudadano.query.all()
    return render_template('ciudadanos.html', ciudadanos=lista)

@app.route('/ciudadano/nuevo', methods=['GET', 'POST'])
@login_required
def ciudadano_nuevo():
    if request.method == 'POST':
        dni = request.form['dni']
        if Ciudadano.query.filter_by(dni=dni).first():
            flash('El ciudadano ya existe.')
            return redirect(url_for('ciudadano_nuevo'))
        nombre = request.form['nombre']
        direccion = request.form['direccion']
        telefono = request.form['telefono']
        c = Ciudadano(dni=dni, nombre=nombre, direccion=direccion, telefono=telefono)
        db.session.add(c)
        db.session.commit()
        flash('Ciudadano creado correctamente.')
        return redirect(url_for('ciudadanos'))
    return render_template('ciudadano_nuevo.html')

@app.route('/ciudadano/<int:cid>')
@login_required
def ciudadano_detalle(cid):
    c = Ciudadano.query.get_or_404(cid)
    return render_template('ciudadano_detalle.html', ciudadano=c)

@app.route('/ciudadano/<int:cid>/historial/nuevo', methods=['POST'])
@login_required
def historial_nuevo(cid):
    descripcion = request.form['descripcion']
    h = Historial(descripcion=descripcion, ciudadano_id=cid)
    db.session.add(h)
    db.session.commit()
    flash('Historial añadido.')
    return redirect(url_for('ciudadano_detalle', cid=cid))

@app.route('/ciudadano/<int:cid>/licencia/nueva', methods=['POST'])
@login_required
def licencia_nueva(cid):
    tipo = request.form['tipo']
    estado = request.form['estado']
    l = Licencia(tipo=tipo, estado=estado, ciudadano_id=cid)
    db.session.add(l)
    db.session.commit()
    flash('Licencia añadida.')
    return redirect(url_for('ciudadano_detalle', cid=cid))

@app.route('/ciudadano/<int:cid>/multa/nueva', methods=['POST'])
@login_required
def multa_nueva(cid):
    motivo = request.form['motivo']
    importe = float(request.form['importe'])
    m = Multa(motivo=motivo, importe=importe, ciudadano_id=cid)
    db.session.add(m)
    db.session.commit()
    flash('Multa añadida.')
    return redirect(url_for('ciudadano_detalle', cid=cid))

@app.route('/ciudadano/<int:cid>/multa/<int:mid>/pagar', methods=['POST'])
@login_required
def multa_pagar(cid, mid):
    multa = Multa.query.get_or_404(mid)
    multa.pagada = True
    db.session.commit()
    flash('Multa marcada como pagada.')
    return redirect(url_for('ciudadano_detalle', cid=cid))

# CREAR USUARIO ADMIN INICIAL AL INICIAR
def crear_admin_si_no_existe():
    if not Usuario.query.filter_by(usuario='admin').first():
        admin = Usuario(usuario='admin', contrasena='admin123', cuerpo='Militares', rango='Jefe', es_admin=True)
        db.session.add(admin)
        db.session.commit()

def inicializar():
    with app.app_context():
        db.create_all()
        crear_admin_si_no_existe()

if __name__ == '__main__':
    inicializar()
    app.run(debug=True)