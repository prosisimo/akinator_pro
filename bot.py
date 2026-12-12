import asyncio
import random
from buscador import buscar_en_internet, buscar_por_tema, obtener_articulo_aleatorio
from database import aprender_personaje, guardar_descripcion, inicializar_db, obtener_datos
import discord
from discord.ext import commands
from discord.ui import Button, View

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

inicializar_db()

usuarios_aprendiendo = set()
aprendizaje_infinito_activo = False


class ConfirmacionView(View):

  def __init__(self, vista_juego, personaje):
    super().__init__(timeout=60)
    self.vista_juego = vista_juego
    self.personaje = personaje

  @discord.ui.button(
      label="✅ ¡Sí, adivinaste!", style=discord.ButtonStyle.green
  )
  async def btn_acierto(
      self, interaction: discord.Interaction, button: Button
  ):
    if interaction.user != self.vista_juego.autor:
      return await interaction.response.send_message(
          "Esta no es tu partida.", ephemeral=True
      )
    await interaction.response.edit_message(view=None)
    await self.vista_juego.canal.send(
        f"🏆 **¡Genial!** Adiviné a **{self.personaje}** en"
        f" **{self.vista_juego.num_pregunta - 1}** preguntas."
    )

  @discord.ui.button(label="❌ No era ese", style=discord.ButtonStyle.red)
  async def btn_fallo(self, interaction: discord.Interaction, button: Button):
    if interaction.user != self.vista_juego.autor:
      return await interaction.response.send_message(
          "Esta no es tu partida.", ephemeral=True
      )
    await interaction.response.edit_message(view=None)
    await self.vista_juego.canal.send(
        "😅 **¡Me ganaste!** Pensé que era ese personaje.\n✍️ Escribe en el"
        " chat **el nombre del personaje real** en el que pensabas:"
    )
    await self.vista_juego.modo_aprendizaje()


class AkinatorView(View):

  def __init__(self, canal, autor, candidatos, preguntas_dict):
    super().__init__(timeout=120)
    self.canal = canal
    self.autor = autor
    self.candidatos = candidatos
    self.preguntas_dict = preguntas_dict
    self.preguntas_pendientes = list(preguntas_dict.keys())
    self.historial = {}
    self.num_pregunta = 1
    self.q_actual = self.elegir_mejor_pregunta()

  def elegir_mejor_pregunta(self):
    if not self.preguntas_pendientes:
      return None
    if len(self.candidatos) <= 2:
      return self.preguntas_pendientes[0]

    mejor_q = self.preguntas_pendientes[0]
    mejor_puntaje = float("inf")
    mitad = len(self.candidatos) / 2

    for q_id in self.preguntas_pendientes:
      si_count = sum(
          1 for p in self.candidatos if p["respuestas"].get(q_id) is True
      )
      no_count = sum(
          1 for p in self.candidatos if p["respuestas"].get(q_id) is False
      )
      if si_count + no_count == 0:
        continue
      diferencia = abs(si_count - mitad) + abs(no_count - mitad)
      if diferencia < mejor_puntaje:
        mejor_puntaje = diferencia
        mejor_q = q_id

    return mejor_q

  def crear_embed_pregunta(self):
    embed = discord.Embed(
        title=f"🧞‍♂️ Pregunta #{self.num_pregunta}",
        description=f"### ❓ {self.preguntas_dict[self.q_actual]}",
        color=discord.Color.blue(),
    )
    embed.set_footer(
        text=(
            f"Jugador: {self.autor.display_name} • Sospechosos posibles:"
            f" {len(self.candidatos)}"
        )
    )
    return embed

  async def manejar_respuesta(self, interaction: discord.Interaction, respuesta):
    if interaction.user != self.autor:
      return await interaction.response.send_message(
          "¡Esta no es tu partida! Dime *quiero jugar* para empezar la tuya.",
          ephemeral=True,
      )

    if respuesta is not None:
      self.historial[self.q_actual] = respuesta
      self.candidatos = [
          p
          for p in self.candidatos
          if self.q_actual not in p["respuestas"]
          or p["respuestas"][self.q_actual] == respuesta
      ]

    self.preguntas_pendientes.remove(self.q_actual)
    self.num_pregunta += 1

    if (
        len(self.candidatos) <= 1 and self.num_pregunta > 2
    ) or not self.preguntas_pendientes:
      await self.finalizar_juego(interaction)
    else:
      self.q_actual = self.elegir_mejor_pregunta()
      await interaction.response.edit_message(
          content="", embed=self.crear_embed_pregunta(), view=self
      )

  async def finalizar_juego(self, interaction: discord.Interaction):
    if len(self.candidatos) >= 1:
      personaje = self.candidatos[0]["nombre"]
      await interaction.response.edit_message(
          content=f"🔍 Analizando pistas y buscando a **{personaje}**...",
          embed=None,
          view=None,
      )

      info = await asyncio.to_thread(buscar_en_internet, personaje)
      embed = discord.Embed(
          title=f"🔮 ¡Creo que tu personaje es {personaje}!",
          color=discord.Color.purple(),
      )

      if info:
        guardar_descripcion(personaje, info["resumen"])
        embed.description = info["resumen"]
        embed.add_field(
            name="🧠 Palabras clave (NLP)",
            value=info["palabras_clave"],
            inline=False,
        )
        embed.add_field(
            name="🌐 Fuente",
            value=f"[Ver en Wikipedia]({info['url']})",
            inline=False,
        )
        if info["imagen"]:
          embed.set_thumbnail(url=info["imagen"])
      else:
        embed.description = (
            "¡Lo saqué de mi memoria local! (No encontré ficha en Wikipedia)."
        )

      embed.set_footer(text="¿Acerté? Confirma usando los botones de abajo.")
      vista_confirmacion = ConfirmacionView(self, personaje)
      await interaction.edit_original_response(
          content="", embed=embed, view=vista_confirmacion
      )

    else:
      embed_rendicion = discord.Embed(
          title="😅 ¡Me ganaste!",
          description=(
              "No tengo ese personaje en mi base de datos.\n\n✍️ Escribe en el"
              " chat **el nombre del personaje** en el que pensabas:"
          ),
          color=discord.Color.orange(),
      )
      await interaction.response.edit_message(
          content="", embed=embed_rendicion, view=None
      )
      await self.modo_aprendizaje()

  async def modo_aprendizaje(self):
    usuarios_aprendiendo.add(self.autor.id)

    def check(m):
      return m.author == self.autor and m.channel == self.canal

    try:
      msg_nombre = await bot.wait_for("message", check=check, timeout=45.0)
      nombre_nuevo = msg_nombre.content.strip()

      await self.canal.send(
          f"💡 ¡Genial! Ahora escribe una **pregunta** cuya respuesta sea"
          f" **SÍ** para **{nombre_nuevo}** (ej: *¿Es un personaje de"
          " Marvel?*):"
      )

      msg_pregunta = await bot.wait_for("message", check=check, timeout=60.0)
      pregunta_nueva = msg_pregunta.content.strip()

      aprender_personaje(nombre_nuevo, self.historial, pregunta_nueva)
      info = await asyncio.to_thread(buscar_en_internet, nombre_nuevo)
      if info:
        guardar_descripcion(nombre_nuevo, info["resumen"])

      await self.canal.send(
          f"✅ **¡Aprendido!** Guardé a **{nombre_nuevo}** en mi base de datos"
          " y busqué su información en internet."
      )

    except asyncio.TimeoutError:
      await self.canal.send(
          "⌛ Tardaste mucho en responder. ¡No pude guardar el personaje!"
      )
    finally:
      usuarios_aprendiendo.discard(self.autor.id)

  @discord.ui.button(label="Sí", style=discord.ButtonStyle.green)
  async def btn_si(self, interaction: discord.Interaction, button: Button):
    await self.manejar_respuesta(interaction, True)

  @discord.ui.button(label="No", style=discord.ButtonStyle.red)
  async def btn_no(self, interaction: discord.Interaction, button: Button):
    await self.manejar_respuesta(interaction, False)

  @discord.ui.button(label="🤷 No sé", style=discord.ButtonStyle.secondary)
  async def btn_no_se(self, interaction: discord.Interaction, button: Button):
    await self.manejar_respuesta(interaction, None)

  @discord.ui.button(label="💡 Estado mental", style=discord.ButtonStyle.blurple)
  async def btn_estado(self, interaction: discord.Interaction, button: Button):
    if interaction.user != self.autor:
      return await interaction.response.send_message(
          "Esta no es tu partida.", ephemeral=True
      )
    top3 = ", ".join([c["nombre"] for c in self.candidatos[:3]])
    await interaction.response.send_message(
        f"🧠 **Análisis interno:** Tengo **{len(self.candidatos)}**"
        f" candidatos activos.\n🔎 Principales sospechosos: **{top3}**",
        ephemeral=True,
    )


async def ciclo_aprendizaje_infinito(canal):
  global aprendizaje_infinito_activo
  contador = 0

  while aprendizaje_infinito_activo:
    info = await asyncio.to_thread(obtener_articulo_aleatorio)

    if info and aprendizaje_infinito_activo:
      aprender_personaje(info["nombre_oficial"], info["atributos"])
      guardar_descripcion(info["nombre_oficial"], info["resumen"])
      contador += 1

      if contador % 5 == 0:
        await canal.send(
            f"🧠 Llevo **{contador}** conceptos nuevos aprendidos (el último"
            f" fue: **{info['nombre_oficial']}**). Escribe *para* cuando"
            " quieras que me detenga."
        )

    await asyncio.sleep(2.5)

  await canal.send(
      f"🛑 **Aprendizaje detenido.** En total sumé **{contador}** entradas"
      " nuevas a mi memoria."
  )


async def iniciar_partida(canal, autor):
  candidatos, preguntas = obtener_datos()
  if not candidatos or not preguntas:
    return await canal.send(
        "⚠️ Mi base de datos está vacía. Dime **aprende tema: Marvel** primero"
        " para cargar personajes."
    )

  vista = AkinatorView(canal, autor, candidatos, preguntas)
  await canal.send(
      content=(
          f"🧞‍♂️ **Piensa en un personaje** (tengo **{len(candidatos)}** en mi"
          " memoria)..."
      ),
      embed=vista.crear_embed_pregunta(),
      view=vista,
  )


async def iniciar_desafio(canal, autor):
  candidatos, _ = obtener_datos()
  if not candidatos:
    return await canal.send("Primero enséñame algunos personajes.")

  elegido = random.choice(candidatos)["nombre"]
  msg = await canal.send("🎲 Preparando un desafío secreto...")
  info = await asyncio.to_thread(buscar_en_internet, elegido)

  if not info:
    return await msg.edit(
        content="No pude generar pistas ahora. ¡Intenta decir **reto** otra vez!"
    )

  embed = discord.Embed(
      title="🕵️‍♂️ ¡Desafío Inverso! Adivina en quién estoy pensando",
      description=(
          f"🔑 **Palabras clave (NLP):** `{info['palabras_clave']}`\n\n"
          "Tienes **25 segundos** para escribir el nombre en el chat."
      ),
      color=discord.Color.magenta(),
  )
  await msg.edit(content="", embed=embed)

  def check(m):
    return m.channel == canal and not m.author.bot

  try:
    respuesta = await bot.wait_for("message", check=check, timeout=25.0)
    if (
        elegido.lower() in respuesta.content.lower()
        or respuesta.content.lower() in elegido.lower()
    ):
      await canal.send(
          f"🎉 **¡Correcto {respuesta.author.display_name}!** Era **{elegido}**."
      )
    else:
      await canal.send(
          f"❌ Casi, pero era **{elegido}**."
      )
  except asyncio.TimeoutError:
    await canal.send(f"⌛ ¡Tiempo agotado! El personaje secreto era **{elegido}**.")


async def mostrar_memoria(canal):
  candidatos, preguntas = obtener_datos()
  ultimos = ", ".join([p["nombre"] for p in candidatos[-25:]])
  muestra = ", ".join(
      random.sample(
          [p["nombre"] for p in candidatos], min(10, len(candidatos))
      )
  )

  embed = discord.Embed(
      title="🧠 Base de Conocimiento — Akinator Pro IA",
      color=discord.Color.teal(),
  )
  embed.add_field(
      name="📊 Estadísticas",
      value=(
          f"• **Personajes guardados:** {len(candidatos)}\n• **Preguntas"
          f" registradas:** {len(preguntas)}"
      ),
      inline=False,
  )
  embed.add_field(
      name="🆕 Últimos 25 aprendidos",
      value=ultimos if ultimos else "Ninguno aún",
      inline=False,
  )
  embed.add_field(
      name="🎲 Ejemplos al azar para probar",
      value=muestra if muestra else "Ninguno aún",
      inline=False,
  )
  await canal.send(embed=embed)


async def mostrar_ranking(canal):
  candidatos, preguntas = obtener_datos()
  total = len(candidatos)
  if total == 0:
    return await canal.send("Aún no hay datos suficientes para el ranking.")

  conteo = {}
  for q_id, texto_q in preguntas.items():
    positivos = sum(1 for p in candidatos if p["respuestas"].get(q_id) is True)
    if positivos > 0:
      conteo[texto_q] = positivos

  top_preguntas = sorted(conteo.items(), key=lambda x: x[1], reverse=True)[:5]
  lineas = []
  for texto_q, cant in top_preguntas:
    porcentaje = int((cant / total) * 100)
    bloques = max(1, round(porcentaje / 10))
    barra = "🟦" * bloques + "⬜" * (10 - bloques)
    lineas.append(
        f"**{texto_q}**\n{barra} `{cant}/{total}` ({porcentaje}%)"
    )

  embed = discord.Embed(
      title="🏆 Top Categorías y Atributos en Memoria",
      description="\n\n".join(lineas) if lineas else "Sin estadísticas aún.",
      color=discord.Color.gold(),
  )
  await canal.send(embed=embed)


async def limpiar_chat(canal, cantidad=100):
  try:
    borrados = await canal.purge(limit=cantidad)
    aviso = await canal.send(
        f"🧹 **Chat limpio** ({len(borrados)} mensajes eliminados). ¡Listo"
        " para presentar!"
    )
    await asyncio.sleep(3)
    await aviso.delete()
  except discord.Forbidden:
    await canal.send(
        "⚠️ No tengo permiso de **Gestionar mensajes** en este servidor para"
        " borrar el historial."
    )


@bot.event
async def on_message(message):
  global aprendizaje_infinito_activo

  if message.author.bot or message.author.id in usuarios_aprendiendo:
    return

  texto = message.content.lower().strip()

  if any(
      frase in texto
      for frase in ["limpia el chat", "limpiar chat", "borra todo", "borrar chat"]
  ):
    await limpiar_chat(message.channel, 100)

  elif any(
      frase in texto
      for frase in [
          "aprende solo",
          "aprende de todo",
          "modo estudio",
          "aprende infinito",
          "investiga solo",
      ]
  ):
    if aprendizaje_infinito_activo:
      await message.channel.send(
          "⚡ Ya estoy aprendiendo sin parar. Dime **para** cuando quieras que"
          " frene."
      )
    else:
      aprendizaje_infinito_activo = True
      await message.channel.send(
          "🚀 **¡Modo aprendizaje autónomo activado!** Voy a explorar Wikipedia"
          " sin parar y guardar todo lo que encuentre.\n🛑 Escribe **para** o"
          " **detente** cuando quieras que termine."
      )
      bot.loop.create_task(ciclo_aprendizaje_infinito(message.channel))

  elif texto in ["para", "detente", "stop", "basta", "frena", "parar"]:
    if aprendizaje_infinito_activo:
      aprendizaje_infinito_activo = False
      await message.channel.send(
          "⏳ Frenando... Terminando de guardar el último dato."
      )
    else:
      await message.channel.send(
          "No estaba investigando nada ahora mismo. ¿Quieres jugar?"
      )

  elif texto.startswith(("info:", "busca:")):
    consulta = message.content.split(":", 1)[1].strip()
    msg_espera = await message.channel.send(
        f"🔎 Consultando ficha de **{consulta}** en Wikipedia..."
    )
    info = await asyncio.to_thread(buscar_en_internet, consulta)
    if info:
      embed = discord.Embed(
          title=f"📖 {info['nombre_oficial']}",
          description=info["resumen"],
          color=discord.Color.blurple(),
      )
      embed.add_field(
          name="🧠 Palabras clave (NLP)",
          value=info["palabras_clave"],
          inline=False,
      )
      embed.add_field(
          name="🌐 Fuente",
          value=f"[Leer artículo completo]({info['url']})",
          inline=False,
      )
      if info["imagen"]:
        embed.set_thumbnail(url=info["imagen"])
      await msg_espera.edit(content="", embed=embed)
    else:
      await msg_espera.edit(
          content=f"❌ No encontré una ficha clara para **{consulta}**."
      )

  elif texto.startswith("aprende tema:"):
    tema = message.content.split(":", 1)[1].strip()
    await message.channel.send(
        f"🌐 Buscando en internet los principales referentes sobre **{tema}**..."
    )

    nombres = await asyncio.to_thread(buscar_por_tema, tema, 12)
    aprendidos = []

    for nombre in nombres:
      info = await asyncio.to_thread(buscar_en_internet, nombre)
      if info:
        aprender_personaje(info["nombre_oficial"], info["atributos"])
        guardar_descripcion(info["nombre_oficial"], info["resumen"])
        aprendidos.append(info["nombre_oficial"])

    if aprendidos:
      await message.channel.send(
          f"✅ **¡Tema aprendido!** Guardé {len(aprendidos)} resultados sobre"
          f" **{tema}**:\n**{', '.join(aprendidos)}**"
      )
    else:
      await message.channel.send(
          f"❌ No encontré resultados claros sobre el tema **{tema}**."
      )

  elif texto.startswith("aprende:"):
    lista_raw = message.content.split(":", 1)[1]
    nombres = [n.strip() for n in lista_raw.split(",") if n.strip()]

    await message.channel.send(
        f"📚 Investigando en internet sobre **{len(nombres)}** personajes..."
        " Dame unos segundos."
    )
    aprendidos = []

    for nombre in nombres:
      info = await asyncio.to_thread(buscar_en_internet, nombre)
      if info:
        aprender_personaje(info["nombre_oficial"], info["atributos"])
        guardar_descripcion(info["nombre_oficial"], info["resumen"])
        aprendidos.append(info["nombre_oficial"])

    if aprendidos:
      await message.channel.send(
          f"✅ **¡Carga completada!** Aprendí y guardé en mi base de datos a:"
          f" **{', '.join(aprendidos)}**"
      )
    else:
      await message.channel.send(
          "❌ No pude encontrar información clara sobre esos nombres."
      )

  elif any(frase in texto for frase in ["reto", "desafío", "desafio"]):
    await iniciar_desafio(message.channel, message.author)

  elif any(
      frase in texto
      for frase in [
          "jugar",
          "adivina",
          "akinator",
          "partida",
          "juguemos",
          "empecemos",
      ]
  ):
    await iniciar_partida(message.channel, message.author)

  elif any(
      frase in texto
      for frase in [
          "memoria",
          "personajes",
          "qué sabes",
          "que sabes",
          "lista",
          "estadísticas",
          "stats",
      ]
  ):
    await mostrar_memoria(message.channel)

  elif any(frase in texto for frase in ["ranking", "top", "categorías"]):
    await mostrar_ranking(message.channel)

  elif any(
      frase in texto
      for frase in ["hola", "buenas", "hey", "ayuda", "que haces", "qué haces"]
  ):
    embed_ayuda = discord.Embed(
        title="👋 ¡Hola! Soy Akinator Pro IA",
        description=(
            "Puedo adivinar el personaje en el que piensas, retarte a adivinar,"
            " buscar fichas rápidas o investigar en Wikipedia por mi cuenta."
        ),
        color=discord.Color.gold(),
    )
    embed_ayuda.add_field(
        name="🎮 Modos de Juego",
        value=(
            '• **"quiero jugar"** o `!jugar` (yo adivino tu personaje)\n•'
            ' **"reto"** o `!reto` (tú adivinas con pistas NLP)'
        ),
        inline=False,
    )
    embed_ayuda.add_field(
        name="🔎 Consulta Rápida",
        value='Escribe **"info: Lionel Messi"** para ver su ficha al instante',
        inline=False,
    )
    embed_ayuda.add_field(
        name="🧠 Enseñarme",
        value=(
            '• **"aprende: Batman, Spider-Man"**\n• **"aprende tema: Dragon'
            ' Ball"**\n• **"aprende de todo"** (investigo sin parar hasta que'
            ' digas **"para"**)'
        ),
        inline=False,
    )
    embed_ayuda.add_field(
        name="📊 Memoria, Ranking y Limpieza",
        value=(
            '• **"¿qué sabes?"** o `!memoria`\n• **"ranking"** (gráficos de'
            ' categorías)\n• **"limpia el chat"** o `!limpiar`'
        ),
        inline=False,
    )
    await message.channel.send(embed=embed_ayuda)

  await bot.process_commands(message)


@bot.command()
async def jugar(ctx):
  await iniciar_partida(ctx.channel, ctx.author)


@bot.command()
async def reto(ctx):
  await iniciar_desafio(ctx.channel, ctx.author)


@bot.command()
async def memoria(ctx):
  await mostrar_memoria(ctx.channel)


@bot.command()
async def ranking(ctx):
  await mostrar_ranking(ctx.channel)


@bot.command()
async def limpiar(ctx, cantidad: int = 100):
  await limpiar_chat(ctx.channel, cantidad)


bot.run("pon aquí tu token de Discord")