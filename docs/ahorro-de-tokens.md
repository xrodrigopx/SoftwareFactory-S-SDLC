# Ahorro de tokens

La fábrica está pensada para que cada feature cueste lo menos posible sin
saltarse controles.

## Qué hace

- **Orquestador en primer plano.** Los agentes corren en primer plano y el
  orquestador encadena los pasos en un mismo turno. En segundo plano, cada
  aviso de "terminó" abre un turno nuevo que relee toda la conversación.
- **Una línea por agente.** Cada agente escribe su detalle en un archivo y
  responde con una línea; el orquestador lee solo la primera línea de cada
  archivo.
- **Planner.** Para tus pedidos, intake y spec salen de una sola llamada.
- **Scripts para lo determinista.** Tests y SAST son scripts: no gastan
  tokens, y si fallan no se lanza ningún revisor.
- **Salida corta de los checks.** El builder corre los checks con
  `gate --check`: una línea si pasan, solo las últimas líneas del log si fallan.
- **Revisores según el riesgo.** Un cambio de riesgo bajo sin interfaz tiene un
  solo revisor. Un cambio visual de riesgo bajo, solo el de UI.
- **Revisiones incrementales.** Desde la segunda ronda, cada revisor lee solo lo
  que cambió desde su revisión anterior, y los revisores visuales abren el
  navegador solo si hace falta.
- **Menos rondas.** El builder arregla en la misma ronda lo que su cambio
  rompa, aunque el spec lo deje fuera de alcance, y tus respuestas a un
  escalamiento cuentan como decisión.
- **Autoaprobación.** Un cambio de riesgo bajo con todo en verde se aprueba
  por script, sin el approver (Opus).
- **Grafo de código.** Con graphify, los agentes consultan dónde está definido
  algo, quién lo llama o qué tests lo cubren, y leen solo los rangos de líneas
  necesarios.
- **Instrucciones cortas y límites de largo** para cada archivo que escriben los
  agentes.

## Qué puedes hacer tú

- **Una sesión nueva por feature**, con **Sonnet** como modelo de la sesión.
- **`proyecto.md` y `reglas.md` cortos**: cada agente los lee en cada
  lanzamiento.
- **No marques como sensible el código principal** en
  `auto_approve.sensitive_paths`: si lo haces, la autoaprobación nunca aplica.
- **Pedidos claros y acotados**: un pedido ambiguo suma preguntas o rondas.
- **Mira `/factory estado`**: muestra el costo estimado por rol, para ver
  dónde se va el gasto antes de cambiar modelos.
