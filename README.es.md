# Metalliano AI Add-on

**Un complemento de Blender para el diseño paramétrico de mobiliario y la exportación de planos técnicos.**

Metalliano AI es un complemento de código abierto para Blender que permite localizar y ejecutar generadores de mobiliario en Python, controlar parámetros de ingeniería, generar una lista de materiales (BOM) y exportar planos de fabricación en formato SVG.

> **Versión actual:** 0.5.43  
> **Compatibilidad:** Blender 3.6.0 y posteriores (la compatibilidad con versiones posteriores debe verificarse).  
> **Licencia:** GNU General Public License v3.0 o posterior.

## Funciones

- Buscar generadores de mobiliario Python en una biblioteca local configurable.
- Cargar archivos JSON asociados y sincronizar sus parámetros con los controles de Blender.
- Ajustar dimensiones, perfiles del bastidor, travesaños longitudinales, uniones, placas de montaje, fijaciones, acabados y apoyos.
- Crear geometría paramétrica mediante el generador seleccionado.
- Consultar una especificación técnica / lista de materiales (BOM), con cantidades, materiales, dimensiones, secciones de perfiles, longitudes de corte y ángulos de los extremos.
- Exportar planos de piezas y conjuntos en SVG, con vistas ortogonales y axonométricas.

Los controles disponibles y el contenido de los planos dependen del generador y de su especificación.

## Idiomas

El repositorio está preparado para un proyecto internacional con documentación en inglés, español y ruso:

- [English](README.md)
- [Español](README.es.md)
- [Русский](README.ru.md)

**Importante:** la versión 0.5.43 todavía ofrece la interfaz de Blender en ruso. La localización de la interfaz al inglés y al español está prevista, pero aún no está implementada. La documentación traducida no significa que esos idiomas ya estén disponibles en la interfaz. Los identificadores internos de Python y las claves JSON se mantienen independientes del idioma.

## Instalación

### Instalación manual (Windows)

1. Descarga el repositorio mediante **Code → Download ZIP** y extrae el archivo.
2. Copia la carpeta `metalliano_ai` al directorio de complementos de la versión de Blender que utilizas. Para Blender 3.6 en Windows, la ruta habitual es:
   `%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons\`
3. Reinicia Blender.
4. Abre **Edit → Preferences → Add-ons**, busca **Metalliano AI** y activa el complemento.

En otros sistemas operativos o versiones de Blender, utiliza el directorio de usuario correspondiente para scripts/addons.

Para crear un ZIP distribuible del complemento, comprime la propia carpeta `metalliano_ai`, de modo que `metalliano_ai/__init__.py` quede en la raíz del ZIP. El ZIP del repositorio contiene el código fuente y no es el paquete de instalación ya preparado.

## Biblioteca de generadores

El complemento proporciona la interfaz y el flujo de trabajo; la geometría del mobiliario se genera mediante scripts Python independientes. Configura la carpeta de la biblioteca para que contenga los archivos de generador `.py`. Un archivo `.json` con el mismo nombre puede proporcionar los parámetros iniciales.

La biblioteca completa de generadores de mobiliario no está incluida actualmente en este repositorio. Los generadores y sus archivos JSON se distribuyen por separado.

## Criterios de ingeniería

- Las dimensiones de la especificación describen la geometría final del diseño; no son márgenes tecnológicos.
- La longitud de corte del perfil y la longitud sobre el eje del proyecto son magnitudes distintas.
- Los archivos SVG son dibujos vectoriales. Deben revisarse antes de utilizarlos en fabricación.

## Colaboración

Al informar de un error, incluye la versión de Blender, la versión del complemento, el nombre del generador, los valores de los parámetros y una descripción del resultado esperado y del resultado obtenido.

Al modificar textos visibles para el usuario, conserva los identificadores internos y las claves JSON. Las nuevas cadenas de interfaz deben incorporarse al sistema de localización.

## Licencia y marca

El código fuente del complemento se distribuye bajo la licencia **GNU GPL v3.0 o posterior**. Consulta el archivo [LICENSE](LICENSE).

La licencia se aplica al código fuente del complemento. No somete automáticamente a la GPL los modelos de mobiliario, planos u otros resultados creados por los usuarios. El nombre y el logotipo de Metalliano no se conceden para uso libre como marca comercial.
