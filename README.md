# EVOLUCIONÓ 2.0
MVP comercial y panel de prospectos.

Render: Build Command `pip install -r requirements.txt`; Start Command `gunicorn wsgi:app`. Configurar SECRET_KEY aleatoria y DATABASE_URL de PostgreSQL para persistencia. Sin DATABASE_URL se usa SQLite local (en Render puede perderse al redesplegar). Sin SECRET_KEY se genera una temporal por proceso, no apta para sesiones persistentes.

Crear administrador desde una terminal con `flask --app wsgi create-admin`. No hay contraseña predeterminada. Tablas iniciales se crean al arrancar; futuras modificaciones deben usar migraciones. Rutas: /, /contacto, /acceso/, /os/, /salud.


### Estudio IA
Configurar OPENAI_API_KEY y OPENAI_MODEL en Render con un modelo disponible compatible con Responses API. No guardar claves en Git. La API tiene facturación independiente de ChatGPT. Los borradores requieren revisión humana y no se publican automáticamente.
