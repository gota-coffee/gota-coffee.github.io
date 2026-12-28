# Calculadora de café filtrado

Calculadora para preparar café filtrado: pones los gramos de café y te da agua, temperatura, vertidos y tiempos.

## Qué incluye

- `index.html`: la calculadora completa en un solo archivo (abre directo en el navegador).
  - Niveles Simple, Intermedio (Personalizada + recetas de campeones: Kasuya 2016, Medina 2023, Peng 2025, Hoffmann) y Avanzado (preguntas escritas: país, variedad, altura, proceso, tueste, especie).
  - Tarjetas de café (5,0–40,0 g) y ratio (1:10,0–1:20,0) con número rodante y regla arrastrable con inercia.
  - Temporizador por vertido, sección "Qué esperar en la taza" (perfil, notas, cómo mover el sabor, recetas para explorar, Aprende).
  - Modo claro y oscuro.
- `selector-cafe/selector-cafe.html`: el componente de tarjetas con regla, aislado y sin librerías.
- `selector-cafe/vue/`: versión Vue 3 + motion-v del componente (sin compilar aún, ver su README).

## Uso

Abre `index.html` en el navegador. No necesita servidor ni dependencias.

## Fuentes

SCA Coffee Standards, Hario (Tetsu Kasuya), Slow Pour Supply (Carlos Medina), Honest Coffee Guide (George Peng), Hario USA (James Hoffmann). Los valores son puntos de partida; el perfil de sabor es una estimación orientativa.

## Gota PWA (iOS y Android)

Esta versión de Gota funciona como una aplicación web progresiva, sin compilación, servidor de pago, cuenta de desarrollador ni dependencias en producción. Conserva el HTML/CSS y la lógica de la calculadora, incluidos los componentes de demostración en `selector-cafe/`.

### Publicar en GitHub Pages

1. Haz una copia de respaldo o crea una rama con los cambios.
2. Extrae el ZIP y copia el contenido del proyecto a la raíz del repositorio existente, no dentro de una carpeta adicional. Mantén la estructura de `assets/`.
3. Sube los cambios a GitHub mediante un commit. Si Pages publica desde `main` y `/`, no hay que cambiar su configuración. Si usa otra rama, publica los cambios allí.
4. Espera al despliegue y abre https://gota-coffee.github.io/ con conexión a internet. La primera carga instala el service worker en segundo plano; vuelve a abrir la aplicación antes de desconectarte.

### Instalar en el teléfono

- **iPhone / iPad:** abre en Safari → Compartir → Añadir a pantalla de inicio → Añadir (activa «Abrir como app web» si aparece).
- **Android:** abre en Chrome → menú de tres puntos → Instalar aplicación (o Añadir a pantalla de inicio) → Instalar.

Para comprobar el modo offline, abre la app con internet, ciérrala por completo, activa modo avión y vuelve a abrirla desde su icono. Prueba el cálculo y el temporizador. Los enlaces a fuentes externas sí necesitan internet. El navegador puede eliminar el almacenamiento local si falta espacio o se borran datos de navegación; entonces será necesaria otra carga en línea.

### Prueba local y mantenimiento

Desde la raíz:

```sh
python3 -m http.server 8000
```

Abre http://localhost:8000/ (el service worker requiere HTTPS o localhost). Abrir el HTML directamente seguirá permitiendo usar la calculadora, pero no instalarla ni habilitar su caché PWA.

Después de cambiar el HTML, tipografías, iconos o configuración del service worker, ejecuta:

```sh
python3 scripts/update_pwa.py
```

Esto recalcula los hashes de scripts inline de la CSP y actualiza el inventario y versión del caché. Incluye `sw.js` en el mismo commit. Si agregas otro recurso necesario para la calculadora, inclúyelo en el inventario del script. El navegador descargará una versión nueva al detectar cambios del worker; ésta se activará al cerrar todas las ventanas de Gota de la versión anterior, para no forzar una recarga durante una preparación.

Los recursos internos están precacheados; el worker no intercepta enlaces externos ni las demos de `selector-cafe/`. Se mantienen las fuentes Doto, Inter Tight y JetBrains Mono en WOFF2 locales, con sus licencias OFL en `assets/fonts/`. La CSP mantiene los hashes de los scripts y no permite conexiones de red desde JavaScript de la calculadora; permite tipografías, manifest y worker del mismo origen.

### Pruebas automáticas (solo desarrollo)

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
python3 tests/test_pwa.py
python3 tests/test_update.py
```

Opcional: define `CHROME_PATH` con la ruta de un Chromium compatible. Las pruebas usan un servidor local temporal y no modifican la web publicada.

### Archivos nuevos

- `manifest.webmanifest`: identificación, alcance, modo standalone, colores e iconos.
- `sw.js`: caché versionado y ciclo de actualización.
- `assets/icons/`: iconos de marca de 192 y 512 px, más variante maskable para Android.
- `assets/fonts/`: fuentes originales, CSS local y licencias.
- `scripts/update_pwa.py`: actualización de caché y hashes CSP.
- `tests/test_pwa.py` y `tests/test_update.py`: comprobaciones de instalación, funcionamiento offline y ciclo de actualización mediante Chromium.

Versión base del repositorio: `8c7081f` («Agrega el método Timemore B75»). No se requiere publicar en App Store ni Google Play para instalar esta PWA.

### Validación de esta entrega

- Chrome for Testing 131 (viewport móvil de 390 × 844): manifest sin errores de instalabilidad y 25 recursos precacheados.
- Offline real simulado por Chromium: recarga, nueva pestaña, 9 métodos, 3 niveles, reglas, tema, persistencia y temporizador.
- Actualización en una copia temporal: el worker anterior se mantiene mientras la app está abierta; tras cerrar, se activa la nueva versión y funciona offline.
- CSS, HTML visible y script principal comparados byte a byte con el commit base; intactos. Sin errores de JavaScript o CSP ni solicitudes externas de la calculadora durante las pruebas.
- Pendiente: instalar y validar en un iPhone/iPad y un Android físicos, después de publicar por HTTPS.

## Derechos

© 2026 Matías Vergara. Todos los derechos reservados.
