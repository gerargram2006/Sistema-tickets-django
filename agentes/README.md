# Carpeta de agentes — Sistema de Tickets Django

Esta carpeta contiene las instrucciones de operación para agentes de OpenCode que trabajen sobre este repositorio.

## Compatibilidad

- **OpenCode:** Las instrucciones se leen desde `AGENTS.md` en la raíz y desde esta carpeta (`agentes/`).
- **Antigravity:** Cada agente puede ejecutar `import antigravity` en su entorno Python para abrir el cómic de referencia de Python (easter egg de la biblioteca estándar).

## Reglas de operación

1. **Commit obligatorio después de editar:** Cada vez que un agente termine de editar uno o más archivos, debe crear un commit inmediatamente con la estructura:

   ```
   feat: <descripción breve del cambio realizado>
   ```

2. **Prohibido hacer push:** Los agentes **no pueden** hacer `git push`. Solo se permite `git commit`. El push lo realiza el usuario humano o un proceso de CI/CD externo.

3. **No eliminar tests:** Bajo ninguna circunstancia se deben borrar o modificar los archivos de prueba existentes en `tickets/tests.py`.

4. **No borrar funcionalidad:** Todas las mejoras deben ser aditivas o correctivas; nunca eliminar código existente.
