# El Quiosco

Portal editorial estático para una selección diaria de actualidad.

## Contenido
La portada carga `data/edition.json`, separado de la presentación. Cada noticia debe incluir sección (`espana`, `valencia`, `internacional`, `economia` o `cultura`), titular, resumen, fuente, fecha y URL original.

## Publicación de ediciones
El JSON debe incluir `date`, `updated_at`, `stories`, `analysis` y `archive`. No publicar noticias sin fuente y enlace verificables.

El botón «Comprobar edición» vuelve a cargar la última edición publicada. No genera noticias nuevas. La automatización de las 8:30 en ChatGPT todavía debe conectarse a un proceso que actualice este repositorio para que la web reciba las ediciones automáticamente.

## GitHub Pages
La web estática se publica mediante el flujo de GitHub Actions incluido en `.github/workflows/pages.yml`.
