---
name: laburar
description: Lleva una issue asignada de SIAT de punta a punta: grilling, spec, tasks hijas, test en guardian, implementación con loop contra Tomcat local, review y entrega lista para `entregar-mr`.
disable-model-invocation: true
---

# /laburar <n>

`<n>` es la issue padre de `externos/siat/siat-rosario`. Vos (sesión principal) sos el **orquestador**: conversás con el usuario, delegás el test y la implementación a subagentes, y llevás el estado en el **archivo de entrega**. El usuario ya está parado en un worktree de siat (herdr) con la rama de la issue.

## Archivo de entrega: el estado

`/home/epalami0/Documentos/Obsidian/DevObsidian/03-Siat/entregas/<n>-<slug>.md`, armado desde [`entrega.md`](entrega.md). Es la única fuente de verdad del flujo: lo que no está ahí se pierde al cerrar la sesión.

- `etapa:` en el frontmatter dice dónde retomar. Al arrancar, si el archivo existe, leelo entero y seguí desde esa etapa sin rehacer las anteriores.
- Actualizalo al cerrar cada etapa (frontmatter y la sección correspondiente), antes de pasar a la siguiente.
- Etapas, en orden: `grilling` → `spec` → `tasks` → `test` → `implementacion` → `review` → `salida` → `lista`. Sin test (decidido en el grilling), `test` se saltea.

## Escalada

Cualquier escalada de un subagente (cree que el test está mal, llegó al tope de ciclos, falla de build Maven, pide aprobar escritura en BD) **frena el flujo**: mostrale al usuario el reporte y esperá su decisión (corregir spec o test y relanzar esa etapa, dar más ciclos, abortar). La spec y el test los cambia solo el usuario o el subagente que corresponda con su OK.

## Etapas

### 0. Arranque

1. Verificá el worktree: `git rev-parse --show-toplevel` es un checkout de siat y la rama no es `develop` ni `master`. Si no, frená y decíselo.
2. Leé la issue (`glab issue view <n> --comments`) y su nota del vault (`grep -rl "^issue: <n>" /home/epalami0/Documentos/Obsidian/DevObsidian/03-Siat/issues/`), respetando sus secciones como dice `CLAUDE.local.md` del clone principal (`Decidido` no se repregunta, `?` se verifica).
3. Creá o retomá el archivo de entrega.

### 1. Grilling

Invocá los skills `grilling` y `domain-modeling` sobre la issue. Además de lo funcional, el árbol tiene que cerrar la rama **Verificación**: test nuevo (UI o API, categoría guardian), test existente a reusar (ID), o sin test y por qué; y si el test necesita sembrar datos (`@bd-escritura`).

Completo cuando la frontera está vacía y el usuario confirmó el entendimiento compartido. Volcá las decisiones en `## Decisiones`.

### 2. Spec

Leé `/home/epalami0/.claude/skills/to-spec/SKILL.md` y escribí la spec con su template en `## Spec` (sin publicarla: va a las tasks). Incluí la sección `## Verificación` con lo decidido.

### 3. Tasks hijas

Excepción a `docs/agents/issue-tracker.md` (que dice creación manual): este flujo crea las tasks hijas él mismo, **con aprobación previa del usuario**.

1. Prepará dos tasks:
   - **Desarrollo**: título de acción, description = spec completa.
   - **Testing** (solo si hay test): description = `Verificación` + criterios de aceptación, nada de la implementación.
2. Labels y milestone: los de la issue padre (`glab issue view <n> -F json`).
3. Mostrá title, description y labels de las dos y esperá el OK.
4. Creá cada una escribiendo la description en el scratchpad y:
   `glab work-items create -R externos/siat/siat-rosario --type task --parent externos/siat/siat-rosario#<n> --title "<t>" --description-file <archivo> -F json`
   Después aplicá labels y milestone con `glab issue update <iid> --label ... --milestone ...` (las tasks aceptan los comandos de issue; si no, usá `glab api`).
5. Guardá los IIDs en `task_dev` / `task_test`.

### 4. Test en guardian

1. Creá el worktree de guardian:
   ```
   G=/home/epalami0/git/proyecto-guardian/guardian-siat
   git -C $G fetch origin master
   git -C $G worktree add /home/epalami0/.herdr/worktrees/guardian-siat/feat-siat-rosario-<n>-<slug> -b "feat/siat-rosario#<n>-<slug>" origin/master
   ln -s $G/.env <worktree>/.env && (cd <worktree> && npm ci --prefer-offline --no-audit --no-fund)
   ```
2. Lanzá el subagente `guardian-test-writer` pasándole: IID de `task_test`, ruta del worktree, categoría, y si hay `@bd-escritura` autorizado o no.
3. Si devuelve una propuesta de Seed: mostrásela al usuario, y con su OK continuá al mismo subagente (SendMessage) para que la escriba.
4. Completo cuando el subagente reporta el test **rojo contra d-siat por el motivo esperado**. Guardá en la entrega: archivo de spec, IDs, comando, salida roja y motivo.

### 5. Implementación

1. Anotá el estado del worktree de guardian: `git -C <wt-guardian> status --porcelain && git -C <wt-guardian> rev-parse HEAD`.
2. Lanzá el subagente `siat-implementador` pasándole: IID de `task_dev`, ruta del worktree siat, ruta del worktree guardian, el comando de test del paso anterior y la categoría (para los `@smoke`). Sin test: solo la compuerta de compilación y los `@smoke` de la categoría.
3. Al volver, verificá que el worktree de guardian quedó idéntico al paso 1. Si cambió, es una escalada.
4. Completo cuando reporta `CICLO: fallo=ok` con Maven y `ant compile` verde. Guardá el reporte de ciclos.

### 6. Review

Invocá `code-review` con punto fijo `origin/develop` (merge-base) y la task de desarrollo como spec.

- `important`: continuá al implementador (SendMessage) para que los corrija y corra otro ciclo completo. Repetí el review hasta que no queden `important`.
- `nit`: listalos en `## Nits` para que decida el usuario. No los corrijas.

### 7. Salida

1. Escribí en la entrega, siguiendo el formato del template (lo parsea `entregar-mr`):
   - Mensaje de commit siat: `feat(#<task_dev>): <descripción>` (o `fix`, `refactor`… según corresponda).
   - Mensaje de commit guardian: `test(siat-rosario#<task_test>): <descripción>`.
   - Body del MR de siat con el skill `mr-summary`, terminando en `Related to #<n>` y `Closes #<task_dev>`, y la línea `MR guardian: {{MR_GUARDIAN}}`.
   - Body del MR de guardian con el template de `<wt-guardian>/.agents/skills/pr/SKILL.md`, terminando en `Related to externos/siat/siat-rosario#<n>`, `Closes externos/siat/siat-rosario#<task_test>`, la línea `MR siat: {{MR_SIAT}}` y: **Mergear después de que el MR de siat esté desplegado en d-siat.**
   - Sin firmas ni coautoría en ningún lado.
2. En la nota de la issue del vault, **agregá** (sin reescribir lo existente) en `## Salida` el link a la entrega y las tasks, y en `## Escenario E2E` el test y su ID.
3. `siat stop agente`.
4. `etapa: lista`. Decile al usuario que revise los dos working trees y la entrega, y que corra `! entregar-mr <n>`.
