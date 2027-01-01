from PyQt6.QtGui import QColor

THEMES = {
    "vetro": ('Vetro', 'vetro', (22, 22, 26, 215), (255, 255, 255), None, '#0a5fc2', '#ffffff'),
    "ipod_classic": ('iPod Classic', 'ghiera', (220, 223, 228, 255), (19, 30, 46), '#f6f9ff', '#1359a4', '#ffffff'),
    "ipod_nano": ('iPod Nano', 'ghiera', (128, 12, 72, 255), (255, 249, 253), '#27142d', '#ff96c6', '#330722'),
    "barra": ('Barra', 'barra', (24, 24, 28, 232), (255, 255, 255), None, '#7a5cff', '#ffffff'),
}

# Only for importing pre-revision settings.
LEGACY = {
    "vetro_chiaro": ('vetro', '#f4f5fa', '#5856d6', 222),
    "vetro_scuro": ('vetro', '#16161a', '#0a5fc2', 215),
    "vetro_tramonto": ('vetro', '#761e46', '#ffb340', 215),
    "ghiera_ghiaccio": ('ipod_classic', '#eceff5', '#4438ca', 240),
    "ghiera_notte": ('ipod_classic', '#18191e', '#0a5fc2', 235),
    "ghiera_drago": ('ipod_classic', '#78101c', '#d3202f', 235),
    "barra_chiaro": ('barra', '#f2f2f0', '#5b2be0', 240),
    "barra_scuro": ('barra', '#18181c', '#7a5cff', 232),
    "barra_drago": ('barra', '#78101c', '#d3202f', 235),
    "draco_default": ('vetro', '#080812', '#9139ee', 253),
    "dark_neon": ('vetro', '#080f17', '#32f9c5', 249),
    "retro_wave": ('vetro', '#2b0d45', '#ff83ce', 244),
}


def ink(color):
    def linear(c):
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    light = sum(linear(c) * weight for c, weight in zip(color.getRgbF(), (.2126, .7152, .0722)))
    return "#000000" if light > .179 else "#ffffff"


def palette(key, options):
    default = THEMES[key]
    if not isinstance(options, dict) or not options:
        return default
    shell = QColor(str(options.get("shell", "")))
    accent = QColor(str(options.get("accent", "")))
    alpha = options.get("alpha")
    if not shell.isValid() or not accent.isValid() or type(alpha) != int:
        return default
    shell.setAlpha(max(175, min(255, alpha)))
    fg = QColor(ink(shell)).getRgb()[:3]
    screen = ("#171923" if fg[0] else "#fafbff") if default[4] else None
    return (*default[:2], shell.getRgb(), fg, screen, accent.name(), ink(accent))

PRESETS = {
    "Classic Silver": ("#dcdfe4", "#34373d"),
    "Midnight Black": ("#202126", "#9399a8"),
    "Draco Purple": ("#302044", "#7500ff"),
    "Ice Blue": ("#d1e8f4", "#2488db"),
    "Ruby Red": ("#601d29", "#ef4b55"),
    "Rose Gold": ("#e4b7ae", "#a96575"),
    "Emerald": ("#163d34", "#39cf98"),
    "Pure White": ("#f4f4f4", "#343434"),
    "Sunset": ("#693c50", "#ffa45b"),
}

COLOR_LABELS = {
    "shell": "Scocca", "accent": "Controlli", "panel": "Pannelli",
    "wheel": "Ghiera", "play": "Play / Pausa", "icons": "Icone",
    "title": "Titoli", "secondary": "Testi secondari",
    "progress": "Avanzamento", "volume": "Volume",
}


def colors(theme, options):
    _, _, bg, fg, screen, accent, _ = theme
    text = QColor(*fg).name()
    result = dict(shell=QColor(*bg).name(), accent=accent, panel=screen or QColor(*bg).name(),
                  wheel=screen or accent, play=accent, icons=text, title=text,
                  secondary=text, progress=accent, volume=accent)
    if isinstance(options, dict):
        for key in result:
            if key in options and QColor(str(options[key])).isValid():
                result[key] = QColor(str(options[key])).name()
    return result


def read_preset(path):
    import json
    import re
    if path.stat().st_size > 8192:
        raise ValueError
    data = json.loads(path.read_text())
    if not isinstance(data, dict):
        raise ValueError
    skin, options = data.get("skin"), data.get("colors")
    if not isinstance(skin, str) or skin not in THEMES or not isinstance(options, dict):
        raise ValueError
    alpha = options.get("alpha")
    if type(alpha) is not int or not 175 <= alpha <= 255 or not {"shell", "accent"} <= options.keys():
        raise ValueError
    for key, value in options.items():
        if key != "alpha" and (key not in COLOR_LABELS or not isinstance(value, str)
                               or not re.fullmatch("#[0-9a-fA-F]{6}", value)):
            raise ValueError
    return skin, options
