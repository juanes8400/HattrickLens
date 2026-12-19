import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { arrancarIdioma } from "./i18n";
import "./index.css";

/** EL IDIOMA, ANTES QUE NADA.
 *
 *  No basta con tenerlo antes de pintar: media aplicación llama a `tx("…")`
 *  al cargar su módulo, para armar constantes, y esas llamadas se quedarían
 *  con el español para siempre. Por eso `App` se importa DESPUÉS de que el
 *  diccionario esté puesto (2026-10-03, al dejar de empaquetar los cinco
 *  idiomas juntos).
 *
 *  Va en una función y no con `await` suelto porque el `await` de primer
 *  nivel no entra en el objetivo de compilación de este proyecto.
 */
async function arrancar(): Promise<void> {
  await arrancarIdioma();
  const { App } = await import("./App");

  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 60_000,
        retry: 1,
        refetchOnWindowFocus: false,
      },
    },
  });
  // La app repintaba al abrir lo que se vio en la última visita, hasta un día
  // después. Se retiró el 2026-12-19, a pedido del usuario: lo viejo no se
  // enseña. Queda borrar lo que dejó guardado en cada navegador.
  try {
    localStorage.removeItem("htlens-cache");
  } catch {
    // Sin almacenamiento tampoco hay nada que borrar.
  }

  ReactDOM.createRoot(document.getElementById("root")!).render(
    <React.StrictMode>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </QueryClientProvider>
    </React.StrictMode>,
  );
}

void arrancar();
