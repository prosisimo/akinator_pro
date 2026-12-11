🧞‍♂️ AKINATOR PRO IA — BOT DE DISCORD

👤 Autor: Santiago Muccini

Un bot inteligente para Discord inspirado en Akinator, capaz de adivinar personajes mediante botones interactivos y aprender automáticamente nuevos datos desde Wikipedia en tiempo real.


============================================================
🎯 1. DESCRIPCIÓN DEL PROYECTO
============================================================

El objetivo de Akinator Pro IA es ofrecer una experiencia de juego interactiva dentro de servidores de Discord sin depender de una base de datos cerrada, permitiendo que el bot crezca solo o con ayuda de los usuarios.

Posibles usos:
  • Entretenimiento y partidas de adivinanzas en comunidades de Discord con botones de Sí y No.
  • Herramienta de consulta rápida que muestra resúmenes, imágenes, enlaces y palabras clave.
  • Sistema de aprendizaje automático continuo que expande su propia memoria SQLite explorando Wikipedia.


============================================================
✨ 2. FUNCIONES Y CARACTERÍSTICAS
============================================================

🗣️ Interacción en Lenguaje Natural
No requiere prefijos obligatorios; entiende frases como "jugar", "adivina", "akinator", "memoria", "qué sabes" o saludos como "hola" y "ayuda" (además de contar con los comandos clásicos !jugar y !memoria).

🎮 Partidas con Botones Interactivos
Utiliza vistas de Discord (discord.ui.View) con botones verdes de Sí y rojos de No, filtrando candidatos en tiempo real y protegiendo la partida para que solo el jugador que la inició pueda responder.

🧠 Aprendizaje Interactivo cuando Pierde
Si el bot se queda sin candidatos y no adivina el personaje, pide su nombre y una nueva pregunta clave para guardarlo en su base de datos junto con su resumen de Wikipedia.

📚 Aprendizaje por Listas y por Temas
Permite enseñar varios personajes separados por coma usando "aprende: nombre1, nombre2" o investigar temas completos usando "aprende tema: nombre del tema".

♾️ Modo Estudio Autónomo (Aprendizaje Infinito)
Al escribir frases como "aprende solo", "aprende de todo", "modo estudio", "aprende infinito" o "investiga solo", el bot explora artículos aleatorios de Wikipedia en segundo plano (avisando cada 5 conceptos nuevos) hasta que el usuario escribe "para", "detente", "stop", "basta" o "frena".

💾 Memoria y Consultas
Al pedirle "memoria" o "qué sabes", muestra la cantidad total de personajes guardados, los últimos 30 aprendidos y el total de preguntas registradas.


============================================================
📸 3. DEMOSTRACIÓN DEL FUNCIONAMIENTO
============================================================

Cuando el usuario inicia una partida, el bot indica cuántos personajes tiene en su memoria y muestra la primera pregunta con los botones Sí y No. 

Al adivinar, presenta una tarjeta visual (Embed) con:
  • El nombre del personaje.
  • Un resumen extraído de Wikipedia.
  • Sus palabras clave obtenidas mediante procesamiento de lenguaje natural (NLP).
  • El enlace directo a la fuente y su imagen en miniatura.


============================================================
⚙️ 4. INSTALACIÓN Y USO
============================================================

1. Clonar o descargar el repositorio del proyecto (bot.py, buscador.py, database.py y requirements.txt).

2. Instalar las librerías necesarias de una sola vez ejecutando en la terminal:
   pip install -r requirements.txt

   (Si tu sistema no reconoce pip directamente, ejecuta):
   python -m pip install -r requirements.txt

3. Abrir el archivo bot.py y colocar el token de la aplicación de Discord dentro de:
   bot.run("pon aquí tu token de Discord")

4. Ejecutar el bot con el comando:
   python bot.py


============================================================
💬 5. COMENTARIOS Y CONTRIBUCIONES
============================================================

Los usuarios y desarrolladores pueden dejar sus opiniones, reportar errores o sugerir nuevas funciones de dos formas:
  • Abriendo un Issue dentro del repositorio en GitHub.
  • Enviando mejoras mediante un Pull Request.


============================================================
🚀 6. CONCLUSIÓN
============================================================

Akinator Pro IA demuestra cómo integrar bots de Discord, bases de datos locales en SQLite, programación asíncrona y búsqueda de información en internet para crear un asistente interactivo que mejora continuamente con cada partida y comando.