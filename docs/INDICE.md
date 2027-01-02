# Índice del código por funcionalidad

**Generado. No se edita a mano:** `python backend/scripts/indice.py`.

Para qué sirve: para cambiar una pantalla hay que saber primero qué
ficheros la forman, y averiguarlo leyendo el repo cuesta más que el
cambio. Aquí está la cadena entera de cada ruta, sacada de las
importaciones y de los decoradores, no de lo que alguien recuerde.

Cómo se usa: busca tu ruta en la tabla, abre su apartado, y abre sólo
los ficheros que lista. Lo que no esté ahí no hace falta leerlo.

Aviso sobre los documentos vecinos: `05-frontend.md` y
`01-arquitectura.md` describen un Next.js con Celery que nunca se
construyó, y `68-catalogo-vistas.md` y `200-vistas-y-tabs.md` son
planes, no código. Para orientarse, este fichero; ésos, para historia.

## Cómo se calcula

Por **símbolo**, no por fichero, que es lo que lo hace útil:
`useTeam.ts` tiene 60 hooks y `services/api.ts` 66 miembros, así que
contar por fichero ataría cada pantalla a media aplicación. Se mira el
cuerpo del hook que se importó y el cuerpo de la función que atiende
la ruta, y se sigue desde ahí.

Lo que alcanzan 30 de las 34 rutas o más se considera
fontanería compartida y se aparta en «Transversal», al final: si no se
apartara, cada fila traería sesenta ficheros y no serviría de nada.

## Las funcionalidades

`Leer` es el total de líneas de TODO lo que hay que abrir para tocar esa
pantalla: la página, sus componentes, su cliente, su endpoint, su
aplicación y sus motores. Es la cuenta que conviene ver bajar.

| Ruta | Página | Líneas | Leer | Endpoints | Dominio | Tests |
| --- | --- | --: | --: | --- | --: | --: |
| `/connected` | [ConnectedPage.tsx](../frontend/src/pages/ConnectedPage.tsx) | 59 | - | - | 0 | 0 |
| `/welcome` | [WelcomePage.tsx](../frontend/src/pages/WelcomePage.tsx) | 268 | 2043 | auth_chpp | 0 | 0 |
| `/guia` | [GuiaPage.tsx](../frontend/src/pages/GuiaPage.tsx) | 52 | - | - | 0 | 0 |
| `/privacidad` | [PrivacidadPage.tsx](../frontend/src/pages/PrivacidadPage.tsx) | 202 | - | - | 0 | 0 |
| `/cookies` | [PrivacidadPage.tsx](../frontend/src/pages/PrivacidadPage.tsx) | 202 | - | - | 0 | 0 |
| `/apoyar` | [ApoyarPage.tsx](../frontend/src/pages/ApoyarPage.tsx) | 159 | 10988 | dashboard | 10 | 48 |
| `/setup` | [SetupPage.tsx](../frontend/src/pages/SetupPage.tsx) | 414 | 11578 | auth_chpp, dashboard | 10 | 48 |
| `/dashboard` | [DashboardNuevo.tsx](../frontend/src/pages/DashboardNuevo.tsx) | 925 | 45640 | alertas, alineacion, cup, economy, league, matches, cambios, dashboard, partidos | 38 | 136 |
| `/club` | [ClubPage.tsx](../frontend/src/pages/ClubPage.tsx) | 601 | 6696 | club | 5 | 12 |
| `/team` | [TeamPage.tsx](../frontend/src/pages/TeamPage.tsx) | 713 | 16732 | clases, plantilla | 17 | 57 |
| `/team/classes` | [ClasificacionPage.tsx](../frontend/src/pages/ClasificacionPage.tsx) | 30 | 16136 | clases | 17 | 57 |
| `/team/salary` | [RepartoPorGrupoPage.tsx](../frontend/src/pages/RepartoPorGrupoPage.tsx) | 23 | 14431 | clases | 17 | 57 |
| `/team/evolution` | [TeamOverviewPage.tsx](../frontend/src/pages/TeamOverviewPage.tsx) | 570 | 17921 | clases, resumen | 17 | 57 |
| `/team/map` | [MapaDeLaPlantillaPage.tsx](../frontend/src/pages/MapaDeLaPlantillaPage.tsx) | 433 | 11447 | precio_comparable, plantilla | 6 | 33 |
| `/team/injuries` | [LesionesPage.tsx](../frontend/src/pages/LesionesPage.tsx) | 153 | 2160 | lesiones | 1 | 3 |
| `/skills` | [PositionsPage.tsx](../frontend/src/pages/PositionsPage.tsx) | 352 | 6011 | plantilla | 4 | 24 |
| `/skills/depth` | [SkillsPage.tsx](../frontend/src/pages/SkillsPage.tsx) | 757 | 6493 | skills | 6 | 20 |
| `/skills/bottleneck` | [CuelloDeBotellaPage.tsx](../frontend/src/pages/CuelloDeBotellaPage.tsx) | 16 | 5301 | skills | 6 | 20 |
| `/skills/best` | [MejorPosicionPage.tsx](../frontend/src/pages/MejorPosicionPage.tsx) | 53 | 6566 | resumen | 5 | 27 |
| `/players/:htPlayerId` | [PlayerPage.tsx](../frontend/src/pages/PlayerPage.tsx) | 1585 | 23511 | clases, jugadores, player_balance, precio_comparable | 20 | 66 |
| `/lineup` | [LineupPage.tsx](../frontend/src/pages/LineupPage.tsx) | 978 | 13463 | alineacion, lesiones, plantilla | 12 | 43 |
| `/lineup/match` | [PrepararPartidoPage.tsx](../frontend/src/pages/PrepararPartidoPage.tsx) | 922 | 19544 | alineacion, rivals | 19 | 85 |
| `/training` | [TrainingPage.tsx](../frontend/src/pages/TrainingPage.tsx) | 1884 | 16533 | entrenamiento, jugadores, modelos, club | 12 | 51 |
| `/transfers/balance` | [PlayerBalancePage.tsx](../frontend/src/pages/PlayerBalancePage.tsx) | 4212 | 25680 | clases, economy, player_balance, precio_comparable, jugadores, plantilla | 19 | 67 |
| `/libro` | [LibroDeVisitasPage.tsx](../frontend/src/pages/LibroDeVisitasPage.tsx) | 137 | 1300 | libro | 0 | 1 |
| `/academy` | [AcademyPage.tsx](../frontend/src/pages/AcademyPage.tsx) | 4136 | 17298 | academy | 13 | 35 |
| `/matches` | [MatchesPage.tsx](../frontend/src/pages/MatchesPage.tsx) | 756 | 9411 | matches, partidos | 5 | 26 |
| `/league` | [LeaguePage.tsx](../frontend/src/pages/LeaguePage.tsx) | 1769 | 19691 | league | 13 | 81 |
| `/cup` | [CupPage.tsx](../frontend/src/pages/CupPage.tsx) | 1236 | 19511 | cup | 21 | 92 |
| `/rivals` | [RivalPickerPage.tsx](../frontend/src/pages/RivalPickerPage.tsx) | 351 | 21575 | cup, league | 23 | 96 |
| `/rivals/:rivalHtTeamId` | [RivalPage.tsx](../frontend/src/pages/RivalPage.tsx) | 1689 | 28215 | rivals, dashboard | 22 | 97 |
| `/economy` | [EconomyPage.tsx](../frontend/src/pages/EconomyPage.tsx) | 1289 | 16730 | economy, precio_comparable | 11 | 46 |
| `/arena` | [ArenaPage.tsx](../frontend/src/pages/ArenaPage.tsx) | 513 | 3955 | arena | 3 | 12 |
| `/insights` | [InsightsPage.tsx](../frontend/src/pages/InsightsPage.tsx) | 200 | 32685 | alertas | 30 | 115 |
| `/sync` | [SyncPage.tsx](../frontend/src/pages/SyncPage.tsx) | 199 | 20471 | cambios, dashboard | 18 | 72 |
| `/news` | [SyncChangesPage.tsx](../frontend/src/pages/SyncChangesPage.tsx) | 889 | 24026 | clases, player_balance, cambios, partidos, plantilla | 21 | 74 |
| `/transparency` | [TransparencyPage.tsx](../frontend/src/pages/TransparencyPage.tsx) | 948 | 19626 | entrenamiento, modelos, modelos | 15 | 44 |
| `/wiki` | [WikiPage.tsx](../frontend/src/pages/WikiPage.tsx) | 182 | - | - | 0 | 0 |
| `/uso` | [UsagePage.tsx](../frontend/src/pages/UsagePage.tsx) | 1633 | 4967 | uso | 1 | 6 |
| `/autor` | [AutorPage.tsx](../frontend/src/pages/AutorPage.tsx) | 331 | - | - | 0 | 0 |
| `/*` | [frontend/src/components/Consentimiento.tsx](../frontend/src/components/Consentimiento.tsx) | 77 | - | - | 0 | 0 |

## Ruta por ruta

### `/connected`

- **Página:** [frontend/src/pages/ConnectedPage.tsx](../frontend/src/pages/ConnectedPage.tsx) (59 líneas)
- **Componentes y hooks suyos (2):**
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
- Sin datos del servidor: esta pantalla no pide nada al backend.

### `/welcome`

- **Página:** [frontend/src/pages/WelcomePage.tsx](../frontend/src/pages/WelcomePage.tsx) (268 líneas)
- **Componentes y hooks suyos (12):**
  - [frontend/src/components/Anuncio.tsx](../frontend/src/components/Anuncio.tsx)
  - [frontend/src/components/Consentimiento.tsx](../frontend/src/components/Consentimiento.tsx)
  - [frontend/src/components/ImagenOpcional.tsx](../frontend/src/components/ImagenOpcional.tsx)
  - [frontend/src/components/SelectorDeIdioma.tsx](../frontend/src/components/SelectorDeIdioma.tsx)
  - [frontend/src/config/anuncios.ts](../frontend/src/config/anuncios.ts)
  - [frontend/src/config/apoyo.ts](../frontend/src/config/apoyo.ts)
  - [frontend/src/config/consentimiento.ts](../frontend/src/config/consentimiento.ts)
  - [frontend/src/hooks/useTeam/auth.ts](../frontend/src/hooks/useTeam/auth.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
- **Pide a `api.`:** `connectChpp`, `sessionProfile`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/auth.ts](../frontend/src/services/api/auth.ts)
- **Rutas HTTP:** `/auth/chpp/connect`, `/auth/chpp/session`
- **Endpoints:** [backend/app/api/v1/endpoints/auth_chpp.py](../backend/app/api/v1/endpoints/auth_chpp.py)
- **Infraestructura:** `app.infrastructure.chpp.client` (8 rutas)

### `/guia`

- **Página:** [frontend/src/pages/GuiaPage.tsx](../frontend/src/pages/GuiaPage.tsx) (52 líneas)
- **Componentes y hooks suyos (9):**
  - [frontend/src/components/Anuncio.tsx](../frontend/src/components/Anuncio.tsx)
  - [frontend/src/components/Consentimiento.tsx](../frontend/src/components/Consentimiento.tsx)
  - [frontend/src/config/anuncios.ts](../frontend/src/config/anuncios.ts)
  - [frontend/src/config/consentimiento.ts](../frontend/src/config/consentimiento.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/layouts/modulos.ts](../frontend/src/layouts/modulos.ts)
  - [frontend/src/pages/WikiPage.tsx](../frontend/src/pages/WikiPage.tsx)
  - [frontend/src/pages/wiki/contenido.ts](../frontend/src/pages/wiki/contenido.ts)
- Sin datos del servidor: esta pantalla no pide nada al backend.

### `/privacidad`

- **Página:** [frontend/src/pages/PrivacidadPage.tsx](../frontend/src/pages/PrivacidadPage.tsx) (202 líneas)
- **Componentes y hooks suyos (7):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/Consentimiento.tsx](../frontend/src/components/Consentimiento.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/config/anuncios.ts](../frontend/src/config/anuncios.ts)
  - [frontend/src/config/consentimiento.ts](../frontend/src/config/consentimiento.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
- Sin datos del servidor: esta pantalla no pide nada al backend.

### `/cookies`

- **Página:** [frontend/src/pages/PrivacidadPage.tsx](../frontend/src/pages/PrivacidadPage.tsx) (202 líneas)
- **Componentes y hooks suyos (7):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/Consentimiento.tsx](../frontend/src/components/Consentimiento.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/config/anuncios.ts](../frontend/src/config/anuncios.ts)
  - [frontend/src/config/consentimiento.ts](../frontend/src/config/consentimiento.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
- Sin datos del servidor: esta pantalla no pide nada al backend.

### `/apoyar`

- **Página:** [frontend/src/pages/ApoyarPage.tsx](../frontend/src/pages/ApoyarPage.tsx) (159 líneas)
- **Componentes y hooks suyos (9):**
  - [frontend/src/components/ApoyarProyecto.tsx](../frontend/src/components/ApoyarProyecto.tsx)
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/config/apoyo.ts](../frontend/src/config/apoyo.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
- **Pide a `api.`:** `dashboard`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/dashboard.ts](../frontend/src/services/api/dashboard.ts)
- **Rutas HTTP:** `/teams/:x/dashboard`
- **Endpoints:** [backend/app/api/v1/endpoints/teams/dashboard.py](../backend/app/api/v1/endpoints/teams/dashboard.py)
- **Aplicación:** `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.dashboard` (5 rutas), `app.application.queries.economy` (8 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.post_match_training` (7 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.training_context` (9 rutas), `app.application.queries.training_squad` (6 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.loyalty_engine` (8 rutas), `app.domain.engines.minutos_del_partido` (7 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.engines.training_engine` (9 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.stamina_reference` (9 rutas)
- **Tests (48):** `tests/test_aprovechamiento.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_cache_por_sync.py`, `tests/test_changes_history.py`, `tests/test_closing_the_formula.py`, `tests/test_dashboard_query.py`, `tests/test_economy_engine.py`, `tests/test_economy_query.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_loyalty_engine.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_minutos_del_partido.py`, `tests/test_parte_del_partido.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_player_detail_endpoint.py`, `tests/test_player_history.py`, `tests/test_position_engine.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rotar_alineaciones.py`, `tests/test_squad_last_match_recency.py`, `tests/test_stamina_reference.py`, `tests/test_stats.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_training_engine.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/setup`

- **Página:** [frontend/src/pages/SetupPage.tsx](../frontend/src/pages/SetupPage.tsx) (414 líneas)
- **Componentes y hooks suyos (10):**
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/SyncProgressPanel.tsx](../frontend/src/components/SyncProgressPanel.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useSincronizacion.ts](../frontend/src/hooks/useSincronizacion.ts)
  - [frontend/src/hooks/useTeam/auth.ts](../frontend/src/hooks/useTeam/auth.ts)
  - [frontend/src/hooks/useTeam/dashboard.ts](../frontend/src/hooks/useTeam/dashboard.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/utils/jugadoresQueCambiaron.ts](../frontend/src/utils/jugadoresQueCambiaron.ts)
- **Pide a `api.`:** `dashboard`, `sessionProfile`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/auth.ts](../frontend/src/services/api/auth.ts), [frontend/src/services/api/dashboard.ts](../frontend/src/services/api/dashboard.ts)
- **Rutas HTTP:** `/auth/chpp/session`, `/teams/:x/dashboard`
- **Endpoints:** [backend/app/api/v1/endpoints/auth_chpp.py](../backend/app/api/v1/endpoints/auth_chpp.py), [backend/app/api/v1/endpoints/teams/dashboard.py](../backend/app/api/v1/endpoints/teams/dashboard.py)
- **Aplicación:** `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.dashboard` (5 rutas), `app.application.queries.economy` (8 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.post_match_training` (7 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.training_context` (9 rutas), `app.application.queries.training_squad` (6 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.loyalty_engine` (8 rutas), `app.domain.engines.minutos_del_partido` (7 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.engines.training_engine` (9 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.stamina_reference` (9 rutas)
- **Tests (48):** `tests/test_aprovechamiento.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_cache_por_sync.py`, `tests/test_changes_history.py`, `tests/test_closing_the_formula.py`, `tests/test_dashboard_query.py`, `tests/test_economy_engine.py`, `tests/test_economy_query.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_loyalty_engine.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_minutos_del_partido.py`, `tests/test_parte_del_partido.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_player_detail_endpoint.py`, `tests/test_player_history.py`, `tests/test_position_engine.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rotar_alineaciones.py`, `tests/test_squad_last_match_recency.py`, `tests/test_stamina_reference.py`, `tests/test_stats.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_training_engine.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/dashboard`

- **Página:** [frontend/src/pages/DashboardNuevo.tsx](../frontend/src/pages/DashboardNuevo.tsx) (925 líneas)
- **Componentes y hooks suyos (27):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/BarraDePrediccion.tsx](../frontend/src/components/BarraDePrediccion.tsx)
  - [frontend/src/components/FlorDeFuerza.tsx](../frontend/src/components/FlorDeFuerza.tsx)
  - [frontend/src/components/Insights.tsx](../frontend/src/components/Insights.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PiezasDelDashboard.tsx](../frontend/src/components/PiezasDelDashboard.tsx)
  - [frontend/src/components/PitchField.tsx](../frontend/src/components/PitchField.tsx)
  - [frontend/src/components/PrecioDeEquilibrio.tsx](../frontend/src/components/PrecioDeEquilibrio.tsx)
  - [frontend/src/components/SplitSelector.tsx](../frontend/src/components/SplitSelector.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFocoDeLista.ts](../frontend/src/hooks/useFocoDeLista.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/alertas.ts](../frontend/src/hooks/useTeam/alertas.ts)
  - [frontend/src/hooks/useTeam/alineacion.ts](../frontend/src/hooks/useTeam/alineacion.ts)
  - [frontend/src/hooks/useTeam/copa.ts](../frontend/src/hooks/useTeam/copa.ts)
  - [frontend/src/hooks/useTeam/dashboard.ts](../frontend/src/hooks/useTeam/dashboard.ts)
  - [frontend/src/hooks/useTeam/economia.ts](../frontend/src/hooks/useTeam/economia.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/liga.ts](../frontend/src/hooks/useTeam/liga.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/partidos.ts](../frontend/src/hooks/useTeam/partidos.ts)
  - [frontend/src/hooks/useTeam/sincronizacion.ts](../frontend/src/hooks/useTeam/sincronizacion.ts)
  - [frontend/src/i18n/glosario.ts](../frontend/src/i18n/glosario.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/alertas.ts](../frontend/src/utils/alertas.ts)
  - [frontend/src/utils/skillLevels.ts](../frontend/src/utils/skillLevels.ts)
- **Pide a `api.`:** `archiveInsight`, `changesHistory`, `cup`, `dashboard`, `economy`, `insights`, `league`, `leagueComparison`, `lineup`, `matches`, `nextOfficialMatch`, `sectoresRecientes`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/alertas.ts](../frontend/src/services/api/alertas.ts), [frontend/src/services/api/alineacion.ts](../frontend/src/services/api/alineacion.ts), [frontend/src/services/api/copa.ts](../frontend/src/services/api/copa.ts), [frontend/src/services/api/dashboard.ts](../frontend/src/services/api/dashboard.ts), [frontend/src/services/api/economia.ts](../frontend/src/services/api/economia.ts), [frontend/src/services/api/liga.ts](../frontend/src/services/api/liga.ts), [frontend/src/services/api/partidos.ts](../frontend/src/services/api/partidos.ts), [frontend/src/services/api/sincronizacion.ts](../frontend/src/services/api/sincronizacion.ts)
- **Rutas HTTP:** `/teams/:x/changes/history`, `/teams/:x/cup`, `/teams/:x/dashboard`, `/teams/:x/economy`, `/teams/:x/insights`, `/teams/:x/insights/:x/archive`, `/teams/:x/league`, `/teams/:x/league/comparison`, `/teams/:x/league/sectores-recientes`, `/teams/:x/lineup`, `/teams/:x/matches`, `/teams/:x/next-official-match`
- **Endpoints:** [backend/app/api/v1/endpoints/analysis/alertas.py](../backend/app/api/v1/endpoints/analysis/alertas.py), [backend/app/api/v1/endpoints/analysis/alineacion.py](../backend/app/api/v1/endpoints/analysis/alineacion.py), [backend/app/api/v1/endpoints/cup.py](../backend/app/api/v1/endpoints/cup.py), [backend/app/api/v1/endpoints/economy.py](../backend/app/api/v1/endpoints/economy.py), [backend/app/api/v1/endpoints/league.py](../backend/app/api/v1/endpoints/league.py), [backend/app/api/v1/endpoints/matches.py](../backend/app/api/v1/endpoints/matches.py), [backend/app/api/v1/endpoints/teams/cambios.py](../backend/app/api/v1/endpoints/teams/cambios.py), [backend/app/api/v1/endpoints/teams/dashboard.py](../backend/app/api/v1/endpoints/teams/dashboard.py), [backend/app/api/v1/endpoints/teams/partidos.py](../backend/app/api/v1/endpoints/teams/partidos.py)
- **Aplicación:** `app.application.commands.mercado_comparable` (12 rutas), `app.application.commands.partidos_de_rivales` (5 rutas), `app.application.commands.sync_team` (7 rutas), `app.application.commands.sync_team.comun` (7 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.academy`, `app.application.queries.alertas_de_cierre`, `app.application.queries.alineacion_enviada` (7 rutas), `app.application.queries.aprovechamiento`, `app.application.queries.arena`, `app.application.queries.cambios_de_clase`, `app.application.queries.changes_history`, `app.application.queries.clases_de_jugador` (9 rutas), `app.application.queries.cruces_de_equilibrio`, `app.application.queries.dashboard` (5 rutas), `app.application.queries.economy` (8 rutas), `app.application.queries.flor_de_fuerza`, `app.application.queries.league`, `app.application.queries.lo_dicho` (7 rutas), `app.application.queries.matches`, `app.application.queries.nombre_del_torneo` (5 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.post_match_training` (7 rutas), `app.application.queries.precio_comparable` (12 rutas), `app.application.queries.prediccion_liga` (7 rutas), `app.application.queries.promocion`, `app.application.queries.proximo_partido` (6 rutas), `app.application.queries.proximo_partido_oficial`, `app.application.queries.rotar_alineaciones` (5 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.team_overview` (5 rutas), `app.application.queries.training_context` (9 rutas), `app.application.queries.training_squad` (6 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.academy_engine`, `app.domain.engines.aporte_por_zona` (5 rutas), `app.domain.engines.arena_engine` (5 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.career_stage_engine` (9 rutas), `app.domain.engines.clases_de_jugador` (9 rutas), `app.domain.engines.criterios_hattrick` (12 rutas), `app.domain.engines.cruces_de_equilibrio`, `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.ex_player_watch`, `app.domain.engines.insights`, `app.domain.engines.lesiones` (6 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.loyalty_engine` (8 rutas), `app.domain.engines.match_analysis`, `app.domain.engines.mercado_comparable` (12 rutas), `app.domain.engines.minutos_del_partido` (7 rutas), `app.domain.engines.next_match_analysis` (5 rutas), `app.domain.engines.player_balance` (11 rutas), `app.domain.engines.plazas_de_entrenamiento` (6 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.prediccion` (12 rutas), `app.domain.engines.pricing_engine` (9 rutas), `app.domain.engines.rival_scouting` (7 rutas), `app.domain.engines.salary_model` (11 rutas), `app.domain.engines.season_simulator` (5 rutas), `app.domain.engines.semilla` (6 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.engines.taquilla`, `app.domain.engines.team_rating_engine` (8 rutas), `app.domain.engines.training_engine` (9 rutas), `app.domain.engines.youth_training_plan` (9 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas), `app.domain.value_objects.stamina_reference` (9 rutas)
- **Infraestructura:** `app.infrastructure.chpp.client` (8 rutas), `app.infrastructure.chpp.parsers` (7 rutas), `app.infrastructure.security.tokens` (7 rutas)
- **Tests (136):** `tests/test_academy_comparativa.py`, `tests/test_academy_engine.py`, `tests/test_academy_training_plan_contract.py`, `tests/test_alertas_de_cierre.py`, `tests/test_alertas_del_reloj.py`, `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_aprovechamiento.py`, `tests/test_arena_engine.py`, `tests/test_arena_query.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_avisos_del_autor.py`, `tests/test_busqueda_de_comparables.py`, `tests/test_cache_por_sync.py`, `tests/test_cambios_de_clase.py`, `tests/test_camel_helper.py`, `tests/test_cantera_por_equipo.py`, `tests/test_career_stage_engine.py`, `tests/test_changes_history.py`, `tests/test_chpp_client_conexion.py`, `tests/test_cinco_de_la_clase_que_se_mira.py`, `tests/test_clases_de_jugador.py`, `tests/test_closing_the_formula.py`, `tests/test_copa_de_esta_temporada.py`, `tests/test_criterios_hattrick.py`, `tests/test_cruces_de_equilibrio.py`, `tests/test_cup_endpoint.py`, `tests/test_dashboard_query.py`, `tests/test_desbloqueo_de_habilidades.py`, `tests/test_economy_engine.py`, `tests/test_economy_query.py`, `tests/test_entrenador_se_lee.py`, `tests/test_entrenador_y_etapas.py`, `tests/test_entrenamiento_completo.py`, `tests/test_experience_calibration_api.py`, `tests/test_flor_de_fuerza.py`, `tests/test_formato_numeros.py`, `tests/test_formatting.py`, `tests/test_habilidades.py`, `tests/test_historial_con_reemplazo.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_insights.py`, `tests/test_insights_endpoint.py`, `tests/test_lados_del_carril.py`, `tests/test_league_comparison_endpoint.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_liga_recien_ascendido.py`, `tests/test_lineas_de_entrenamiento.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_loyalty_engine.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_analysis.py`, `tests/test_match_parsers.py`, `tests/test_match_type_helpers.py`, `tests/test_maximo_es_el_mejor_partido.py`, `tests/test_mayor_tsi_del_rival.py`, `tests/test_mercado_comparable.py`, `tests/test_mercado_peticiones.py`, `tests/test_mercado_rechazado.py`, `tests/test_mercado_resolucion.py`, `tests/test_mercado_una_subasta_una_fila.py`, `tests/test_metodo_de_resumen.py`, `tests/test_metodo_ocho.py`, `tests/test_middleware_idioma.py`, `tests/test_minutos_de_seleccion.py`, `tests/test_minutos_del_partido.py`, `tests/test_next_match_analysis.py`, `tests/test_ojeadores.py`, `tests/test_parametros_juveniles.py`, `tests/test_parser_transfersearch.py`, `tests/test_parte_del_partido.py`, `tests/test_partidos_ajenos_sin_ficha.py`, `tests/test_partidos_de_rivales.py`, `tests/test_paso_del_mercado.py`, `tests/test_plan_de_entrenamiento.py`, `tests/test_player_balance.py`, `tests/test_player_detail_endpoint.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_prediccion_liga.py`, `tests/test_preparacion_del_rival.py`, `tests/test_previous_club_bonus.py`, `tests/test_pricing_engine.py`, `tests/test_prioridad_de_entrenamiento.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_liga.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rival_scouting.py`, `tests/test_rivals_endpoint.py`, `tests/test_rivals_most_recent.py`, `tests/test_rotar_alineaciones.py`, `tests/test_salary_model.py`, `tests/test_season_simulator.py`, `tests/test_sede.py`, `tests/test_semana_en_curso_tras_el_cierre.py`, `tests/test_simulacion_de_venta.py`, `tests/test_squad_last_match_recency.py`, `tests/test_stamina_reference.py`, `tests/test_stats.py`, `tests/test_stint_edit.py`, `tests/test_sync_corte_de_base.py`, `tests/test_sync_diff.py`, `tests/test_sync_diff_integration.py`, `tests/test_sync_endpoint_auth.py`, `tests/test_sync_flow.py`, `tests/test_tacticas.py`, `tests/test_taquilla_del_partido.py`, `tests/test_team_isolation.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_timeseries_modelos_nuevos.py`, `tests/test_token_encryption.py`, `tests/test_training_engine.py`, `tests/test_training_forecast_endpoint.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_ultimo_entrenamiento.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weather.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`, `tests/test_youth_parser.py`, `tests/test_youth_skill_score.py`

### `/club`

- **Página:** [frontend/src/pages/ClubPage.tsx](../frontend/src/pages/ClubPage.tsx) (601 líneas)
- **Componentes y hooks suyos (21):**
  - [frontend/src/charts/Chart.tsx](../frontend/src/charts/Chart.tsx)
  - [frontend/src/charts/chartOptions.ts](../frontend/src/charts/chartOptions.ts)
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/DateRangeFilter.tsx](../frontend/src/components/DateRangeFilter.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/SerieConCausas.tsx](../frontend/src/components/SerieConCausas.tsx)
  - [frontend/src/components/StaffRoleCard.tsx](../frontend/src/components/StaffRoleCard.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/hooks/useAncho.ts](../frontend/src/hooks/useAncho.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/club.ts](../frontend/src/hooks/useTeam/club.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/i18n/glosario.ts](../frontend/src/i18n/glosario.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/services/api/club.ts](../frontend/src/services/api/club.ts)
  - [frontend/src/utils/skillLevels.ts](../frontend/src/utils/skillLevels.ts)
  - [frontend/src/utils/staffEffects.ts](../frontend/src/utils/staffEffects.ts)
  - [frontend/src/utils/ventanaDeGraficas.ts](../frontend/src/utils/ventanaDeGraficas.ts)
- **Pide a `api.`:** `club`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/club.ts](../frontend/src/services/api/club.ts)
- **Rutas HTTP:** `/teams/:x/club`
- **Endpoints:** [backend/app/api/v1/endpoints/teams/club.py](../backend/app/api/v1/endpoints/teams/club.py)
- **Aplicación:** `app.application.queries.club`, `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.staff_effects`, `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas)
- **Tests (12):** `tests/test_cache_por_sync.py`, `tests/test_club_query.py`, `tests/test_economy_engine.py`, `tests/test_formato_numeros.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_psicologia.py`, `tests/test_staff_effects.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_weekly.py`

### `/team`

- **Página:** [frontend/src/pages/TeamPage.tsx](../frontend/src/pages/TeamPage.tsx) (713 líneas)
- **Componentes y hooks suyos (28):**
  - [frontend/src/components/CountryFlag.tsx](../frontend/src/components/CountryFlag.tsx)
  - [frontend/src/components/DataTable.tsx](../frontend/src/components/DataTable.tsx)
  - [frontend/src/components/EnlaceATransparencia.tsx](../frontend/src/components/EnlaceATransparencia.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PlayerLink.tsx](../frontend/src/components/PlayerLink.tsx)
  - [frontend/src/components/Specialty.tsx](../frontend/src/components/Specialty.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/components/clases/FiltroDeClases.tsx](../frontend/src/components/clases/FiltroDeClases.tsx)
  - [frontend/src/components/clases/GrupoEnLaTabla.tsx](../frontend/src/components/clases/GrupoEnLaTabla.tsx)
  - [frontend/src/components/clases/clasificaciones.ts](../frontend/src/components/clases/clasificaciones.ts)
  - [frontend/src/components/clases/colores.ts](../frontend/src/components/clases/colores.ts)
  - [frontend/src/components/clases/comun.tsx](../frontend/src/components/clases/comun.tsx)
  - [frontend/src/components/clases/filtro.ts](../frontend/src/components/clases/filtro.ts)
  - [frontend/src/components/clases/frases.ts](../frontend/src/components/clases/frases.ts)
  - [frontend/src/components/jugadores/FichasDeJugadores.tsx](../frontend/src/components/jugadores/FichasDeJugadores.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/usePersistido.ts](../frontend/src/hooks/usePersistido.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/plantilla.ts](../frontend/src/hooks/useTeam/plantilla.ts)
  - [frontend/src/hooks/useTeam/resumen.ts](../frontend/src/hooks/useTeam/resumen.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/abreviaturas.ts](../frontend/src/utils/abreviaturas.ts)
  - [frontend/src/utils/countryCodes.ts](../frontend/src/utils/countryCodes.ts)
  - [frontend/src/utils/etapasDeCarrera.ts](../frontend/src/utils/etapasDeCarrera.ts)
  - [frontend/src/utils/holgura.ts](../frontend/src/utils/holgura.ts)
- **Pide a `api.`:** `playerClasses`, `setPlayerGroup`, `squad`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/clases.ts](../frontend/src/services/api/clases.ts), [frontend/src/services/api/plantilla.ts](../frontend/src/services/api/plantilla.ts)
- **Rutas HTTP:** `/teams/:x/player-classes`, `/teams/:x/player-groups/members/:x`, `/teams/:x/squad`
- **Endpoints:** [backend/app/api/v1/endpoints/analysis/clases.py](../backend/app/api/v1/endpoints/analysis/clases.py), [backend/app/api/v1/endpoints/teams/plantilla.py](../backend/app/api/v1/endpoints/teams/plantilla.py)
- **Aplicación:** `app.application.commands.mercado_comparable` (12 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.clases_de_jugador` (9 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.precio_comparable` (12 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.career_stage_engine` (9 rutas), `app.domain.engines.clases_de_jugador` (9 rutas), `app.domain.engines.criterios_hattrick` (12 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.mercado_comparable` (12 rutas), `app.domain.engines.player_balance` (11 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.pricing_engine` (9 rutas), `app.domain.engines.salary_model` (11 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas)
- **Tests (57):** `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_busqueda_de_comparables.py`, `tests/test_cache_por_sync.py`, `tests/test_career_stage_engine.py`, `tests/test_changes_history.py`, `tests/test_clases_de_jugador.py`, `tests/test_criterios_hattrick.py`, `tests/test_economy_engine.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_lados_del_carril.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_mercado_comparable.py`, `tests/test_mercado_peticiones.py`, `tests/test_mercado_resolucion.py`, `tests/test_mercado_una_subasta_una_fila.py`, `tests/test_parte_del_partido.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_previous_club_bonus.py`, `tests/test_pricing_engine.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rotar_alineaciones.py`, `tests/test_salary_model.py`, `tests/test_simulacion_de_venta.py`, `tests/test_squad_last_match_recency.py`, `tests/test_stats.py`, `tests/test_stint_edit.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/team/classes`

- **Página:** [frontend/src/pages/ClasificacionPage.tsx](../frontend/src/pages/ClasificacionPage.tsx) (30 líneas)
- **Componentes y hooks suyos (25):**
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PitchField.tsx](../frontend/src/components/PitchField.tsx)
  - [frontend/src/components/PlayerLink.tsx](../frontend/src/components/PlayerLink.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/components/clases/ClasesDeJugador.tsx](../frontend/src/components/clases/ClasesDeJugador.tsx)
  - [frontend/src/components/clases/Economica.tsx](../frontend/src/components/clases/Economica.tsx)
  - [frontend/src/components/clases/Etapa.tsx](../frontend/src/components/clases/Etapa.tsx)
  - [frontend/src/components/clases/MisClasificaciones.tsx](../frontend/src/components/clases/MisClasificaciones.tsx)
  - [frontend/src/components/clases/Personalizar.tsx](../frontend/src/components/clases/Personalizar.tsx)
  - [frontend/src/components/clases/Rentabilidad.tsx](../frontend/src/components/clases/Rentabilidad.tsx)
  - [frontend/src/components/clases/Titularidad.tsx](../frontend/src/components/clases/Titularidad.tsx)
  - [frontend/src/components/clases/clasificaciones.ts](../frontend/src/components/clases/clasificaciones.ts)
  - [frontend/src/components/clases/colores.ts](../frontend/src/components/clases/colores.ts)
  - [frontend/src/components/clases/comun.tsx](../frontend/src/components/clases/comun.tsx)
  - [frontend/src/components/clases/elegida.ts](../frontend/src/components/clases/elegida.ts)
  - [frontend/src/hooks/useAncho.ts](../frontend/src/hooks/useAncho.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/usePersistido.ts](../frontend/src/hooks/usePersistido.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/resumen.ts](../frontend/src/hooks/useTeam/resumen.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/etapasDeCarrera.ts](../frontend/src/utils/etapasDeCarrera.ts)
- **Pide a `api.`:** `playerClasses`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/clases.ts](../frontend/src/services/api/clases.ts)
- **Rutas HTTP:** `/teams/:x/player-classes`
- **Endpoints:** [backend/app/api/v1/endpoints/analysis/clases.py](../backend/app/api/v1/endpoints/analysis/clases.py)
- **Aplicación:** `app.application.commands.mercado_comparable` (12 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.clases_de_jugador` (9 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.precio_comparable` (12 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.career_stage_engine` (9 rutas), `app.domain.engines.clases_de_jugador` (9 rutas), `app.domain.engines.criterios_hattrick` (12 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.mercado_comparable` (12 rutas), `app.domain.engines.player_balance` (11 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.pricing_engine` (9 rutas), `app.domain.engines.salary_model` (11 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas)
- **Tests (57):** `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_busqueda_de_comparables.py`, `tests/test_cache_por_sync.py`, `tests/test_career_stage_engine.py`, `tests/test_changes_history.py`, `tests/test_clases_de_jugador.py`, `tests/test_criterios_hattrick.py`, `tests/test_economy_engine.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_lados_del_carril.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_mercado_comparable.py`, `tests/test_mercado_peticiones.py`, `tests/test_mercado_resolucion.py`, `tests/test_mercado_una_subasta_una_fila.py`, `tests/test_parte_del_partido.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_previous_club_bonus.py`, `tests/test_pricing_engine.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rotar_alineaciones.py`, `tests/test_salary_model.py`, `tests/test_simulacion_de_venta.py`, `tests/test_squad_last_match_recency.py`, `tests/test_stats.py`, `tests/test_stint_edit.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/team/salary`

- **Página:** [frontend/src/pages/RepartoPorGrupoPage.tsx](../frontend/src/pages/RepartoPorGrupoPage.tsx) (23 líneas)
- **Componentes y hooks suyos (16):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/components/clases/RepartoPorGrupo.tsx](../frontend/src/components/clases/RepartoPorGrupo.tsx)
  - [frontend/src/components/clases/clasificaciones.ts](../frontend/src/components/clases/clasificaciones.ts)
  - [frontend/src/components/clases/colores.ts](../frontend/src/components/clases/colores.ts)
  - [frontend/src/components/clases/comun.tsx](../frontend/src/components/clases/comun.tsx)
  - [frontend/src/components/clases/filtro.ts](../frontend/src/components/clases/filtro.ts)
  - [frontend/src/components/clases/reparto.ts](../frontend/src/components/clases/reparto.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/resumen.ts](../frontend/src/hooks/useTeam/resumen.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
- **Pide a `api.`:** `playerClasses`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/clases.ts](../frontend/src/services/api/clases.ts)
- **Rutas HTTP:** `/teams/:x/player-classes`
- **Endpoints:** [backend/app/api/v1/endpoints/analysis/clases.py](../backend/app/api/v1/endpoints/analysis/clases.py)
- **Aplicación:** `app.application.commands.mercado_comparable` (12 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.clases_de_jugador` (9 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.precio_comparable` (12 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.career_stage_engine` (9 rutas), `app.domain.engines.clases_de_jugador` (9 rutas), `app.domain.engines.criterios_hattrick` (12 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.mercado_comparable` (12 rutas), `app.domain.engines.player_balance` (11 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.pricing_engine` (9 rutas), `app.domain.engines.salary_model` (11 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas)
- **Tests (57):** `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_busqueda_de_comparables.py`, `tests/test_cache_por_sync.py`, `tests/test_career_stage_engine.py`, `tests/test_changes_history.py`, `tests/test_clases_de_jugador.py`, `tests/test_criterios_hattrick.py`, `tests/test_economy_engine.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_lados_del_carril.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_mercado_comparable.py`, `tests/test_mercado_peticiones.py`, `tests/test_mercado_resolucion.py`, `tests/test_mercado_una_subasta_una_fila.py`, `tests/test_parte_del_partido.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_previous_club_bonus.py`, `tests/test_pricing_engine.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rotar_alineaciones.py`, `tests/test_salary_model.py`, `tests/test_simulacion_de_venta.py`, `tests/test_squad_last_match_recency.py`, `tests/test_stats.py`, `tests/test_stint_edit.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/team/evolution`

- **Página:** [frontend/src/pages/TeamOverviewPage.tsx](../frontend/src/pages/TeamOverviewPage.tsx) (570 líneas)
- **Componentes y hooks suyos (19):**
  - [frontend/src/charts/Chart.tsx](../frontend/src/charts/Chart.tsx)
  - [frontend/src/charts/chartOptions.ts](../frontend/src/charts/chartOptions.ts)
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/EnlaceATransparencia.tsx](../frontend/src/components/EnlaceATransparencia.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/components/clases/clasificaciones.ts](../frontend/src/components/clases/clasificaciones.ts)
  - [frontend/src/components/clases/colores.ts](../frontend/src/components/clases/colores.ts)
  - [frontend/src/components/habilidades/MirarA.tsx](../frontend/src/components/habilidades/MirarA.tsx)
  - [frontend/src/components/habilidades/graficasPorGrupo.ts](../frontend/src/components/habilidades/graficasPorGrupo.ts)
  - [frontend/src/config/flags.ts](../frontend/src/config/flags.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/usePersistido.ts](../frontend/src/hooks/usePersistido.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/resumen.ts](../frontend/src/hooks/useTeam/resumen.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
- **Pide a `api.`:** `playerClasses`, `teamOverview`, `teamOverviewSeries`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/clases.ts](../frontend/src/services/api/clases.ts), [frontend/src/services/api/resumen.ts](../frontend/src/services/api/resumen.ts)
- **Rutas HTTP:** `/teams/:x/overview`, `/teams/:x/overview/series`, `/teams/:x/player-classes`
- **Endpoints:** [backend/app/api/v1/endpoints/analysis/clases.py](../backend/app/api/v1/endpoints/analysis/clases.py), [backend/app/api/v1/endpoints/analysis/resumen.py](../backend/app/api/v1/endpoints/analysis/resumen.py)
- **Aplicación:** `app.application.commands.mercado_comparable` (12 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.clases_de_jugador` (9 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.precio_comparable` (12 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.team_overview` (5 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.career_stage_engine` (9 rutas), `app.domain.engines.clases_de_jugador` (9 rutas), `app.domain.engines.criterios_hattrick` (12 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.mercado_comparable` (12 rutas), `app.domain.engines.player_balance` (11 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.pricing_engine` (9 rutas), `app.domain.engines.salary_model` (11 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas)
- **Tests (57):** `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_busqueda_de_comparables.py`, `tests/test_cache_por_sync.py`, `tests/test_career_stage_engine.py`, `tests/test_changes_history.py`, `tests/test_clases_de_jugador.py`, `tests/test_criterios_hattrick.py`, `tests/test_economy_engine.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_lados_del_carril.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_mercado_comparable.py`, `tests/test_mercado_peticiones.py`, `tests/test_mercado_resolucion.py`, `tests/test_mercado_una_subasta_una_fila.py`, `tests/test_parte_del_partido.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_previous_club_bonus.py`, `tests/test_pricing_engine.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rotar_alineaciones.py`, `tests/test_salary_model.py`, `tests/test_simulacion_de_venta.py`, `tests/test_squad_last_match_recency.py`, `tests/test_stats.py`, `tests/test_stint_edit.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/team/map`

- **Página:** [frontend/src/pages/MapaDeLaPlantillaPage.tsx](../frontend/src/pages/MapaDeLaPlantillaPage.tsx) (433 líneas)
- **Componentes y hooks suyos (17):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PlayerLink.tsx](../frontend/src/components/PlayerLink.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/components/transferencias/Lamina.tsx](../frontend/src/components/transferencias/Lamina.tsx)
  - [frontend/src/components/transferencias/mundo.ts](../frontend/src/components/transferencias/mundo.ts)
  - [frontend/src/components/transferencias/zonasDelMapa.ts](../frontend/src/components/transferencias/zonasDelMapa.ts)
  - [frontend/src/hooks/useAncho.ts](../frontend/src/hooks/useAncho.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/plantilla.ts](../frontend/src/hooks/useTeam/plantilla.ts)
  - [frontend/src/hooks/useTheme.ts](../frontend/src/hooks/useTheme.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/countryCodes.ts](../frontend/src/utils/countryCodes.ts)
- **Pide a `api.`:** `preciosComparables`, `squad`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/plantilla.ts](../frontend/src/services/api/plantilla.ts), [frontend/src/services/api/transferencias.ts](../frontend/src/services/api/transferencias.ts)
- **Rutas HTTP:** `/teams/:x/precios-comparables`, `/teams/:x/squad`
- **Endpoints:** [backend/app/api/v1/endpoints/precio_comparable.py](../backend/app/api/v1/endpoints/precio_comparable.py), [backend/app/api/v1/endpoints/teams/plantilla.py](../backend/app/api/v1/endpoints/teams/plantilla.py)
- **Aplicación:** `app.application.commands.mercado_comparable` (12 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.precio_comparable` (12 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.criterios_hattrick` (12 rutas), `app.domain.engines.mercado_comparable` (12 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas)
- **Tests (33):** `tests/test_anuncio_sin_pujas.py`, `tests/test_busqueda_de_comparables.py`, `tests/test_cache_por_sync.py`, `tests/test_camel_helper.py`, `tests/test_changes_history.py`, `tests/test_criterios_hattrick.py`, `tests/test_formato_numeros.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_mercado_comparable.py`, `tests/test_mercado_peticiones.py`, `tests/test_mercado_resolucion.py`, `tests/test_mercado_una_subasta_una_fila.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_position_engine.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_proximo_partido.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rotar_alineaciones.py`, `tests/test_squad_last_match_recency.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/team/injuries`

- **Página:** [frontend/src/pages/LesionesPage.tsx](../frontend/src/pages/LesionesPage.tsx) (153 líneas)
- **Componentes y hooks suyos (14):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/DataTable.tsx](../frontend/src/components/DataTable.tsx)
  - [frontend/src/components/IconosDeBaja.tsx](../frontend/src/components/IconosDeBaja.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PlayerLink.tsx](../frontend/src/components/PlayerLink.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/lesiones.ts](../frontend/src/hooks/useTeam/lesiones.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/pages/lesionesTexto.ts](../frontend/src/pages/lesionesTexto.ts)
  - [frontend/src/utils/abreviaturas.ts](../frontend/src/utils/abreviaturas.ts)
- **Pide a `api.`:** `injuries`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/lesiones.ts](../frontend/src/services/api/lesiones.ts)
- **Rutas HTTP:** `/teams/:x/injuries`
- **Endpoints:** [backend/app/api/v1/endpoints/lesiones.py](../backend/app/api/v1/endpoints/lesiones.py)
- **Aplicación:** `app.application.queries.lesiones`
- **Dominio:** `app.domain.engines` (28 rutas)
- **Tests (3):** `tests/test_anuncio_sin_pujas.py`, `tests/test_camel_helper.py`, `tests/test_lesiones.py`

### `/skills`

- **Página:** [frontend/src/pages/PositionsPage.tsx](../frontend/src/pages/PositionsPage.tsx) (352 líneas)
- **Componentes y hooks suyos (14):**
  - [frontend/src/components/CountryFlag.tsx](../frontend/src/components/CountryFlag.tsx)
  - [frontend/src/components/DataTable.tsx](../frontend/src/components/DataTable.tsx)
  - [frontend/src/components/EnlaceATransparencia.tsx](../frontend/src/components/EnlaceATransparencia.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PlayerLink.tsx](../frontend/src/components/PlayerLink.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/plantilla.ts](../frontend/src/hooks/useTeam/plantilla.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/abreviaturas.ts](../frontend/src/utils/abreviaturas.ts)
  - [frontend/src/utils/countryCodes.ts](../frontend/src/utils/countryCodes.ts)
- **Pide a `api.`:** `squad`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/plantilla.ts](../frontend/src/services/api/plantilla.ts)
- **Rutas HTTP:** `/teams/:x/squad`
- **Endpoints:** [backend/app/api/v1/endpoints/teams/plantilla.py](../backend/app/api/v1/endpoints/teams/plantilla.py)
- **Aplicación:** `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas)
- **Tests (24):** `tests/test_cache_por_sync.py`, `tests/test_changes_history.py`, `tests/test_formato_numeros.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_player_balance.py`, `tests/test_position_engine.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_proximo_partido.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rotar_alineaciones.py`, `tests/test_squad_last_match_recency.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/skills/depth`

- **Página:** [frontend/src/pages/SkillsPage.tsx](../frontend/src/pages/SkillsPage.tsx) (757 líneas)
- **Componentes y hooks suyos (16):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/CountryFlag.tsx](../frontend/src/components/CountryFlag.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/Specialty.tsx](../frontend/src/components/Specialty.tsx)
  - [frontend/src/components/SplitSelector.tsx](../frontend/src/components/SplitSelector.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/components/puestos/Pastilla.tsx](../frontend/src/components/puestos/Pastilla.tsx)
  - [frontend/src/components/puestos/comun.ts](../frontend/src/components/puestos/comun.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useTeam/habilidades.ts](../frontend/src/hooks/useTeam/habilidades.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/countryCodes.ts](../frontend/src/utils/countryCodes.ts)
  - [frontend/src/utils/skillLevels.ts](../frontend/src/utils/skillLevels.ts)
- **Pide a `api.`:** `skills`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/habilidades.ts](../frontend/src/services/api/habilidades.ts)
- **Rutas HTTP:** `/teams/:x/skills`
- **Endpoints:** [backend/app/api/v1/endpoints/skills.py](../backend/app/api/v1/endpoints/skills.py)
- **Aplicación:** `app.application.queries.flor_de_fuerza`, `app.application.queries.habilidades`
- **Dominio:** `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.prediccion` (12 rutas), `app.domain.engines.team_rating_engine` (8 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.ht_constants` (30 rutas)
- **Tests (20):** `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_camel_helper.py`, `tests/test_flor_de_fuerza.py`, `tests/test_habilidades.py`, `tests/test_lados_del_carril.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_match_type_helpers.py`, `tests/test_once_del_ultimo_partido.py`, `tests/test_parte_del_partido.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_prediccion_engine.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_rival_de_promocion.py`, `tests/test_team_rating_engine.py`

### `/skills/bottleneck`

- **Página:** [frontend/src/pages/CuelloDeBotellaPage.tsx](../frontend/src/pages/CuelloDeBotellaPage.tsx) (16 líneas)
- **Componentes y hooks suyos (11):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/puestos/CuelloDeBotella.tsx](../frontend/src/components/puestos/CuelloDeBotella.tsx)
  - [frontend/src/components/puestos/Pastilla.tsx](../frontend/src/components/puestos/Pastilla.tsx)
  - [frontend/src/components/puestos/comun.ts](../frontend/src/components/puestos/comun.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useTeam/habilidades.ts](../frontend/src/hooks/useTeam/habilidades.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/i18n/glosario.ts](../frontend/src/i18n/glosario.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
- **Pide a `api.`:** `skills`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/habilidades.ts](../frontend/src/services/api/habilidades.ts)
- **Rutas HTTP:** `/teams/:x/skills`
- **Endpoints:** [backend/app/api/v1/endpoints/skills.py](../backend/app/api/v1/endpoints/skills.py)
- **Aplicación:** `app.application.queries.flor_de_fuerza`, `app.application.queries.habilidades`
- **Dominio:** `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.prediccion` (12 rutas), `app.domain.engines.team_rating_engine` (8 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.ht_constants` (30 rutas)
- **Tests (20):** `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_camel_helper.py`, `tests/test_flor_de_fuerza.py`, `tests/test_habilidades.py`, `tests/test_lados_del_carril.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_match_type_helpers.py`, `tests/test_once_del_ultimo_partido.py`, `tests/test_parte_del_partido.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_prediccion_engine.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_rival_de_promocion.py`, `tests/test_team_rating_engine.py`

### `/skills/best`

- **Página:** [frontend/src/pages/MejorPosicionPage.tsx](../frontend/src/pages/MejorPosicionPage.tsx) (53 líneas)
- **Componentes y hooks suyos (10):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/MejorPosicion.tsx](../frontend/src/components/MejorPosicion.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PitchField.tsx](../frontend/src/components/PitchField.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/resumen.ts](../frontend/src/hooks/useTeam/resumen.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
- **Pide a `api.`:** `teamOverview`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/resumen.ts](../frontend/src/services/api/resumen.ts)
- **Rutas HTTP:** `/teams/:x/overview`
- **Endpoints:** [backend/app/api/v1/endpoints/analysis/resumen.py](../backend/app/api/v1/endpoints/analysis/resumen.py)
- **Aplicación:** `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.team_overview` (5 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas)
- **Tests (27):** `tests/test_cache_por_sync.py`, `tests/test_changes_history.py`, `tests/test_economy_engine.py`, `tests/test_formato_numeros.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_position_engine.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_proximo_partido.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rotar_alineaciones.py`, `tests/test_squad_last_match_recency.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/players/:htPlayerId`

- **Página:** [frontend/src/pages/PlayerPage.tsx](../frontend/src/pages/PlayerPage.tsx) (1585 líneas)
- **Componentes y hooks suyos (36):**
  - [frontend/src/charts/Chart.tsx](../frontend/src/charts/Chart.tsx)
  - [frontend/src/charts/chartOptions.ts](../frontend/src/charts/chartOptions.ts)
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/CountryFlag.tsx](../frontend/src/components/CountryFlag.tsx)
  - [frontend/src/components/DataTable.tsx](../frontend/src/components/DataTable.tsx)
  - [frontend/src/components/DateRangeFilter.tsx](../frontend/src/components/DateRangeFilter.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PlayerDistributionPanel.tsx](../frontend/src/components/PlayerDistributionPanel.tsx)
  - [frontend/src/components/PrecioDeEquilibrio.tsx](../frontend/src/components/PrecioDeEquilibrio.tsx)
  - [frontend/src/components/PrecioPorComparables.tsx](../frontend/src/components/PrecioPorComparables.tsx)
  - [frontend/src/components/Specialty.tsx](../frontend/src/components/Specialty.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/components/VentaVsCosto.tsx](../frontend/src/components/VentaVsCosto.tsx)
  - [frontend/src/components/clases/SusClases.tsx](../frontend/src/components/clases/SusClases.tsx)
  - [frontend/src/components/clases/clasificaciones.ts](../frontend/src/components/clases/clasificaciones.ts)
  - [frontend/src/components/clases/colores.ts](../frontend/src/components/clases/colores.ts)
  - [frontend/src/components/clases/comun.tsx](../frontend/src/components/clases/comun.tsx)
  - [frontend/src/components/clases/frases.ts](../frontend/src/components/clases/frases.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/usePersistido.ts](../frontend/src/hooks/usePersistido.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/jugadores.ts](../frontend/src/hooks/useTeam/jugadores.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/plantilla.ts](../frontend/src/hooks/useTeam/plantilla.ts)
  - [frontend/src/hooks/useTeam/resumen.ts](../frontend/src/hooks/useTeam/resumen.ts)
  - [frontend/src/hooks/useTeam/transferencias.ts](../frontend/src/hooks/useTeam/transferencias.ts)
  - [frontend/src/i18n/glosario.ts](../frontend/src/i18n/glosario.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/abreviaturas.ts](../frontend/src/utils/abreviaturas.ts)
  - [frontend/src/utils/countryCodes.ts](../frontend/src/utils/countryCodes.ts)
  - [frontend/src/utils/etapaMasReciente.ts](../frontend/src/utils/etapaMasReciente.ts)
  - [frontend/src/utils/etapasDeCarrera.ts](../frontend/src/utils/etapasDeCarrera.ts)
  - [frontend/src/utils/holgura.ts](../frontend/src/utils/holgura.ts)
  - [frontend/src/utils/skillLevels.ts](../frontend/src/utils/skillLevels.ts)
- **Pide a `api.`:** `playerBalance`, `playerClassChanges`, `playerClasses`, `playerDetail`, `precioComparable`, `ventaVsCosto`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/clases.ts](../frontend/src/services/api/clases.ts), [frontend/src/services/api/jugadores.ts](../frontend/src/services/api/jugadores.ts), [frontend/src/services/api/transferencias.ts](../frontend/src/services/api/transferencias.ts)
- **Rutas HTTP:** `/teams/:x/player-balance`, `/teams/:x/player-classes`, `/teams/:x/player-classes/changes`, `/teams/:x/players/:x`, `/teams/:x/players/:x/precio-comparable`, `/teams/:x/players/:x/venta-vs-costo`
- **Endpoints:** [backend/app/api/v1/endpoints/analysis/clases.py](../backend/app/api/v1/endpoints/analysis/clases.py), [backend/app/api/v1/endpoints/analysis/jugadores.py](../backend/app/api/v1/endpoints/analysis/jugadores.py), [backend/app/api/v1/endpoints/player_balance.py](../backend/app/api/v1/endpoints/player_balance.py), [backend/app/api/v1/endpoints/precio_comparable.py](../backend/app/api/v1/endpoints/precio_comparable.py)
- **Aplicación:** `app.application.commands.mercado_comparable` (12 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.cambios_de_clase`, `app.application.queries.clases_de_jugador` (9 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.precio_comparable` (12 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.training_context` (9 rutas), `app.application.queries.venta_vs_costo`, `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.career_stage_engine` (9 rutas), `app.domain.engines.clases_de_jugador` (9 rutas), `app.domain.engines.criterios_hattrick` (12 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.loyalty_engine` (8 rutas), `app.domain.engines.mercado_comparable` (12 rutas), `app.domain.engines.player_balance` (11 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.pricing_engine` (9 rutas), `app.domain.engines.salary_model` (11 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.engines.training_engine` (9 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas), `app.domain.value_objects.stamina_reference` (9 rutas)
- **Tests (66):** `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_aprovechamiento.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_busqueda_de_comparables.py`, `tests/test_cache_por_sync.py`, `tests/test_cambios_de_clase.py`, `tests/test_camel_helper.py`, `tests/test_career_stage_engine.py`, `tests/test_changes_history.py`, `tests/test_clases_de_jugador.py`, `tests/test_closing_the_formula.py`, `tests/test_criterios_hattrick.py`, `tests/test_economy_engine.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_lados_del_carril.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_loyalty_engine.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_mercado_comparable.py`, `tests/test_mercado_peticiones.py`, `tests/test_mercado_resolucion.py`, `tests/test_mercado_una_subasta_una_fila.py`, `tests/test_parte_del_partido.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_player_detail_endpoint.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_previous_club_bonus.py`, `tests/test_pricing_engine.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rotar_alineaciones.py`, `tests/test_salary_model.py`, `tests/test_simulacion_de_venta.py`, `tests/test_squad_last_match_recency.py`, `tests/test_stamina_reference.py`, `tests/test_stats.py`, `tests/test_stint_edit.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_training_engine.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_venta_vs_costo.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/lineup`

- **Página:** [frontend/src/pages/LineupPage.tsx](../frontend/src/pages/LineupPage.tsx) (978 líneas)
- **Componentes y hooks suyos (24):**
  - [frontend/src/charts/Chart.tsx](../frontend/src/charts/Chart.tsx)
  - [frontend/src/charts/chartOptions.ts](../frontend/src/charts/chartOptions.ts)
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/BajasDelOnce.tsx](../frontend/src/components/BajasDelOnce.tsx)
  - [frontend/src/components/EnlaceATransparencia.tsx](../frontend/src/components/EnlaceATransparencia.tsx)
  - [frontend/src/components/IconosDeBaja.tsx](../frontend/src/components/IconosDeBaja.tsx)
  - [frontend/src/components/LineupAvailabilityNotice.tsx](../frontend/src/components/LineupAvailabilityNotice.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/Pildoras.tsx](../frontend/src/components/Pildoras.tsx)
  - [frontend/src/components/PitchField.tsx](../frontend/src/components/PitchField.tsx)
  - [frontend/src/components/PlayerLink.tsx](../frontend/src/components/PlayerLink.tsx)
  - [frontend/src/components/SplitSelector.tsx](../frontend/src/components/SplitSelector.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/usePersistido.ts](../frontend/src/hooks/usePersistido.ts)
  - [frontend/src/hooks/useTeam/alineacion.ts](../frontend/src/hooks/useTeam/alineacion.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/lesiones.ts](../frontend/src/hooks/useTeam/lesiones.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/plantilla.ts](../frontend/src/hooks/useTeam/plantilla.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/pages/lesionesTexto.ts](../frontend/src/pages/lesionesTexto.ts)
  - [frontend/src/utils/lineupAvailability.ts](../frontend/src/utils/lineupAvailability.ts)
- **Pide a `api.`:** `injuries`, `lineup`, `lineupHindsight`, `squad`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/alineacion.ts](../frontend/src/services/api/alineacion.ts), [frontend/src/services/api/lesiones.ts](../frontend/src/services/api/lesiones.ts), [frontend/src/services/api/plantilla.ts](../frontend/src/services/api/plantilla.ts)
- **Rutas HTTP:** `/teams/:x/injuries`, `/teams/:x/lineup`, `/teams/:x/lineup/hindsight`, `/teams/:x/squad`
- **Endpoints:** [backend/app/api/v1/endpoints/analysis/alineacion.py](../backend/app/api/v1/endpoints/analysis/alineacion.py), [backend/app/api/v1/endpoints/lesiones.py](../backend/app/api/v1/endpoints/lesiones.py), [backend/app/api/v1/endpoints/teams/plantilla.py](../backend/app/api/v1/endpoints/teams/plantilla.py)
- **Aplicación:** `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.lesiones`, `app.application.queries.player_balance` (25 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.lesiones` (6 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.plazas_de_entrenamiento` (6 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.prediccion` (12 rutas), `app.domain.engines.team_rating_engine` (8 rutas), `app.domain.engines.youth_training_plan` (9 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas)
- **Tests (43):** `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_cache_por_sync.py`, `tests/test_camel_helper.py`, `tests/test_changes_history.py`, `tests/test_clases_de_jugador.py`, `tests/test_formato_numeros.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_lados_del_carril.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lesiones.py`, `tests/test_lineas_de_entrenamiento.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_parte_del_partido.py`, `tests/test_plan_de_entrenamiento.py`, `tests/test_player_balance.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rotar_alineaciones.py`, `tests/test_squad_last_match_recency.py`, `tests/test_sync_diff.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/lineup/match`

- **Página:** [frontend/src/pages/PrepararPartidoPage.tsx](../frontend/src/pages/PrepararPartidoPage.tsx) (922 líneas)
- **Componentes y hooks suyos (14):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/IconosDeBaja.tsx](../frontend/src/components/IconosDeBaja.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/Pildoras.tsx](../frontend/src/components/Pildoras.tsx)
  - [frontend/src/components/PlayerLink.tsx](../frontend/src/components/PlayerLink.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/proximoPartido.ts](../frontend/src/hooks/useTeam/proximoPartido.ts)
  - [frontend/src/hooks/useTeam/rivales.ts](../frontend/src/hooks/useTeam/rivales.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/prepararPartido.ts](../frontend/src/utils/prepararPartido.ts)
- **Pide a `api.`:** `nextMatch`, `rivalScouting`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/proximoPartido.ts](../frontend/src/services/api/proximoPartido.ts), [frontend/src/services/api/rivales.ts](../frontend/src/services/api/rivales.ts)
- **Rutas HTTP:** `/teams/:x/next-match`, `/teams/:x/rivals/:x/scouting`
- **Endpoints:** [backend/app/api/v1/endpoints/analysis/alineacion.py](../backend/app/api/v1/endpoints/analysis/alineacion.py), [backend/app/api/v1/endpoints/rivals.py](../backend/app/api/v1/endpoints/rivals.py)
- **Aplicación:** `app.application.commands.partidos_de_rivales` (5 rutas), `app.application.commands.sync_team` (7 rutas), `app.application.commands.sync_team.comun` (7 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.alineacion_enviada` (7 rutas), `app.application.queries.lo_dicho` (7 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.prediccion_liga` (7 rutas), `app.application.queries.proximo_partido` (6 rutas), `app.application.queries.rotar_alineaciones` (5 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.aporte_por_zona` (5 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.lesiones` (6 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.next_match_analysis` (5 rutas), `app.domain.engines.plazas_de_entrenamiento` (6 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.prediccion` (12 rutas), `app.domain.engines.rival_scouting` (7 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.engines.team_rating_engine` (8 rutas), `app.domain.engines.weather`, `app.domain.engines.youth_training_plan` (9 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas)
- **Infraestructura:** `app.infrastructure.chpp.client` (8 rutas), `app.infrastructure.chpp.parsers` (7 rutas), `app.infrastructure.security.tokens` (7 rutas)
- **Tests (85):** `tests/test_alertas_del_reloj.py`, `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_arena_query.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_camel_helper.py`, `tests/test_cantera_por_equipo.py`, `tests/test_changes_history.py`, `tests/test_chpp_client_conexion.py`, `tests/test_cinco_de_la_clase_que_se_mira.py`, `tests/test_clases_de_jugador.py`, `tests/test_closing_the_formula.py`, `tests/test_cup_endpoint.py`, `tests/test_dashboard_query.py`, `tests/test_desbloqueo_de_habilidades.py`, `tests/test_economy_engine.py`, `tests/test_entrenador_se_lee.py`, `tests/test_entrenador_y_etapas.py`, `tests/test_entrenamiento_completo.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_formatting.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_insights_endpoint.py`, `tests/test_lados_del_carril.py`, `tests/test_league_comparison_endpoint.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineas_de_entrenamiento.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_maximo_es_el_mejor_partido.py`, `tests/test_mayor_tsi_del_rival.py`, `tests/test_mercado_resolucion.py`, `tests/test_middleware_idioma.py`, `tests/test_minutos_de_seleccion.py`, `tests/test_minutos_del_partido.py`, `tests/test_next_match_analysis.py`, `tests/test_ojeadores.py`, `tests/test_parser_transfersearch.py`, `tests/test_parte_del_partido.py`, `tests/test_partidos_ajenos_sin_ficha.py`, `tests/test_partidos_de_rivales.py`, `tests/test_plan_de_entrenamiento.py`, `tests/test_player_balance.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_prediccion_engine.py`, `tests/test_prediccion_liga.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_liga.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rival_scouting.py`, `tests/test_rivals_endpoint.py`, `tests/test_rivals_most_recent.py`, `tests/test_rotar_alineaciones.py`, `tests/test_sede.py`, `tests/test_squad_last_match_recency.py`, `tests/test_sync_corte_de_base.py`, `tests/test_sync_diff.py`, `tests/test_sync_diff_integration.py`, `tests/test_sync_endpoint_auth.py`, `tests/test_sync_flow.py`, `tests/test_tacticas.py`, `tests/test_team_isolation.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_token_encryption.py`, `tests/test_training_forecast_endpoint.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weather.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`, `tests/test_youth_parser.py`

### `/training`

- **Página:** [frontend/src/pages/TrainingPage.tsx](../frontend/src/pages/TrainingPage.tsx) (1884 líneas)
- **Componentes y hooks suyos (25):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/CountryFlag.tsx](../frontend/src/components/CountryFlag.tsx)
  - [frontend/src/components/DataTable.tsx](../frontend/src/components/DataTable.tsx)
  - [frontend/src/components/EnlaceATransparencia.tsx](../frontend/src/components/EnlaceATransparencia.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PlayerLink.tsx](../frontend/src/components/PlayerLink.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/components/entrenamiento/APosteriori.tsx](../frontend/src/components/entrenamiento/APosteriori.tsx)
  - [frontend/src/components/entrenamiento/CasillaDeContraste.tsx](../frontend/src/components/entrenamiento/CasillaDeContraste.tsx)
  - [frontend/src/components/entrenamiento/GraficaDelAprovechamiento.tsx](../frontend/src/components/entrenamiento/GraficaDelAprovechamiento.tsx)
  - [frontend/src/hooks/useAncho.ts](../frontend/src/hooks/useAncho.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/club.ts](../frontend/src/hooks/useTeam/club.ts)
  - [frontend/src/hooks/useTeam/entrenamiento.ts](../frontend/src/hooks/useTeam/entrenamiento.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/jugadores.ts](../frontend/src/hooks/useTeam/jugadores.ts)
  - [frontend/src/hooks/useTeam/modelos.ts](../frontend/src/hooks/useTeam/modelos.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/abreviaturas.ts](../frontend/src/utils/abreviaturas.ts)
  - [frontend/src/utils/countryCodes.ts](../frontend/src/utils/countryCodes.ts)
  - [frontend/src/utils/skillLevels.ts](../frontend/src/utils/skillLevels.ts)
  - [frontend/src/utils/staffEffects.ts](../frontend/src/utils/staffEffects.ts)
- **Pide a `api.`:** `aprovechamiento`, `club`, `experienceModel`, `playerTrainingLevels`, `postMatchTraining`, `trainingDevelopment`, `trainingFormula`, `trainingSquad`, `ultimoEntrenamiento`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/club.ts](../frontend/src/services/api/club.ts), [frontend/src/services/api/entrenamiento.ts](../frontend/src/services/api/entrenamiento.ts), [frontend/src/services/api/jugadores.ts](../frontend/src/services/api/jugadores.ts), [frontend/src/services/api/modelos.ts](../frontend/src/services/api/modelos.ts)
- **Rutas HTTP:** `/teams/:x/club`, `/teams/:x/experience/calibration`, `/teams/:x/players/:x/training/levels`, `/teams/:x/training/aprovechamiento`, `/teams/:x/training/development`, `/teams/:x/training/formula`, `/teams/:x/training/last`, `/teams/:x/training/post-match`, `/teams/:x/training/squad`
- **Endpoints:** [backend/app/api/v1/endpoints/analysis/entrenamiento.py](../backend/app/api/v1/endpoints/analysis/entrenamiento.py), [backend/app/api/v1/endpoints/analysis/jugadores.py](../backend/app/api/v1/endpoints/analysis/jugadores.py), [backend/app/api/v1/endpoints/analysis/modelos.py](../backend/app/api/v1/endpoints/analysis/modelos.py), [backend/app/api/v1/endpoints/teams/club.py](../backend/app/api/v1/endpoints/teams/club.py)
- **Aplicación:** `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.aprovechamiento`, `app.application.queries.club`, `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.post_match_training` (7 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.training_context` (9 rutas), `app.application.queries.training_squad` (6 rutas), `app.application.queries.ultimo_entrenamiento`, `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.experience_engine`, `app.domain.engines.loyalty_engine` (8 rutas), `app.domain.engines.minutos_del_partido` (7 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.staff_effects`, `app.domain.engines.stats` (19 rutas), `app.domain.engines.training_engine` (9 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.stamina_reference` (9 rutas)
- **Tests (51):** `tests/test_aprovechamiento.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_cache_por_sync.py`, `tests/test_changes_history.py`, `tests/test_closing_the_formula.py`, `tests/test_club_query.py`, `tests/test_economy_engine.py`, `tests/test_experience_calibration_api.py`, `tests/test_experience_engine.py`, `tests/test_formato_numeros.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_loyalty_engine.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_minutos_del_partido.py`, `tests/test_parte_del_partido.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_player_detail_endpoint.py`, `tests/test_player_history.py`, `tests/test_position_engine.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_psicologia.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rotar_alineaciones.py`, `tests/test_squad_last_match_recency.py`, `tests/test_staff_effects.py`, `tests/test_stamina_reference.py`, `tests/test_stats.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_training_engine.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_ultimo_entrenamiento.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/transfers/balance`

- **Página:** [frontend/src/pages/PlayerBalancePage.tsx](../frontend/src/pages/PlayerBalancePage.tsx) (4212 líneas)
- **Componentes y hooks suyos (40):**
  - [frontend/src/charts/Chart.tsx](../frontend/src/charts/Chart.tsx)
  - [frontend/src/charts/colors.ts](../frontend/src/charts/colors.ts)
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/BotonDeBorrado.tsx](../frontend/src/components/BotonDeBorrado.tsx)
  - [frontend/src/components/CountryFlag.tsx](../frontend/src/components/CountryFlag.tsx)
  - [frontend/src/components/DataTable.tsx](../frontend/src/components/DataTable.tsx)
  - [frontend/src/components/EnlaceATransparencia.tsx](../frontend/src/components/EnlaceATransparencia.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PlayerLink.tsx](../frontend/src/components/PlayerLink.tsx)
  - [frontend/src/components/PrecioDeEquilibrio.tsx](../frontend/src/components/PrecioDeEquilibrio.tsx)
  - [frontend/src/components/Specialty.tsx](../frontend/src/components/Specialty.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/components/ValoracionDelEquipo.tsx](../frontend/src/components/ValoracionDelEquipo.tsx)
  - [frontend/src/components/clases/FiltroDeClases.tsx](../frontend/src/components/clases/FiltroDeClases.tsx)
  - [frontend/src/components/clases/clasificaciones.ts](../frontend/src/components/clases/clasificaciones.ts)
  - [frontend/src/components/clases/colores.ts](../frontend/src/components/clases/colores.ts)
  - [frontend/src/components/clases/filtro.ts](../frontend/src/components/clases/filtro.ts)
  - [frontend/src/components/transferencias/Lamina.tsx](../frontend/src/components/transferencias/Lamina.tsx)
  - [frontend/src/components/transferencias/MapaDePaises.tsx](../frontend/src/components/transferencias/MapaDePaises.tsx)
  - [frontend/src/components/transferencias/mundo.ts](../frontend/src/components/transferencias/mundo.ts)
  - [frontend/src/components/transferencias/zonasDelMapa.ts](../frontend/src/components/transferencias/zonasDelMapa.ts)
  - [frontend/src/config/flags.ts](../frontend/src/config/flags.ts)
  - [frontend/src/hooks/useAncho.ts](../frontend/src/hooks/useAncho.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useModal.ts](../frontend/src/hooks/useModal.ts)
  - [frontend/src/hooks/usePersistido.ts](../frontend/src/hooks/usePersistido.ts)
  - [frontend/src/hooks/useTeam/economia.ts](../frontend/src/hooks/useTeam/economia.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/plantilla.ts](../frontend/src/hooks/useTeam/plantilla.ts)
  - [frontend/src/hooks/useTeam/resumen.ts](../frontend/src/hooks/useTeam/resumen.ts)
  - [frontend/src/hooks/useTeam/transferencias.ts](../frontend/src/hooks/useTeam/transferencias.ts)
  - [frontend/src/hooks/useTheme.ts](../frontend/src/hooks/useTheme.ts)
  - [frontend/src/i18n/glosario.ts](../frontend/src/i18n/glosario.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/abreviaturas.ts](../frontend/src/utils/abreviaturas.ts)
  - [frontend/src/utils/countryCodes.ts](../frontend/src/utils/countryCodes.ts)
  - [frontend/src/utils/simulacionDeVenta.ts](../frontend/src/utils/simulacionDeVenta.ts)
- **Pide a `api.`:** `deleteTransferAttempt`, `economy`, `editStint`, `playerBalance`, `playerClasses`, `preciosComparables`, `setManualPurchasePrice`, `squad`, `transferAttempts`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/clases.ts](../frontend/src/services/api/clases.ts), [frontend/src/services/api/comun.ts](../frontend/src/services/api/comun.ts), [frontend/src/services/api/economia.ts](../frontend/src/services/api/economia.ts), [frontend/src/services/api/jugadores.ts](../frontend/src/services/api/jugadores.ts), [frontend/src/services/api/plantilla.ts](../frontend/src/services/api/plantilla.ts), [frontend/src/services/api/transferencias.ts](../frontend/src/services/api/transferencias.ts)
- **Rutas HTTP:** `/teams/:x/economy`, `/teams/:x/player-balance`, `/teams/:x/player-classes`, `/teams/:x/players/:x/purchase-price`, `/teams/:x/precios-comparables`, `/teams/:x/squad`, `/teams/:x/stints/:x`, `/teams/:x/transfer-attempts`, `/teams/:x/transfer-attempts/:x`
- **Endpoints:** [backend/app/api/v1/endpoints/analysis/clases.py](../backend/app/api/v1/endpoints/analysis/clases.py), [backend/app/api/v1/endpoints/economy.py](../backend/app/api/v1/endpoints/economy.py), [backend/app/api/v1/endpoints/player_balance.py](../backend/app/api/v1/endpoints/player_balance.py), [backend/app/api/v1/endpoints/precio_comparable.py](../backend/app/api/v1/endpoints/precio_comparable.py), [backend/app/api/v1/endpoints/teams/jugadores.py](../backend/app/api/v1/endpoints/teams/jugadores.py), [backend/app/api/v1/endpoints/teams/plantilla.py](../backend/app/api/v1/endpoints/teams/plantilla.py)
- **Aplicación:** `app.application.commands.mercado_comparable` (12 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.clases_de_jugador` (9 rutas), `app.application.queries.economy` (8 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.precio_comparable` (12 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.transfer_attempts`, `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.career_stage_engine` (9 rutas), `app.domain.engines.clases_de_jugador` (9 rutas), `app.domain.engines.criterios_hattrick` (12 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.mercado_comparable` (12 rutas), `app.domain.engines.player_balance` (11 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.pricing_engine` (9 rutas), `app.domain.engines.salary_model` (11 rutas), `app.domain.engines.semilla` (6 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas), `app.domain.value_objects.skill`
- **Tests (67):** `tests/test_age.py`, `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_busqueda_de_comparables.py`, `tests/test_cache_por_sync.py`, `tests/test_camel_helper.py`, `tests/test_career_stage_engine.py`, `tests/test_changes_history.py`, `tests/test_clases_de_jugador.py`, `tests/test_criterios_hattrick.py`, `tests/test_dashboard_query.py`, `tests/test_economy_engine.py`, `tests/test_economy_query.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_formatting.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_lados_del_carril.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_mercado_comparable.py`, `tests/test_mercado_peticiones.py`, `tests/test_mercado_resolucion.py`, `tests/test_mercado_una_subasta_una_fila.py`, `tests/test_middleware_idioma.py`, `tests/test_parte_del_partido.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_previous_club_bonus.py`, `tests/test_pricing_engine.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rotar_alineaciones.py`, `tests/test_salary_model.py`, `tests/test_semana_en_curso_tras_el_cierre.py`, `tests/test_simulacion_de_venta.py`, `tests/test_squad_last_match_recency.py`, `tests/test_stats.py`, `tests/test_stint_edit.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_timeseries_modelos_nuevos.py`, `tests/test_training_squad.py`, `tests/test_transfer_attempts.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_arrival.py`, `tests/test_youth_htms.py`

### `/libro`

- **Página:** [frontend/src/pages/LibroDeVisitasPage.tsx](../frontend/src/pages/LibroDeVisitasPage.tsx) (137 líneas)
- **Componentes y hooks suyos (6):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
- **Pide a `api.`:** `guestbook`, `signGuestbook`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/libro.ts](../frontend/src/services/api/libro.ts)
- **Rutas HTTP:** `/guestbook`
- **Endpoints:** [backend/app/api/v1/endpoints/libro.py](../backend/app/api/v1/endpoints/libro.py)
- **Tests (1):** `tests/test_team_isolation.py`

### `/academy`

- **Página:** [frontend/src/pages/AcademyPage.tsx](../frontend/src/pages/AcademyPage.tsx) (4136 líneas)
- **Componentes y hooks suyos (23):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/CountryFlag.tsx](../frontend/src/components/CountryFlag.tsx)
  - [frontend/src/components/DataTable.tsx](../frontend/src/components/DataTable.tsx)
  - [frontend/src/components/EnlaceATransparencia.tsx](../frontend/src/components/EnlaceATransparencia.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/Specialty.tsx](../frontend/src/components/Specialty.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/hooks/useAsentado.ts](../frontend/src/hooks/useAsentado.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useParametrosJuveniles.ts](../frontend/src/hooks/useParametrosJuveniles.ts)
  - [frontend/src/hooks/usePersistido.ts](../frontend/src/hooks/usePersistido.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/juveniles.ts](../frontend/src/hooks/useTeam/juveniles.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/i18n/glosario.ts](../frontend/src/i18n/glosario.ts)
  - [frontend/src/i18n/habilidades.ts](../frontend/src/i18n/habilidades.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/abreviaturas.ts](../frontend/src/utils/abreviaturas.ts)
  - [frontend/src/utils/chiCuadrado.ts](../frontend/src/utils/chiCuadrado.ts)
  - [frontend/src/utils/countryCodes.ts](../frontend/src/utils/countryCodes.ts)
  - [frontend/src/utils/skillLevels.ts](../frontend/src/utils/skillLevels.ts)
- **Pide a `api.`:** `academy`, `academyComparativa`, `academyScouts`, `academyScoutsLedger`, `academySkillScores`, `academyTrainingPlan`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/juveniles.ts](../frontend/src/services/api/juveniles.ts)
- **Rutas HTTP:** `/teams/:x/academy`, `/teams/:x/academy/comparativa`, `/teams/:x/academy/scouts`, `/teams/:x/academy/scouts-ledger`, `/teams/:x/academy/skill-scores`, `/teams/:x/academy/training-plan`
- **Endpoints:** [backend/app/api/v1/endpoints/academy.py](../backend/app/api/v1/endpoints/academy.py)
- **Aplicación:** `app.application.queries.academy`, `app.application.queries.ojeadores`, `app.application.queries.player_balance` (25 rutas), `app.application.queries.team_overview` (5 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.academy_engine`, `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.player_balance` (11 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.salary_model` (11 rutas), `app.domain.engines.youth_skill_score`, `app.domain.engines.youth_training_plan` (9 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas)
- **Tests (35):** `tests/test_academy_comparativa.py`, `tests/test_academy_engine.py`, `tests/test_academy_training_plan_contract.py`, `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_asignacion_optima.py`, `tests/test_banquillo_no_se_rinde.py`, `tests/test_cache_por_sync.py`, `tests/test_camel_helper.py`, `tests/test_cuenta_de_ojeadores_consulta.py`, `tests/test_economy_engine.py`, `tests/test_formato_numeros.py`, `tests/test_formatting.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineas_de_entrenamiento.py`, `tests/test_metodo_ocho.py`, `tests/test_middleware_idioma.py`, `tests/test_parametros_juveniles.py`, `tests/test_paso_del_mercado.py`, `tests/test_plan_de_entrenamiento.py`, `tests/test_player_balance.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_previous_club_bonus.py`, `tests/test_prioridad_de_entrenamiento.py`, `tests/test_rellena_banquillo.py`, `tests/test_salary_model.py`, `tests/test_simulacion_de_venta.py`, `tests/test_stint_edit.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_ultimo_entrenamiento.py`, `tests/test_weekly.py`, `tests/test_youth_skill_score.py`

### `/matches`

- **Página:** [frontend/src/pages/MatchesPage.tsx](../frontend/src/pages/MatchesPage.tsx) (756 líneas)
- **Componentes y hooks suyos (20):**
  - [frontend/src/charts/Chart.tsx](../frontend/src/charts/Chart.tsx)
  - [frontend/src/charts/chartOptions.ts](../frontend/src/charts/chartOptions.ts)
  - [frontend/src/components/AutopsiaDelPartido.tsx](../frontend/src/components/AutopsiaDelPartido.tsx)
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/DataTable.tsx](../frontend/src/components/DataTable.tsx)
  - [frontend/src/components/EnlaceATransparencia.tsx](../frontend/src/components/EnlaceATransparencia.tsx)
  - [frontend/src/components/MatchSectorMap.tsx](../frontend/src/components/MatchSectorMap.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/ParteDelPartido.tsx](../frontend/src/components/ParteDelPartido.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/usePersistido.ts](../frontend/src/hooks/usePersistido.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/partidos.ts](../frontend/src/hooks/useTeam/partidos.ts)
  - [frontend/src/i18n/glosario.ts](../frontend/src/i18n/glosario.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/abreviaturas.ts](../frontend/src/utils/abreviaturas.ts)
- **Pide a `api.`:** `lastMatchReport`, `matchAutopsy`, `matchDetail`, `matches`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/partidos.ts](../frontend/src/services/api/partidos.ts)
- **Rutas HTTP:** `/teams/:x/last-match-report`, `/teams/:x/match-autopsy`, `/teams/:x/matches`, `/teams/:x/matches/:x`
- **Endpoints:** [backend/app/api/v1/endpoints/matches.py](../backend/app/api/v1/endpoints/matches.py), [backend/app/api/v1/endpoints/teams/partidos.py](../backend/app/api/v1/endpoints/teams/partidos.py)
- **Aplicación:** `app.application.queries.autopsia_del_partido`, `app.application.queries.matches`, `app.application.queries.nombre_del_torneo` (5 rutas), `app.application.queries.parte_del_partido`, `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.match_analysis`, `app.domain.engines.prediccion` (12 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas)
- **Tests (26):** `tests/test_anuncio_sin_pujas.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_cache_por_sync.py`, `tests/test_camel_helper.py`, `tests/test_economy_engine.py`, `tests/test_formato_numeros.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_match_analysis.py`, `tests/test_match_parsers.py`, `tests/test_match_type_helpers.py`, `tests/test_maximo_es_el_mejor_partido.py`, `tests/test_parte_del_partido.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_prediccion_liga.py`, `tests/test_proximo_partido_liga.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_sede.py`, `tests/test_tacticas.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_weekly.py`

### `/league`

- **Página:** [frontend/src/pages/LeaguePage.tsx](../frontend/src/pages/LeaguePage.tsx) (1769 líneas)
- **Componentes y hooks suyos (22):**
  - [frontend/src/charts/Chart.tsx](../frontend/src/charts/Chart.tsx)
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/BarraDePrediccion.tsx](../frontend/src/components/BarraDePrediccion.tsx)
  - [frontend/src/components/DataTable.tsx](../frontend/src/components/DataTable.tsx)
  - [frontend/src/components/EnlaceATransparencia.tsx](../frontend/src/components/EnlaceATransparencia.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PitchField.tsx](../frontend/src/components/PitchField.tsx)
  - [frontend/src/components/PitchZoneMethodSelector.tsx](../frontend/src/components/PitchZoneMethodSelector.tsx)
  - [frontend/src/components/SplitSelector.tsx](../frontend/src/components/SplitSelector.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/components/TsiHistogramPanel.tsx](../frontend/src/components/TsiHistogramPanel.tsx)
  - [frontend/src/components/pitchZoneMethods.ts](../frontend/src/components/pitchZoneMethods.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/liga.ts](../frontend/src/hooks/useTeam/liga.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTheme.ts](../frontend/src/hooks/useTheme.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/pages/SimularJornada.tsx](../frontend/src/pages/SimularJornada.tsx)
  - [frontend/src/utils/abreviaturas.ts](../frontend/src/utils/abreviaturas.ts)
- **Pide a `api.`:** `league`, `leagueComparison`, `leagueTeamOfWeek`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/liga.ts](../frontend/src/services/api/liga.ts)
- **Rutas HTTP:** `/teams/:x/league`, `/teams/:x/league/comparison`, `/teams/:x/league/team-of-the-week`
- **Endpoints:** [backend/app/api/v1/endpoints/league.py](../backend/app/api/v1/endpoints/league.py)
- **Aplicación:** `app.application.commands.sync_team` (7 rutas), `app.application.commands.sync_team.comun` (7 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.alineacion_enviada` (7 rutas), `app.application.queries.flor_de_fuerza`, `app.application.queries.league`, `app.application.queries.lo_dicho` (7 rutas), `app.application.queries.nombre_del_torneo` (5 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.prediccion_liga` (7 rutas), `app.application.queries.promocion`, `app.application.queries.squad` (24 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.prediccion` (12 rutas), `app.domain.engines.rival_scouting` (7 rutas), `app.domain.engines.season_simulator` (5 rutas), `app.domain.engines.semilla` (6 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.engines.team_of_the_week`, `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas)
- **Infraestructura:** `app.infrastructure.chpp.client` (8 rutas), `app.infrastructure.chpp.parsers` (7 rutas), `app.infrastructure.security.tokens` (7 rutas)
- **Tests (81):** `tests/test_alertas_del_reloj.py`, `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_cache_por_sync.py`, `tests/test_camel_helper.py`, `tests/test_cantera_por_equipo.py`, `tests/test_changes_history.py`, `tests/test_chpp_client_conexion.py`, `tests/test_clases_de_jugador.py`, `tests/test_closing_the_formula.py`, `tests/test_cup_endpoint.py`, `tests/test_dashboard_query.py`, `tests/test_desbloqueo_de_habilidades.py`, `tests/test_entrenador_se_lee.py`, `tests/test_entrenador_y_etapas.py`, `tests/test_entrenamiento_completo.py`, `tests/test_experience_calibration_api.py`, `tests/test_flor_de_fuerza.py`, `tests/test_formato_numeros.py`, `tests/test_historial_con_reemplazo.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_insights_endpoint.py`, `tests/test_jornadas_ya_jugadas.py`, `tests/test_lados_del_carril.py`, `tests/test_league_comparison_endpoint.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_liga_recien_ascendido.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_maximo_es_el_mejor_partido.py`, `tests/test_metodo_de_resumen.py`, `tests/test_minutos_de_seleccion.py`, `tests/test_minutos_del_partido.py`, `tests/test_ojeadores.py`, `tests/test_parser_transfersearch.py`, `tests/test_parte_del_partido.py`, `tests/test_partidos_ajenos_sin_ficha.py`, `tests/test_player_balance.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_prediccion_liga.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_liga.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rival_scouting.py`, `tests/test_rivals_endpoint.py`, `tests/test_rotar_alineaciones.py`, `tests/test_season_simulator.py`, `tests/test_sede.py`, `tests/test_squad_last_match_recency.py`, `tests/test_sync_corte_de_base.py`, `tests/test_sync_diff_integration.py`, `tests/test_sync_endpoint_auth.py`, `tests/test_sync_flow.py`, `tests/test_tacticas.py`, `tests/test_team_isolation.py`, `tests/test_team_of_the_week.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_token_encryption.py`, `tests/test_training_forecast_endpoint.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weather.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`, `tests/test_youth_parser.py`

### `/cup`

- **Página:** [frontend/src/pages/CupPage.tsx](../frontend/src/pages/CupPage.tsx) (1236 líneas)
- **Componentes y hooks suyos (16):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/BarraDePrediccion.tsx](../frontend/src/components/BarraDePrediccion.tsx)
  - [frontend/src/components/DataTable.tsx](../frontend/src/components/DataTable.tsx)
  - [frontend/src/components/EnlaceATransparencia.tsx](../frontend/src/components/EnlaceATransparencia.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PitchZoneMethodSelector.tsx](../frontend/src/components/PitchZoneMethodSelector.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/components/pitchZoneMethods.ts](../frontend/src/components/pitchZoneMethods.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/copa.ts](../frontend/src/hooks/useTeam/copa.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/abreviaturas.ts](../frontend/src/utils/abreviaturas.ts)
- **Pide a `api.`:** `cup`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/copa.ts](../frontend/src/services/api/copa.ts)
- **Rutas HTTP:** `/teams/:x/cup`
- **Endpoints:** [backend/app/api/v1/endpoints/cup.py](../backend/app/api/v1/endpoints/cup.py)
- **Aplicación:** `app.application.commands.partidos_de_rivales` (5 rutas), `app.application.commands.sync_team` (7 rutas), `app.application.commands.sync_team.comun` (7 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.alineacion_enviada` (7 rutas), `app.application.queries.lo_dicho` (7 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.prediccion_liga` (7 rutas), `app.application.queries.proximo_partido` (6 rutas), `app.application.queries.rotar_alineaciones` (5 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.aporte_por_zona` (5 rutas), `app.domain.engines.arena_engine` (5 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.lesiones` (6 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.match_analysis`, `app.domain.engines.next_match_analysis` (5 rutas), `app.domain.engines.plazas_de_entrenamiento` (6 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.prediccion` (12 rutas), `app.domain.engines.rival_scouting` (7 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.engines.taquilla`, `app.domain.engines.team_rating_engine` (8 rutas), `app.domain.engines.youth_training_plan` (9 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas)
- **Infraestructura:** `app.infrastructure.chpp.client` (8 rutas), `app.infrastructure.chpp.parsers` (7 rutas), `app.infrastructure.security.tokens` (7 rutas)
- **Tests (92):** `tests/test_alertas_del_reloj.py`, `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_arena_engine.py`, `tests/test_arena_query.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_cache_por_sync.py`, `tests/test_camel_helper.py`, `tests/test_cantera_por_equipo.py`, `tests/test_changes_history.py`, `tests/test_chpp_client_conexion.py`, `tests/test_cinco_de_la_clase_que_se_mira.py`, `tests/test_clases_de_jugador.py`, `tests/test_closing_the_formula.py`, `tests/test_copa_de_esta_temporada.py`, `tests/test_cup_endpoint.py`, `tests/test_dashboard_query.py`, `tests/test_desbloqueo_de_habilidades.py`, `tests/test_economy_engine.py`, `tests/test_entrenador_se_lee.py`, `tests/test_entrenador_y_etapas.py`, `tests/test_entrenamiento_completo.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_formatting.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_insights_endpoint.py`, `tests/test_lados_del_carril.py`, `tests/test_league_comparison_endpoint.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineas_de_entrenamiento.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_analysis.py`, `tests/test_match_type_helpers.py`, `tests/test_maximo_es_el_mejor_partido.py`, `tests/test_mayor_tsi_del_rival.py`, `tests/test_mercado_resolucion.py`, `tests/test_middleware_idioma.py`, `tests/test_minutos_de_seleccion.py`, `tests/test_minutos_del_partido.py`, `tests/test_next_match_analysis.py`, `tests/test_ojeadores.py`, `tests/test_parser_transfersearch.py`, `tests/test_parte_del_partido.py`, `tests/test_partidos_ajenos_sin_ficha.py`, `tests/test_partidos_de_rivales.py`, `tests/test_plan_de_entrenamiento.py`, `tests/test_player_balance.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_prediccion_liga.py`, `tests/test_preparacion_del_rival.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_liga.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rival_scouting.py`, `tests/test_rivals_endpoint.py`, `tests/test_rivals_most_recent.py`, `tests/test_rotar_alineaciones.py`, `tests/test_sede.py`, `tests/test_squad_last_match_recency.py`, `tests/test_sync_corte_de_base.py`, `tests/test_sync_diff.py`, `tests/test_sync_diff_integration.py`, `tests/test_sync_endpoint_auth.py`, `tests/test_sync_flow.py`, `tests/test_tacticas.py`, `tests/test_taquilla_del_partido.py`, `tests/test_team_isolation.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_token_encryption.py`, `tests/test_training_forecast_endpoint.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weather.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`, `tests/test_youth_parser.py`

### `/rivals`

- **Página:** [frontend/src/pages/RivalPickerPage.tsx](../frontend/src/pages/RivalPickerPage.tsx) (351 líneas)
- **Componentes y hooks suyos (12):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/DataTable.tsx](../frontend/src/components/DataTable.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/copa.ts](../frontend/src/hooks/useTeam/copa.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/liga.ts](../frontend/src/hooks/useTeam/liga.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/abreviaturas.ts](../frontend/src/utils/abreviaturas.ts)
- **Pide a `api.`:** `cup`, `league`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/copa.ts](../frontend/src/services/api/copa.ts), [frontend/src/services/api/liga.ts](../frontend/src/services/api/liga.ts)
- **Rutas HTTP:** `/teams/:x/cup`, `/teams/:x/league`
- **Endpoints:** [backend/app/api/v1/endpoints/cup.py](../backend/app/api/v1/endpoints/cup.py), [backend/app/api/v1/endpoints/league.py](../backend/app/api/v1/endpoints/league.py)
- **Aplicación:** `app.application.commands.partidos_de_rivales` (5 rutas), `app.application.commands.sync_team` (7 rutas), `app.application.commands.sync_team.comun` (7 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.alineacion_enviada` (7 rutas), `app.application.queries.league`, `app.application.queries.lo_dicho` (7 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.prediccion_liga` (7 rutas), `app.application.queries.promocion`, `app.application.queries.proximo_partido` (6 rutas), `app.application.queries.rotar_alineaciones` (5 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.aporte_por_zona` (5 rutas), `app.domain.engines.arena_engine` (5 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.lesiones` (6 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.match_analysis`, `app.domain.engines.next_match_analysis` (5 rutas), `app.domain.engines.plazas_de_entrenamiento` (6 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.prediccion` (12 rutas), `app.domain.engines.rival_scouting` (7 rutas), `app.domain.engines.season_simulator` (5 rutas), `app.domain.engines.semilla` (6 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.engines.taquilla`, `app.domain.engines.team_rating_engine` (8 rutas), `app.domain.engines.youth_training_plan` (9 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas)
- **Infraestructura:** `app.infrastructure.chpp.client` (8 rutas), `app.infrastructure.chpp.parsers` (7 rutas), `app.infrastructure.security.tokens` (7 rutas)
- **Tests (96):** `tests/test_alertas_del_reloj.py`, `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_arena_engine.py`, `tests/test_arena_query.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_cache_por_sync.py`, `tests/test_camel_helper.py`, `tests/test_cantera_por_equipo.py`, `tests/test_changes_history.py`, `tests/test_chpp_client_conexion.py`, `tests/test_cinco_de_la_clase_que_se_mira.py`, `tests/test_clases_de_jugador.py`, `tests/test_closing_the_formula.py`, `tests/test_copa_de_esta_temporada.py`, `tests/test_cup_endpoint.py`, `tests/test_dashboard_query.py`, `tests/test_desbloqueo_de_habilidades.py`, `tests/test_economy_engine.py`, `tests/test_entrenador_se_lee.py`, `tests/test_entrenador_y_etapas.py`, `tests/test_entrenamiento_completo.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_formatting.py`, `tests/test_historial_con_reemplazo.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_insights_endpoint.py`, `tests/test_lados_del_carril.py`, `tests/test_league_comparison_endpoint.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_liga_recien_ascendido.py`, `tests/test_lineas_de_entrenamiento.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_analysis.py`, `tests/test_match_type_helpers.py`, `tests/test_maximo_es_el_mejor_partido.py`, `tests/test_mayor_tsi_del_rival.py`, `tests/test_mercado_resolucion.py`, `tests/test_metodo_de_resumen.py`, `tests/test_middleware_idioma.py`, `tests/test_minutos_de_seleccion.py`, `tests/test_minutos_del_partido.py`, `tests/test_next_match_analysis.py`, `tests/test_ojeadores.py`, `tests/test_parser_transfersearch.py`, `tests/test_parte_del_partido.py`, `tests/test_partidos_ajenos_sin_ficha.py`, `tests/test_partidos_de_rivales.py`, `tests/test_plan_de_entrenamiento.py`, `tests/test_player_balance.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_prediccion_liga.py`, `tests/test_preparacion_del_rival.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_liga.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rival_scouting.py`, `tests/test_rivals_endpoint.py`, `tests/test_rivals_most_recent.py`, `tests/test_rotar_alineaciones.py`, `tests/test_season_simulator.py`, `tests/test_sede.py`, `tests/test_squad_last_match_recency.py`, `tests/test_sync_corte_de_base.py`, `tests/test_sync_diff.py`, `tests/test_sync_diff_integration.py`, `tests/test_sync_endpoint_auth.py`, `tests/test_sync_flow.py`, `tests/test_tacticas.py`, `tests/test_taquilla_del_partido.py`, `tests/test_team_isolation.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_token_encryption.py`, `tests/test_training_forecast_endpoint.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weather.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`, `tests/test_youth_parser.py`

### `/rivals/:rivalHtTeamId`

- **Página:** [frontend/src/pages/RivalPage.tsx](../frontend/src/pages/RivalPage.tsx) (1689 líneas)
- **Componentes y hooks suyos (22):**
  - [frontend/src/charts/Chart.tsx](../frontend/src/charts/Chart.tsx)
  - [frontend/src/charts/chartOptions.ts](../frontend/src/charts/chartOptions.ts)
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/BarraDePrediccion.tsx](../frontend/src/components/BarraDePrediccion.tsx)
  - [frontend/src/components/DataTable.tsx](../frontend/src/components/DataTable.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PitchField.tsx](../frontend/src/components/PitchField.tsx)
  - [frontend/src/components/PitchZoneMethodSelector.tsx](../frontend/src/components/PitchZoneMethodSelector.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/components/TsiHistogramPanel.tsx](../frontend/src/components/TsiHistogramPanel.tsx)
  - [frontend/src/components/pitchZoneMethods.ts](../frontend/src/components/pitchZoneMethods.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/usePersistido.ts](../frontend/src/hooks/usePersistido.ts)
  - [frontend/src/hooks/useTeam/dashboard.ts](../frontend/src/hooks/useTeam/dashboard.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/rivales.ts](../frontend/src/hooks/useTeam/rivales.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/abreviaturas.ts](../frontend/src/utils/abreviaturas.ts)
  - [frontend/src/utils/puestoEnCancha.ts](../frontend/src/utils/puestoEnCancha.ts)
- **Pide a `api.`:** `dashboard`, `rivalScouting`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/dashboard.ts](../frontend/src/services/api/dashboard.ts), [frontend/src/services/api/rivales.ts](../frontend/src/services/api/rivales.ts)
- **Rutas HTTP:** `/teams/:x/dashboard`, `/teams/:x/rivals/:x/scouting`
- **Endpoints:** [backend/app/api/v1/endpoints/rivals.py](../backend/app/api/v1/endpoints/rivals.py), [backend/app/api/v1/endpoints/teams/dashboard.py](../backend/app/api/v1/endpoints/teams/dashboard.py)
- **Aplicación:** `app.application.commands.partidos_de_rivales` (5 rutas), `app.application.commands.sync_team` (7 rutas), `app.application.commands.sync_team.comun` (7 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.alineacion_enviada` (7 rutas), `app.application.queries.dashboard` (5 rutas), `app.application.queries.economy` (8 rutas), `app.application.queries.lo_dicho` (7 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.post_match_training` (7 rutas), `app.application.queries.prediccion_liga` (7 rutas), `app.application.queries.proximo_partido` (6 rutas), `app.application.queries.rotar_alineaciones` (5 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.training_context` (9 rutas), `app.application.queries.training_squad` (6 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.aporte_por_zona` (5 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.lesiones` (6 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.loyalty_engine` (8 rutas), `app.domain.engines.minutos_del_partido` (7 rutas), `app.domain.engines.next_match_analysis` (5 rutas), `app.domain.engines.plazas_de_entrenamiento` (6 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.prediccion` (12 rutas), `app.domain.engines.rival_scouting` (7 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.engines.team_rating_engine` (8 rutas), `app.domain.engines.training_engine` (9 rutas), `app.domain.engines.youth_training_plan` (9 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas), `app.domain.value_objects.stamina_reference` (9 rutas)
- **Infraestructura:** `app.infrastructure.chpp.client` (8 rutas), `app.infrastructure.chpp.parsers` (7 rutas), `app.infrastructure.security.tokens` (7 rutas)
- **Tests (97):** `tests/test_alertas_del_reloj.py`, `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_aprovechamiento.py`, `tests/test_arena_query.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_cache_por_sync.py`, `tests/test_camel_helper.py`, `tests/test_cantera_por_equipo.py`, `tests/test_changes_history.py`, `tests/test_chpp_client_conexion.py`, `tests/test_cinco_de_la_clase_que_se_mira.py`, `tests/test_clases_de_jugador.py`, `tests/test_closing_the_formula.py`, `tests/test_cup_endpoint.py`, `tests/test_dashboard_query.py`, `tests/test_desbloqueo_de_habilidades.py`, `tests/test_economy_engine.py`, `tests/test_economy_query.py`, `tests/test_entrenador_se_lee.py`, `tests/test_entrenador_y_etapas.py`, `tests/test_entrenamiento_completo.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_formatting.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_insights_endpoint.py`, `tests/test_lados_del_carril.py`, `tests/test_league_comparison_endpoint.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineas_de_entrenamiento.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_loyalty_engine.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_maximo_es_el_mejor_partido.py`, `tests/test_mayor_tsi_del_rival.py`, `tests/test_mercado_resolucion.py`, `tests/test_middleware_idioma.py`, `tests/test_minutos_de_seleccion.py`, `tests/test_minutos_del_partido.py`, `tests/test_next_match_analysis.py`, `tests/test_ojeadores.py`, `tests/test_parser_transfersearch.py`, `tests/test_parte_del_partido.py`, `tests/test_partidos_ajenos_sin_ficha.py`, `tests/test_partidos_de_rivales.py`, `tests/test_paso_del_mercado.py`, `tests/test_plan_de_entrenamiento.py`, `tests/test_player_balance.py`, `tests/test_player_detail_endpoint.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_prediccion_liga.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_liga.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rival_scouting.py`, `tests/test_rivals_endpoint.py`, `tests/test_rivals_most_recent.py`, `tests/test_rotar_alineaciones.py`, `tests/test_sede.py`, `tests/test_squad_last_match_recency.py`, `tests/test_stamina_reference.py`, `tests/test_stats.py`, `tests/test_sync_corte_de_base.py`, `tests/test_sync_diff.py`, `tests/test_sync_diff_integration.py`, `tests/test_sync_endpoint_auth.py`, `tests/test_sync_flow.py`, `tests/test_tacticas.py`, `tests/test_team_isolation.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_token_encryption.py`, `tests/test_training_engine.py`, `tests/test_training_forecast_endpoint.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weather.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`, `tests/test_youth_parser.py`

### `/economy`

- **Página:** [frontend/src/pages/EconomyPage.tsx](../frontend/src/pages/EconomyPage.tsx) (1289 líneas)
- **Componentes y hooks suyos (16):**
  - [frontend/src/charts/Chart.tsx](../frontend/src/charts/Chart.tsx)
  - [frontend/src/charts/chartOptions.ts](../frontend/src/charts/chartOptions.ts)
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/DateRangeFilter.tsx](../frontend/src/components/DateRangeFilter.tsx)
  - [frontend/src/components/EnlaceATransparencia.tsx](../frontend/src/components/EnlaceATransparencia.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/components/ValoracionDelEquipo.tsx](../frontend/src/components/ValoracionDelEquipo.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/economia.ts](../frontend/src/hooks/useTeam/economia.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/plantilla.ts](../frontend/src/hooks/useTeam/plantilla.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
- **Pide a `api.`:** `economy`, `preciosComparables`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/economia.ts](../frontend/src/services/api/economia.ts), [frontend/src/services/api/transferencias.ts](../frontend/src/services/api/transferencias.ts)
- **Rutas HTTP:** `/teams/:x/economy`, `/teams/:x/precios-comparables`
- **Endpoints:** [backend/app/api/v1/endpoints/economy.py](../backend/app/api/v1/endpoints/economy.py), [backend/app/api/v1/endpoints/precio_comparable.py](../backend/app/api/v1/endpoints/precio_comparable.py)
- **Aplicación:** `app.application.commands.mercado_comparable` (12 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.economy` (8 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.precio_comparable` (12 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.criterios_hattrick` (12 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.mercado_comparable` (12 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.semilla` (6 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas)
- **Tests (46):** `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_asignacion_optima.py`, `tests/test_busqueda_de_comparables.py`, `tests/test_cache_por_sync.py`, `tests/test_camel_helper.py`, `tests/test_changes_history.py`, `tests/test_clases_de_jugador.py`, `tests/test_criterios_hattrick.py`, `tests/test_dashboard_query.py`, `tests/test_economy_engine.py`, `tests/test_economy_query.py`, `tests/test_formato_numeros.py`, `tests/test_formatting.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_lados_del_carril.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_mercado_comparable.py`, `tests/test_mercado_peticiones.py`, `tests/test_mercado_resolucion.py`, `tests/test_mercado_una_subasta_una_fila.py`, `tests/test_middleware_idioma.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_proximo_partido.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rotar_alineaciones.py`, `tests/test_semana_en_curso_tras_el_cierre.py`, `tests/test_squad_last_match_recency.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_timeseries_modelos_nuevos.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/arena`

- **Página:** [frontend/src/pages/ArenaPage.tsx](../frontend/src/pages/ArenaPage.tsx) (513 líneas)
- **Componentes y hooks suyos (13):**
  - [frontend/src/charts/Chart.tsx](../frontend/src/charts/Chart.tsx)
  - [frontend/src/charts/colors.ts](../frontend/src/charts/colors.ts)
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/estadio.ts](../frontend/src/hooks/useTeam/estadio.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTheme.ts](../frontend/src/hooks/useTheme.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
- **Pide a `api.`:** `arena`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/estadio.ts](../frontend/src/services/api/estadio.ts)
- **Rutas HTTP:** `/teams/:x/arena`
- **Endpoints:** [backend/app/api/v1/endpoints/arena.py](../backend/app/api/v1/endpoints/arena.py)
- **Aplicación:** `app.application.queries.arena`, `app.application.queries.nombre_del_torneo` (5 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines.arena_engine` (5 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.value_objects.ht_constants` (30 rutas)
- **Tests (12):** `tests/test_anuncio_sin_pujas.py`, `tests/test_arena_engine.py`, `tests/test_arena_query.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_camel_helper.py`, `tests/test_economy_engine.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_match_type_helpers.py`, `tests/test_prediccion_engine.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_transparencia.py`, `tests/test_weekly.py`

### `/insights`

- **Página:** [frontend/src/pages/InsightsPage.tsx](../frontend/src/pages/InsightsPage.tsx) (200 líneas)
- **Componentes y hooks suyos (12):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/Insights.tsx](../frontend/src/components/Insights.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PrecioDeEquilibrio.tsx](../frontend/src/components/PrecioDeEquilibrio.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFocoDeLista.ts](../frontend/src/hooks/useFocoDeLista.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/alertas.ts](../frontend/src/hooks/useTeam/alertas.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
- **Pide a `api.`:** `archiveInsight`, `archivedInsights`, `insights`, `restoreInsight`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/alertas.ts](../frontend/src/services/api/alertas.ts)
- **Rutas HTTP:** `/teams/:x/insights`, `/teams/:x/insights/:x/archive`, `/teams/:x/insights/archived`
- **Endpoints:** [backend/app/api/v1/endpoints/analysis/alertas.py](../backend/app/api/v1/endpoints/analysis/alertas.py)
- **Aplicación:** `app.application.commands.mercado_comparable` (12 rutas), `app.application.commands.sync_team` (7 rutas), `app.application.commands.sync_team.comun` (7 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.academy`, `app.application.queries.alertas_de_cierre`, `app.application.queries.alineacion_enviada` (7 rutas), `app.application.queries.aprovechamiento`, `app.application.queries.arena`, `app.application.queries.cambios_de_clase`, `app.application.queries.clases_de_jugador` (9 rutas), `app.application.queries.cruces_de_equilibrio`, `app.application.queries.economy` (8 rutas), `app.application.queries.league`, `app.application.queries.lo_dicho` (7 rutas), `app.application.queries.nombre_del_torneo` (5 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.post_match_training` (7 rutas), `app.application.queries.precio_comparable` (12 rutas), `app.application.queries.prediccion_liga` (7 rutas), `app.application.queries.promocion`, `app.application.queries.proximo_partido` (6 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.team_overview` (5 rutas), `app.application.queries.training_context` (9 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.academy_engine`, `app.domain.engines.arena_engine` (5 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.career_stage_engine` (9 rutas), `app.domain.engines.clases_de_jugador` (9 rutas), `app.domain.engines.criterios_hattrick` (12 rutas), `app.domain.engines.cruces_de_equilibrio`, `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.ex_player_watch`, `app.domain.engines.insights`, `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.mercado_comparable` (12 rutas), `app.domain.engines.minutos_del_partido` (7 rutas), `app.domain.engines.player_balance` (11 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.prediccion` (12 rutas), `app.domain.engines.pricing_engine` (9 rutas), `app.domain.engines.rival_scouting` (7 rutas), `app.domain.engines.salary_model` (11 rutas), `app.domain.engines.season_simulator` (5 rutas), `app.domain.engines.semilla` (6 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.engines.training_engine` (9 rutas), `app.domain.engines.youth_training_plan` (9 rutas), `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas), `app.domain.value_objects.stamina_reference` (9 rutas)
- **Infraestructura:** `app.infrastructure.chpp.client` (8 rutas), `app.infrastructure.chpp.parsers` (7 rutas), `app.infrastructure.security.tokens` (7 rutas)
- **Tests (115):** `tests/test_academy_comparativa.py`, `tests/test_academy_engine.py`, `tests/test_academy_training_plan_contract.py`, `tests/test_alertas_de_cierre.py`, `tests/test_alertas_del_reloj.py`, `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_aprovechamiento.py`, `tests/test_arena_engine.py`, `tests/test_arena_query.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_avisos_del_autor.py`, `tests/test_busqueda_de_comparables.py`, `tests/test_cache_por_sync.py`, `tests/test_cambios_de_clase.py`, `tests/test_cantera_por_equipo.py`, `tests/test_career_stage_engine.py`, `tests/test_changes_history.py`, `tests/test_chpp_client_conexion.py`, `tests/test_clases_de_jugador.py`, `tests/test_closing_the_formula.py`, `tests/test_criterios_hattrick.py`, `tests/test_cruces_de_equilibrio.py`, `tests/test_cup_endpoint.py`, `tests/test_dashboard_query.py`, `tests/test_desbloqueo_de_habilidades.py`, `tests/test_economy_engine.py`, `tests/test_economy_query.py`, `tests/test_entrenador_se_lee.py`, `tests/test_entrenador_y_etapas.py`, `tests/test_entrenamiento_completo.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_formatting.py`, `tests/test_historial_con_reemplazo.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_insights.py`, `tests/test_insights_endpoint.py`, `tests/test_lados_del_carril.py`, `tests/test_league_comparison_endpoint.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_liga_recien_ascendido.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_maximo_es_el_mejor_partido.py`, `tests/test_mercado_comparable.py`, `tests/test_mercado_peticiones.py`, `tests/test_mercado_rechazado.py`, `tests/test_mercado_resolucion.py`, `tests/test_mercado_una_subasta_una_fila.py`, `tests/test_metodo_de_resumen.py`, `tests/test_metodo_ocho.py`, `tests/test_middleware_idioma.py`, `tests/test_minutos_de_seleccion.py`, `tests/test_minutos_del_partido.py`, `tests/test_ojeadores.py`, `tests/test_parametros_juveniles.py`, `tests/test_parser_transfersearch.py`, `tests/test_parte_del_partido.py`, `tests/test_partidos_ajenos_sin_ficha.py`, `tests/test_paso_del_mercado.py`, `tests/test_plan_de_entrenamiento.py`, `tests/test_player_balance.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_prediccion_liga.py`, `tests/test_previous_club_bonus.py`, `tests/test_pricing_engine.py`, `tests/test_prioridad_de_entrenamiento.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_liga.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rivals_endpoint.py`, `tests/test_rotar_alineaciones.py`, `tests/test_salary_model.py`, `tests/test_season_simulator.py`, `tests/test_sede.py`, `tests/test_simulacion_de_venta.py`, `tests/test_squad_last_match_recency.py`, `tests/test_stamina_reference.py`, `tests/test_stats.py`, `tests/test_stint_edit.py`, `tests/test_sync_corte_de_base.py`, `tests/test_sync_diff_integration.py`, `tests/test_sync_endpoint_auth.py`, `tests/test_sync_flow.py`, `tests/test_tacticas.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_token_encryption.py`, `tests/test_training_engine.py`, `tests/test_training_forecast_endpoint.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_ultimo_entrenamiento.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weather.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`, `tests/test_youth_parser.py`, `tests/test_youth_skill_score.py`

### `/sync`

- **Página:** [frontend/src/pages/SyncPage.tsx](../frontend/src/pages/SyncPage.tsx) (199 líneas)
- **Componentes y hooks suyos (15):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/SyncChangesFeed.tsx](../frontend/src/components/SyncChangesFeed.tsx)
  - [frontend/src/components/SyncProgressPanel.tsx](../frontend/src/components/SyncProgressPanel.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useSincronizacion.ts](../frontend/src/hooks/useSincronizacion.ts)
  - [frontend/src/hooks/useTeam/dashboard.ts](../frontend/src/hooks/useTeam/dashboard.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/sincronizacion.ts](../frontend/src/hooks/useTeam/sincronizacion.ts)
  - [frontend/src/i18n/glosario.ts](../frontend/src/i18n/glosario.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/jugadoresQueCambiaron.ts](../frontend/src/utils/jugadoresQueCambiaron.ts)
- **Pide a `api.`:** `dashboard`, `syncChanges`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/dashboard.ts](../frontend/src/services/api/dashboard.ts), [frontend/src/services/api/sincronizacion.ts](../frontend/src/services/api/sincronizacion.ts)
- **Rutas HTTP:** `/teams/:x/dashboard`, `/teams/:x/sync/changes`
- **Endpoints:** [backend/app/api/v1/endpoints/teams/cambios.py](../backend/app/api/v1/endpoints/teams/cambios.py), [backend/app/api/v1/endpoints/teams/dashboard.py](../backend/app/api/v1/endpoints/teams/dashboard.py)
- **Aplicación:** `app.application.commands.mercado_comparable` (12 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.cruces_de_equilibrio`, `app.application.queries.dashboard` (5 rutas), `app.application.queries.economy` (8 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.post_match_training` (7 rutas), `app.application.queries.precio_comparable` (12 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.sync_comparison`, `app.application.queries.training_context` (9 rutas), `app.application.queries.training_squad` (6 rutas), `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.criterios_hattrick` (12 rutas), `app.domain.engines.cruces_de_equilibrio`, `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.loyalty_engine` (8 rutas), `app.domain.engines.mercado_comparable` (12 rutas), `app.domain.engines.minutos_del_partido` (7 rutas), `app.domain.engines.movimiento_de_valor`, `app.domain.engines.player_balance` (11 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.salary_model` (11 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.engines.sync_diff`, `app.domain.engines.training_engine` (9 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas), `app.domain.value_objects.stamina_reference` (9 rutas)
- **Tests (72):** `tests/test_alertas_de_cierre.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_aprovechamiento.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_busqueda_de_comparables.py`, `tests/test_cache_por_sync.py`, `tests/test_cambios_academia_profundo.py`, `tests/test_cambios_del_ultimo_sync.py`, `tests/test_cambios_juveniles.py`, `tests/test_changes_history.py`, `tests/test_closing_the_formula.py`, `tests/test_criterios_hattrick.py`, `tests/test_cruces_de_equilibrio.py`, `tests/test_dashboard_query.py`, `tests/test_economy_engine.py`, `tests/test_economy_query.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_formatting.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_insights.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_loyalty_engine.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_mercado_comparable.py`, `tests/test_mercado_peticiones.py`, `tests/test_mercado_resolucion.py`, `tests/test_mercado_una_subasta_una_fila.py`, `tests/test_middleware_idioma.py`, `tests/test_minutos_del_partido.py`, `tests/test_movimiento_de_valor.py`, `tests/test_parte_del_partido.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_player_detail_endpoint.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_previous_club_bonus.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rotar_alineaciones.py`, `tests/test_salary_model.py`, `tests/test_salida_de_un_juvenil.py`, `tests/test_simulacion_de_venta.py`, `tests/test_squad_last_match_recency.py`, `tests/test_stamina_reference.py`, `tests/test_stats.py`, `tests/test_stint_edit.py`, `tests/test_sync_comparison.py`, `tests/test_sync_diff.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_training_engine.py`, `tests/test_training_squad.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/news`

- **Página:** [frontend/src/pages/SyncChangesPage.tsx](../frontend/src/pages/SyncChangesPage.tsx) (889 líneas)
- **Componentes y hooks suyos (29):**
  - [frontend/src/components/AvisoDelBarrido.tsx](../frontend/src/components/AvisoDelBarrido.tsx)
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/BotonDeBorrado.tsx](../frontend/src/components/BotonDeBorrado.tsx)
  - [frontend/src/components/GroupedPlayerChanges.tsx](../frontend/src/components/GroupedPlayerChanges.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/ParteDelPartido.tsx](../frontend/src/components/ParteDelPartido.tsx)
  - [frontend/src/components/PlayerLink.tsx](../frontend/src/components/PlayerLink.tsx)
  - [frontend/src/components/PrecioDeEquilibrio.tsx](../frontend/src/components/PrecioDeEquilibrio.tsx)
  - [frontend/src/components/SyncChangesFeed.tsx](../frontend/src/components/SyncChangesFeed.tsx)
  - [frontend/src/components/SyncComparisonReport.tsx](../frontend/src/components/SyncComparisonReport.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/components/YouthChanges.tsx](../frontend/src/components/YouthChanges.tsx)
  - [frontend/src/components/clases/CambiosDeClase.tsx](../frontend/src/components/clases/CambiosDeClase.tsx)
  - [frontend/src/components/clases/clasificaciones.ts](../frontend/src/components/clases/clasificaciones.ts)
  - [frontend/src/components/clases/colores.ts](../frontend/src/components/clases/colores.ts)
  - [frontend/src/components/clases/frases.ts](../frontend/src/components/clases/frases.ts)
  - [frontend/src/config/flags.ts](../frontend/src/config/flags.ts)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/hooks/useTeam/partidos.ts](../frontend/src/hooks/useTeam/partidos.ts)
  - [frontend/src/hooks/useTeam/plantilla.ts](../frontend/src/hooks/useTeam/plantilla.ts)
  - [frontend/src/hooks/useTeam/resumen.ts](../frontend/src/hooks/useTeam/resumen.ts)
  - [frontend/src/hooks/useTeam/sincronizacion.ts](../frontend/src/hooks/useTeam/sincronizacion.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/etapasDeCarrera.ts](../frontend/src/utils/etapasDeCarrera.ts)
  - [frontend/src/utils/jugadoresQueCambiaron.ts](../frontend/src/utils/jugadoresQueCambiaron.ts)
- **Pide a `api.`:** `changesHistory`, `deleteTransferAttempt`, `lastMatchReport`, `playerClassChanges`, `playerClasses`, `setTimesSeen`, `squad`, `syncChanges`, `transferAttempts`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/clases.ts](../frontend/src/services/api/clases.ts), [frontend/src/services/api/partidos.ts](../frontend/src/services/api/partidos.ts), [frontend/src/services/api/plantilla.ts](../frontend/src/services/api/plantilla.ts), [frontend/src/services/api/sincronizacion.ts](../frontend/src/services/api/sincronizacion.ts), [frontend/src/services/api/transferencias.ts](../frontend/src/services/api/transferencias.ts)
- **Rutas HTTP:** `/teams/:x/changes/history`, `/teams/:x/last-match-report`, `/teams/:x/player-classes`, `/teams/:x/player-classes/changes`, `/teams/:x/squad`, `/teams/:x/sync/changes`, `/teams/:x/transfer-attempts`, `/teams/:x/transfer-attempts/:x`
- **Endpoints:** [backend/app/api/v1/endpoints/analysis/clases.py](../backend/app/api/v1/endpoints/analysis/clases.py), [backend/app/api/v1/endpoints/player_balance.py](../backend/app/api/v1/endpoints/player_balance.py), [backend/app/api/v1/endpoints/teams/cambios.py](../backend/app/api/v1/endpoints/teams/cambios.py), [backend/app/api/v1/endpoints/teams/partidos.py](../backend/app/api/v1/endpoints/teams/partidos.py), [backend/app/api/v1/endpoints/teams/plantilla.py](../backend/app/api/v1/endpoints/teams/plantilla.py)
- **Aplicación:** `app.application.commands.mercado_comparable` (12 rutas), `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.cambios_de_clase`, `app.application.queries.changes_history`, `app.application.queries.clases_de_jugador` (9 rutas), `app.application.queries.cruces_de_equilibrio`, `app.application.queries.parte_del_partido`, `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.precio_comparable` (12 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.sync_comparison`, `app.application.queries.transfer_attempts`, `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.asignacion_optima` (19 rutas), `app.domain.engines.career_stage_engine` (9 rutas), `app.domain.engines.clases_de_jugador` (9 rutas), `app.domain.engines.criterios_hattrick` (12 rutas), `app.domain.engines.cruces_de_equilibrio`, `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.mercado_comparable` (12 rutas), `app.domain.engines.movimiento_de_valor`, `app.domain.engines.player_balance` (11 rutas), `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.pricing_engine` (9 rutas), `app.domain.engines.salary_model` (11 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.engines.sync_diff`, `app.domain.value_objects.formations` (19 rutas), `app.domain.value_objects.formatting` (26 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.ht_time` (15 rutas), `app.domain.value_objects.skill`
- **Tests (74):** `tests/test_age.py`, `tests/test_alertas_de_cierre.py`, `tests/test_alineacion_para_descubrir.py`, `tests/test_anuncio_sin_pujas.py`, `tests/test_asignacion_optima.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_busqueda_de_comparables.py`, `tests/test_cache_por_sync.py`, `tests/test_cambios_academia_profundo.py`, `tests/test_cambios_de_clase.py`, `tests/test_cambios_del_ultimo_sync.py`, `tests/test_cambios_juveniles.py`, `tests/test_camel_helper.py`, `tests/test_career_stage_engine.py`, `tests/test_changes_history.py`, `tests/test_clases_de_jugador.py`, `tests/test_criterios_hattrick.py`, `tests/test_cruces_de_equilibrio.py`, `tests/test_economy_engine.py`, `tests/test_experience_calibration_api.py`, `tests/test_formato_numeros.py`, `tests/test_formatting.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_insights.py`, `tests/test_lados_del_carril.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_mercado_comparable.py`, `tests/test_mercado_peticiones.py`, `tests/test_mercado_resolucion.py`, `tests/test_mercado_una_subasta_una_fila.py`, `tests/test_middleware_idioma.py`, `tests/test_movimiento_de_valor.py`, `tests/test_parte_del_partido.py`, `tests/test_paso_del_mercado.py`, `tests/test_player_balance.py`, `tests/test_player_history.py`, `tests/test_plazas_de_entrenamiento.py`, `tests/test_position_engine.py`, `tests/test_post_match_training.py`, `tests/test_precalentado_en_otro_hilo.py`, `tests/test_prediccion_engine.py`, `tests/test_previous_club_bonus.py`, `tests/test_pricing_engine.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rotar_alineaciones.py`, `tests/test_salary_model.py`, `tests/test_salida_de_un_juvenil.py`, `tests/test_simulacion_de_venta.py`, `tests/test_squad_last_match_recency.py`, `tests/test_stats.py`, `tests/test_stint_edit.py`, `tests/test_sync_comparison.py`, `tests/test_sync_diff.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_training_squad.py`, `tests/test_transfer_attempts.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_arrival.py`, `tests/test_youth_htms.py`

### `/transparency`

- **Página:** [frontend/src/pages/TransparencyPage.tsx](../frontend/src/pages/TransparencyPage.tsx) (948 líneas)
- **Componentes y hooks suyos (17):**
  - [frontend/src/charts/Chart.tsx](../frontend/src/charts/Chart.tsx)
  - [frontend/src/charts/chartOptions.ts](../frontend/src/charts/chartOptions.ts)
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/ContrasteConSubidas.tsx](../frontend/src/components/ContrasteConSubidas.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/useTeam/entrenamiento.ts](../frontend/src/hooks/useTeam/entrenamiento.ts)
  - [frontend/src/hooks/useTeam/index.ts](../frontend/src/hooks/useTeam/index.ts)
  - [frontend/src/hooks/useTeam/jugadores.ts](../frontend/src/hooks/useTeam/jugadores.ts)
  - [frontend/src/hooks/useTeam/modelos.ts](../frontend/src/hooks/useTeam/modelos.ts)
  - [frontend/src/hooks/useTeam/nucleo.ts](../frontend/src/hooks/useTeam/nucleo.ts)
  - [frontend/src/i18n/glosario.ts](../frontend/src/i18n/glosario.ts)
  - [frontend/src/i18n/habilidades.ts](../frontend/src/i18n/habilidades.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
- **Pide a `api.`:** `calculos`, `experienceModel`, `loyaltyModel`, `positionModel`, `trainingFormula`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/entrenamiento.ts](../frontend/src/services/api/entrenamiento.ts), [frontend/src/services/api/jugadores.ts](../frontend/src/services/api/jugadores.ts), [frontend/src/services/api/modelos.ts](../frontend/src/services/api/modelos.ts)
- **Rutas HTTP:** `/teams/:x/experience/calibration`, `/teams/:x/loyalty/model`, `/teams/:x/training/formula`, `/teams/calculos`, `/teams/positions/model`
- **Endpoints:** [backend/app/api/v1/endpoints/analysis/entrenamiento.py](../backend/app/api/v1/endpoints/analysis/entrenamiento.py), [backend/app/api/v1/endpoints/analysis/modelos.py](../backend/app/api/v1/endpoints/analysis/modelos.py), [backend/app/api/v1/endpoints/teams/modelos.py](../backend/app/api/v1/endpoints/teams/modelos.py)
- **Aplicación:** `app.application.dto.dashboard` (24 rutas), `app.application.dto.squad` (24 rutas), `app.application.queries.player_balance` (25 rutas), `app.application.queries.player_history` (15 rutas), `app.application.queries.squad` (24 rutas), `app.application.queries.training_context` (9 rutas), `app.application.queries.transparencia`, `app.application.queries.weekly` (28 rutas)
- **Dominio:** `app.domain.engines` (28 rutas), `app.domain.engines.economy_engine` (24 rutas), `app.domain.engines.experience_engine`, `app.domain.engines.lineup_optimizer` (17 rutas), `app.domain.engines.loyalty_engine` (8 rutas), `app.domain.engines.metodo_ocho`, `app.domain.engines.position_engine` (27 rutas), `app.domain.engines.prediccion` (12 rutas), `app.domain.engines.season_simulator` (5 rutas), `app.domain.engines.stats` (19 rutas), `app.domain.engines.training_engine` (9 rutas), `app.domain.engines.youth_skill_score`, `app.domain.engines.youth_training_plan` (9 rutas), `app.domain.value_objects.ht_constants` (30 rutas), `app.domain.value_objects.stamina_reference` (9 rutas)
- **Tests (44):** `tests/test_aprovechamiento.py`, `tests/test_autopsia_del_partido.py`, `tests/test_aviso_del_amistoso.py`, `tests/test_changes_history.py`, `tests/test_closing_the_formula.py`, `tests/test_economy_engine.py`, `tests/test_experience_calibration_api.py`, `tests/test_experience_engine.py`, `tests/test_holgura_para_vender.py`, `tests/test_ht_constants.py`, `tests/test_htms.py`, `tests/test_league_matches_academy_queries.py`, `tests/test_lineup_optimizer.py`, `tests/test_lo_dicho_de_la_promocion.py`, `tests/test_loyalty_engine.py`, `tests/test_mapa_de_la_plantilla.py`, `tests/test_marca_de_en_venta.py`, `tests/test_match_type_helpers.py`, `tests/test_maximo_es_el_mejor_partido.py`, `tests/test_parte_del_partido.py`, `tests/test_plan_de_entrenamiento.py`, `tests/test_player_balance.py`, `tests/test_player_history.py`, `tests/test_position_engine.py`, `tests/test_prediccion_engine.py`, `tests/test_proximo_partido.py`, `tests/test_proximo_partido_liga.py`, `tests/test_proximo_partido_oficial.py`, `tests/test_recien_llegados_en_la_ventana.py`, `tests/test_rival_de_promocion.py`, `tests/test_rotar_alineaciones.py`, `tests/test_season_simulator.py`, `tests/test_sede.py`, `tests/test_squad_last_match_recency.py`, `tests/test_stats.py`, `tests/test_tacticas.py`, `tests/test_team_overview.py`, `tests/test_team_rating_engine.py`, `tests/test_training_engine.py`, `tests/test_transparencia.py`, `tests/test_ventanas_de_comparacion.py`, `tests/test_veteranos_y_deficit.py`, `tests/test_weekly.py`, `tests/test_youth_htms.py`

### `/wiki`

- **Página:** [frontend/src/pages/WikiPage.tsx](../frontend/src/pages/WikiPage.tsx) (182 líneas)
- **Componentes y hooks suyos (4):**
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/layouts/modulos.ts](../frontend/src/layouts/modulos.ts)
  - [frontend/src/pages/wiki/contenido.ts](../frontend/src/pages/wiki/contenido.ts)
- Sin datos del servidor: esta pantalla no pide nada al backend.

### `/uso`

- **Página:** [frontend/src/pages/UsagePage.tsx](../frontend/src/pages/UsagePage.tsx) (1633 líneas)
- **Componentes y hooks suyos (13):**
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/CountryFlag.tsx](../frontend/src/components/CountryFlag.tsx)
  - [frontend/src/components/Insights.tsx](../frontend/src/components/Insights.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/components/PersonasEnElTiempo.tsx](../frontend/src/components/PersonasEnElTiempo.tsx)
  - [frontend/src/components/Tabs.tsx](../frontend/src/components/Tabs.tsx)
  - [frontend/src/hooks/useConsulta.ts](../frontend/src/hooks/useConsulta.ts)
  - [frontend/src/hooks/useFormat.ts](../frontend/src/hooks/useFormat.ts)
  - [frontend/src/hooks/usePersistido.ts](../frontend/src/hooks/usePersistido.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
  - [frontend/src/utils/countryCodes.ts](../frontend/src/utils/countryCodes.ts)
  - [frontend/src/utils/etiquetasDeUso.ts](../frontend/src/utils/etiquetasDeUso.ts)
- **Pide a `api.`:** `atenderReporte`, `avisos`, `publicarAviso`, `reportes`, `retirarAviso`, `usage`, `usageLog`
- **Donde se escriben esas llamadas:** [frontend/src/services/api/uso.ts](../frontend/src/services/api/uso.ts)
- **Rutas HTTP:** `/avisos`, `/avisos/:x/retirar`, `/feedback`, `/feedback/:x/atendido`, `/usage`, `/usage/log`
- **Endpoints:** [backend/app/api/v1/endpoints/uso.py](../backend/app/api/v1/endpoints/uso.py)
- **Dominio:** `app.domain.engines` (28 rutas)
- **Tests (6):** `tests/test_avisos_del_autor.py`, `tests/test_uso_en_el_tiempo.py`, `tests/test_uso_endpoint.py`, `tests/test_uso_por_pais.py`, `tests/test_uso_por_usuario.py`, `tests/test_uso_registro.py`

### `/autor`

- **Página:** [frontend/src/pages/AutorPage.tsx](../frontend/src/pages/AutorPage.tsx) (331 líneas)
- **Componentes y hooks suyos (7):**
  - [frontend/src/components/ApoyarProyecto.tsx](../frontend/src/components/ApoyarProyecto.tsx)
  - [frontend/src/components/Ayuda.tsx](../frontend/src/components/Ayuda.tsx)
  - [frontend/src/components/ImagenOpcional.tsx](../frontend/src/components/ImagenOpcional.tsx)
  - [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx)
  - [frontend/src/config/apoyo.ts](../frontend/src/config/apoyo.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
- Sin datos del servidor: esta pantalla no pide nada al backend.

### `/*`

- **Página:** [frontend/src/components/Consentimiento.tsx](../frontend/src/components/Consentimiento.tsx) (77 líneas)
- **Componentes y hooks suyos (4):**
  - [frontend/src/config/anuncios.ts](../frontend/src/config/anuncios.ts)
  - [frontend/src/config/consentimiento.ts](../frontend/src/config/consentimiento.ts)
  - [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts)
  - [frontend/src/i18n/tx.ts](../frontend/src/i18n/tx.ts)
- Sin datos del servidor: esta pantalla no pide nada al backend.

## Transversal

Lo que alcanzan 30 de 34 rutas o más. Tocar aquí es tocar
toda la aplicación, así que conviene mirar antes qué rutas dependen de
ello, y correr los tests generales enteros.

- `app.api.deps`
- `app.core.config`
- `app.infrastructure.db`
- `app.infrastructure.db.session`
- `app.infrastructure.security.jwt`

**Tests que cubren esa parte compartida (100):** correrlos al tocarla.

## Qué conviene partir

`coste` es las líneas por el número de pantallas que abren el fichero:
lo que cuesta de verdad no es lo grande que sea, sino lo grande por lo
a menudo que hay que leerlo. Un fichero enorme que sólo lee una
pantalla no estorba; uno mediano que leen veintiséis, sí.

| Coste | Líneas | Pantallas | Fichero |
| --: | --: | --: | --- |
| 40275 | 1611 | 25 | [backend/app/application/queries/player_balance.py](../backend/app/application/queries/player_balance.py) |
| 17532 | 1461 | 12 | [backend/app/domain/engines/criterios_hattrick.py](../backend/app/domain/engines/criterios_hattrick.py) |
| 16416 | 684 | 24 | [backend/app/application/queries/squad.py](../backend/app/application/queries/squad.py) |
| 15600 | 520 | 30 | [backend/app/domain/value_objects/ht_constants.py](../backend/app/domain/value_objects/ht_constants.py) |
| 15528 | 1294 | 12 | [backend/app/domain/engines/mercado_comparable.py](../backend/app/domain/engines/mercado_comparable.py) |
| 13992 | 424 | 33 | [frontend/src/components/Panels.tsx](../frontend/src/components/Panels.tsx) |
| 13560 | 1130 | 12 | [backend/app/domain/engines/prediccion.py](../backend/app/domain/engines/prediccion.py) |
| 13027 | 1861 | 7 | [backend/app/infrastructure/chpp/parsers/__init__.py](../backend/app/infrastructure/chpp/parsers/__init__.py) |
| 12808 | 1601 | 8 | [frontend/src/charts/chartOptions.ts](../frontend/src/charts/chartOptions.ts) |
| 12096 | 1512 | 8 | [backend/app/application/queries/economy.py](../backend/app/application/queries/economy.py) |
| 11976 | 998 | 12 | [backend/app/application/queries/precio_comparable.py](../backend/app/application/queries/precio_comparable.py) |
| 11547 | 1283 | 9 | [backend/app/domain/engines/youth_training_plan.py](../backend/app/domain/engines/youth_training_plan.py) |
| 9860 | 580 | 17 | [backend/app/domain/engines/lineup_optimizer.py](../backend/app/domain/engines/lineup_optimizer.py) |
| 9030 | 602 | 15 | [backend/app/application/queries/player_history.py](../backend/app/application/queries/player_history.py) |
| 7616 | 224 | 34 | [frontend/src/i18n/index.ts](../frontend/src/i18n/index.ts) |
| 7182 | 266 | 27 | [backend/app/domain/engines/position_engine.py](../backend/app/domain/engines/position_engine.py) |
| 7042 | 1006 | 7 | [backend/app/application/queries/post_match_training.py](../backend/app/application/queries/post_match_training.py) |
| 6240 | 520 | 12 | [backend/app/application/commands/mercado_comparable.py](../backend/app/application/commands/mercado_comparable.py) |
| 6216 | 259 | 24 | [backend/app/domain/engines/economy_engine.py](../backend/app/domain/engines/economy_engine.py) |
| 6020 | 215 | 28 | [backend/app/application/queries/weekly.py](../backend/app/application/queries/weekly.py) |
