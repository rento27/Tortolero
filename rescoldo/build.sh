#!/usr/bin/env bash
# Genera el PDF y el DOCX de la postulación desde el Markdown maestro.
set -euo pipefail
cd "$(dirname "$0")/postulacion"

SRC=RESCOLDO_Postulacion_BloodWindow.md
OUT=RESCOLDO_Postulacion_BloodWindow

pandoc "$SRC" -o "$OUT.docx"
pandoc "$SRC" -s --metadata title="RESCOLDO" -c ../estilo.css --embed-resources -o "$OUT.html"

node -e '
const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto("file://" + process.argv[1]);
  await p.pdf({ path: process.argv[2], format: "Letter", printBackground: true,
    margin: { top: "22mm", bottom: "22mm", left: "22mm", right: "22mm" },
    displayHeaderFooter: true, headerTemplate: "<span></span>",
    footerTemplate: "<div style=\"font-size:8px;width:100%;text-align:center;color:#777\">RESCOLDO · Blood Window × Disney 2026 · <span class=pageNumber></span>/<span class=totalPages></span></div>" });
  await b.close();
})();
' "$PWD/$OUT.html" "$PWD/$OUT.pdf"

rm -f "$OUT.html"
echo "Listo: $OUT.pdf y $OUT.docx"
