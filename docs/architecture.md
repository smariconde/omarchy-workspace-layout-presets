# Plugin structure

Desde 0.4.0, el manifiesto, el widget y el panel usan el ID
`io.github.smariconde.workspace-layouts`. El Marketplace retiró el anterior.
El ID identifica el widget en Omarchy. Los perfiles V1 conservan su ruta
`omarchy-workspace-layout-presets/profiles` en XDG y no requieren migración.

```text
.
├── manifest.json             # Omarchy bar-widget contract
├── BarWidget.qml             # Compact bar entry point and panel trigger
├── Panel.qml                 # Accessible panel flow and notifications
├── qml/
│   ├── ProfileList.qml       # List, inspect, rename, duplicate, delete
│   ├── LayoutMap.qml         # Wordless proportional sketch of a saved layout
│   ├── RestorePreview.qml    # Read-only launch/skip/warning/blocked plan
│   └── ConfirmDialog.qml     # Required destructive-action confirmation
├── backend/
│   ├── layoutctl.py          # Typed JSON CLI boundary called with argv arrays
│   ├── capture.py            # hyprctl JSON capture and profile construction
│   ├── capture_review.py     # ambiguous browser/webapp review and commit
│   ├── capture_store.py      # private five-minute capture-review tokens
│   ├── infer_dwindle.py      # Rectangle-to-binary-tree inference
│   ├── layout_preview.py     # Pure split-tree-to-rectangle expansion
│   ├── launchers.py          # Desktop-entry-only launch resolution
│   ├── restore.py            # Plan, guarded replay, verification
│   ├── plan_store.py         # Single-use approval tokens for a planned restore
│   ├── profile_store.py      # Schema validation and atomic profile operations
│   └── atomic_json.py        # Private, all-or-nothing JSON write primitive
├── tests/
│   ├── fixtures/             # Captured Hyprland and profile JSON fixtures
│   ├── test_infer_dwindle.py
│   ├── test_layout_preview.py
│   ├── test_profile_store.py
│   ├── test_plan_store.py
│   └── test_restore_plan.py
├── tools/
│   ├── check_release_payload.py  # Tracked tree carries no assistant instructions
│   └── check_action_pins.py      # Workflow actions pinned to commit SHAs
└── .github/workflows/tests.yml   # SHA-pinned actions, read-only token
```

## Boundaries

`BarWidget.qml` owns the small bar affordance. `Panel.qml` owns interaction,
accessibility, confirmations, and rendering JSON returned by `layoutctl`.
Cada instancia del panel vuelve a pedir `profile list` al abrirse y descarta
una selección que ya no exista, porque Omarchy puede conservar instancias
separadas del widget entre barras o workspaces.
The backend owns all Hyprland and filesystem interactions. QML passes only
fixed executable paths and argument arrays; it never constructs shell source
from a profile.

`layoutctl` exposes these JSON-only command families used by the V1 menu:

```text
capture prepare <name>
capture commit <capture-id> <assignments-json>
plan <profile-id>
restore <approved-plan-id>
profile list|show|rename|duplicate|delete --confirm|export|import
```

The restore command is deliberately separate from planning so the UI can show
launch, skip, warning, and blocked entries before a state-changing action.

`capture prepare` saves immediately when every launcher is unambiguous. When a
Chromium-family browser window may represent an Omarchy webapp, it instead
returns a short-lived opaque capture ID, transient display-only window titles,
and safe `.desktop` choices. `capture commit` accepts one bounded JSON object
mapping those node IDs to an offered desktop ID or `null`. The private draft
contains neither titles nor URLs, and only `profile_store.py` writes the final
profile. The QML boundary still passes an executable and separate arguments;
the assignment JSON is parsed strictly as data and never becomes executable
input.

## Contrato CLI v1 (M0)

La UI invoca exclusivamente un ejecutable fijo y un array de argumentos. No
compone una línea de shell, y el contenido de un perfil nunca se convierte en
argumentos nuevos ni en código. La gramática pública es:

```text
layoutctl capture prepare <name>
layoutctl capture commit <capture-id> <assignments-json>
layoutctl plan <profile-id>
layoutctl restore <approved-plan-id>
layoutctl profile list
layoutctl profile show <profile-id>
layoutctl profile rename <profile-id> <name>
layoutctl profile duplicate <profile-id> <new-profile-id>
layoutctl profile delete <profile-id> --confirm
layoutctl profile export <profile-id> <destination>
layoutctl profile import <source>
```

Cada invocación escribe exactamente un objeto JSON en stdout, tanto en éxito
como en error. La forma común es:

```json
{
  "contractVersion": 1,
  "status": "ok | error | blocked",
  "data": {},
  "warnings": [],
  "blocked": [],
  "error": null
}
```

`warnings` y `blocked` contienen objetos con `code` y `message`; una respuesta
`blocked` nunca realiza cambios. Una respuesta `error` lleva el detalle en
`error` (`code`, `message`). Los códigos de proceso son 0 para éxito, 1 para
un error de operación, 2 para argumentos inválidos y 3 para un comando
declarado pero todavía no implementado.

`approved-plan-id` es un token opaco emitido y guardado por `plan` (ver M4). No
codifica operaciones, argumentos de lanzamiento ni geometría, y `restore` no
aceptará otra fuente de instrucciones. El token está asociado al perfil y al
workspace objetivo que se comprobó vacío; se invalida al usarlo o al vencer su
ventana de aprobación. `restore` reconstruye el plan desde el perfil validado,
revalida el destino y el guardián de compatibilidad, y delega los cambios a un
executor de replay inyectable. El executor predeterminado usa arrays de
argumentos con `shell=False`; si no existe evidencia separada del puente Lua,
la operación permanece bloqueada y no toca Hyprland. El probe QML escribe una
atestación privada y efímera bajo `$XDG_RUNTIME_DIR`, con versión, tipo de
puente, workspace del probe y vencimiento; `restore` exige que siga vigente y
que coincida con la versión actual.

### Perfil V1 y operaciones de almacenamiento (M1)

`profile_store.py` valida el perfil completo antes de escribirlo, importarlo o
devolverlo con `show`. El esquema es cerrado: campos desconocidos se rechazan
para evitar que los perfiles acumulen líneas de comando, documentos, URLs u
otros datos de sesión. Cada ventana tiene un `id` seguro, `app`
(`desktopId` opcional, `wmClass`, `ordinal`) y un `launch` de tipo `desktop`
con un `desktopId` validado o de tipo `unresolved`. Los nodos tiled forman un
árbol con un ancla y operaciones que añaden cada nodo una sola vez; los ratios
son finitos y están estrictamente entre 0 y 1. Las ventanas floating usan
`geometry` normalizada (`x`, `y`, `width`, `height`) entre 0 y 1.

Los IDs de perfil se convierten exclusivamente en nombres bajo el directorio
de perfiles. `show`, `rename` y `duplicate` devuelven el perfil validado.
`delete` exige el argumento literal `--confirm`; sin él responde `blocked`
con `confirmation_required` y no llama al almacenamiento. Duplicate, import y
export crean archivos privados con escritura atómica sin sobrescritura; si el
destino ya existe responden `blocked` con `already_exists`. Import deriva el
ID del nombre base seguro del archivo elegido por la persona usuaria y bloquea
cualquier colisión.

### Boceto del layout en `profile show`

`layout_preview.py` es el único dueño de la expansión inversa a la inferencia
Dwindle: dado un ancla y una secuencia de splits validada, devuelve un
rectángulo normalizado por nodo. Es puro, sin I/O ni llamadas a Hyprland, y
`restore.py` lo reutiliza para reconstruir la geometría esperada al verificar
un replay. Existe un solo lugar donde vive la semántica del ratio, de modo que
lo que dibuja la interfaz y lo que verifica la restauración no puedan divergir.

`profile show` añade a su respuesta un objeto `layout` junto a `profile` y
`details`. Es un campo aditivo: `contractVersion` sigue en 1.

```json
"layout": {
  "mode": "exact | approximate",
  "aspect": {"width": 2560, "height": 1392},
  "windows": [
    {"id": "window-1", "placement": "tiled", "x": 0.0, "y": 0.0, "width": 0.5, "height": 1.0}
  ]
}
```

`mode` refleja `layoutConfidence`. Con `exact` los rectángulos provienen de los
splits medidos. Con `approximate` los splits guardados son una cadena sintética
que no representa geometría observada, así que el backend no los expande y
emite en su lugar una grilla de celdas iguales; la interfaz debe presentarla
como aproximada y nunca como la disposición real. `aspect` es el rectángulo
útil del monitor de origen, para que el boceto conserve la forma de la
pantalla. Las ventanas floating se emiten después de las tiled, con la
geometría normalizada que ya guarda el perfil, y se dibujan encima.

El objeto describe proporciones, no contenido: no lleva nombres de aplicación,
clases, rutas ni argumentos de lanzamiento. `qml/LayoutMap.qml` sólo pinta esos
rectángulos y no calcula geometría.

### Captura segura (M2)

`capture.py` concentra las cuatro consultas de sólo lectura a Hyprland,
siempre mediante arrays fijos: `activeworkspace`, `clients`, `monitors` y
`getoption general:layout`. Su adaptador es inyectable para que las fixtures
anonimizadas cubran la transformación sin una sesión gráfica. La captura exige
un workspace regular activo, su único monitor asociado y el layout `dwindle`.

Sólo conserva el nombre del workspace, el conector y rectángulo útil del
monitor, clase de ventana, estado tiled/floating y geometría floating
normalizada. No conserva títulos, direcciones de ventana, PID ni otros campos
presentes en `hyprctl`. El descriptor de lanzamiento se resuelve únicamente a
un identificador de un `.desktop` de tipo `Application` con `Exec`; `Exec`
nunca se guarda ni se ejecuta en esta etapa. La falta de un descriptor y las
instancias repetidas son advertencias explícitas.

`capture_review.py` superpone la única excepción interactiva: si una clase de
navegador compatible también puede corresponder a una webapp instalada,
convierte ese nodo en `unresolved` hasta que la persona elija. El título se
devuelve únicamente para presentar una pista con texto plano. `capture_store.py`
conserva durante cinco minutos el perfil saneado y la lista exacta de IDs
ofrecidos, con permisos privados; nunca recibe el título, `Exec` ni una URL.
El commit valida todas las elecciones contra esa lista antes de pedir a
`profile_store.py` la escritura atómica.

La inferencia M3 trabaja sólo con geometría tiled y no lee ni persiste campos
adicionales de Hyprland. Acepta particiones binarias *slicing*: cada corte
vertical u horizontal debe abarcar todo el rectángulo de su nodo. Los cortes
equivalentes se resuelven de forma determinista (vertical antes que horizontal
y luego por coordenada). El ratio es la fracción que ocupa el lado nuevo,
medida en el centro del espacio entre ventanas. Si no existe un árbol slicing,
la captura conserva el orden estable de nodos, marca
`layoutConfidence: "fallback"` y añade una advertencia explícita; de otro modo
guarda el ancla y los splits inferidos con `layoutConfidence: "exact"`.

Un estado fullscreen, un layout no soportado, datos geométricos inválidos o
más de diez ventanas de cada tipo bloquean la captura antes de escribir. El ID
opaco se deriva del nombre visible normalizado a minúsculas ASCII y la creación
no sobrescribe un perfil existente.

### Plan de restauración (M4)

`restore.py` produce el plan y es el único módulo que albergará sintaxis de
dispatch de Hyprland. `build_plan` es puro: recibe el perfil validado y las
mismas cuatro respuestas JSON que usa la captura, y devuelve una vista previa
sin tocar el escritorio. `plan_profile` añade la lectura del perfil, las
consultas de sólo lectura y la emisión del token.

Un plan bloquea antes de existir si el layout activo no es `dwindle`
(`unsupported_layout`), el workspace activo es especial
(`unsupported_workspace`), no hay un monitor utilizable
(`monitor_unavailable`), el workspace objetivo contiene alguna ventana
(`workspace_not_empty`) o ninguna ventana del perfil tiene lanzador seguro
(`nothing_to_restore`). Un perfil que ya no valida es `error`, no un plan.

El plan expone `entries` (`launch` o `skip` por ventana), `steps`,
`layoutMode`, `target` y `summary`. `layoutMode` es `tree` sólo cuando el
perfil es `exact` y todas sus ventanas tiled tienen lanzador; si una ventana
tiled queda sin resolver, degrada a `order` con la advertencia
`tree_incomplete` en vez de reconstruir un árbol incompleto. Las ventanas
floating se escalan desde la geometría normalizada al rectángulo útil actual y
se recortan para seguir alcanzables (`geometry_clamped`); un monitor distinto
al guardado añade `monitor_changed`.

`plan_store.py` guarda cada aprobación bajo
`$XDG_RUNTIME_DIR/omarchy-workspace-layout-presets/plans/<token>.json`, con el
directorio de datos como único respaldo. El registro contiene sólo `planId`,
`profileId`, `profileDigest`, `createdAt`, `expiresAt` y el `target`
comprobado: ninguna operación, argumento ni geometría. `restore` reconstruirá
el plan desde el perfil validado, comprobará que el digest y las condiciones
siguen vigentes y consumirá el token, que es de un solo uso y caduca a los 300
segundos. Un plan bloqueado no emite token.

Antes de cualquier replay, `restore.py` debe pasar el guardián de compatibilidad:
la salida de `hyprctl version` debe ser parseable y corresponder a Hyprland
0.56.0 o superior, el layout debe seguir siendo `dwindle`, y una prueba explícita
debe haber verificado el puente Lua exacto de la versión de Omarchy en uso.
La versión por sí sola no prueba que los dispatches estén disponibles; si falta
esa evidencia, la respuesta es `blocked` con `dispatch_unverified` y no se
consume ni ejecuta el plan.

`build_replay_actions` compila un plan validado en acciones tipadas antes de
cualquier I/O: cada lanzamiento es un `argv` proveniente de un `.desktop`, los
dispatches estáticos son arrays de tres elementos y el focus de un nodo es una
acción propia. El executor asocia cada `windowId` con la dirección nueva que
observa después de lanzarlo y recién entonces construye el selector Lua
`address:0x…`; nunca enfoca por clase cuando puede haber instancias repetidas.
Los códigos de campo `%f`, `%F`, `%u` y `%U` se omiten al restaurar porque el
plugin no proporciona archivos ni URLs; cualquier otro código no resoluble
bloquea la compilación con un error JSON y nunca expone un traceback en la UI.
Los ratios del perfil expresan la fracción ocupada por el lado nuevo. Antes de
`splitratio … exact`, se convierten a la escala Dwindle donde `1.0` representa
50/50 y, con el `split_bias = 0` predeterminado de Omarchy, el valor se aplica
al lado superior/izquierdo. La compilación escapa las cadenas Lua y nunca
produce shell source. El proceso del launcher se crea de forma asíncrona, con
`shell=False`, sus descriptores estándar cerrados y una sesión independiente:
una aplicación debe poder vivir más que el proceso breve de `layoutctl` y nunca
se termina por el timeout reservado a los dispatches. La espera de la nueva
dirección de ventana es un límite separado de 30 segundos; vencerlo produce un
resultado parcial sin cerrar el proceso ni intentar rollback. El executor
consume estas acciones sólo después de revalidar el token, el perfil y el
workspace; una acción fallida se reporta como resultado parcial y no provoca
rollback destructivo. Antes de cada acción vuelve a enfocar el workspace
objetivo y espera la ventana lanzada mediante consultas JSON de clientes. La
verificación reconstruye los rectángulos tiled normalizados y marca como
parcial un resultado con lados, proporciones o identidades diferentes.

`atomic_json.py` concentra la escritura privada (`0600`) y atómica que usan
tanto `profile_store` como `plan_store`; cada almacén conserva sus rutas, su
validación y su vocabulario de errores.

### Integración QML → backend (M0.2)

En Omarchy 4.x con Quickshell 0.3.1, `qml/LayoutctlClient.qml` usa
`Quickshell.Io.Process`: su propiedad `command` recibe un array y no invoca un
shell. El único comando expuesto por ahora es el array fijo:

```text
[<ruta-local-del-plugin>/backend/layoutctl.py, "profile", "list"]
```

La ruta se resuelve desde el propio archivo QML y se acepta sólo si es una URL
`file:` local; `layoutctl.py` y `bridge_attestation.py` son ejecutables por
ruta. `StdioCollector` espera el fin de
stdout y el manejador `onExited` entrega a QML el código de salida, el objeto
JSON ya parseado (o `null` si no es válido) y stderr. El proceso no se ejecuta
en modo detached: Quickshell lo termina al recargar o cerrar la shell.

Como Quickshell todavía informa `Process.running` durante `onExited`, el
cliente conserva esos valores y difiere las señales con `Qt.callLater`; así un
manejador puede encadenar de forma fiable el refresco posterior a Save o
Delete.

Las futuras operaciones deben ser métodos explícitos del cliente con arrays
creados en código. No se añadirá un método genérico que reciba un comando, una
cadena de shell o argumentos derivados de perfiles. El probe del puente usa
el mismo límite: `qml/BridgeProbe.qml` consulta el workspace cuando la persona
confirma **Restore**, ejecuta sólo el dispatch Lua fijo de focus y llama al
helper de atestación con el ID entero validado. Sólo después de obtener
evidencia fresca `LayoutctlClient` invoca
`layoutctl restore <approved-plan-id>`. Un fallo del probe no consume el plan
ni lanza aplicaciones.

Como QML ejecuta el archivo por ruta absoluta y no como módulo, `layoutctl.py`
añade el directorio del plugin a `sys.path` cuando se invoca sin paquete y usa
importaciones `backend.*` en ambos modos. Una prueba ejecuta el archivo como
proceso independiente para que esa vía no vuelva a romperse en silencio.

## Desarrollo

La secuencia, estado y criterios de salida viven en
[`development-plan.md`](development-plan.md). Esta arquitectura conserva sólo
los límites entre componentes y los contratos que deben mantenerse estables.
