# El Quiosco

Periódico digital de actualidad con cobertura amplia, páginas independientes por sección y análisis contextual.

## Criterio editorial
No existe una cuota fija de noticias. La edición incorpora todas las noticias relevantes localizadas en los medios y agencias consultados durante las últimas 24 horas. La portada selecciona los asuntos principales; las páginas de sección reúnen toda la cobertura encontrada.

Cuando varios medios informan del mismo acontecimiento, se publica un dossier común con resumen propio y enlaces separados a cada cobertura. No se repiten piezas idénticas. Las actualizaciones sustanciales se incorporan al dossier existente.

## Estructura
- `index.html`: portada.
- `espana/`, `valencia/`, `internacional/`, `economia/`, `cultura/`: páginas por sección.
- `data/edition.json`: edición vigente.
- `data/archive/`: ediciones archivadas.
- `scripts/build_edition.py`: generador alternativo basado en la API de OpenAI (opcional, de pago).
- `.github/workflows/editorial.yml`: ejecución manual del generador alternativo; ya no tiene programación diaria.
- `.github/workflows/pages.yml`: despliegue de GitHub Pages al actualizar el repositorio.

## Preparación y publicación sin API de pago
La edición diaria se prepara mediante la tarea programada de ChatGPT «El Quiosco de la mañana», configurada para las 8:30 (Europe/Madrid). La tarea se ha actualizado para intentar escribir directamente en este repositorio mediante la conexión autorizada de GitHub, sin usar `OPENAI_API_KEY` ni la API de OpenAI.

La escritura de `data/edition.json` y del archivo diario de `data/archive/` activa el despliegue de GitHub Pages. La publicación desde esta conversación ya se ha probado correctamente; queda por comprobar que la tarea programada puede usar la conexión de GitHub en segundo plano en su siguiente ejecución. No es necesario crear una clave de API para esta vía.

## Generación alternativa con API
El script `scripts/build_edition.py` y el workflow manual `.github/workflows/editorial.yml` se conservan como alternativa. Su ejecución requiere una clave `OPENAI_API_KEY` y puede generar costes independientes de la suscripción de ChatGPT. No se ejecutan automáticamente. Si no se desea pagar la API, no hay que configurar ese secreto ni lanzar ese workflow.

## Fotografías y verificación
El script intenta extraer la imagen Open Graph o Twitter de cada artículo original. Si no encuentra una imagen, deja el campo vacío; no inventa una foto ni presenta una imagen genérica como si documentara el hecho. El crédito identifica el medio o sitio de origen cuando la página lo declara.

## Datos por noticia/dossier
Cada elemento de `stories` contiene sección, titular, resumen, fuente, fecha, enlace, tipo, imagen, texto alternativo, crédito y `coverage` (lista de enlaces de medios que cubren el mismo asunto).

## Publicación y límites
La edición se genera mediante la API de OpenAI y se guarda en `data/edition.json` y `data/archive/AAAA-MM-DD.json`. GitHub Actions hace el commit y despliega GitHub Pages. La búsqueda procura una cobertura amplia, pero ningún buscador puede garantizar que se detecten absolutamente todas las noticias publicadas por todos los periódicos. Las fuentes y enlaces se deben poder comprobar en cada edición.

## Sitio
https://pabloplazamo-hub.github.io/el-quiosco/
