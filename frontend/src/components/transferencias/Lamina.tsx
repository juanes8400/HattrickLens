/** Una lámina del mapa (el mundo o Europa ampliada), sin saber qué se pinta:
 *  quien la usa dice el color de cada zona, cuáles van rayadas y cuáles se
 *  pueden tocar. La comparten los mapas de Transferencias y de Jugadores
 *  (2026-11-28). */
import { useId } from "react";
import { useAncho } from "../../hooks/useAncho";
import clsx from "clsx";
import "flag-icons/css/flag-icons.min.css";
import { puntosDelMundo, type Dibujo } from "./mundo";
import { ATLANTICO, SIN_ZONA } from "./zonasDelMapa";

export interface PinturaDelMapa {
  /** El color de la zona; las que no tienen dato van en `tierra`. */
  relleno: (clave: string) => string;
  /** Rayada: su color depende de muy pocos datos. */
  rayada: (clave: string) => boolean;
  /** Si tiene dato (y por tanto se puede tocar y lleva su punto). */
  tiene: (clave: string) => boolean;
}

export interface ColoresDeLaLamina {
  mar: string;
  tierra: string;
  borde: string;
  raya: string;
}

export function Bandera({ clave }: { clave: string }) {
  if (clave === SIN_ZONA || clave === "oc") return null;
  return (
    <span
      aria-hidden
      className={`fi fi-${clave} shrink-0 rounded-[2px] shadow-[0_0_0_1px_color-mix(in_srgb,var(--border)_75%,transparent)]`}
    />
  );
}

export function Lamina({
  dibujo,
  pintura,
  colores,
  activa,
  onEncima,
  onToca,
  circulo,
  europa,
  etiqueta,
}: {
  dibujo: Dibujo;
  pintura: PinturaDelMapa;
  colores: ColoresDeLaLamina;
  activa: string | null;
  onEncima: (clave: string | null) => void;
  onToca: (clave: string) => void;
  /** El círculo del Atlántico, con lo que no tiene país; sólo en el mundo. */
  circulo?: { n: number; etiqueta: string } | null;
  europa: boolean;
  etiqueta: string;
}) {
  const rayas = useId().replace(/:/g, "");
  // La letra del círculo, con un mínimo en píxeles de pantalla (8.31.1): el
  // mapa se encoge en un móvil y, escalada sólo con el dibujo, quedaba en 5 px.
  const { lienzo, ancho } = useAncho();
  const { caja, p } = dibujo;
  const eventos = (clave: string) =>
    pintura.tiene(clave)
      ? {
          onMouseEnter: () => onEncima(clave),
          onMouseLeave: () => onEncima(null),
          onClick: () => onToca(clave),
          style: { cursor: "pointer" },
        }
      : {};
  const escala = caja.ancho / 560;
  const [ax, ay] = p(...ATLANTICO);
  const pantalla = ancho / caja.ancho;
  const letra = (px: number) => Math.max(px * escala, (px + 1) / pantalla);
  // El número cabe dentro del círculo aunque la letra haya crecido.
  const radio = circulo
    ? Math.max((6 + Math.sqrt(circulo.n) * 1.4) * escala, letra(10) * 0.95)
    : 0;

  return (
    <svg
      ref={lienzo}
      role="img"
      aria-label={etiqueta}
      viewBox={`${caja.x} ${caja.y} ${caja.ancho} ${caja.alto}`}
      className={clsx(
        "block h-auto w-full rounded-md",
        // Europa es casi cuadrada: a todo lo ancho, en una sola columna, se
        // comería la pantalla.
        europa && "mx-auto max-w-[32rem]",
      )}
      style={{ background: colores.mar }}
    >
      <defs>
        <pattern
          id={rayas}
          width={4 * escala}
          height={4 * escala}
          patternUnits="userSpaceOnUse"
          patternTransform="rotate(45)"
        >
          <line
            x1="0"
            y1="0"
            x2="0"
            y2={4 * escala}
            stroke={colores.raya}
            strokeOpacity={0.45}
            strokeWidth={1.1 * escala}
          />
        </pattern>
      </defs>
      {dibujo.zonas.map((z, i) => (
        <path
          key={i}
          d={z.d}
          fill={pintura.relleno(z.zona)}
          stroke={
            activa != null && z.zona === activa ? colores.raya : colores.borde
          }
          strokeWidth={activa != null && z.zona === activa ? 1.4 : 0.4}
          vectorEffect="non-scaling-stroke"
          fillRule="evenodd"
          {...eventos(z.zona)}
        />
      ))}
      {dibujo.zonas
        .filter((z) => pintura.rayada(z.zona))
        .map((z, i) => (
          <path
            key={`r${i}`}
            d={z.d}
            fill={`url(#${rayas})`}
            fillRule="evenodd"
            pointerEvents="none"
          />
        ))}
      {Object.entries(puntosDelMundo())
        .filter(([clave]) => pintura.tiene(clave))
        .map(([clave, [lon, lat]]) => {
          const [x, y] = p(lon, lat);
          return (
            <g key={clave} {...eventos(clave)}>
              <circle cx={x} cy={y} r={9 * escala} fill="transparent" />
              <circle
                cx={x}
                cy={y}
                r={3.4 * escala}
                fill={pintura.relleno(clave)}
                stroke={colores.raya}
                strokeWidth={clave === activa ? 1.6 : 0.7}
                vectorEffect="non-scaling-stroke"
              />
            </g>
          );
        })}
      {circulo && (
        <g {...eventos(SIN_ZONA)}>
          <circle
            cx={ax}
            cy={ay}
            r={radio}
            fill={pintura.relleno(SIN_ZONA)}
            stroke={colores.raya}
            strokeWidth={activa === SIN_ZONA ? 1.8 : 1}
            vectorEffect="non-scaling-stroke"
          />
          <text
            x={ax}
            y={ay + letra(10) * 0.35}
            textAnchor="middle"
            fontSize={letra(10)}
            fontWeight={700}
            fill={colores.raya}
          >
            {circulo.n}
          </text>
          <text
            x={ax}
            y={ay + radio + letra(11)}
            textAnchor="middle"
            fontSize={letra(9)}
            fill={colores.raya}
            stroke={colores.mar}
            strokeWidth={letra(3)}
            paintOrder="stroke"
          >
            {circulo.etiqueta}
          </text>
        </g>
      )}
    </svg>
  );
}
