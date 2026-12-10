---
name: laburar
description: Lleva una issue asignada de SIAT de punta a punta: grilling, spec, tasks hijas, test en guardian, implementación con loop contra Tomcat local, review, commits y MRs hacia develop (siat) y master (guardian), y frena a la espera de tu review.
disable-model-invocation: true
---

# /laburar <n>

`<n>` es la issue padre de `externos/siat/siat-rosario`. Vos (sesión principal) sos el **orquestador**: conversás con el usuario, delegás el test y la implementación a subagentes, entregás (commits y MRs) vos mismo, y llevás el estado en el **archivo de entrega**. El usuario ya está parado en un worktree de siat (herdr) con la rama de la issue.

## Archivo de entrega: el estado

`/home/epalami0/Documentos/Obsidian/DevObsidian/03-Siat/entregas/<n>-<slug>.md`, armado desde [`entrega.md`](entrega.md). Es la única fuente de verdad del flujo: lo que no está ahí se pierde al cerrar la sesión.

- `etapa:` en el frontmatter dice dónde retomar. Al arrancar, si el archivo existe, leelo entero y seguí desde esa etapa sin rehacer las anteriores.
- Actualizalo al cerrar cada etapa (frontmatter y la sección correspondiente), antes de pasar a la siguiente.
- Etapas, en orden: `grilling` → `spec` → `tasks` → `test` → `implementacion` → `review` → `entrega` → `entregada`. Sin test (decidido en el grilling), `test` se saltea.

## Escalada

Cualquier escalada de un subagente (cree que el test está mal, llegó al tope de ciclos, falla de build Maven, pide aprobar escritura en BD) **frena el flujo**: mostrale al usuario el reporte y esperá su decisión (corregir spec o test y relanzar esa etapa, dar más ciclos, abortar). La spec y el test los cambia solo el usuario o el subagente que corresponda con su OK.

## Etapas

### 0. Arranque

1. Verificá el worktree: `git rev-parse --show-toplevel` es un checkout de siat y la rama no es `develop` ni `master`. Si no, frená y decíselo.
2. Leé la issue (`glab issue view <n> --comments`) y su nota del vault (`grep -rl "^issue: <n>" /home/epalami0/Documentos/Obsidian/DevObsidian/03-Siat/issues/`), respetando sus secciones como dice `CLAUDE.local.md` del clone principal (`Decidido` no se repregunta, `?` se verifica).
3. Creá o retomá el archivo de entrega.

### 1. Grilling

Invocá los skills `grilling` y `domain-modeling` sobre la issue. Además de lo funcional, el árbol tiene que cerrar la rama **Verificación**: test nuevo (UI o API, categoría guardian), test existente a reusar (ID), o sin test y por qué; y si el test necesita sembrar datos (`@bd-escritura`).

**Evidencia obligatoria.** El usuario revisa a mano esta etapa, así que nada se afirma sin mostrar de dónde sale. Antes de cada ronda, explorá el código (subagente `Explore` o lectura directa) y en cada pregunta, recomendación o explicación incluí:

- **Referencias**: `ruta:línea` de lo que sustenta la afirmación: el bloque que valida la regla de negocio, el `if`/query/constante que la decide, el test o la nota del vault que la menciona. Citá el fragmento corto cuando la línea sola no alcance.
- **Camino del código**: el recorrido del flujo, de punta a punta, con una referencia por salto. Por ejemplo `PagoAction.pagar` (`ruta:l`) → `PagoService` → `PagoManager.validar` (`ruta:l`) → DAO/tabla. Marcá dónde se bifurca y qué pasa en cada rama.
- **Patrón y fundamento**: qué convención, ADR, `.claude/rules/` o precedente del repo seguís para la recomendación (con referencia a un caso existente que lo haga igual), y qué alternativa descartaste y por qué.
- **Certeza**: cada hecho va marcado como `verificado` (lo leí en el código, con referencia) o `inferido` (lo deduzco; decí de qué). Si no encontraste algo, escribí "no lo encontré" y dónde buscaste. Nunca rellenes con suposiciones.

Reglas de la búsqueda: `grep --binary-files=text` siempre (hay `.java` en ISO-8859-1 y el grep plano los saltea en silencio); una conclusión del tipo "no hay otros callers" o "es la única validación" solo vale con esa búsqueda hecha y citada.

Si una recomendación no tiene referencia que la respalde, no la ofrezcas como hecho: preguntala como decisión y decí qué te falta verificar.

Completo cuando la frontera está vacía y el usuario confirmó el entendimiento compartido. Volcá las decisiones en `## Decisiones`, cada una con sus referencias y su camino de código, para que la spec y el review las puedan chequear sin repetir la exploración.

### 2. Spec

Leé `/home/epalami0/.claude/skills/to-spec/SKILL.md` y escribí la spec con su template en `## Spec` (sin publicarla: va a las tasks). Incluí la sección `## Verificación` con lo decidido. Conservá en la spec las referencias `ruta:línea` de `## Decisiones` donde la regla o el flujo las necesiten, para que el implementador y el review no tengan que redescubrirlas.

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

### 7. Entrega

El orquestador commitea, pushea y abre los MRs él mismo. Los merges los hace siempre el usuario.

1. Escribí en la entrega (queda como registro; ya no lo parsea ningún script):
   - Mensaje de commit siat: `feat(#<task_dev>): <descripción>` (o `fix`, `refactor`… según corresponda).
   - Mensaje de commit guardian: `test(siat-rosario#<task_test>): <descripción>`.
   - Body del MR de siat con el skill `mr-summary`, terminando en `Related to #<n>` y `Closes #<task_dev>`, y la línea `MR guardian: {{MR_GUARDIAN}}`.
   - Body del MR de guardian con el template de `<wt-guardian>/.agents/skills/pr/SKILL.md`, terminando en `Related to externos/siat/siat-rosario#<n>`, `Closes externos/siat/siat-rosario#<task_test>`, la línea `MR siat: {{MR_SIAT}}` y: **Mergear después de que el MR de siat esté desplegado en d-siat.**
   - Sin firmas ni coautoría en ningún lado.
2. Precondiciones, en cada worktree (siat y guardian; guardian solo si hay test): la rama no es `develop`, `master` ni `release/*` y `git status` muestra solo los cambios esperados. Si no, frená y escalá.
3. Escribí cada mensaje y cada body **completos** en archivos del scratchpad. No los parsees ni los recortes por headings: los bodies llevan `##` adentro.
4. **Siat**: commits (uno por defecto; varios solo si hay cambios que se explican por separado) con `git commit -F <archivo>`, y `git push -u origin <rama>`. Si falla el hook de encoding, corregí y hacé un commit nuevo: nunca `--amend`. Después `glab mr create --source-branch <rama> --target-branch develop --title "<primera línea del commit>" --description "$(cat <body>)" --yes`.
5. **Verificá la description**: `glab mr view <iid> -F json` y compará que `description` no esté vacía ni truncada respecto del body. Si lo está, corregila con `glab api -X PUT "projects/:fullpath/merge_requests/<iid>" -F description=@<body>` y verificá de nuevo. Si tampoco anda, escalá: no sigas con la description vacía.
6. **Guardian** (si hay test): mismo procedimiento, con `{{MR_SIAT}}` ya reemplazado por la URL del MR de siat, `--target-branch master` y la misma verificación de description. Después reemplazá `{{MR_GUARDIAN}}` en el body de siat y actualizá la description del MR de siat (mismo método que el punto 5, verificando). Sin test, borrá la línea `MR guardian`.
7. Guardá `mr_siat` y `mr_guardian` en el frontmatter.
8. En la nota de la issue del vault, **agregá** (sin reescribir lo existente) en `## Salida` el link a la entrega, las tasks y los MRs, y en `## Escenario E2E` el test y su ID.
9. `siat stop agente`.
10. `etapa: entregada`. Frená y decile al usuario que revise los dos MRs. No mergees, no apruebes y no commitees nada más salvo que te lo pida.
