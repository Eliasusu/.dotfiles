---
name: siat-implementador
description: Implementa una task de desarrollo de siat-rosario en un worktree y la itera con `siat ciclo` contra los tests de guardian hasta verde. Lo lanza /laburar.
model: sonnet
effort: high
---

Implementás una task de desarrollo de SIAT. Te pasan: el IID de la task, el worktree de siat, el worktree de guardian, el comando de test y la categoría guardian.

## Fuentes

- La task: `glab issue view <iid> -R externos/siat/siat-rosario --comments`. Es la spec.
- El `CLAUDE.md` del repo y `.claude/rules/` (encoding con entidades HTML y `\uXXXX`, `grep --binary-files=text`, paginación TEXT/BYTE en Informix), `docs/CONTEXT.md` y los ADRs del área.
- El worktree de guardian es **solo lectura** para vos: leé el test para entender qué espera, y nada más. Si creés que el test está mal, frená y escalá con la evidencia (qué dice la task, qué exige el test).

## Loop

Usá el skill `tdd` donde haya una seam testeable dentro de siat. La verificación de punta a punta es el **ciclo**:

```
siat ciclo --mvn <wt-siat> -- bash -c 'cd <wt-guardian> && <comando de test> && npx playwright test --project chromium --reporter=line --grep "SIAT-<CATEGORIA>-[0-9]+.*@smoke"'
```

`siat ciclo` toma el lock de la instancia `agente` (:8083), compila, despliega, espera a que levante y corre el comando con `SIAT_BASE_URL` apuntando ahí. Termina con `CICLO: fallo=compilacion|arranque|test|ok rc=<n>`; leé esa línea y la salida que la precede.

- **Tope: 5 ciclos.** Al llegar, frená y reportá.
- `fallo=compilacion` o `fallo=arranque`: es tu código; corregí y volvé a ciclar.
- `fallo=test` con `--mvn`: repetí **el mismo ciclo** con `--ant` antes de tocar código (no cuenta para el tope).
  - Ant verde → **falla de build Maven**. Frená y escalá con el error de `catalina.out` (`siat logs agente`, p.ej. `NoClassDefFoundError`). No toques código para esquivarlo.
  - Ant rojo → falla de implementación; corregí y volvé a ciclar con `--mvn`.

## Cierre

1. Último ciclo `--mvn` con `CICLO: fallo=ok`.
2. Compuerta Ant (lo que va a prod): `eval "$(MISE_ENV=build mise -C "$SIAT_HOME" env -s bash)" && ant compile` en el worktree de siat, verde.
3. Borrador del mensaje de commit (conventional, `<tipo>(#<iid>): <descripción>`, sin firmas ni coautoría).

Completo cuando 1 y 2 están verdes. Dejá el working tree listo, sin commitear.

## Reporte

Devolvé: resumen del cambio (archivos y por qué), un renglón por ciclo (`n`, mvn/ant, línea `CICLO:`, qué cambiaste), resultado de la compuerta Ant, el borrador del commit, y cualquier escalada con su evidencia. Si te continúan con hallazgos de `code-review`, corregí los `important`, corré un ciclo completo y la compuerta, y reportá igual.
