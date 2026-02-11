BLUE = "#1C4E80"
GOLD = "#D9A404"
DARK_BG = "#102A43"
LIGHT_BG = "#F5F8FC"


def build_stylesheet(dark_mode: bool) -> str:
    bg = "#0F1C2E" if dark_mode else LIGHT_BG
    panel = "#1B2A41" if dark_mode else "#FFFFFF"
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
        background-color: #C0392B;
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
    """
