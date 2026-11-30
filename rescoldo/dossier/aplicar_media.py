#!/usr/bin/env python3
"""Fondo rojo brasa + página "Escucha y mira RESCOLDO" en el dossier.
Uso: python3 aplicar_media.py RESCOLDO_Dossier_BloodWindow.html
"""
import sys

CSS_OLD = "  .strip{ position:absolute; left:0; right:0; display:grid; grid-template-columns:repeat(6,1fr); gap:6px; }\n</style>"
CSS_NEW = """  .strip{ position:absolute; left:0; right:0; display:grid; grid-template-columns:repeat(6,1fr); gap:6px; }
  /* Fondo rojo brasa */
  :root{ --ink:#1c0805; }
  html,body{ background:#120403; }
  .page{ background:radial-gradient(ellipse at 72% 28%, #4a170c 0%, #260a06 48%, #140504 100%); }
  .shade-l::after{ background:linear-gradient(90deg, rgba(28,8,5,.95) 0%, rgba(28,8,5,.84) 38%, rgba(28,8,5,.25) 68%, rgba(28,8,5,0) 100%); }
  .shade-r::after{ background:linear-gradient(270deg, rgba(28,8,5,.95) 0%, rgba(28,8,5,.84) 38%, rgba(28,8,5,.25) 68%, rgba(28,8,5,0) 100%); }
  .shade-b::after{ background:linear-gradient(0deg, rgba(28,8,5,.96) 0%, rgba(28,8,5,.7) 35%, rgba(28,8,5,.1) 70%, rgba(28,8,5,.35) 100%); }
  .shade-full::after{ background:rgba(28,8,5,.74); }
  .media{ display:grid; grid-template-columns:repeat(4,1fr); gap:.26in; margin-top:.3in; }
  .media .tile{ height:2.35in; border-radius:2px; }
  .media .tile .play{ position:absolute; left:50%; top:50%; width:.62in; height:.62in; margin:-.31in 0 0 -.31in; border-radius:50%; background:rgba(224,102,42,.92); display:flex; align-items:center; justify-content:center; font-family:Inter, sans-serif; font-size:18pt; color:#fff; box-shadow:0 4px 18px rgba(0,0,0,.5); }
  .media .tipo{ font-family:Inter, sans-serif; font-size:8pt; letter-spacing:.24em; text-transform:uppercase; color:var(--ember2); margin:12px 0 4px; font-weight:600; }
  .media .tt{ font-size:17pt; color:#fff; line-height:1.1; margin-bottom:6px; }
  .media a{ font-family:Inter, sans-serif; font-size:8.5pt; letter-spacing:.12em; text-transform:uppercase; color:#f3a04a; text-decoration:none; border-bottom:1px solid rgba(243,160,74,.5); }
</style>"""

PAGE_ANCHOR = "<!-- 17 · CONTACTO / CIERRE -->"
PAGE = """<!-- 16b · ESCUCHA Y MIRA -->
<section class="page">
  <div class="content" style="left:.7in; right:.7in; top:.55in;">
    <div class="num">MATERIAL AUDIOVISUAL</div>
    <h2 style="font-size:34pt;">Escucha y mira RESCOLDO</h2>
    <p class="xs" style="margin-top:8px; color:var(--dim);">Material de exploración hecho para el proyecto. Cada enlace se abre desde este PDF.</p>
    <div class="media">
      <div>
        <a href="https://drive.google.com/file/d/1YiBmwdpjPiZ6c3m6YDcfOqttL8xS3Kcq/view" style="border:0;"><div class="tile" style="background-image:url(img/hue_08.jpg);"><div class="play">▶</div></div></a>
        <div class="tipo">Video · 4:04</div>
        <div class="tt">Huehuetéotl</div>
        <p class="xs">El volcán despierta y de la tierra agrietada sale una figura de barro y fuego. Es la primera prueba visual del mundo de la serie.</p>
        <a href="https://drive.google.com/file/d/1YiBmwdpjPiZ6c3m6YDcfOqttL8xS3Kcq/view">Ver el corto</a>
      </div>
      <div>
        <a href="https://drive.google.com/file/d/1Fv6j3kKwKAz8fZXwlRnFoymec7LBrt4i/view" style="border:0;"><div class="tile" style="background-image:url(img/tz1.jpg);"><div class="play">♪</div></div></a>
        <div class="tipo">Canción</div>
        <div class="tt">TZOMÉ · Colimotl</div>
        <p class="xs">El tema del rey. Letra de René Tortolero.</p>
        <a href="https://drive.google.com/file/d/1Fv6j3kKwKAz8fZXwlRnFoymec7LBrt4i/view">Escuchar</a>
      </div>
      <div>
        <a href="https://drive.google.com/file/d/1lbTMdATmRid7tuaSWqr3H2Q13405lnvh/view" style="border:0;"><div class="tile" style="background-image:url(img/ape_15.jpg);"><div class="play">♪</div></div></a>
        <div class="tipo">Canción</div>
        <div class="tt">El que cree</div>
        <p class="xs">El tema de la piedra catorce, la que completa a los catorce. Letra de René Tortolero.</p>
        <a href="https://drive.google.com/file/d/1lbTMdATmRid7tuaSWqr3H2Q13405lnvh/view">Escuchar</a>
      </div>
      <div>
        <a href="https://drive.google.com/file/d/1FLbTnaPq7KK8lArCHSi6cjp8oqAPupw3/view" style="border:0;"><div class="tile" style="background-image:url(img/ape_07.jpg);"><div class="play">♪</div></div></a>
        <div class="tipo">Narración</div>
        <div class="tt">Prólogo de Tona</div>
        <p class="xs">La historia del fuego nuevo, como me la contaron a mí. La narra René Digital: mi voz recreada con IA.</p>
        <a href="https://drive.google.com/file/d/1FLbTnaPq7KK8lArCHSi6cjp8oqAPupw3/view">Escuchar</a>
      </div>
    </div>
    <p class="xs" style="margin-top:.3in; color:var(--dim); font-size:9.5pt;">Música y voces de René Tortolero, producidas con herramientas digitales y de IA a partir de letras y textos propios.</p>
  </div>
  <div class="footer"><span>RESCOLDO · Audiovisual</span><span>17</span></div>
</section>

<!-- 17 · CONTACTO / CIERRE -->"""

for path in sys.argv[1:]:
    s = open(path, encoding="utf-8").read()
    n = 0
    if CSS_OLD in s and "Fondo rojo brasa" not in s:
        s = s.replace(CSS_OLD, CSS_NEW); n += 1
    if PAGE_ANCHOR in s and "ESCUCHA Y MIRA" not in s:
        s = s.replace(PAGE_ANCHOR, PAGE); n += 1
    open(path, "w", encoding="utf-8").write(s)
    print(f"{path}: {n} cambios")
