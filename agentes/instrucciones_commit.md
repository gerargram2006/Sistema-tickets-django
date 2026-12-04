# Instrucción de commit para agentes

## Estructura obligatoria

Después de terminar cualquier edición, el agente debe ejecutar:

```bash
git add -A
git commit -m "feat: <descripción del cambio>"
```

Ejemplos válidos:

- `feat: corregir error de pos en detalle_ticket`
- `feat: agregar validacion de n en API urgentes`
- `feat: mejorar seguridad de configuracion`

## Prohibición de push

Los agentes **no deben ejecutar** `git push`. Solo `git commit`. El push es responsabilidad del usuario o del pipeline de CI/CD.

## Cuando no hacer commit

- Si no hubo cambios en archivos rastreados.
- Si el usuario pide explícitamente no commitear.
