"""
mascot_guide.py - Copiloto Visual Flotante para Edge-Validator.
Personaje: Bulldog Frances Fortachon de Cuerpo Completo con Lentes (Sin Fondo).
"""
import base64
import html
import streamlit as st

def _build_frenchie_svg(state: str, accent: str, is_fail: bool = False) -> str:
    """Genera un SVG vectorial limpio de cuerpo completo de un Bulldog Frances fortachon con lentes."""
    if state == "analizando":
        anim_style = "animation: frenchieFloat 2.6s ease-in-out infinite;"
        extra_prop = """
        <!-- Lupa cuantitativa en la pata -->
        <circle cx="108" cy="84" r="13" fill="rgba(56,189,248,0.22)" stroke="#38bdf8" stroke-width="3"/>
        <line x1="117" y1="93" x2="128" y2="104" stroke="#f59e0b" stroke-width="4.5" stroke-linecap="round"/>
        """
    elif state == "ups_caida":
        anim_style = "animation: frenchieTumble 1.1s ease-out forwards; transform-origin: 70px 95px;"
        extra_prop = """
        <!-- Cartel ¡Ups! y estrellitas -->
        <rect x="88" y="8" width="44" height="22" rx="7" fill="#f59e0b"/>
        <text x="110" y="23" text-anchor="middle" font-size="12" font-weight="900" fill="#0f172a" font-family="sans-serif">¡Ups!</text>
        <text x="14" y="34" font-size="14" fill="#fbbf24">✦</text>
        <text x="122" y="52" font-size="12" fill="#fbbf24">✦</text>
        """
    elif state == "veredicto":
        anim_style = "animation: frenchieBounce 1.8s ease-in-out infinite; transform-origin: 70px 110px;"
        if is_fail:
            extra_prop = """
            <!-- Casco de seguridad amarillo y curita en la mejilla -->
            <path d="M40 34 Q70 10 100 34 Z" fill="#facc15" stroke="#ca8a04" stroke-width="2.2"/>
            <rect x="35" y="32" width="70" height="6" rx="3" fill="#eab308"/>
            <rect x="82" y="56" width="13" height="5" rx="2" transform="rotate(-22 82 56)" fill="#fda4af" stroke="#e11d48" stroke-width="1"/>
            """
        else:
            extra_prop = """
            <!-- Medalla dorada en el pecho musculoso -->
            <polygon points="62,86 70,100 78,86" fill="#ef4444"/>
            <circle cx="70" cy="105" r="10" fill="#fbbf24" stroke="#b45309" stroke-width="2.2"/>
            <text x="70" y="108.5" text-anchor="middle" font-size="9.5" font-weight="900" fill="#78350f" font-family="sans-serif">OK</text>
            """
    else:
        anim_style = "animation: frenchieFloat 2.8s ease-in-out infinite;"
        extra_prop = """
        <!-- Pata delantera levantada saludando -->
        <ellipse cx="111" cy="78" rx="11" ry="9" fill="#d6c7b2" stroke="#57534e" stroke-width="2.2"/>
        <circle cx="107" cy="74" r="2" fill="#78716c"/>
        <circle cx="111" cy="72" r="2" fill="#78716c"/>
        <circle cx="115" cy="74" r="2" fill="#78716c"/>
        """

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="140" height="145" viewBox="0 0 140 145">
      <style>
        @keyframes frenchieFloat {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-4px); }} }}
        @keyframes frenchieBounce {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.04); }} }}
        @keyframes frenchieTumble {{ 0% {{ transform: rotate(0deg); }} 100% {{ transform: rotate(-16deg) translateY(4px); }} }}
      </style>
      <g style="{anim_style}">
        <!-- Sombra sutil en el suelo (sin caja de fondo) -->
        <ellipse cx="70" cy="136" rx="38" ry="6" fill="rgba(0,0,0,0.28)"/>

        <!-- Patas traseras cortas y musculosas -->
        <rect x="38" y="106" width="16" height="24" rx="8" fill="#a89984" stroke="#44403c" stroke-width="2.2"/>
        <rect x="86" y="106" width="16" height="24" rx="8" fill="#a89984" stroke="#44403c" stroke-width="2.2"/>
        <ellipse cx="45" cy="130" rx="10" ry="5" fill="#d6c7b2" stroke="#44403c" stroke-width="2"/>
        <ellipse cx="95" cy="130" rx="10" ry="5" fill="#d6c7b2" stroke="#44403c" stroke-width="2"/>

        <!-- Torso ancho y fortachon (pecho de Bulldog Frances) -->
        <path d="M36 74 C32 96, 40 120, 70 120 C100 120, 108 96, 104 74 Z" fill="#b8a996" stroke="#44403c" stroke-width="2.4"/>
        <!-- Pechera blanca musculosa -->
        <path d="M52 76 C50 96, 56 112, 70 112 C84 112, 90 96, 88 76 Z" fill="#f5f5f4"/>
        <!-- Definicion de pectorales -->
        <path d="M55 88 Q62 94 70 89 Q78 94 85 88" fill="none" stroke="#a8a29e" stroke-width="2" stroke-linecap="round"/>

        <!-- Collar tactico con placa -->
        <path d="M46 73 Q70 81 94 73" fill="none" stroke="{accent}" stroke-width="6" stroke-linecap="round"/>
        <circle cx="70" cy="79" r="4.5" fill="#fbbf24" stroke="#78350f" stroke-width="1.5"/>

        <!-- Patas delanteras fortachonas apoyadas -->
        <rect x="44" y="88" width="15" height="42" rx="7.5" fill="#d6c7b2" stroke="#44403c" stroke-width="2.2"/>
        <rect x="81" y="88" width="15" height="42" rx="7.5" fill="#d6c7b2" stroke="#44403c" stroke-width="2.2"/>
        <ellipse cx="51" cy="131" rx="10" ry="5.5" fill="#e7e5e4" stroke="#44403c" stroke-width="2"/>
        <ellipse cx="89" cy="131" rx="10" ry="5.5" fill="#e7e5e4" stroke="#44403c" stroke-width="2"/>

        <!-- Orejas grandes de murcielago erguidas (rasgo clave de Bulldog Frances) -->
        <path d="M42 36 C32 8, 52 4, 57 30 Z" fill="#78716c" stroke="#44403c" stroke-width="2.2" stroke-linejoin="round"/>
        <path d="M45 32 C39 14, 50 12, 54 29 Z" fill="#fda4af" opacity="0.65"/>
        <path d="M98 36 C108 8, 88 4, 83 30 Z" fill="#78716c" stroke="#44403c" stroke-width="2.2" stroke-linejoin="round"/>
        <path d="M95 32 C101 14, 90 12, 86 29 Z" fill="#fda4af" opacity="0.65"/>

        <!-- Cabeza cuadrada de Bulldog Frances -->
        <rect x="40" y="26" width="60" height="48" rx="20" fill="#d6c7b2" stroke="#44403c" stroke-width="2.4"/>
        <!-- Antifaz oscuro caracteristico alrededor de ojos -->
        <ellipse cx="55" cy="44" rx="11" ry="9" fill="#57534e"/>
        <ellipse cx="85" cy="44" rx="11" ry="9" fill="#57534e"/>
        <!-- Arruguitas en la frente -->
        <path d="M63 32 Q70 30 77 32" fill="none" stroke="#78716c" stroke-width="1.8" stroke-linecap="round"/>
        <path d="M65 36 Q70 34 75 36" fill="none" stroke="#78716c" stroke-width="1.6" stroke-linecap="round"/>

        <!-- Hocico chato y mofletes caidos de Bulldog Frances -->
        <path d="M47 56 C44 68, 56 72, 70 66 C84 72, 96 68, 93 56 C90 49, 50 49, 47 56 Z" fill="#e7e5e4" stroke="#44403c" stroke-width="2"/>
        <!-- Nariz chata negra -->
        <ellipse cx="70" cy="54" rx="8" ry="5" fill="#1c1917"/>
        <circle cx="67" cy="53" r="1.4" fill="#78716c"/>
        <circle cx="73" cy="53" r="1.4" fill="#78716c"/>
        <!-- Boca simpatica y colmillito tierno -->
        <path d="M58 63 Q70 68 82 63" fill="none" stroke="#292524" stroke-width="2" stroke-linecap="round"/>
        <polygon points="62,64 64,61 66,64" fill="#ffffff"/>

        <!-- Lentes cuantitativos de marco grueso -->
        <rect x="44" y="37" width="21" height="14" rx="4" fill="rgba(56,189,248,0.18)" stroke="#0f172a" stroke-width="2.8"/>
        <rect x="75" y="37" width="21" height="14" rx="4" fill="rgba(56,189,248,0.18)" stroke="#0f172a" stroke-width="2.8"/>
        <line x1="65" y1="43" x2="75" y2="43" stroke="#0f172a" stroke-width="3"/>
        <line x1="40" y1="42" x2="44" y2="43" stroke="#0f172a" stroke-width="2.5"/>
        <line x1="96" y1="43" x2="100" y2="42" stroke="#0f172a" stroke-width="2.5"/>

        <!-- Ojos expresivos -->
        <circle cx="54.5" cy="44" r="3.2" fill="#0f172a"/>
        <circle cx="85.5" cy="44" r="3.2" fill="#0f172a"/>
        <circle cx="55.5" cy="42.8" r="1.1" fill="#ffffff"/>
        <circle cx="86.5" cy="42.8" r="1.1" fill="#ffffff"/>

        {extra_prop}
      </g>
    </svg>"""
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def render_dog_guide(state: str = "guia_inicio", title: str = "", message: str = "", height: int = 150) -> None:
    """Renderiza al Bulldog Frances Fortachon con Lentes de cuerpo completo flotando sin fondo."""
    safe_title = html.escape(title)
    safe_msg = html.escape(message)
    is_fail = any(w in (title + " " + message).lower() for w in ["falla", "descartada", "reprob", "cuidado", "casco", "no super", "error", "alerta"])

    if state == "analizando":
        accent = "#38bdf8"
        badge = "REVISIÓN DE DATOS"
    elif state == "ups_caida":
        accent = "#f59e0b"
        badge = "¡UPS! REVISAR REGLA"
    elif state == "veredicto":
        accent = "#ef4444" if is_fail else "#10b981"
        badge = "ALERTA DE RIGOR" if is_fail else "VEREDICTO APROBADO"
    else:
        accent = "#10b981"
        badge = "COPILOTO EDGE-VALIDATOR"

    img_uri = _build_frenchie_svg(state=state, accent=accent, is_fail=is_fail)

    st.markdown(f"""
    <div style="
        display: flex;
        align-items: center;
        gap: 14px;
        background: transparent;
        padding: 4px 2px;
        margin: 6px 0 14px 0;
    ">
      <img src="{img_uri}" alt="Bulldog Frances Fortachon Edge-Validator" style="
          width: 112px;
          height: 116px;
          flex-shrink: 0;
          filter: drop-shadow(0 6px 12px rgba(0,0,0,0.4));
      "/>
      <div style="
          flex: 1;
          min-width: 0;
          background: rgba(255, 255, 255, 0.03);
          border: 1px solid {accent}55;
          border-left: 3px solid {accent};
          border-radius: 14px;
          padding: 10px 16px;
      ">
        <div style="font-size: 0.70rem; font-weight: 800; letter-spacing: 0.06em; color: {accent}; margin-bottom: 2px;">
          🐶 {badge}
        </div>
        <div style="font-size: 1.00rem; font-weight: 700; color: {accent}; margin-bottom: 3px;">
          {safe_title}
        </div>
        <div style="font-size: 0.88rem; line-height: 1.42; opacity: 0.92;">
          {safe_msg}
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)
