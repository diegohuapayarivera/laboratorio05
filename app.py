from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, date
from db import get_connection

app = Flask(__name__)
CORS(app)


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "mensaje": "Servidor Flask del Laboratorio 5 funcionando correctamente"
    }), 200


@app.route("/ping", methods=["GET"])
def ping():
    """
    Endpoint para que el cliente Java verifique si el servidor está activo.
    """
    return jsonify({
        "estado": "online",
        "mensaje": "Servidor activo",
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }), 200


@app.route("/pedido", methods=["POST"])
def crear_pedido():
    """
    Guarda la cabecera del pedido en MySQL.
    Esta cabecera irá en la BD del VPS.
    """
    data = request.get_json()

    if not data:
        return jsonify({
            "error": "No se recibió información en formato JSON"
        }), 400

    codcli = data.get("codcli")
    importe = data.get("importe")

    if not codcli or importe is None:
        return jsonify({
            "error": "Los campos codcli e importe son obligatorios"
        }), 400

    try:
        connection = get_connection()
        cursor = connection.cursor()

        sql = """
            INSERT INTO Pedido (fecreg, codcli, importe)
            VALUES (%s, %s, %s)
        """

        valores = (
            date.today(),
            codcli,
            importe
        )

        cursor.execute(sql, valores)
        connection.commit()

        numped_generado = cursor.lastrowid

        cursor.close()
        connection.close()

        return jsonify({
            "mensaje": "Pedido registrado correctamente en el servidor",
            "numped": numped_generado,
            "codcli": codcli,
            "importe": float(importe)
        }), 201

    except Exception as error:
        return jsonify({
            "error": "Error al registrar el pedido",
            "detalle": str(error)
        }), 500


@app.route("/monitoreo", methods=["POST"])
def registrar_monitoreo():
    """
    Registra el estado del servidor en la tabla Monitoreo.

    estadovps:
    1 = servidor activo
    0 = servidor caído
    """
    data = request.get_json()

    if not data:
        return jsonify({
            "error": "No se recibió información en formato JSON"
        }), 400

    estadovps = data.get("estadovps")

    if estadovps is None:
        return jsonify({
            "error": "El campo estadovps es obligatorio"
        }), 400

    try:
        connection = get_connection()
        cursor = connection.cursor()

        sql = """
            INSERT INTO Monitoreo (estadovps, fecreg)
            VALUES (%s, %s)
        """

        valores = (
            estadovps,
            datetime.now()
        )

        cursor.execute(sql, valores)
        connection.commit()

        numreg_generado = cursor.lastrowid

        cursor.close()
        connection.close()

        return jsonify({
            "mensaje": "Estado del servidor registrado correctamente",
            "numreg": numreg_generado,
            "estadovps": estadovps
        }), 201

    except Exception as error:
        return jsonify({
            "error": "Error al registrar monitoreo",
            "detalle": str(error)
        }), 500


@app.route("/pedidos", methods=["GET"])
def listar_pedidos():
    """
    Lista las cabeceras de pedidos registradas.
    Nos servirá para validar que el servidor está guardando correctamente.
    """
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        sql = """
            SELECT numped, fecreg, codcli, importe
            FROM Pedido
            ORDER BY numped DESC
        """

        cursor.execute(sql)
        pedidos = cursor.fetchall()

        cursor.close()
        connection.close()

        return jsonify({
            "pedidos": pedidos
        }), 200

    except Exception as error:
        return jsonify({
            "error": "Error al listar pedidos",
            "detalle": str(error)
        }), 500


@app.route("/monitoreos", methods=["GET"])
def listar_monitoreos():
    """
    Lista los registros de monitoreo.
    """
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        sql = """
            SELECT numreg, estadovps, fecreg
            FROM Monitoreo
            ORDER BY numreg DESC
        """

        cursor.execute(sql)
        monitoreos = cursor.fetchall()

        cursor.close()
        connection.close()

        return jsonify({
            "monitoreos": monitoreos
        }), 200

    except Exception as error:
        return jsonify({
            "error": "Error al listar monitoreos",
            "detalle": str(error)
        }), 500


@app.route("/sincronizar-pedido", methods=["POST"])
def sincronizar_pedido():
    """
    Endpoint que usará el cliente Java cuando el servidor vuelva a estar activo.

    El cliente enviará una cabecera pendiente guardada localmente.
    Si se graba correctamente en el VPS, el cliente podrá marcar su detalle local como estado = 1.
    """
    data = request.get_json()

    if not data:
        return jsonify({
            "error": "No se recibió información en formato JSON"
        }), 400

    codcli = data.get("codcli")
    importe = data.get("importe")
    fecreg = data.get("fecreg")

    if not codcli or importe is None:
        return jsonify({
            "error": "Los campos codcli e importe son obligatorios"
        }), 400

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if fecreg:
            sql = """
                INSERT INTO Pedido (fecreg, codcli, importe)
                VALUES (%s, %s, %s)
            """
            valores = (fecreg, codcli, importe)
        else:
            sql = """
                INSERT INTO Pedido (fecreg, codcli, importe)
                VALUES (%s, %s, %s)
            """
            valores = (date.today(), codcli, importe)

        cursor.execute(sql, valores)
        connection.commit()

        numped_generado = cursor.lastrowid

        cursor.close()
        connection.close()

        return jsonify({
            "mensaje": "Pedido sincronizado correctamente con el servidor",
            "numped": numped_generado,
            "codcli": codcli,
            "importe": float(importe)
        }), 201

    except Exception as error:
        return jsonify({
            "error": "Error al sincronizar pedido",
            "detalle": str(error)
        }), 500


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )