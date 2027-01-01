import { useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import clsx from "clsx";
import { api, errorMessage } from "../services/api";
import { useDashboard, useSessionProfile } from "../hooks/useTeam";
import { relative } from "../hooks/useFormat";
import {
  useSincronizacion,
  useVigilarSincronizacion,
} from "../hooks/useSincronizacion";
import { tx } from "../i18n/tx";
import { ApoyarProyecto } from "../components/ApoyarProyecto";
import { ReportarFallo } from "../components/ReportarFallo";
import { SelectorDeClub } from "../components/SelectorDeClub";
import { SelectorDeIdioma } from "../components/SelectorDeIdioma";
import { VeloDeEspera } from "../components/VeloDeEspera";
import { ImagenOpcional, SELLO_PROVEEDOR } from "../components/ImagenOpcional";
import { NAV, USO, agrupar, nombreNav, paginaDeRuta } from "./navegacion";
import { SIGUIENTE_TEMA, useTema, type Tema } from "../hooks/useTheme";

function NavigationLinks({ onNavigate }: { onNavigate?: () => void }) {
  // Suscribe el menú al idioma: al cambiarlo se vuelve a pintar.
  const { t } = useTranslation();
  // «Uso» sólo se le enseña al dueño de la instalación. Esconder el enlace no
  // protege nada --el candado vive en el servidor-- pero evita enseñar a los
  // demás una puerta que no van a poder abrir.
  const profile = useSessionProfile();
  const items = profile.data?.user.isAdmin ? [...NAV, USO] : NAV;
  return (
    // El menú es uno de los dos landmarks de navegación de la página --el otro
    // son las migas, que sí se llamaban «Breadcrumb»--. Sin nombre, el menú de
    // verdad era el que aparecía como «navigation» a secas (2026-08-31).
    <>
      {/* Arriba del todo del menú, encima de «Club»: se ve siempre y no
          interrumpe nunca, que es justo lo contrario de una ventana al
          entrar. Sólo aparece con la bandera encendida Y con enlace. */}
      <ApoyarProyecto forma="menu" />
      <nav
        aria-label={t("layout.secciones", "Secciones de Hattrick Lens")}
        className="flex flex-col gap-0.5"
      >
        {agrupar(items).map((grupo) => (
          <div key={grupo.titulo} className="flex flex-col gap-0.5">
            {/* El rótulo se pinta aquí y se REPITE como nombre de la lista de
              abajo; por eso se oculta a la lectura, para no oírlo dos veces.
              Las mayúsculas van por CSS y no en el texto, así que se sigue
              pronunciando «Club» y no «ce-ele-u-be». */}
            <div
              aria-hidden="true"
              className="px-2 pb-1 pt-3 text-[11px] uppercase tracking-wide text-[var(--muted)]"
            >
              {nombreNav(grupo.titulo, grupo.clave)}
            </div>
            {/* Una lista de verdad por grupo: los veinte enlaces eran hermanos
              sueltos, así que la agrupación que se ve --cinco bloques
              temáticos-- no existía para quien no la ve. Con `ul` se oye
              «lista de 6, elemento 3» y se sabe cuánto queda. */}
            <ul
              aria-label={nombreNav(grupo.titulo, grupo.clave)}
              className="flex list-none flex-col gap-0.5"
            >
              {grupo.enlaces.map((item) => (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    onClick={onNavigate}
                    className={({ isActive }) =>
                      clsx(
                        "block rounded-md px-2 py-1.5 text-sm",
                        isActive
                          ? "bg-[var(--accent-soft)] font-medium text-[var(--accent)]"
                          : "text-[var(--muted)] hover:bg-[var(--surface-2)] hover:text-[var(--text)]",
                      )
                    }
                  >
                    {nombreNav(item.label, item.clave)}
                  </NavLink>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </nav>
      {/* AL PIE Y NO FLOTANDO (2026-10-25). Un botón fijo sobre el contenido
          tapa algo en todas las pantallas para servir en una; aquí se
          encuentra cuando se busca, que es cuando hace falta. Y va al final
          del menú a propósito: es una salida, no una sección. */}
      <ReportarFallo />
    </>
  );
}

function ClubNavigation({
  teamName,
  seriesName,
  leagueName,
  onNavigate,
}: {
  teamName?: string;
  seriesName?: string | null;
  leagueName?: string | null;
  onNavigate?: () => void;
}) {
  const { t } = useTranslation();
  return (
    <>
      {/* La versión al lado del nombre, en pequeño. Sirve para una pregunta
          concreta que se hace a diario: «¿esto que estoy mirando ya tiene el
          arreglo?». Por eso lleva también el commit --la versión dice qué
          release es, el commit dice qué código hay delante-- y por eso va
          donde siempre se mira, no escondida en una pantalla de ajustes.

          `title` con las dos cosas separadas: a 10 píxeles el commit se lee
          mal, y copiarlo de un tooltip es más fiable que transcribirlo. */}
      {/* EL NOMBRE ARRIBA Y LA VERSIÓN DEBAJO (2026-11-14). Iban en una sola
          línea mientras el nombre fue el corto; con «Hattrick Lens» ya no
          caben los dos en los 200 píxeles de la barra, y el nombre se partía
          en dos renglones. */}
      <div className="mb-3 flex items-center gap-2 px-2 py-1.5 font-semibold">
        <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-[var(--accent)] text-xs font-bold text-white">
          HL
        </span>
        <span className="flex min-w-0 flex-col leading-tight">
          <span className="whitespace-nowrap">Hattrick Lens</span>
          <span
            className="text-[10px] font-normal tabular-nums text-[var(--muted)]"
            title={
              __COMMIT__
                ? t(
                    "layout.versionConCommit",
                    "Versión {{version}} · commit {{commit}}",
                    { version: __VERSION__, commit: __COMMIT__ },
                  )
                : t("layout.version", "Versión {{version}}", {
                    version: __VERSION__,
                  })
            }
          >
            v{__VERSION__}
            {__COMMIT__ ? ` · ${__COMMIT__}` : ""}
          </span>
        </span>
      </div>
      <div className="mb-3 rounded-lg border border-[var(--border)] bg-[var(--surface)] p-2">
        <div className="text-sm">{teamName ?? "-"}</div>
        <div className="text-xs text-[var(--muted)]">
          {[seriesName, leagueName].filter(Boolean).join(" · ")}
        </div>
      </div>
      {/* Con qué club se mira todo. Debajo del nombre, que es lo que acaba de
          leerse, y encima del menú: la pregunta «¿de qué club es esto?» va
          antes que cualquier pantalla. No se ve con un solo club, que es el
          caso de casi todos los managers. */}
      <SelectorDeClub />
      <NavigationLinks onNavigate={onNavigate} />
    </>
  );
}

/** Cómo se llama cada estado del tema en voz alta: clave y español. El ciclo
 *  vive junto al tipo, en `useTheme`, porque es lógica y se prueba aparte. */
const ETIQUETA_TEMA: Record<Tema, [string, string]> = {
  sistema: ["layout.temaSistema", "el del sistema"],
  claro: ["layout.temaClaro", "claro"],
  oscuro: ["layout.temaOscuro", "oscuro"],
};
const ICONO_TEMA: Record<Tema, string> = {
  sistema: "◐",
  claro: "○",
  oscuro: "●",
};

export function AppLayout() {
  const { t } = useTranslation();
  const [tema, cambiarTema] = useTema();
  const { data } = useDashboard();
  const { corriendo: sincronizando } = useSincronizacion();
  useVigilarSincronizacion();
  const profile = useSessionProfile();
  const location = useLocation();
  const [banner, setBanner] = useState<{
    tone: "danger" | "warning" | "positive";
    text: string;
  } | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [accountOpen, setAccountOpen] = useState(false);

  const connect = useMutation({
    mutationFn: api.connectChpp,
    onSuccess: ({ authorizeUrl }) => {
      window.location.href = authorizeUrl;
    },
    onError: (error) =>
      setBanner({
        tone: "danger",
        text: t(
          "layout.errorReconectar",
          "No se pudo reconectar con Hattrick: {{error}}",
          { error: errorMessage(error) },
        ),
      }),
  });

  const current = paginaDeRuta(location.pathname);
  const connected = profile.data?.connectionStatus === "active";
  const nombreTema = (cual: Tema) => t(...ETIQUETA_TEMA[cual]);

  return (
    <div className="flex min-h-screen">
      {/* Lo primero que alcanza el tabulador. Sin esto había que pasar por
          las VEINTITRÉS paradas de la barra lateral para llegar al contenido,
          en cada página y en cada visita (medido el 2026-08-31). Está oculto
          hasta que recibe el foco: quien usa ratón no lo ve nunca. */}
      <a
        href="#contenido"
        className="fixed left-3 -top-24 z-50 rounded-md border border-[var(--accent)] bg-[var(--surface)] px-4 py-2 text-sm shadow-lg transition-[top] focus:top-3"
      >
        {t("layout.saltar", "Saltar al contenido")}
      </a>
      {mobileOpen && (
        <div className="fixed inset-0 z-30 lg:hidden">
          <button
            className="absolute inset-0 bg-black/55"
            onClick={() => setMobileOpen(false)}
            aria-label={t("layout.cerrarMenu", "Cerrar menú")}
          />
          <aside className="relative h-full w-72 max-w-[86vw] overflow-y-auto border-r border-[var(--border)] bg-[var(--bg)] p-3 shadow-2xl">
            <div className="mb-1 flex justify-end">
              <button
                className="rounded-md px-2 py-1 text-sm text-[var(--muted)]"
                onClick={() => setMobileOpen(false)}
              >
                {t("layout.cerrar", "Cerrar ×")}
              </button>
            </div>
            <ClubNavigation
              teamName={data?.teamName}
              seriesName={data?.seriesName}
              leagueName={data?.leagueName}
              onNavigate={() => setMobileOpen(false)}
            />
          </aside>
        </div>
      )}

      <aside className="sticky top-0 hidden h-screen w-60 shrink-0 overflow-y-auto border-r border-[var(--border)] p-3 lg:block">
        <ClubNavigation
          teamName={data?.teamName}
          seriesName={data?.seriesName}
          leagueName={data?.leagueName}
        />
      </aside>

      <div className="min-w-0 flex-1">
        <header className="sticky top-0 z-20 flex items-center gap-2 border-b border-[var(--border)] bg-[color-mix(in_srgb,var(--bg)_92%,transparent)] px-3 py-3 backdrop-blur sm:gap-3 sm:px-6">
          <button
            className="rounded-md border border-[var(--border)] px-2 py-1.5 text-sm text-[var(--muted)] lg:hidden"
            onClick={() => setMobileOpen(true)}
            aria-label={t("layout.abrirMenu", "Abrir menú")}
            aria-expanded={mobileOpen}
          >
            ☰
          </button>

          <nav
            aria-label="Breadcrumb"
            className="min-w-0 truncate text-sm text-[var(--muted)]"
          >
            <span className="font-medium text-[var(--text)]">
              {current
                ? nombreNav(current.label, current.clave)
                : "Hattrick Lens"}
            </span>
            <span className="hidden sm:inline">
              {data?.teamName && ` · ${data.teamName}`}
            </span>
          </nav>

          {/* El sello, arriba a la derecha de la cabecera global: escrito
              una vez, sale en TODAS las pantallas y ninguna puede quedarse
              sin él por olvido. `ml-auto` aquí y no en el bloque de la
              cuenta, que ahora ya no lo necesita.

              Se esconde en pantallas estrechas: en un móvil la cabecera
              lleva el menú, la miga y el estado de conexión, y un cuarto
              elemento empuja a la miga hasta dejarla en dos letras. En el
              móvil el sello vive en la bienvenida, que es donde alguien que
              no conoce esto se pregunta si es de fiar. */}
          <div className="ml-auto hidden shrink-0 sm:block">
            <ImagenOpcional
              src={SELLO_PROVEEDOR}
              alt={t(
                "layout.sello",
                "Proveedor certificado de productos Hattrick",
              )}
              width={88}
              height={35}
              className="h-7 w-auto object-contain"
            />
          </div>

          <div className="relative">
            <button
              onClick={() => setAccountOpen((open) => !open)}
              aria-expanded={accountOpen}
              className={clsx(
                "whitespace-nowrap rounded-md border px-2 py-1.5 text-sm sm:px-3",
                connected
                  ? "border-[color-mix(in_srgb,var(--positive)_30%,transparent)] bg-[color-mix(in_srgb,var(--positive)_10%,transparent)] text-[var(--positive)]"
                  : "border-[color-mix(in_srgb,var(--warning)_30%,transparent)] bg-[color-mix(in_srgb,var(--warning)_10%,transparent)] text-[var(--warning)]",
              )}
            >
              <span aria-hidden="true">{connected ? "✓" : "!"}</span>
              <span className="ml-1 hidden md:inline">
                {connected
                  ? t("layout.conectado", "Hattrick conectado")
                  : t("layout.reconectar", "Reconectar Hattrick")}
              </span>
            </button>
            {accountOpen && (
              <div className="absolute right-0 top-11 z-20 w-64 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-3 shadow-xl">
                <div className="text-sm font-semibold">
                  {profile.data?.user.loginName ??
                    t("layout.cuenta", "Cuenta Hattrick")}
                </div>
                <div className="mt-1 text-xs text-[var(--muted)]">
                  {connected
                    ? t("layout.conexionActiva", "Conexión con Hattrick activa")
                    : t(
                        "layout.conexionAtencion",
                        "La conexión requiere atención",
                      )}
                </div>
                <div className="mt-3 border-t border-[var(--border)] pt-3">
                  <Link
                    to="/setup"
                    className="block rounded-md px-2 py-1.5 text-sm hover:bg-[var(--surface-2)]"
                  >
                    {t("layout.clubImportacion", "Club e importación")}
                  </Link>
                  <button
                    onClick={() => connect.mutate()}
                    disabled={connect.isPending}
                    className="mt-1 w-full rounded-md px-2 py-1.5 text-left text-sm hover:bg-[var(--surface-2)] disabled:opacity-60"
                  >
                    {connect.isPending
                      ? t("layout.abriendoHattrick", "Abriendo Hattrick…")
                      : t("layout.reconectarCon", "Reconectar con Hattrick")}
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* 2026-08-15, pedido explícito: sincronizar ocurre en UNA pantalla,
              no desde cualquier parte. Esto ya no dispara nada, informa de la
              antigüedad del dato y lleva a Sincronización. */}
          <Link
            to="/sync"
            // EN UNA LÍNEA (2026-11-21, revisión en teléfono): a 375 px «hace 5
            // d» se partía en dos y la cabecera crecía.
            className={clsx(
              "shrink-0 whitespace-nowrap rounded-md px-2 py-1.5 text-sm font-medium sm:px-3",
              data?.stale
                ? "bg-[color-mix(in_srgb,var(--warning)_15%,transparent)] text-[var(--warning)]"
                : "bg-[color-mix(in_srgb,var(--positive)_15%,transparent)] text-[var(--positive)]",
            )}
          >
            {sincronizando ? (
              // Se ve desde cualquier pantalla que sigue en marcha. En el
              // teléfono, sólo el símbolo: la palabra no cabe en la cabecera.
              <>
                <span
                  aria-hidden="true"
                  className="inline-block motion-safe:animate-spin"
                >
                  ↻
                </span>
                <span className="sr-only sm:not-sr-only sm:ml-1">
                  {tx("Sincronizando…")}
                </span>
              </>
            ) : (
              <>
                <span className="hidden sm:inline">
                  {t("layout.datosDe", "Datos de")}{" "}
                </span>
                {relative(data?.syncedAt ?? null)}
              </>
            )}
          </Link>

          {/* Tres estados, no dos: el ciclo tiene que poder VOLVER a seguir
              al sistema, o el primer clic encierra al usuario fuera de su
              propia preferencia para siempre. El nombre accesible dice en
              cuál está, porque el estado no puede vivir sólo en el icono. */}
          {/* IDIOMA (2026-09-15, más explícito el 2026-09-16): los dos a la
              vista y el actual marcado. Un solo botón con «EN» no decía si
              ése era el idioma puesto o al que se iba a cambiar. El nombre
              de cada idioma va en su propio idioma, que es como se reconoce.
              Al elegir recarga la página para que todo salga en el nuevo. */}
          <SelectorDeIdioma />

          <button
            onClick={() => cambiarTema(SIGUIENTE_TEMA[tema])}
            aria-label={t(
              "layout.temaCambiar",
              "Tema: {{actual}}. Cambiar a {{siguiente}}",
              {
                actual: nombreTema(tema),
                siguiente: nombreTema(SIGUIENTE_TEMA[tema]),
              },
            )}
            title={t("layout.tema", "Tema: {{actual}}", {
              actual: nombreTema(tema),
            })}
            className="rounded-md border border-[var(--border)] px-2 py-1.5 text-sm text-[var(--muted)]"
          >
            <span aria-hidden="true">{ICONO_TEMA[tema]}</span>
          </button>
        </header>

        {banner && (
          <div
            role="alert"
            className={clsx(
              "flex items-center justify-between gap-3 border-b px-4 py-2 text-sm sm:px-6",
              banner.tone === "danger"
                ? "border-[color-mix(in_srgb,var(--danger)_30%,transparent)] bg-[color-mix(in_srgb,var(--danger)_10%,transparent)] text-[var(--danger)]"
                : banner.tone === "warning"
                  ? "border-[color-mix(in_srgb,var(--warning)_30%,transparent)] bg-[color-mix(in_srgb,var(--warning)_10%,transparent)] text-[var(--warning)]"
                  : "border-[color-mix(in_srgb,var(--positive)_30%,transparent)] bg-[color-mix(in_srgb,var(--positive)_10%,transparent)] text-[var(--positive)]",
            )}
          >
            <span>{banner.text}</span>
            <button
              onClick={() => setBanner(null)}
              aria-label={t("layout.descartarAviso", "Descartar aviso")}
              className="shrink-0 opacity-70 hover:opacity-100"
            >
              ×
            </button>
          </div>
        )}

        {/* `tabIndex={-1}` para que el salto deje el foco AQUÍ y no sólo
            mueva el scroll: sin él, el siguiente tabulador volvería al
            principio de la barra lateral. */}
        <main id="contenido" tabIndex={-1} className="p-4 outline-none sm:p-6">
          <VeloDeEspera>
            <Outlet />
          </VeloDeEspera>
        </main>
      </div>
    </div>
  );
}
