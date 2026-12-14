"""Small seasonal accents for the profile banner."""

from datetime import date, timedelta

THEMES = ("default", "fall", "winter", "summer", "halloween")


def thanksgiving(year: int) -> date:
    first = date(year, 11, 1)
    return first + timedelta(days=(3 - first.weekday()) % 7 + 21)


def by_name(name: str) -> str:
    return name if name in THEMES else "default"


def pick_theme(today: date) -> str:
    md = (today.month, today.day)
    if (10, 17) <= md <= (11, 3):
        return "halloween"
    center = thanksgiving(today.year)
    if center - timedelta(days=14) <= today <= center + timedelta(days=3):
        return "fall"
    if md >= (12, 11) or md <= (1, 3):
        return "winter"
    if (6, 20) <= md <= (7, 7):
        return "summer"
    return "default"


CSS = """
  .season-drift { animation: season-drift 6s ease-in-out 2 both; }
  .season-glow { animation: season-glow 5s ease-in-out 2 both; }
  @keyframes season-drift { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(5px); } }
  @keyframes season-glow { 0%, 100% { opacity: .65; } 50% { opacity: 1; } }
  @media (prefers-reduced-motion: reduce) {
    .season-drift, .season-glow { animation: none; }
  }
"""

# Accents stay in the margins, away from the wordmark and subtitle.
ART = {
    "fall": """
      <g transform="translate(20 24) rotate(-25)" fill="#FF9830">
        <path d="M0 0 Q15 -8 18 0 Q14 12 0 0Z"/>
        <path stroke="#C86D24" d="M-2 5 L13 -2"/>
      </g>
      <g transform="translate(725 52) rotate(28)" fill="#FADE2A">
        <path d="M0 0 Q15 -8 18 0 Q14 12 0 0Z"/>
        <path stroke="#B77921" d="M-2 5 L13 -2"/>
      </g>
      <path transform="translate(43 147) rotate(45)" fill="#F2495C" d="M0 0 Q12 -7 15 0 Q10 10 0 0Z"/>
      <path transform="translate(711 174) rotate(-35)" fill="#FF9830" d="M0 0 Q13 -7 16 0 Q10 10 0 0Z"/>
    """,
    "winter": """
      <g fill="#8AB8FF">
        <circle cx="24" cy="24" r="2.5"/><circle cx="74" cy="13" r="2"/>
        <circle cx="735" cy="64" r="3"/><circle cx="694" cy="13" r="2"/>
        <circle cx="35" cy="145" r="3"/><circle cx="65" cy="182" r="2"/>
        <circle cx="727" cy="181" r="2.5"/>
      </g>
      <g transform="translate(725 26)">
        <circle r="8" fill="#FFF5F5" stroke="#F2495C"/>
        <path fill="#F2495C" d="M0 0 L0 -7 A7 7 0 0 1 6 -3 Z M0 0 L6 3 A7 7 0 0 1 0 7 Z M0 0 L-6 3 A7 7 0 0 1 -6 -3 Z"/>
      </g>
      <path d="M25 175 v-9 a4 4 0 0 1 8 0" fill="none" stroke="#F2495C" stroke-width="3" stroke-linecap="round"/>
      <path d="M25 175 v-9 a4 4 0 0 1 8 0" fill="none" stroke="#FFF5F5" stroke-width="3" stroke-dasharray="2 3"/>
    """,
    "summer": """
      <g transform="translate(35 25)" stroke="#5794F2" fill="none" stroke-width="1.6" stroke-linecap="round">
        <path d="M0 -5 V-15 M0 5 V15 M-5 0 H-15 M5 0 H15 M-4 -4 L-10 -10 M4 4 L10 10 M-4 4 L-10 10 M4 -4 L10 -10"/>
        <circle r="2" fill="#FADE2A" stroke="none"/>
      </g>
      <g transform="translate(726 35)" stroke="#F2495C" fill="none" stroke-width="1.6" stroke-linecap="round">
        <path d="M0 -5 V-13 M0 5 V13 M-5 0 H-13 M5 0 H13 M-4 -4 L-9 -9 M4 4 L9 9 M-4 4 L-9 9 M4 -4 L9 -9"/>
      </g>
      <circle cx="33" cy="160" r="2" fill="#F2495C"/>
      <circle cx="716" cy="173" r="2" fill="#5794F2"/>
    """,
    "halloween": """
      <g fill="#B877D9">
        <path transform="translate(18 25)" d="M0 0 Q6 -8 12 0 L15 -5 L18 0 Q24 -8 30 0 Q23 -2 20 7 L15 4 L10 7 Q7 -2 0 0Z"/>
        <path transform="translate(715 43) scale(.75)" d="M0 0 Q6 -8 12 0 L15 -5 L18 0 Q24 -8 30 0 Q23 -2 20 7 L15 4 L10 7 Q7 -2 0 0Z"/>
      </g>
      <g fill="#FF9830">
        <path d="M36 145 l2 5 5 2 -5 2 -2 5 -2 -5 -5 -2 5 -2Z"/>
        <path d="M723 169 l2 5 5 2 -5 2 -2 5 -2 -5 -5 -2 5 -2Z"/>
      </g>
    """,
}


def render(theme: str) -> str:
    if theme not in ART:
        return ""
    motion = "season-glow" if theme == "summer" else "season-drift"
    return (
        f'<g id="seasonal-accents" data-season="{theme}" opacity=".75" aria-hidden="true">'
        f'<g class="{motion}">{ART[theme]}</g></g>'
    )
