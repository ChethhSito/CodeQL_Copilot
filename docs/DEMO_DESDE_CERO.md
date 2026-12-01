# Demo desde cero: Semgrep, CodeQL y Copilot Autofix

> Esta rama contiene vulnerabilidades intencionales para una demostración
> académica. No debe fusionarse con `main`, desplegarse ni exponerse a Internet.

## Estado preparado

- `main` conserva la consulta SQL parametrizada y la protección de rate limiting.
- `demo-vulnerable-video` vuelve a construir la consulta SQL concatenando la
  entrada `category`.
- La rama agrega `/api/evaluate-video` como un caso nuevo de `eval` para que el
  pull request pueda mostrar la alerta. Permanece deshabilitado por defecto.
- La prueba de seguridad falla antes de la corrección y deja de fallar después
  de aplicar el Autofix.

## 1. Abrir la copia para la demostración

```powershell
cd H:\seguridad\CodeQL_Copilot_demo_vulnerable
git status
git branch --show-current
```

Debe aparecer la rama `demo-vulnerable-video`.

## 2. Instalar dependencias y comprobar el laboratorio

```powershell
npm ci
npm test
npm run test:security
```

Resultados esperados:

- `npm test` pasa porque comprueba el comportamiento funcional del laboratorio.
- `npm run test:security` falla porque todavía no se utilizan parámetros SQL.
  Esta falla es intencional y representa el estado anterior a la corrección.

## 3. Ejecutar Semgrep localmente

Si Semgrep está instalado en un entorno virtual:

```powershell
.\.venv\Scripts\semgrep.exe scan --config semgrep.yml src
```

O, si el comando está disponible en el sistema:

```powershell
semgrep scan --config semgrep.yml src
```

Hallazgos esperados:

- `grupo3.javascript.sql-concatenado`: consulta SQL construida con entrada HTTP.
- `grupo3.javascript.eval`: ejecución de texto mediante `eval`. Semgrep puede
  mostrar el caso anterior y el nuevo caso agregado para el video.

Semgrep detecta patrones rápidamente, pero este escaneo local no activa
Copilot Autofix.

## 4. Ejecutar CodeQL mediante GitHub Actions

Para que GitHub produzca una alerta nueva y permita probar Autofix, la rama debe
existir en GitHub y analizarse mediante un pull request contra `main`.

Cuando se autorice la publicación:

```powershell
git push -u origin demo-vulnerable-video
```

Después:

1. Crear un pull request de `demo-vulnerable-video` hacia `main`.
2. No fusionar el pull request.
3. Esperar los workflows **CodeQL** y **Semgrep**.
4. Abrir **Security > Code scanning** o la sección de alertas del pull request.

CodeQL debe mostrar el recorrido aproximado:

```text
req.query.category
        ↓
variable category
        ↓
construcción de sql
        ↓
pool.query(sql)
```

## 5. Mostrar Copilot Autofix

En la alerta estándar de SQL injection:

1. Abrir la alerta generada por CodeQL, no la alerta personalizada de Semgrep.
2. Seleccionar la opción de generar o revisar una corrección con Copilot Autofix.
3. Explicar el cambio sugerido:

```javascript
const sql =
  "SELECT id, name, category, price FROM products WHERE category = $1 ORDER BY name";

const result = await pool.query(sql, [category]);
```

Autofix reemplaza la concatenación por `$1` y envía `category` como un parámetro
separado. La propuesta debe revisarse antes de aceptarla.

## 6. Validar la corrección

Después de aplicar la corrección:

```powershell
npm test
npm run test:security
semgrep scan --config semgrep.yml src
```

La prueba de seguridad debe pasar y el hallazgo de SQL concatenado debe
desaparecer. El hallazgo de `eval` puede mantenerse porque es un caso académico
separado.

## 7. Limpiar después del video

1. Cerrar el pull request sin fusionarlo.
2. Eliminar la rama remota de demostración.
3. Conservar `main` como versión corregida.

Desde la copia principal se puede retirar el worktree local con:

```powershell
git -C H:\seguridad\CodeQL_Copilot worktree remove `
  H:\seguridad\CodeQL_Copilot_demo_vulnerable
git -C H:\seguridad\CodeQL_Copilot branch -D demo-vulnerable-video
```

Ejecutar esos comandos solamente cuando la grabación haya terminado y ya no se
necesite la rama local.
