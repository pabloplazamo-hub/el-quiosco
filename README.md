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
- `scripts/build_edition.py`: investigación web, agrupación editorial y extracción de imágenes de los artículos.
- `.github/workflows/editorial.yml`: generación diaria y publicación de Pages.

## Activación necesaria: clave de API
El generador utiliza la API de OpenAI (Responses API con búsqueda web). Para activarlo, hay que guardar una clave de API como secreto del repositorio:
1. Crear una clave en https://platform.openai.com/api-keys (la API tiene facturación independiente de la suscripción de ChatGPT).
2. En GitHub, abrir Settings → Secrets and variables → Actions → New repository secret.
3. Nombre: `OPENAI_API_KEY`.
4. Valor: la clave de API. Guardarla directamente en GitHub; no pegarla en el código ni en el chat.

Una vez creado el secreto, el workflow puede ejecutarse cada día a las 8:30 hora de Madrid. GitHub programa dos comprobaciones en UTC para adaptarse al horario de verano e invierno; solo genera la edición en la franja de las 8 de Madrid.

## Generación manual
En la portada, «Preparar nueva edición» abre el workflow de GitHub. Allí, con la sesión iniciada, pulsa «Run workflow». El botón no guarda credenciales en el navegador: la ejecución y la clave permanecen en GitHub Actions.

## Fotografías y verificación
El script intenta extraer la imagen Open Graph o Twitter de cada artículo original. Si no encuentra una imagen, deja el campo vacío; no inventa una foto ni presenta una imagen genérica como si documentara el hecho. El crédito identifica el medio o sitio de origen cuando la página lo declara.

## Datos por noticia/dossier
Cada elemento de `stories` contiene sección, titular, resumen, fuente, fecha, enlace, tipo, imagen, texto alternativo, crédito y `coverage` (lista de enlaces de medios que cubren el mismo asunto).

## Publicación y límites
La edición se genera mediante la API de OpenAI y se guarda en `data/edition.json` y `data/archive/AAAA-MM-DD.json`. GitHub Actions hace el commit y despliega GitHub Pages. La búsqueda procura una cobertura amplia, pero ningún buscador puede garantizar que se detecten absolutamente todas las noticias publicadas por todos los periódicos. Las fuentes y enlaces se deben poder comprobar en cada edición.

## Sitio
https://pabloplazamo-hub.github.io/el-quiosco/
