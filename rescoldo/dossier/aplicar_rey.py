#!/usr/bin/env python3
"""Aplica el giro TZOMÉ = rey Colimán al dossier HTML y al documento maestro.
Uso: python3 aplicar_rey.py <archivo> [<archivo> ...]
"""
import sys

R = [
# ---------- LOGLINE ----------
("Al pie de dos volcanes gemelos, uno vivo y otro apagado, catorce desconocidos reciben en su puerta una piedra negra y lisa. Mientras la tengan, el fuego no puede tocarlos. Tienen setenta y dos horas para devolverla antes de que el volcán despierte. Uno de ellos ya se quedó con la suya hace cincuenta y dos años, y desde entonces el fuego arde sin que nadie lo cuide.",
 "Cuenta la leyenda que el último rey de Colima, cercado por los españoles, subió al volcán con los suyos y se metió al fuego, y que la montaña no lo dejó morir. Quinientos años después, catorce desconocidos reciben una piedra negra que los protege del fuego. Tienen setenta y dos horas para devolverla al rey antes de que el volcán despierte. Uno de ellos ya se quedó con la suya una vez, y desde entonces el fuego arde sin que nadie lo cuide."),

# ---------- SINOPSIS: TZOMÉ ----------
("Se llama a sí misma <b>TZOMÉ</b>. Dice que le dieron poco tiempo y que después <em>vuelve abajo</em>. Lo único que deja claro es su miedo:",
 "Se llama a sí misma <b>TZOMÉ</b>. Es lo que quedó del <b>rey Colimán</b>, Colímotl, el último señor de Colima, a quien la tradición también llama Tzomé. Cuenta la leyenda que, cercado por los españoles, subió al cráter con los suyos y se metió al fuego, y que el volcán no lo dejó morir: lo guardó bajo la ceniza como se guarda una brasa. <em>\"Yo te sostengo el fuego. Tú sostienes la memoria.\"</em> Dice que le dieron poco tiempo y que después <em>vuelve abajo</em>. Lo único que deja claro es su miedo:"),
("Se llama a sí misma **TZOMÉ**. Dice que le dieron poco tiempo y que después *vuelve abajo*. Dice que los llamó porque todavía creen, pero no dice en qué. Lo único que deja claro es su miedo:",
 "Se llama a sí misma **TZOMÉ**. Es lo que quedó del **rey Colimán**, Colímotl, el último señor de Colima, a quien la tradición también llama Tzomé. Cuenta la leyenda que, cercado por los españoles, subió al cráter con los suyos y se metió al fuego, y que el volcán no lo dejó morir: lo guardó bajo la ceniza como se guarda una brasa. *\"Yo te sostengo el fuego. Tú sostienes la memoria.\"* Dice que le dieron poco tiempo y que después *vuelve abajo*. Dice que los llamó porque todavía creen, pero no dice en qué. Lo único que deja claro es su miedo:"),
("TZOMÉ, lo que se dejó cerca del fuego a propósito para que el valle pudiera vivir lejos, se está apagando.",
 "TZOMÉ, el rey que lleva quinientos años sosteniendo la memoria bajo la ceniza, se está apagando."),
("Desde esa noche el fuego de la montaña quedó sin nadie que lo cuidara. TZOMÉ, que es lo que se dejó cerca del fuego a propósito para que el valle pudiera vivir lejos, se está apagando.",
 "Desde esa noche el fuego de la montaña quedó sin nadie que lo cuidara. TZOMÉ, el rey que lleva quinientos años sosteniendo la memoria bajo la ceniza, se está apagando."),

# ---------- UNIVERSO: REGLA 1 (HTML) ----------
("<li><b>Cada 52 años el fuego necesita una mano.</b> La montaña arroja catorce piedras lejos, el mar las pule y vuelven a catorce personas.</li>",
 "<li><b>El pacto.</b> El volcán guarda al rey bajo la ceniza: la montaña sostiene el fuego, el rey sostiene la memoria. Cada 52 años le concede tres días y catorce invitados. Las piedras que la montaña arrojó lejos, pulidas por el mar, vuelven a catorce personas: <em>a ti sí te vi.</em></li>"),
# ---------- UNIVERSO: REGLA 1 (MD) ----------
("1. **Cada cincuenta y dos años el fuego necesita una mano.** La montaña arroja catorce piedras lejos y el mar las pule. Las piedras vuelven, una por una, a catorce personas.",
 "1. **El pacto.** El volcán guarda al rey bajo la ceniza: la montaña sostiene el fuego, el rey sostiene la memoria. Cada cincuenta y dos años le concede tres días y catorce invitados. Las piedras que la montaña arrojó lejos, pulidas por el mar, vuelven a catorce personas: *a ti sí te vi*."),
("<li><b>TZOMÉ no puede tocar.</b> Es luz, calor y voz. En toda la serie hace una sola acción física: un soplido.</li>",
 "<li><b>TZOMÉ no puede tocar.</b> Es luz, calor y voz. En toda la serie hace una sola acción física: un soplido. Y como dice todavía la gente de Colima, <em>el volcán truena cuando maltratan a los descendientes del rey.</em></li>"),
("4. **TZOMÉ no puede tocar.** Es luz, calor y voz. Señala, mide y advierte. En toda la serie hace una sola acción física: un soplido.",
 "4. **TZOMÉ no puede tocar.** Es luz, calor y voz. Señala, mide y advierte. En toda la serie hace una sola acción física: un soplido. Y, como todavía dice la gente de Colima, *el volcán truena cuando maltratan a los descendientes del rey*."),

# ---------- PERSONAJE TZOMÉ (HTML) ----------
("""    <div class="kicker" style="margin-top:6px;">La voz</div>
    <div class="rule"></div>
    <p class="sm">Una presencia sin cuerpo que habla desde las brasas y aparece como luz y deformación del aire. Frases cortas, humor seco, nunca explica de más. Sabe las distancias porque ocupa la única que nadie puede ocupar: <em>la de demasiado cerca</em>.</p>
    <p class="sm">Quiere un relevo, no una salida. Teme que alguien guarde la piedra.</p>
    <p class="quote" style="font-size:16pt; margin-top:14px;">"A lo que se queda cerca para que lo demás pueda irse lejos, a eso le decimos TZOMÉ."</p>
    <p class="xs" style="color:var(--dim); margin-top:14px;">Personaje de ficción contemporáneo. No representa a ninguna deidad ni figura histórica.</p>""",
 """    <div class="kicker" style="margin-top:6px;">El rey bajo la ceniza</div>
    <div class="rule" style="margin:12px 0 12px;"></div>
    <p class="xs">Lo que quedó del <b>rey Colimán</b>, Colímotl, el último señor de Colima, al que la tradición también llama Tzomé. Se hizo rey por una guerra por la sal. Venció dos veces a los hombres de hierro. Repartía el grano en los años malos y se quedaba sin comer. Cercado, subió al cráter con los suyos y se metió al fuego. El volcán no lo dejó morir.</p>
    <p class="xs">Quinientos años bajo la ceniza le quitaron el cuerpo, la cara y el trono, y se le pegaron los que vinieron después. Por eso habla en plural: <em>"peleamos", "nos quitaron"</em>. Habla desde las brasas, como luz y calor. Quiere un relevo, no una salida. Teme que alguien guarde la piedra.</p>
    <p class="quote" style="font-size:15pt; margin-top:8px;">"Tú no te vas. Yo te sostengo el fuego. Tú sostienes la memoria."</p>
    <p class="xs" style="color:var(--dim); margin-top:8px; font-size:9.5pt;">Inspirado en la leyenda colimense del rey Colimán. La serie no es una reconstrucción histórica: lo que cuenta de su reinado es tradición, no acta.</p>"""),
# ---------- PERSONAJE TZOMÉ (MD) ----------
("""**TZOMÉ · *La voz.***
Una presencia sin cuerpo que habla desde las brasas y aparece como luz y deformación del aire. Habla en frases cortas, nunca explica de más y tiene un humor seco. Sabe las distancias porque ocupa la única que nadie puede ocupar: la de demasiado cerca. Quiere un relevo, no una salida. Teme que alguien guarde la piedra. La gran revelación es lo que es: *"A lo que se queda cerca para que lo demás pueda irse lejos, a eso le decimos TZOMÉ."* Es un personaje de ficción contemporáneo y no representa a ninguna deidad ni figura histórica.""",
 """**TZOMÉ · *El rey bajo la ceniza.***
Lo que quedó del rey Colimán, Colímotl, el último señor de Colima, al que la tradición también llama Tzomé. Cuenta la leyenda que se hizo rey por una guerra por la sal, que venció dos veces a los hombres de hierro, que repartía el grano en los años malos y se quedaba sin comer, y que, cercado, subió al cráter con los suyos y se metió al fuego. El volcán no lo dejó morir: *"Tú no te vas. Yo te sostengo el fuego. Tú sostienes la memoria."* Quinientos años bajo la ceniza le quitaron el cuerpo, la cara y el trono, y se le pegaron los que vinieron después. Por eso habla en plural (*"peleamos", "nos quitaron"*). Habla desde las brasas, como luz y deformación del aire, en frases cortas y con humor seco. Quiere un relevo, no una salida. Teme que alguien guarde la piedra. Está inspirado en la leyenda colimense del rey Colimán; la serie no es una reconstrucción histórica y lo que cuenta de su reinado es tradición, no acta."""),

# ---------- EPISODIOS ----------
("1974: un muchacho ve a una mujer caminar hacia la luz de un cráter. Hoy,",
 "Cuenta la leyenda que un rey cercado sube al cráter con los suyos y se mete al fuego. En 1974, un muchacho ve a su madre caminar hacia esa misma luz. Hoy,"),
("En 1974, un muchacho ve desde una ladera cómo una mujer camina hacia la luz de un cráter. En el presente,",
 "Cuenta la leyenda que, cercado por los españoles, el rey Colimán sube al cráter con los suyos y se mete al fuego. En 1974, un muchacho ve desde una ladera a su madre caminar hacia esa misma luz. En el presente,"),
("Durante un nixtamal con agua de ceniza, TZOMÉ cuenta el trato más viejo del valle:",
 "Durante un nixtamal con agua de ceniza, TZOMÉ cuenta cómo gobernaba (repartía el grano y se quedaba sin comer) y el trato más viejo del valle:"),
("En una cocina, durante un nixtamal con agua de ceniza, TZOMÉ les cuenta el trato más viejo del valle:",
 "En una cocina, durante un nixtamal con agua de ceniza, TZOMÉ cuenta cómo gobernaba (repartía el grano en los años malos y se quedaba sin comer) y el trato más viejo del valle:"),
("A las salinas de Cuyutlán y al mar, de donde vienen las piedras.",
 "A las salinas de Cuyutlán y al mar, de donde vienen las piedras y por donde llegaron los barcos: TZOMÉ cuenta la guerra por la sal que lo hizo rey."),
("La sal conserva y cobra. El mar devuelve lo que la montaña arrojó, ya sin filo.",
 "Ahí TZOMÉ cuenta la guerra por la sal que lo hizo rey y los barcos que llegaron por el mar. La sal conserva y cobra. El mar devuelve lo que la montaña arrojó, ya sin filo."),
("TZOMÉ revela lo que es. El relevo",
 "TZOMÉ dice por fin quién fue. El relevo"),
("TZOMÉ revela lo que es. Lucía",
 "TZOMÉ dice por fin quién fue y qué le dijo el volcán la noche que subió. Lucía"),

# ---------- TRATAMIENTO: COLD OPEN 1523 (HTML) ----------
("""      <div class="scene">Cold open · Ladera del volcán · Noche · 1974</div>
      <p>Un muchacho de dieciséis años, TOMÁS, corre cuesta arriba entre la milpa, apretando algo en el puño. El cielo es naranja. En la boca del cráter hay una luz que no parpadea como el fuego. Respira.</p>
      <p>Una fila de trece siluetas sube hacia esa luz.""",
 """      <div class="scene">Cold open · Borde del cráter · Amanecer · 1523</div>
      <p>Un hombre sin corona, flaco de días sin comer, mira su valle punteado de antorchas que no son suyas. Detrás, los suyos. No dice nada. Se da la vuelta y se mete al fuego. Los demás lo siguen. La lava no lo consume: lo cubre de ceniza como a una brasa. Una voz de montaña: <em>"Tú no te vas."</em></p>
      <div class="scene">Ladera del volcán · Noche · 1974</div>
      <p>TOMÁS, de dieciséis años, corre cuesta arriba entre la milpa, apretando algo en el puño. En la boca del cráter hay una luz que no parpadea como el fuego.</p>
      <p>Una fila de trece siluetas sube hacia esa luz."""),
("""      <p>La misma piedra, la misma hoja: DAFNE (24) en la recepción de un hotel, que la sube a historias en un minuto; un señor en el tablero de su camioneta; una adolescente dentro del refrigerador; CHEQUE (47) sobre el montón de sal que acaba de raspar en Cuyutlán.</p>""",
 """      <p>La misma piedra: DAFNE (24) en un hotel, que la sube a historias en un minuto; un señor en su camioneta; CHEQUE (47) sobre el montón de sal que acaba de raspar en Cuyutlán.</p>"""),
# ---------- TRATAMIENTO: COLD OPEN 1523 (MD) ----------
("""**COLD OPEN · LADERA DEL VOLCÁN DE FUEGO · NOCHE · 1974**""",
 """**COLD OPEN · BORDE DEL CRÁTER · AMANECER · 1523**

Un hombre sin corona, flaco de días sin comer, mira desde el borde del cráter su valle entero, punteado de antorchas que no son suyas: cientos de puntos naranjas que entran en los pueblos que él convenció uno por uno. Detrás de él, los suyos: su familia, sus guerreros, las mujeres de su casa. No dice nada. Se da la vuelta, mira hacia adentro del cráter y se mete al fuego. Los demás lo siguen, uno tras otro, sin que nadie dé una orden.

La lava no lo consume. Lo cubre de ceniza, como se tapa una brasa para que dure. Desde lo hondo, una voz que es la montaña:

> **LA MONTAÑA (V.O.):** Tú no te vas.

**LADERA DEL VOLCÁN DE FUEGO · NOCHE · 1974**"""),

# ---------- NOTA FINAL (HTML) ----------
("Su mitología es una invención contemporánea declarada como ficción, apoyada en datos públicos sobre Colima (volcanes gemelos, tumbas de tiro, perros de barro, salinas de Cuyutlán). No atribuye creencias, rituales ni personajes a ninguna comunidad real. Personajes, nombres y hechos son ficticios.",
 "Se inspira en la leyenda colimense del rey Colimán (Colímotl), al que la tradición también llama Tzomé, y en datos públicos sobre Colima (volcanes gemelos, tumbas de tiro, perros de barro, salinas de Cuyutlán). Lo que cuenta del rey es tradición, no acta, y el pacto con el volcán, las piedras y los catorce son mitología propia declarada como ficción. No habla en nombre de ninguna comunidad. Los personajes contemporáneos son ficticios."),
# ---------- NOTA FINAL (MD) ----------
("La mitología de la serie (las piedras, los nichos, el ciclo, TZOMÉ y sus reglas) es una invención contemporánea declarada como ficción. Se apoya en datos geográficos y arqueológicos de conocimiento público sobre Colima: los volcanes gemelos, las tumbas de tiro, los perros de barro y las salinas de Cuyutlán. No atribuye creencias, rituales ni personajes a ninguna comunidad real. TZOMÉ es un personaje de ficción y no corresponde a ninguna figura histórica ni deidad. Los personajes, nombres y hechos de la serie son ficticios.",
 "Se inspira en la leyenda colimense del rey Colimán (Colímotl), al que la tradición también llama Tzomé, y en datos geográficos y arqueológicos de conocimiento público sobre Colima: los volcanes gemelos, las tumbas de tiro, los perros de barro y las salinas de Cuyutlán. Lo que la serie cuenta del rey es tradición, no acta; no pretende ser una reconstrucción histórica. El pacto con el volcán, las piedras, los nichos y el ciclo de los catorce son mitología propia declarada como ficción. La serie no habla en nombre de ninguna comunidad. Los personajes contemporáneos, sus nombres y sus hechos son ficticios."),
]

for path in sys.argv[1:]:
    s = open(path, encoding="utf-8").read()
    hits = 0
    for a, b in R:
        if a in s:
            s = s.replace(a, b); hits += 1
    open(path, "w", encoding="utf-8").write(s)
    print(f"{path}: {hits} cambios")
