from flask import Flask, render_template, request, redirect, url_for, flash, send_file
from werkzeug.utils import secure_filename
from pymongo import MongoClient
from bson.objectid import ObjectId
import smtplib
from email.message import EmailMessage
from flask_mail import Mail, Message
import os

app = Flask(__name__)
app.secret_key = "clave_secreta"

# Configuración de subida de imágenes
UPLOAD_FOLDER = "static/fondos"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

def comprueba_fondo():
    pass

DOCUMENTOS = ["doc", "docx"]

def usuario():
    pass

def password():
    pass

# Extensiones permitidas
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# 🔗 Conexión a MongoDB
client = MongoClient("mongodb://localhost:27017/")
db = client["galeriaDB"]
coleccion = db["fondos"]

app.config["MAIL_SERVER"] = "localhost" 
app.config["MAIL_PORT"] = 25                  
app.config["MAIL_USERNAME"] = None              
app.config["MAIL_PASSWORD"] = None               
app.config["MAIL_USE_TLS"] = False
app.config["MAIL_USE_SSL"] = False
app.config["MAIL_DEFAULT_SENDER"] = "cepibase@tudominio.com"

mail = Mail(app)

@app.route("/")
def index():
    tema = request.args.get("tema", "todos")

    # Filtrar por tag
    if tema == "todos":
        fondos = list(coleccion.find())
    else:
        fondos = list(coleccion.find({"tags": tema}))

    # Marcar pestaña activa
    activo = {k: "" for k in ["todos", "animales", "naturaleza", "ciudad", "deporte", "personas"]}
    if tema in activo:
        activo[tema] = "active"
    else:
        activo["todos"] = "active"

    return render_template("index.html", fondos=fondos, activo=activo)

@app.route("/aportar", methods=["GET"])
def aportar():
    return render_template("aportar.html", mensaje="")


@app.route("/insertar", methods=["POST"])
def insertar():
    archivo = request.files.get("archivo")
    titulo = request.form.get("titulo")
    descripcion = request.form.get("descripcion")
    tags = []

    # Validaciones
    if not archivo or archivo.filename == "":
        flash("Debe seleccionar un archivo de imagen.")
        return redirect(url_for("aportar"))

    if not allowed_file(archivo.filename):
        flash("Formato de archivo no permitido. Solo PNG/JPG.")
        return redirect(url_for("aportar"))

    if not titulo:
        flash("Debe ingresar un título.")
        return redirect(url_for("aportar"))

    if not descripcion:
        flash("Debe ingresar una descripción.")
        return redirect(url_for("aportar"))

    # Tags seleccionados
    for tag in ["animales", "naturaleza", "ciudad", "deporte", "personas"]:
        if tag in request.form:
            tags.append(tag)

    if not tags:
        flash("Debe seleccionar al menos un tag.")
        return redirect(url_for("aportar"))

    # Guardar archivo
    filename = secure_filename(archivo.filename)
    ruta = os.path.join(app.config["UPLOAD_FOLDER"], filename)

    base, ext = os.path.splitext(filename)
    contador = 1
    while os.path.exists(ruta):  # si ya existe, renombrar
        filename = f"{base}_{contador}{ext}"
        ruta = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        contador += 1

    archivo.save(ruta)

    # Insertar en MongoDB
    coleccion.insert_one({
        "fondo": filename,
        "titulo": titulo,
        "descripcion": descripcion,
        "tags": tags
    })

    flash("Fondo agregado con éxito 🎉")
    return redirect(url_for("index"))

# Ruta para mostrar el formulario de email con los datos de un fondo
@app.route("/form_email")
def form_email():
    fondo_id = request.args.get("_id")
    if not fondo_id:
        flash("Fondo no especificado")
        return redirect(url_for("index"))

    # Buscar el fondo en MongoDB
    fondo_doc = coleccion.find_one({"_id": ObjectId(fondo_id)})
    if not fondo_doc:
        flash("Fondo no encontrado")
        return redirect(url_for("index"))

    return render_template("form_email.html",
                           id=fondo_doc["_id"],
                           fondo=fondo_doc["fondo"],
                           titulo=fondo_doc["titulo"],
                           descripcion=fondo_doc["descripcion"])

@app.route("/email", methods=["POST"])
def enviar_email():
    email_destino = request.form.get("email")
    fondo_id = request.form.get("_id")

    if not email_destino or not fondo_id:
        flash("Faltan datos para enviar el email.")
        return redirect(url_for("index"))  # ✅ return agregado

    # Obtener el fondo de MongoDB
    fondo_doc = coleccion.find_one({"_id": ObjectId(fondo_id)})
    if not fondo_doc:
        flash("Fondo no encontrado.")
        return redirect(url_for("index"))  # ✅ return agregado

    # Crear el mensaje
    msg = Message(subject=f"Fondo solicitado: {fondo_doc['titulo']}",
                  recipients=[email_destino])
    
    html_content = render_template("email.html",
                                   titulo=fondo_doc["titulo"],
                                   descripcion=fondo_doc["descripcion"])
    msg.html = html_content
    #Contenido adjunto
    ruta_imagen = os.path.join(app.config["UPLOAD_FOLDER"], fondo_doc["fondo"])
    with open(ruta_imagen, "rb") as img:
        msg.attach(filename=fondo_doc["fondo"],
                   content_type=f"image/{fondo_doc['fondo'].split('.')[-1]}",
                   data=img.read())

    try:
        mail.send(msg)
        flash("Email enviado correctamente 🎉")
    except Exception as e:
        flash(f"No se pudo enviar el email: {e}")

    # ✅ Asegurarse de devolver algo
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)

