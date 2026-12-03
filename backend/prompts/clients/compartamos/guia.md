# Guía de correo — Compartamos Banco (Perú) — Diseño base

> **Decisiones a confirmar con Compartamos Banco antes de producción:** tratamiento («usted» propuesto), texto del pie automático, firma del equipo, URL HTTPS pública del logo (subirlo al branding de ISC) y si se usan los títulos «Bienvenido a la organización» / «Ficha de Datos de Identidad». Paleta tomada del logo oficial: magenta #ce0058 y naranja #ffa300.

## 1. Alcance y prioridad

Aplicar esta guía en modo guía como identidad visual común de las notificaciones de Compartamos Banco (Perú). Deriva de la guía validada para otro cliente del mismo rubro: conserva sus componentes y reglas de lógica, y cambia identidad, paleta, cabecera, botón y pie. Las decisiones marcadas «a confirmar» se validan con el banco antes de cargar en producción.

Primero rigen el contrato técnico y las validaciones; después la configuración explícita del proyecto y esta guía. El original y los mapeos explícitos son las únicas fuentes de contenido funcional. La guía autoriza presentación y, bajo las condiciones indicadas, título, firma de respaldo, texto de respaldo del botón y pie automático.

Conservar todas las expresiones, directivas y ramas Velocity literalmente, con sus datos y texto funcional en la misma rama. Ninguna regla estética autoriza mover o reconstruir lógica. No inventar variables, contactos, rutas, estados ni políticas. Los ejemplos del catálogo no son datos reales.

El diseño base se aplica igual a todas las notificaciones; los estados usan los colores de la sección 3.

## 2. Identidad e idioma

- Cliente: Compartamos Banco (Perú). Usar este nombre únicamente en sustituciones literales autorizadas por la configuración; no sustituir referencias dinámicas del producto por el nombre del banco.
- Idioma recomendado del proyecto: español neutro; tratamiento de «usted» (a confirmar con el banco). Respetar siempre una configuración explícita de tratamiento si se completa en la interfaz.
- Mantener tono claro, profesional y directo. No agregar afirmaciones sobre creación de cuentas, activación, sincronización o éxito que el original no contenga.
- Traducir asunto y texto visible de cada rama sin simplificar asuntos condicionales. Mantener los títulos breves y fieles al tipo de aviso.
- Si falta título y la configuración permite generarlo, derivarlo del tipo o nombre de la notificación. Para la plantilla de bienvenida o alta de identidad que contiene la ficha del colaborador, usar exactamente la jerarquía «Bienvenido a la organización» como título principal y «Ficha de Datos de Identidad» como subtítulo. No aplicar estos textos a invitaciones ni a otras notificaciones.
- No reformatear fechas ni generar bloques de traducción de fechas: esa operación pertenece a la función determinista de la aplicación.

## 3. Paleta

| Uso | Valor |
|---|---|
| Principal (magenta del logo): títulos, enlaces, botón, etiquetas de tabla y pie | #ce0058 |
| Acento (naranja del logo): franja superior de cabecera | #ffa300 |
| Texto secundario y avisos de seguridad | #5b6b82 |
| Celdas de valores y paneles opcionales | #fdf3f7 |
| Texto del cuerpo | #1f2d3d |
| Éxito completo | #1b7a4b |
| Advertencia o resultado parcial | #b45309 |
| Error | #c62839 |
| Fondo del cuerpo / título sobre cabecera | #ffffff |

Colores auxiliares de implementación, coherentes con el ejemplo pero no especificados como códigos exactos en el PDF: fondo exterior #ffffff; borde #dddddd; separador #e5e9ef; texto claro del pie #ffffff.

No usar verde, ámbar ni rojo como decoración. Aplicarlos solo a estados explícitos del original. El naranja corporativo de la franja no significa advertencia por sí mismo.

## 4. Estructura base del diseño base

Usar la siguiente escala tipográfica del template del workflow; no sustituirla por tamaños predeterminados del navegador ni aproximaciones.

- Fondo exterior gris claro `#eef1f5`, como marco alrededor del correo; el contenedor principal, el cuerpo y las secciones de contenido permanecen blancos `#ffffff`. Construir el envoltorio con tablas de presentación y declarar el ancho también mediante estilos inline, porque ISC puede retirar los atributos HTML `width` y `align` al guardar. La tabla exterior debe usar `style="width:100%;margin:0;padding:20px 0;background-color:#eef1f5"`; su celda envolvente debe usar `style="text-align:center;padding:0"`; y la tabla principal debe usar `style="width:100%;max-width:650px;margin:0 auto;background-color:#ffffff;text-align:left"`. Se pueden repetir `width="100%"`, `width="650"` y `align="center"` como respaldo, pero el centrado y el ancho no deben depender únicamente de esos atributos. No aplicar el gris al cuerpo ni colocar paneles grises detrás del texto. El contenedor principal no lleva padding. Debe contener, en este orden y como bloques hermanos, la cabecera, un único bloque de cuerpo con padding 30px y el pie. Cabecera y pie ocupan el 100% del ancho del mismo contenedor. No cerrar el contenedor principal antes del pie, no colocar el pie fuera de él y no anidar tarjetas principales.
- No usar márgenes negativos para extender cabecera, cuerpo o pie ni para compensar padding. Si el original tiene padding en el envoltorio exterior, reorganizar solo los contenedores HTML estáticos para trasladarlo al bloque de cuerpo, sin mover contenido entre ramas Velocity.
- Tipografía obligatoria en todo el contenedor: Arial, Helvetica, sans-serif. Cuerpo 14px, line-height 1.6, color #1f2d3d y alineación izquierda. Declarar la familia en el contenedor principal para que también la hereden tablas, botones, firma y pie.
- Cabecera corporativa: un único contenedor estructural con fondo blanco #ffffff, franja superior 6px solid #ffa300, borde inferior 3px solid #ce0058 y padding 30px 32px (el logo es a color sobre fondo blanco; no ponerlo sobre magenta). Dentro de ese mismo contenedor mostrar primero únicamente el logo corporativo configurado y, debajo, el título funcional mediante una etiqueta HTML real `h1` o `h2`, en magenta #ce0058, 26px, line-height aproximado 1.2 y negrita. No representar el título solamente con `div`, `p`, `span` o texto suelto. No cerrar el contenedor de cabecera entre el logo y el título. No escribir «COMPARTAMOS BANCO», «COMPARTAMOS» ni ninguna otra identificación institucional como texto separado: la marca ya está contenida visualmente en el logo.
- No agregar otra línea debajo del título: el acento naranja va arriba de la cabecera y el borde magenta cierra la cabecera. No repetir el título en el cuerpo. En la plantilla de bienvenida o alta de identidad que contiene la ficha del colaborador, y con la generación de título habilitada, la cabecera debe mostrar exactamente «Bienvenido a la organización» como título principal magenta de 26px y, inmediatamente debajo, «Ficha de Datos de Identidad» como subtítulo de 14px, peso normal y color #5b6b82. El subtítulo no reemplaza ni duplica el título principal. En otras notificaciones, usar su propio título funcional; no insertar ninguno de estos textos. No crear afirmaciones sobre altas en avisos de otro tipo.
- Si un título está condicionado por Velocity, conservar cada variante dentro de su rama original. No extraerlo de la condición para construir una cabecera común.
- Subtítulos del cuerpo: magenta #ce0058 y negrita. Usar 16px para «Información del Colaborador» y otros encabezados de ficha; usar 17px para encabezados de acción como «Gestión de Contraseña», conforme al workflow.
- Orden funcional: cabecera, saludo y mensaje, componentes existentes, firma y pie. No mover contenido entre ramas para cumplir este esquema.
- Logo corporativo obligatorio: usar exclusivamente el destino configurado en Branding, ya sea una URL HTTPS o el placeholder protegido de una imagen embebida. Ubicar un único logo dentro de la cabecera blanca, arriba a la izquierda, antes del título, con ancho aproximado de 160–180px y proporciones conservadas. El bloque que contiene el logo debe usar alineación izquierda; reemplazar la alineación derecha del branding anterior y no conservar `text-align:right` ni `margin-left:auto`. Si existe un logo anterior, reemplazarlo; si el original no tiene imagen, insertar el logo configurado; si ya aparece el destino configurado, conservarlo sin duplicarlo. El logo debe ser la única representación de la marca en la cabecera: no agregar encima, debajo ni al costado una versión textual del nombre institucional, aunque aparezca como cliente configurado o en el nombre de esta guía. No inventar ni tomar URLs de esta guía y no modificar imágenes funcionales ajenas al branding.
- Usar HTML de correo con estilos inline. Evitar depender de CSS externo, JavaScript, flex o grid. Conservar las tablas de presentación existentes cuando permitan aplicar el estilo sin alterar lógica. Radio y sombra son mejoras opcionales; la legibilidad no debe depender de ellas.

## 5. Componentes

Aplicar solamente los componentes que el contenido original requiera. No obligar a todas las notificaciones a tener tabla de datos, CTA, aviso ni lista.

### 5.1 Mensaje introductorio

Conservar saludo y párrafos en su posición funcional y rama original. Aplicar el tratamiento configurado sin agregar contexto de negocio. Conservar los datos destacados existentes y aplicar la regla obligatoria de referencias visibles en negrita de la sección 5.7.

- En el saludo inicial usar siempre `Hola` seguido del nombre o de la referencia Velocity original y una coma. Ejemplo estructural: `Hola <strong>[NOMBRE ORIGINAL]</strong>,`.
- No usar `Estimado`, `Estimada`, `Estimado/a`, `Apreciado/a` ni variantes formales equivalentes.
- Esta regla cambia únicamente la fórmula visible de saludo: no autoriza modificar, sustituir, agregar ni eliminar la referencia Velocity original del destinatario.

### 5.2 Tabla de datos

Si existe una ficha de pares etiqueta/valor, presentarla en una única tabla de dos columnas, ancho 100%, border-collapse:collapse, Arial/Helvetica/sans-serif y tamaño 14px.

**Este diseño de tabla es obligatorio cuando existe una ficha de pares etiqueta/valor. No devolver una tabla blanca, una lista ni filas con etiquetas grises. Antes de responder, comprobar literalmente que cada celda de etiqueta use fondo `#ce0058` y que cada celda de valor use fondo `#fdf3f7`.**

- Etiquetas: fondo magenta #ce0058, texto blanco #ffffff y negrita; ancho orientativo 40%.
- Valores: fondo gris claro #fdf3f7 y texto #1f2d3d; ancho orientativo 60%. Aplicar la negrita de referencias visibles indicada en 5.7.
- Celdas: padding aproximado 8px 10px, alineación vertical superior y borde 1px solid #dddddd; conservar una tabla única, con separadores horizontales y verticales finos. No dividirla en tarjetas por tema. Si falta un título y hay una ficha del colaborador, esta guía autoriza «Información del Colaborador» encima de la tabla; conservar el título equivalente existente sin duplicarlo.
- Conservar filas, orden, expresiones completas, condiciones y bucles. No convertir en ficha una tabla que represente otro tipo de datos ni forzar una reconstrucción insegura.
- No completar hasta 14 filas: esa cantidad pertenece al ejemplo de Bienvenida. Usar únicamente los campos reales de la plantilla.
- Mantener correos y URLs según original o mapeos explícitos; enlaces en magenta #ce0058.

Para un usuario o identificador central sin tabla, usar un panel simple de ancho completo con fondo #fdf3f7, sin borde lateral, sin sombra y sin borde discontinuo. En `User Invitation`, presentar el bloque con padding 16px: etiqueta «Su nombre de usuario» en Arial/Helvetica/sans-serif, 11px, mayúsculas, color #5b6b82 y `letter-spacing:1px`; debajo, la referencia original del alias en 22px, negrita y color #ce0058, con 4px de separación superior. No convertirlo en una oración en línea ni reducir el alias a 14–16px. Conservar literalmente la referencia Velocity original.

Cuando el original informa quién solicitó un acceso en nombre del destinatario, presentar la oración introductoria completa dentro de un panel informativo neutro de ancho completo con `background-color:#fdf3f7`, borde `1px solid #d9e0e8`, `border-radius:4px`, padding `15px` y margen inferior aproximado de `20px`. Mantener el texto en 14px, `line-height:1.6`, color `#1f2d3d` y sin margen interno. La referencia visible original del solicitante —por ejemplo, `requesterName`— debe permanecer dentro de esa misma oración y envolverse en un único `strong`. No mostrar el solicitante fuera del panel, no duplicarlo y no convertir este bloque informativo en estado de éxito, advertencia o error.

Aplicar el mismo panel informativo neutro a la oración principal que comunica que una solicitud fue cancelada, revocada o dejó de estar pendiente. El panel debe contener la oración completa, incluidas todas las condiciones originales que determinan el posesivo, el destinatario, el modo ROBO y la persona que realizó la cancelación. No extraer del panel segmentos condicionales, nombres ni el texto final de estado; no mezclar este resumen con el recuadro discontinuo del comentario o motivo que pueda aparecer después.

### 5.3 Avisos de vigencia y advertencias

Si el original contiene un aviso de vigencia, presentarlo como texto sobre blanco con título en negrita, margen superior 20px y texto #1f2d3d. Sin recuadro de color, sin borde lateral y sin panel de fondo. Conservar todo el mensaje original.

No crear una condición de usuario externo. Si el aviso depende de esa condición en el original, mantenerla literalmente y dejar el aviso dentro de ella. No agregar una vigencia de tres meses, trámite de extensión o política de baja por haberlos visto en el catálogo.

Para un resultado parcial explícito, usar el ámbar #b45309 en la etiqueta de estado o borde de un panel #fdf3f7. No interpretar una fecha ordinaria como advertencia automáticamente.

Cuando un elemento de acceso contiene fechas opcionales de inicio, activación, finalización, remoción o expiración, mantener cada fecha junto al nombre del elemento al que pertenece. Después del nombre en negrita, mostrar cada dato entre paréntesis mediante un `span` con `color:#5b6b82`, `font-size:12px` y texto normal; el valor Velocity de la fecha queda dentro de un único `strong`. Ejemplos de redacción visible: «(Fecha de inicio de acceso: [FECHA])» y «(Fecha de finalización de acceso: [FECHA])»; si el original expresa expiración o remoción, conservar ese significado en la etiqueta traducida.

- Conservar literalmente la referencia original de la fecha y su condición `#if`; insertar el `span` dentro de esa misma rama, después de la directiva de apertura y antes de su `#end`.
- Si existen fecha de inicio y fecha de fin para el mismo elemento, mostrar ambas en el orden original, con el mismo estilo secundario y sin fusionar sus condiciones.
- No sacar la fecha del `li`, fila o bloque del elemento correspondiente. No convertir fechas ordinarias en alertas, paneles de color, tarjetas separadas ni estados de error.
- Este formato visual es independiente del postproceso opcional **Traducir fechas**, que puede reemplazar posteriormente el valor visible sin alterar su ubicación ni su estilo.

### 5.4 Gestión y botón de acción

Si el original requiere una acción mediante enlace, presentar su texto seguido de botón centrado y enlace alterno sobre fondo blanco, sin panel, recuadro ni borde lateral. Conservar el subtítulo funcional original, si existe, en magenta.

- Botón centrado y compatible con clientes de correo: usar una tabla de presentación autocontenida con `role="presentation"`, `cellpadding="0"`, `cellspacing="0"`, `border="0"` y `style="margin:30px auto;width:auto"`. La tabla del CTA debe medir solamente lo necesario para su etiqueta: **no usar `width="100%"`, `style="width:100%"`, `max-width:100%` ni heredar el ancho completo del contenedor**. Su única celda debe llevar `background-color:#ce0058`, `border-radius:4px`, `text-align:center`, `white-space:nowrap` y `padding:14px 34px`; colocar también `bgcolor="#ce0058"` y `align="center"` como respaldo. Dentro de esa celda, el único `a` usa Arial/Helvetica/sans-serif, color #ffffff, negrita, tamaño 14px, sin subrayado y sin padding propio. No construir el botón solamente con un `a` dentro de un `div` ni depender de `display:inline-block`, porque ISC elimina esa propiedad al guardar y algunos clientes dejan de mostrar el fondo. Usar esquinas apenas redondeadas; no usar forma de píldora, radios grandes ni sombra.
- Etiqueta del botón: acción del original, traducida y breve. No usar «Configurar contraseña» en acciones que no correspondan a esa función.
- href del botón: copiar literalmente el destino completo del original o aplicar exclusivamente el mapeo explícito autorizado. Conservar todos los segmentos estáticos y dinámicos; no inventar rutas.
- Respaldo debajo del botón, dentro de la misma sección: Arial/Helvetica/sans-serif, texto secundario 12px, line-height 1.6, color #5b6b82 y alineación izquierda. No usar cursiva ni centrar este bloque. El enlace va debajo, subrayado en magenta #ce0058 y con `word-break:break-all`.
- Texto de respaldo obligatorio y literal para todos los botones: «Si el botón no funciona, copie y pegue la siguiente URL en su navegador:». Usar exactamente esa oración, con esa puntuación y la palabra «URL»; no sustituirla por «dirección», «enlace», «vínculo» ni otra variante. Si el original contiene una instrucción equivalente, reemplazar únicamente su texto visible por esta redacción y conservar debajo el mismo destino funcional, sin duplicar el respaldo.
- Botón y enlace alterno deben tener exactamente el mismo destino completo. El botón muestra la etiqueta de acción; el enlace alterno muestra el destino completo como texto visible.
- En `User Invitation`, conservar literalmente `${registrationUrl}` tanto en el `href` del botón como en el `href` y el texto visible del respaldo. No cambiar su nombre, capitalización ni forma. Esta referencia solo se resuelve cuando el evento de invitación de ISC aporta una URL de registro; el diseño no debe intentar reemplazarla por otra ruta.
- Solo se autoriza duplicar las expresiones necesarias para representar ese mismo destino en el CTA y su respaldo, dentro de la misma rama y conforme al contrato técnico. No repetir otras variables ni sacar enlaces de sus ramas.
- Conservar una sola vez las instrucciones funcionales; no dejar enlaces redundantes adicionales al CTA y su respaldo.

Si no existe un destino autorizado, no crear botón ni respaldo. No agrupar acciones de ramas diferentes en una sección común.

### 5.5 Resultados y estados

Aplicar una variante segura del Estilo B, combinada con el diseño base: mantener una única cabecera corporativa blanca con franja naranja, borde magenta y logo compartido. Comunicar el resultado mediante una etiqueta de texto simple, sin iconos, círculos, cápsulas, fondos de estado, emojis ni imágenes adicionales. La etiqueta va en mayúsculas, centrada sobre el título, con 11px, negrita y espaciado entre letras. El título queda centrado en magenta #ce0058 y no adopta el color del estado.

- Información: texto principal y títulos en magenta; panel #fdf3f7 solo cuando ayude a identificar un bloque ya existente.
- Éxito completo: presentar el mensaje y su listado original dentro de un panel neutro gris, con fondo `#fdf3f7`, borde `1px solid #d9e0e8`, borde izquierdo `4px solid #7b8794`, `border-radius:4px`, padding `15px` y margen vertical aproximado de `15px`. Usar texto `#1f2d3d`; el encabezado del resultado va en negrita, sin verde y sin iconos. Conservar listados originales de accesos o aplicaciones.
- Resultado parcial: etiqueta y elementos fallidos en #b45309; puede utilizarse panel #fdf3f7 con borde superior o izquierdo ámbar.
- Error: presentar el mensaje y su listado original dentro de un panel rojo claro, con fondo `#fff3f4`, borde `1px solid #efc3c8`, borde izquierdo `4px solid #c62839`, `border-radius:4px`, padding `15px` y margen vertical aproximado de `15px`. El encabezado del resultado y los motivos de fallo explícitos usan `#c62839` y negrita; el resto conserva texto `#1f2d3d`. No agregar iconos. Conservar solamente la remediación y soporte que ya estén autorizados.

Cuando una plantilla ya contiene ramas independientes para elementos correctos y fallidos —por ejemplo, una rama original que comprueba una colección de resultados exitosos y otra que comprueba una colección de exclusiones o errores— aplicar los paneles anteriores por separado:

- Insertar la apertura y el cierre del panel de éxito íntegramente dentro de la rama original de éxito, después de su `#if` y antes de su `#end` correspondiente.
- Insertar la apertura y el cierre del panel de error íntegramente dentro de la rama original de fallo, después de su `#if` y antes de su `#end` correspondiente.
- Mantener fuera de ambos paneles el encabezado común de la identidad, solicitud o elemento al que pertenecen los resultados. Cuando el original muestra una identidad antes de sus resultados —por ejemplo, la referencia visible `identityName` del elemento iterado— presentarla una sola vez, en una línea independiente, como encabezado de 16px, color `#ce0058`, negrita y con margen aproximado de `12px 0 8px 0`. Conservar literalmente la referencia Velocity original; no escribir el nombre de la variable como texto, no inventar una etiqueta y no moverla fuera de su `#foreach`.
- Si ambas ramas producen contenido, mostrar ambos paneles en su orden original. No fusionarlos ni ocultar el panel exitoso porque también existan fallos.
- No envolver directivas, no mover `#set`, `#foreach`, `#if`, `#else` o `#end`, no crear condiciones nuevas y no inferir éxito o fallo solamente por el nombre de una variable.

La etiqueta de estado solo puede colocarse dentro de una rama original que ya represente inequívocamente ese resultado. No deducir estados de nombres de variables, no crear ni duplicar condiciones, no mover directivas y no adelantar a la cabecera una condición que en el original aparece más adelante.

Para notificaciones de decisión individual que ya contienen ramas originales de aprobación y rechazo, aplicar estos componentes dentro de cada rama, sin reconstruir el condicional:

- Decisión aprobada: panel con fondo `#f4f8fb`, borde izquierdo `4px solid #28a745`, `border-radius:0 4px 4px 0`, padding `15px` y margen inferior `20px`. Mantener el texto general en `#1f2d3d` y destacar únicamente la palabra visible «aprobado» o «aprobada» con `color:#28a745` y negrita.
- Finalización programada asociada a la aprobación: panel independiente dentro de la condición original de la fecha, con fondo `#fff9e6`, borde izquierdo `4px solid #f0ad4e`, `border-radius:0 4px 4px 0`, padding `15px` y margen inferior `20px`. Usar texto `#8a6d3b`; comenzar con «Nota:» en negrita y conservar en negrita el objeto solicitado y la fecha visibles. No agregar una fecha ni una condición que no existan.
- Decisión rechazada o denegada: panel con fondo `#fff3f3`, borde izquierdo `4px solid #d9534f`, `border-radius:0 4px 4px 0`, padding `15px` y margen inferior `20px`. Mantener el texto general en `#1f2d3d` y destacar únicamente «rechazado», «rechazada», «denegado» o «denegada» con `color:#d9534f` y negrita.

El panel rojo de decisión debe contener únicamente la oración que comunica el rechazo o la denegación. Cerrarlo inmediatamente después de esa oración y antes de cualquier condición anidada de comentario, motivo, contacto o consulta. En particular, si después aparece un `#if` que comprueba un comentario del revisor:

- dejar ese `#if`, su `#else` y su `#end` completamente fuera del panel rojo;
- dentro de la rama que contiene el comentario, aplicar el recuadro neutro discontinuo definido en la sección de comentarios;
- dentro de la rama alternativa sin comentario, mostrar la indicación de contacto como párrafo normal sobre fondo blanco, sin panel rojo ni recuadro discontinuo;
- no envolver conjuntamente la decisión, el comentario y la alternativa de contacto en un único contenedor.

La apertura y el cierre de cada panel deben quedar íntegramente después del `#if`, `#else` o condición que ya identifica ese resultado y antes de su `#end` correspondiente. La nota de finalización no puede salir de la rama aprobada cuando originalmente está anidada allí. Estas reglas de decisión individual prevalecen para esos mensajes sobre el panel gris genérico de resultados exitosos; no cambian el diseño de colecciones `successDetails` y `exclusionDetails`.

Para `User Password Changed`:

- En la rama original de fallo completo determinada por `sourceFailedCount`, mostrar la etiqueta textual «FALLIDA» sobre el título «Actualización de Contraseña Fallida».
- En la rama alternativa de actualización completada, mostrar la etiqueta textual «EXITOSA» sobre el título «Actualización de Contraseña».
- Si la rama original de `appFailedCount` aparece más adelante en el cuerpo, conservarla exactamente en esa ubicación y destacar allí «CON OBSERVACIONES» y la lista original mediante ámbar. No trasladar esa condición a la cabecera ni repetirla para cambiar el título.
- El logo y la estructura corporativa compartida permanecen fuera de estas ramas y aparecen una sola vez.

### 5.6 Listas, seguridad y soporte

Conservar listas, cantidad de elementos, orden y bucles. Texto 14px, line-height 1.6, sangría aproximada 20px. No inventar pasos ni recomendaciones como reconectar VPN o reiniciar el equipo.

Cuando una lista de accesos está agrupada por una referencia dinámica de tipo o categoría —por ejemplo, la variable visible iterada antes de los detalles— presentar esa referencia seguida de dos puntos como encabezado independiente de 16px, color `#ce0058`, negrita y margen aproximado de `15px 0 5px 0`. Mantener el encabezado dentro de su `#foreach` original e inmediatamente antes de la lista de elementos correspondiente. No mostrarlo como un `li`, no dejarlo en negro, no anteponer una etiqueta inventada y no moverlo fuera del bucle. Los elementos quedan debajo en una lista con padding izquierdo aproximado de 20px.

Cuando el original contiene un comentario, observación o motivo escrito por un revisor, aprobador, rechazador o cancelador, presentar juntos el texto explicativo y el comentario dentro de un recuadro neutro de ancho completo con fondo `#fafafa`, borde `1px dashed #cccccc`, `border-radius:4px`, padding `15px` y margen vertical aproximado de `20px`. Usar texto alineado a la izquierda, 13px, `line-height:1.6` y color `#555555`. Colocar el comentario original en una línea nueva y en cursiva mediante `em`; conservar literalmente su referencia Velocity y cualquier comilla original.

- Mantener dentro del recuadro todas las directivas originales que determinan quién realizó la acción o si existe el comentario. No mover, duplicar ni reconstruir `#if`, `#else`, `#end` ni la referencia del comentario.
- No agregar el título «Importante:», no usar colores de éxito o error y no convertir el comentario en una alerta.
- No crear el recuadro si el original no contiene un comentario, observación o motivo.

Avisos de seguridad existentes: destacarlos obligatoriamente en un recuadro neutro de ancho completo con fondo #fafafa, borde `1px dashed #cccccc`, `border-radius:4px`, padding 15px y margen superior aproximado de 30px. Usar Arial/Helvetica/sans-serif, texto centrado de 13px, `line-height:1.6` y color #555555. Mostrar «Importante:» en negrita, centrado, únicamente cuando el original ya contenga un aviso de seguridad equivalente —por ejemplo, que el destinatario no reconozca, no haya solicitado o no haya realizado la operación— y conservar debajo el mensaje y sus enlaces originales; los enlaces usan #ce0058 y subrayado.

Si el aviso de seguridad comparte un mismo `p` con una oración funcional anterior y está separado mediante `br`, cerrar el párrafo después de la oración anterior y colocar únicamente el aviso dentro de este recuadro. Esta separación es solo de presentación: conservar literalmente ambos textos, su orden, sus enlaces y cualquier referencia o directiva Velocity; no mover el aviso a otra rama. Una frase como «Si usted no realizó este cambio, comuníquese de inmediato con su administrador de TI» debe quedar dentro del recuadro con el título «Importante:», no como continuación del párrafo anterior.

No convertir comentarios de revisores, motivos de rechazo, notas funcionales, fechas, resultados ni mensajes SAP en avisos titulados «Importante». No agregar íconos, imágenes, emojis ni colores de estado en este componente. Conservar su ubicación funcional antes de la firma y no agregar un aviso cuando no exista contenido autorizado en el original.

No inventar correo de Control de Accesos TI, mesa de ayuda, teléfono ni URL. El nombre del banco no autoriza inferir dominios o direcciones.

### 5.7 Referencias visibles en negrita

Envolver en un único strong cada expresión Velocity que represente un dato visible del cuerpo, incluidos saludo, fechas, nombres de acceso, valores de tabla y nombre dinámico del producto.

- Conservar literalmente la expresión completa, su notación, cantidad y rama. No convertir referencias simples a formales ni a la inversa.
- No agregar otro strong si la expresión ya está en negrita por su contenedor.
- No insertar formato dentro de directivas ni atributos como href, src o style.
- El destino visible del enlace de respaldo conserva su estilo de enlace, sin negrita obligatoria.
- Si varios tokens y segmentos literales forman un único dato compuesto, envolver la expresión visible completa sin alterar sus segmentos.
- En la firma, envolver la línea completa del equipo en un único strong, incluidas sus referencias dinámicas. Despedida en texto normal.

## 6. Firma y pie

Conservar la firma existente y adaptar únicamente referencias literales autorizadas. Si falta firma, utilizar la configurada en la app; propuesta para configurar, no sustitución automática de firmas existentes:

Saludos,
Equipo de Gestión de Identidades y Accesos TI

Despedida normal y nombre del equipo en negrita, ambos en Arial/Helvetica/sans-serif, 14px y line-height 1.6. Mantener cualquier referencia dinámica original, incluso el nombre del producto, sin sustituirla por un literal.

Pie del diseño base: Arial/Helvetica/sans-serif, banda de fondo #ce0058 a todo el ancho del mismo contenedor principal, texto centrado 11px #ffffff y padding 16px 32px. Debe comenzar inmediatamente después del cuerpo blanco, sin margen superior, espacio blanco, contenedor separado ni cambio de ancho. La firma queda en el cuerpo blanco antes del pie. No usar un pie gris con línea fina. En HTML basado en tablas, ubicar el pie como la última fila de la tabla principal; en HTML basado en `div`, ubicarlo como el último hijo del contenedor principal antes de cerrarlo.

Reemplazar siempre el texto del pie automático por esta frase exacta, una sola vez:

«Este es un correo generado automáticamente por el sistema de Gestión de Identidades de Compartamos Banco.» (texto a confirmar con el banco)

El pie debe contener únicamente esa frase. No conservar allí el nombre del cliente anterior ni agregar nombres de cliente, producto, equipo, correos, URLs, datos de soporte, firma u otro contenido del cuerpo. Esta regla explícita del proyecto reemplaza solamente el pie automático original; no autoriza eliminar ni mover contenido funcional de otras secciones.

## 7. Comprobación final

- Todas las ramas, directivas, referencias, destinos y contenido funcional originales se conservan en su contexto.
- El diseño usa cabecera blanca con franja naranja superior y borde magenta inferior, exactamente un logo configurado como única representación de marca, sin nombre institucional escrito por separado, título magenta, tabla única de etiquetas `#ce0058` y valores `#fdf3f7`, botón magenta con texto blanco, `border-radius:4px` y pie magenta. En Bienvenida, comprobar además que «Bienvenido a la organización» sea el título principal y «Ficha de Datos de Identidad» aparezca debajo como subtítulo, una sola vez cada uno.
- Si hay URL de logo de destino configurada, comprobar que aparezca literalmente una sola vez en el atributo `src` del resultado. Si existe una ficha de datos, comprobar que ninguna etiqueta de fila haya quedado con fondo blanco.
- Tablas y avisos aparecen solo cuando corresponden; no se agregaron campos, condiciones o políticas del catálogo.
- Botón y respaldo comparten el destino íntegro autorizado dentro de la misma rama.
- Las expresiones dinámicas visibles están en negrita conforme a 5.7, sin alterar su sintaxis.
- No hay datos ficticios del documento, URLs inferidas, firmas duplicadas ni referencias residuales a otros clientes.
- La visualización es coherente, pero no se afirma compatibilidad de correo ni ejecución correcta de Velocity sin las pruebas correspondientes.
