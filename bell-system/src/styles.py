BLUE = "#123A63"
GOLD = "#D9A404"
RED = "#B42025"
DARK_BG = "#0E1827"
LIGHT_BG = "#F5F8FC"


def build_stylesheet(dark_mode: bool) -> str:
    bg = "#0B1320" if dark_mode else LIGHT_BG
    panel = "#16253A" if dark_mode else "#FFFFFF"
    text = "#EAF1F9" if dark_mode else "#1A2A3A"

    return f"""
    QWidget {{
        background-color: {bg};
        color: {text};
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 13px;
    }}
    QFrame#Card {{
        background-color: {panel};
        border-radius: 14px;
        border: 1px solid rgba(217,164,4,0.35);
    }}
    QFrame#HeroCard {{
        background-color: {'#1A2B44' if dark_mode else '#EAF2FB'};
        border-radius: 16px;
        border: 2px solid rgba(180,32,37,0.35);
    }}
    QPushButton {{
        background-color: {BLUE};
        color: white;
        border-radius: 10px;
        border: 1px solid #16395f;
        padding: 8px 14px;
        font-weight: 600;
    }}
    QPushButton:hover {{
        background-color: #255f9b;
    }}
    QPushButton#AccentButton {{
        background-color: {GOLD};
        color: #1c1c1c;
        border: none;
    }}
    QPushButton#DangerButton {{
        background-color: {RED};
        border: none;
    }}
    QListWidget, QTableWidget, QLineEdit, QSpinBox, QComboBox, QTimeEdit {{
        background-color: {'#243B55' if dark_mode else '#F7FAFE'};
        border-radius: 8px;
        border: 1px solid rgba(28,78,128,0.5);
        padding: 6px;
    }}
    QLabel#Heading {{
        font-size: 22px;
        font-weight: 700;
        color: {GOLD};
    }}
    QLabel#SubHeading {{
        font-size: 16px;
        font-weight: 600;
        color: {BLUE};
    }}
    QLabel#DigitalClock {{
        font-size: 28px;
        font-weight: 700;
        color: {GOLD};
        letter-spacing: 2px;
    }}
    QLabel#VersionTag {{
        font-size: 11px;
        color: {'#D0D9E6' if dark_mode else '#4B6178'};
        font-weight: 600;
    }}
    QLabel#StatValue {{
        font-size: 26px;
        font-weight: 700;
        color: {GOLD};
    }}
    QLabel#StatLabel {{
        font-size: 12px;
        color: {'#C4D4E8' if dark_mode else '#2A4365'};
        font-weight: 600;
    }}
    """
