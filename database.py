import sqlite3

DB_NAME = "akinator.db"


def inicializar_db():
  conn = sqlite3.connect(DB_NAME)
  cursor = conn.cursor()

  # Tabla de personajes
  cursor.execute("""
        CREATE TABLE IF NOT EXISTS personajes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT UNIQUE NOT NULL,
            descripcion TEXT
        )
    """)

  # Tabla de preguntas
  cursor.execute("""
        CREATE TABLE IF NOT EXISTS preguntas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            texto TEXT UNIQUE NOT NULL
        )
    """)

  # Tabla de conocimiento (1 = Sí, 0 = No)
  cursor.execute("""
        CREATE TABLE IF NOT EXISTS conocimiento (
            personaje_id INTEGER,
            pregunta_id INTEGER,
            valor INTEGER,
            PRIMARY KEY (personaje_id, pregunta_id),
            FOREIGN KEY (personaje_id) REFERENCES personajes(id),
            FOREIGN KEY (pregunta_id) REFERENCES preguntas(id)
        )
    """)

  # Datos iniciales si la base está vacía
  cursor.execute("SELECT COUNT(*) FROM personajes")
  if cursor.fetchone()[0] == 0:
    cursor.executemany(
        "INSERT INTO personajes (nombre) VALUES (?)",
        [("Mario Bros",), ("Messi",), ("Goku",)],
    )
    cursor.executemany(
        "INSERT INTO preguntas (texto) VALUES (?)",
        [
            ("¿Tu personaje es una persona de la vida real?",),
            ("¿Tu personaje es de un videojuego?",),
            ("¿Tu personaje puede volar?",),
        ],
    )
    # Relaciones: (personaje_id, pregunta_id, valor)
    relaciones = [
        (1, 1, 0),
        (1, 2, 1),
        (1, 3, 0),  # Mario
        (2, 1, 1),
        (2, 2, 0),
        (2, 3, 0),  # Messi
        (3, 1, 0),
        (3, 2, 0),
        (3, 3, 1),  # Goku
    ]
    cursor.executemany(
        "INSERT INTO conocimiento VALUES (?, ?, ?)", relaciones
    )

  conn.commit()
  conn.close()


def obtener_datos():
  conn = sqlite3.connect(DB_NAME)
  cursor = conn.cursor()

  cursor.execute("SELECT id, nombre, descripcion FROM personajes")
  personajes = {
      row[0]: {"id": row[0], "nombre": row[1], "desc": row[2], "respuestas": {}}
      for row in cursor.fetchall()
  }

  cursor.execute("SELECT id, texto FROM preguntas")
  preguntas = {row[0]: row[1] for row in cursor.fetchall()}

  cursor.execute("SELECT personaje_id, pregunta_id, valor FROM conocimiento")
  for p_id, q_id, val in cursor.fetchall():
    if p_id in personajes:
      personajes[p_id]["respuestas"][q_id] = bool(val)

  conn.close()
  return list(personajes.values()), preguntas


def aprender_personaje(nombre_nuevo, historial_respuestas, nueva_pregunta=None):
  conn = sqlite3.connect(DB_NAME)
  cursor = conn.cursor()

  # 1. Insertar nuevo personaje
  cursor.execute(
      "INSERT OR IGNORE INTO personajes (nombre) VALUES (?)", (nombre_nuevo,)
  )
  cursor.execute("SELECT id FROM personajes WHERE nombre = ?", (nombre_nuevo,))
  personaje_id = cursor.fetchone()[0]

  # 2. Guardar las respuestas que dio el usuario en esta partida
  for pregunta_id, respuesta_bool in historial_respuestas.items():
    cursor.execute(
        "INSERT OR REPLACE INTO conocimiento VALUES (?, ?, ?)",
        (personaje_id, pregunta_id, int(respuesta_bool)),
    )

  # 3. Si el usuario enseñó una pregunta nueva, guardarla y marcarla como SÍ (1)
  if nueva_pregunta:
    cursor.execute(
        "INSERT OR IGNORE INTO preguntas (texto) VALUES (?)", (nueva_pregunta,)
    )
    cursor.execute(
        "SELECT id FROM preguntas WHERE texto = ?", (nueva_pregunta,)
    )
    nueva_q_id = cursor.fetchone()[0]
    cursor.execute(
        "INSERT OR REPLACE INTO conocimiento VALUES (?, ?, 1)",
        (personaje_id, nueva_q_id),
    )

  conn.commit()
  conn.close()


def guardar_descripcion(nombre, descripcion):
  conn = sqlite3.connect(DB_NAME)
  cursor = conn.cursor()
  cursor.execute(
      "UPDATE personajes SET descripcion = ? WHERE nombre = ?",
      (descripcion, nombre),
  )
  conn.commit()
  conn.close()