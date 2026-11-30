# RESCOLDO

Repositorio exclusivo del proyecto **RESCOLDO**, reorientado a **miniserie de género fantástico** (6 episodios, folk horror / dark fantasy) para la convocatoria **Blood Window × Disney 2026**.

> *El fuego no se apagó. Solo cambió de lugar.*

## Estructura

```
rescoldo/
├── README.md                          ← este archivo
├── CHECKLIST_BASES.md                 ← los 9 requisitos de la convocatoria, uno por uno
├── postulacion/
│   ├── RESCOLDO_Postulacion_BloodWindow.md   ← DOCUMENTO MAESTRO (fuente)
│   ├── RESCOLDO_Postulacion_BloodWindow.pdf  ← lo que se envía
│   ├── RESCOLDO_Postulacion_BloodWindow.docx ← versión editable
│   └── CORREO_DE_ENVIO.md             ← texto del correo a contacto@bloodwindow.mx
├── dossier/
│   └── RESCOLDO_Dossier_BloodWindow.html  ← DOSSIER VISUAL (17 págs., usa las imágenes de img/)
├── canon/
│   └── DEL_EVENTO_A_LA_SERIE.md       ← qué se conservó del canon y qué se dejó fuera
└── build.sh                           ← regenera PDF y DOCX desde el .md
```

## Regenerar el PDF y el DOCX

```bash
./build.sh
```

Requiere `pandoc` y Node con `playwright` (Chromium).

## Reglas del proyecto

- **Fuente única:** el documento maestro es `postulacion/RESCOLDO_Postulacion_BloodWindow.md`. El PDF y el DOCX se generan desde él; no se editan a mano.
- **Fuera del proyecto:** Nico Mejía, Ramón, La Sal Playa y todo material de terceros (menús, recetarios, libros, contratos del evento gastronómico).
- **TZOMÉ es el rey Colimán (Colímotl)**, decisión de René del 29 nov 2026. Se basa en la tradición colimense que también lo llama Tzomé. Lo que se cuenta del rey se presenta como leyenda, no como historia comprobada. El pacto con el volcán, las piedras y los catorce son ficción propia.
- **Mitología propia declarada:** se apoya en datos públicos de Colima, pero no atribuye creencias ni rituales a ninguna comunidad.

## Dossier visual

`dossier/RESCOLDO_Dossier_BloodWindow.html` es la versión que se envía: 17 páginas horizontales con fotogramas de los videos de RESCOLDO (Huehuetéotl, Apertura, Tona) y la exploración visual de TZOMÉ.

Las imágenes no están en el repo. Viven en el Kingston, en `/Volumes/RESCATE_KINGSTON/_DOSSIER_BLOODWINDOW/img/`, junto a una copia del HTML con el contacto ya lleno.

Para sacar el PDF: abre el HTML en Chrome, presiona Cmd+P, elige **Guardar como PDF**, márgenes **Ninguno** y activa **Gráficos de fondo**.

En el dossier se dejaron fuera los fotogramas con marcas o personas de La Sal y Nico, y las escenas del evento gastronómico.
