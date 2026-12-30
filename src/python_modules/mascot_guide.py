"""
mascot_guide.py - Copiloto Visual Flotante (Sin Caja de Fondo) para Edge-Validator.
Personaje: Perro Amigable y Fortachon con Lentes.
"""
import html
import streamlit as st


def render_dog_guide(state: str = "guia_inicio", title: str = "", message: str = "", height: int = 130) -> None:
    """Renderiza al Perro Fortachon con Lentes flotando limpio en la interfaz."""
    safe_title = html.escape(title)
    safe_msg = html.escape(message)

    if state == "analizando":
        accent = "#38bdf8"
        anim = "dogFloat 2.8s ease-in-out infinite"
        extra = '<circle cx="96" cy="78" r="13" fill="rgba(56,189,248,0.15)" stroke="#38bdf8" stroke-width="3"/><line x1="105" y1="87" x2="115" y2="97" stroke="#f59e0b" stroke-width="4" stroke-linecap="round"/>'
    elif state == "ups_caida":
        accent = "#f59e0b"
        anim = "dogTumble 1.1s ease-out forwards"
        extra = '<rect x="78" y="8" width="38" height="20" rx="6" fill="#f59e0b"/><text x="97" y="22" text-anchor="middle" font-size="11" font-weight="800" fill="#0f172a" font-family="sans-serif">¡Ups!</text><text x="15" y="28" font-size="13" fill="#fbbf24">✦</text>'
    elif state == "veredicto":
        is_fail = any(w in (title + " " + message).lower() for w in ["falla", "descartada", "reprob", "cuidado", "casco", "no super", "error", "alerta"])
        accent = "#ef4444" if is_fail else "#10b981"
        anim = "dogBounce 1.8s ease-in-out infinite"
        if is_fail:
            extra = '<path d="M36 30 Q60 10 84 30 Z" fill="#facc15" stroke="#ca8a04" stroke-width="2"/><rect x="32" y="28" width="56" height="5" rx="2.5" fill="#eab308"/><rect x="66" y="54" width="12" height="5" rx="2" transform="rotate(-20 66 54)" fill="#fda4af" stroke="#e11d48" stroke-width="1"/>'
        else:
            extra = '<polygon points="54,84 60,96 66,84" fill="#ef4444"/><circle cx="60" cy="100" r="9" fill="#fbbf24" stroke="#d97706" stroke-width="2"/><text x="60" y="103" text-anchor="middle" font-size="9" font-weight="900" fill="#78350f" font-family="sans-serif">OK</text>'
    else:
        accent = "#10b981"
        anim = "dogFloat 2.8s ease-in-out infinite"
        extra = '<ellipse cx="98" cy="76" rx="10" ry="8" fill="#d97706" stroke="#92400e" stroke-width="2"/><circle cx="94" cy="72" r="2.2" fill="#fef3c7"/><circle cx="98" cy="70" r="2.2" fill="#fef3c7"/><circle cx="102" cy="72" r="2.2" fill="#fef3c7"/>'

    st.markdown(f"""
    <style>
      @keyframes dogFloat {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-5px); }} }}
      @keyframes dogBounce {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.05); }} }}
      @keyframes dogTumble {{ 0% {{ transform: rotate(0deg); }} 100% {{ transform: rotate(-15deg) translateY(3px); }} }}
      .floating-mascot-row {{
        display: flex;
        align-items: center;
        gap: 14px;
        background: transparent;
        padding: 4px 2px;
        margin: 6px 0 12px 0;
      }}
      .speech-bubble {{
        position: relative;
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid {accent}66;
        border-left: 3px solid {accent};
        border-radius: 14px;
        padding: 10px 16px;
        flex: 1;
      }}
      .speech-title {{
        font-size: 0.96rem;
        font-weight: 700;
        color: {accent};
        margin-bottom: 3px;
      }}
      .speech-msg {{
        font-size: 0.88rem;
        line-height: 1.45;
        opacity: 0.92;
        margin: 0;
      }}
    </style>
    <div class="floating-mascot-row">
      <div style="flex-shrink:0; filter: drop-shadow(0 6px 10px rgba(0,0,0,0.35)); animation: {anim};">
        <svg width="86" height="86" viewBox="0 0 120 120" xmlns="http://w3.org">
          <path d="M28 106 C28 82, 92 82, 92 106 Z" fill="#1e293b" stroke="#475569" stroke-width="2.5"/>
          <path d="M44 86 L60 102 L76 86" fill="none" stroke="{accent}" stroke-width="3"/>
          <ellipse cx="27" cy="94" rx="10" ry="13" fill="#d97706" stroke="#92400e" stroke-width="2"/>
          <ellipse cx="93" cy="94" rx="10" ry="13" fill="#d97706" stroke="#92400e" stroke-width="2"/>
          <path d="M34 34 C18 32, 16 58, 28 62 C34 64, 37 50, 38 42 Z" fill="#92400e"/>
          <path d="M86 34 C102 32, 104 58, 92 62 C86 64, 83 50, 82 42 Z" fill="#92400e"/>
          <rect x="34" y="26" width="52" height="54" rx="22" fill="#f59e0b" stroke="#b45309" stroke-width="2.5"/>
          <ellipse cx="60" cy="63" rx="18" ry="13" fill="#fef3c7"/>
          <ellipse cx="60" cy="57" rx="7" ry="4.5" fill="#1e293b"/>
          <path d="M53 67 Q60 73 67 67" fill="none" stroke="#1e293b" stroke-width="2.2" stroke-linecap="round"/>
          <rect x="39" y="40" width="17" height="13" rx="4" fill="rgba(255,255,255,0.2)" stroke="#0f172a" stroke-width="2.8"/>
          <rect x="64" y="40" width="17" height="13" rx="4" fill="rgba(255,255,255,0.2)" stroke="#0f172a" stroke-width="2.8"/>
          <line x1="56" y1="46" x2="64" y2="46" stroke="#0f172a" stroke-width="2.8"/>
          <circle cx="47.5" cy="46.5" r="2.6" fill="#0f172a"/>
          <circle cx="72.5" cy="46.5" r="2.6" fill="#0f172a"/>
          <circle cx="48.3" cy="45.6" r="0.9" fill="#ffffff"/>
          <circle cx="73.3" cy="45.6" r="0.9" fill="#ffffff"/>
          {extra}
        </svg>
      </div>
      <div class="speech-bubble">
        <div class="speech-title">{safe_title}</div>
        <p class="speech-msg">{safe_msg}</p>
      </div>
    </div>
    """, unsafe_allow_html=True)
