# El Quiosco

Periódico digital de actualidad con cobertura amplia, páginas independientes por sección y análisis contextual.

## Criterio editorial
La recopilación se hace de forma sistemática, medio por medio y sección por sección, en **El País, El Mundo, La Vanguardia y El Confidencial**. Se revisan la portada general y las portadas/páginas de inicio de todas las secciones editoriales disponibles en cada cabecera: España/política, tribunales, sociedad, sucesos, Comunitat Valenciana/local cuando exista, Internacional, Economía/Empresas, Cultura, Tecnología/Ciencia/Salud/Medio ambiente, Deportes y cualquier otra sección con contenido propio.

Primero se inventarían las piezas visibles en los listados de cada sección, siguiendo paginación y enlaces de «más» cuando existan; después se clasifican en las secciones del Quiosco. No hay cuota ni máximo de noticias por medio, sección o edición. La portada del Quiosco es solo un índice: las páginas de sección deben contener todos los dossiers y artículos inventariados. Si una portada no es accesible o no se puede recorrer completa, se declara la limitación y no se presenta esa revisión como exhaustiva.

Las piezas sobre un mismo acontecimiento, decisión o asunto concreto se agrupan en un dossier común dentro de la sección temática correspondiente. Cada cobertura conserva su titular literal, medio, sección original, autor, fecha/hora, enlace y fotografía original cuando pueda verificarse. Las piezas individuales no desaparecen por agruparse; las que no tengan equivalente en otros medios también se incluyen. Se evitan únicamente duplicados exactos y se justifican las exclusiones.

## Estructura
- `index.html`: portada.
- `espana/`, `valencia/`, `internacional/`, `economia/`, `cultura/` y `dogv/`: páginas por sección; DOGV es un bloque editorial independiente.
- `data/edition.json`: edición vigente.
- `data/archive/`: ediciones archivadas.
- `scripts/build_edition.py`: generador alternativo basado en la API de OpenAI (opcional, de pago).
- `.github/workflows/editorial.yml`: ejecución manual del generador alternativo con API; puede generar costes.
- `.github/workflows/manual-rss-edition.yml`: actualización manual de la edición mediante RSS y reglas, sin modelo ni API de pago.
- `scripts/build_manual_edition.py`: clasifica y agrupa titulares RSS recientes mediante reglas conservadoras; conserva el análisis editorial, DOGV y contenidos culturales existentes.
- `.github/workflows/pages.yml`: despliegue de GitHub Pages al actualizar el repositorio.

## Ingesta y control de fuentes RSS

Todos los canales declarados con `kind: "rss"` en `data/sources.json` se leen automáticamente cada hora mediante `.github/workflows/rss-ingestion.yml`. La ingesta no utiliza modelos, claves ni APIs de pago.

- `scripts/fetch_sources.py` descubre dinámicamente todos los feeds del catálogo; no mantiene una lista paralela y obsoleta de URLs.
- `data/rss_latest.json` conserva un inventario deduplicado de titulares, extractos, fechas, enlaces y feeds de procedencia.
- `data/source_health.json` registra por feed la hora de comprobación, HTTP, número de entradas y errores. Distingue feeds correctos, vacíos y fallidos. La página Prensa muestra este diagnóstico en un monitor visible que lee el estado actualizado directamente del repositorio.
- Las fuentes de tipo `homepage`, `section` o `publication` quedan identificadas como fuentes que requieren consulta web; no se presentan como feeds comprobados.
- La ingesta RSS no sustituye la apertura y verificación del artículo original. Un feed vacío o fallido debe activar una vía alternativa de consulta y quedar reflejado en `quality_control`.

Las actualizaciones horarias del inventario RSS no provocan un redespliegue de la web pública, porque son datos de trabajo editorial. La ingesta horaria no inicia ninguna generación editorial ni ejecuta `editorial.yml`.

## Preparación y publicación sin API de pago
La edición diaria se prepara mediante la tarea programada de ChatGPT «El Quiosco de la mañana», configurada para las 8:30 (Europe/Madrid). Sus instrucciones permanentes exigen revisar las portadas de sección de los cuatro periódicos, inventariar todas las piezas y agrupar por tema dentro de cada sección del Quiosco. La tarea intenta escribir directamente en este repositorio mediante la conexión autorizada de GitHub, sin usar `OPENAI_API_KEY` ni la API de OpenAI.

La escritura de `data/edition.json` y de un archivo en `data/archive/` activa el despliegue de GitHub Pages. La tarea debe comprobar por separado que los archivos se han guardado y que Pages ha terminado el despliegue. No es necesario crear una clave de API para esta vía.

### Actualización manual desde la web
El botón «Actualizar RSS manualmente» abre el workflow `manual-rss-edition.yml` en GitHub. Hay que iniciar sesión en GitHub y pulsar «Run workflow» para confirmar la ejecución; la web estática no puede lanzar una ejecución autenticada de GitHub Actions con un solo clic sin un intermediario seguro. El workflow vuelve a descargar los feeds, genera una edición mediante reglas, conserva `analysis`, `dogv_analysis` y `film_releases`, guarda un archivo histórico y activa Pages. No verifica el texto íntegro de los artículos ni redacta análisis nuevos. La edición identifica expresamente su origen como actualización manual RSS.

## Generación alternativa con API
El script `scripts/build_edition.py` y el workflow manual `.github/workflows/editorial.yml` se conservan como alternativa. Su ejecución requiere una clave `OPENAI_API_KEY` y puede generar costes independientes de la suscripción de ChatGPT. No se ejecutan automáticamente. Si no se desea pagar la API, no hay que configurar ese secreto ni lanzar ese workflow.

## Fotografías y verificación
El script intenta extraer la imagen Open Graph o Twitter de cada artículo original. Si no encuentra una imagen, deja el campo vacío; no inventa una foto ni presenta una imagen genérica como si documentara el hecho. El crédito identifica el medio o sitio de origen cuando la página lo declara.

## Datos por noticia/dossier
Cada elemento de `stories` contiene sección, titular, resumen, fuente, fecha, enlace, tipo, imagen, texto alternativo, crédito y `coverage` (lista de enlaces de medios que cubren el mismo asunto).

## Publicación y límites
El workflow alternativo `editorial.yml` ejecuta `scripts/build_edition.py`, que utiliza `OPENAI_API_KEY` y puede generar costes de API. No forma parte de la actualización manual RSS ni de la ingesta horaria. La cobertura de cualquier edición depende de la disponibilidad y calidad de los feeds y de la verificación de los enlaces.

## Sitio
https://pabloplazamo-hub.github.io/el-quiosco/


## Sección DOGV — análisis diario

La edición diaria incorpora una sección fija e independiente llamada **DOGV**, dedicada al análisis periodístico del *Diari Oficial de la Generalitat Valenciana*. No es un mero resumen de anuncios ni una reproducción de sumarios: hay que consultar el DOGV publicado en la fecha local de la edición y examinar el contenido de las disposiciones y sus anexos.

La sección debe:
- Seleccionar las disposiciones con mayor relevancia pública, política, institucional, económica o social, sin imponer una cuota ni un máximo artificial.
- Explicar con claridad qué aprueba, modifica, regula, convoca o resuelve cada disposición; qué cambia respecto de la situación anterior y desde cuándo produce efectos.
- Identificar las administraciones, organismos, empresas públicas, municipios, sectores, colectivos y personas afectadas.
- Analizar las consecuencias prácticas, presupuestarias, jurídicas y políticas cuando puedan acreditarse, distinguiendo siempre los hechos del contexto y de la interpretación.
- Revisar especialmente decretos, leyes, órdenes, resoluciones, convocatorias, subvenciones, contratos, convenios, empleo público, nombramientos, presupuestos, modificaciones de crédito, sanidad, educación, vivienda, urbanismo, territorio, infraestructuras, medio ambiente y sector público instrumental.
- Comprobar si los requisitos son condiciones de acceso, criterios de valoración, obligaciones o simples menciones; no confundirlos. Por ejemplo, verificar literalmente el alcance de requisitos de residencia o empadronamiento, antigüedad, méritos y plazos.
- Proponer posibles noticias para Valencia Plaza cuando exista un enfoque periodístico, explicando el ángulo y qué documentación o fuentes adicionales convendría consultar.
- Mantener asuntos de días anteriores en seguimiento cuando una nueva publicación los modifique o aporte información relevante.

Cada entrada debe incluir un titular explicativo, resumen, tipo y número/fecha de disposición cuando consten, organismo emisor, enlace directo al documento oficial y un análisis de su alcance. Prioriza el enlace a la ficha o PDF oficial concreto, no a la portada general del DOGV. Cita artículos, apartados y anexos relevantes cuando sea posible. No inventes contenido, efectos, fechas, importes ni requisitos. Si el texto no permite confirmar una conclusión, indícalo expresamente.

La sección se integra en la edición diaria como bloque propio **DOGV**, separado de España, Comunitat Valenciana, Internacional, Economía y sociedad y Cultura. Debe conservar su propio contenido e histórico en las ediciones archivadas. Si un asunto del DOGV genera además una noticia de actualidad, puede aparecer también en la sección temática correspondiente, pero sin duplicar el análisis del documento: enlaza o referencia la entrada DOGV.
