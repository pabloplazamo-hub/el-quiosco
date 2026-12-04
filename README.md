# El Quiosco

Periódico digital de actualidad con cobertura amplia, páginas independientes por sección y análisis contextual.

## Criterio editorial
No existe una cuota fija de noticias. La edición incluye todas las noticias relevantes encontradas en los principales periódicos y agencias consultados, sin limitar el número por sección. La portada selecciona los asuntos principales; las páginas de sección reúnen toda la cobertura localizada.

Cuando varios medios informan del mismo acontecimiento, se publica un único dossier temático con un resumen común y una lista de coberturas para conservar los enlaces originales y permitir comparar enfoques. No se repiten piezas idénticas como si fueran noticias distintas. Las actualizaciones sustanciales se incorporan al dossier existente.

## Estructura
- `index.html`: portada.
- `espana/`, `valencia/`, `internacional/`, `economia/`, `cultura/`: páginas independientes con la cobertura completa de cada sección.
- `data/edition.json`: edición vigente.
- `data/archive/`: archivo de ediciones.

## Datos de cada noticia o dossier
Cada elemento de `stories` debe incluir:
- `section`: `espana`, `valencia`, `internacional`, `economia` o `cultura`.
- `title`, `summary`, `type`, `published_at`.
- `source` y `url`: fuente principal y enlace original.
- `image`, `image_alt`, `image_credit`: fotografía pertinente, texto alternativo y crédito.
- `coverage` (opcional): lista de coberturas del mismo asunto, cada una con `source`, `url`, `published_at` y, si procede, `title`.

Si existe `coverage`, la noticia se presenta como dossier y se muestran todos los enlaces a los medios que han informado del asunto. La fotografía debe corresponder al acontecimiento o identificarse claramente como imagen de archivo/ilustrativa; nunca se atribuye a un hecho una foto genérica.

## Publicación
El portal lee `data/edition.json`. El botón de actualizar recarga la edición publicada, pero no genera contenido nuevo por sí mismo. La automatización diaria prepara la selección; la escritura automática de los archivos del repositorio requiere una integración de publicación.

## GitHub Pages
El sitio se publica mediante GitHub Actions. Las rutas internas son relativas para funcionar bajo GitHub Pages.
