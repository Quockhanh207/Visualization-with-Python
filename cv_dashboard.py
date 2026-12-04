"""
Dashboard năng lực xử lý dữ liệu – CV cá nhân (Streamlit + Plotly)

Chạy:
    pip install streamlit plotly pandas
    streamlit run cv_dashboard.py

Đặt cùng thư mục với file này (hoặc thư mục con "data/") 5 file:
    profile.json, education.json, skills.csv, projects.csv, certifications.csv
"""

import copy
import datetime as dt
import html
import json
import re
import textwrap
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st
from streamlit import config as _st_config

# ------------------------------------------------------------------ #
# CẤU HÌNH CHUNG
# ------------------------------------------------------------------ #
# Đặt theme sáng, tông xanh navy. Nếu chưa có .streamlit/config.toml, theme này có hiệu lực từ lần tải
# lại trang kế tiếp (F5). Dùng file config.toml đi kèm để áp dụng ngay và ổn định.
try:
    for _k, _v in {"theme.base": "light", "theme.primaryColor": "#1F3A5F", "theme.backgroundColor": "#FFFFFF",
                   "theme.secondaryBackgroundColor": "#F3F5F8", "theme.textColor": "#1B2A41"}.items():
        _st_config.set_option(_k, _v)
except Exception:
    pass

st.set_page_config(
    page_title="Hồ sơ năng lực – Phân tích dữ liệu",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------ #
# GIAO DIỆN: BẢNG MÀU + TEMPLATE PLOTLY + CSS
# ------------------------------------------------------------------ #
NAVY, TEAL, GOLD, SLATE, BURGUNDY, GREEN = (
    "#1F3A5F", "#2A7F9E", "#B08D57", "#7A8CA5", "#8C4B4B", "#4F7F5F",
)
PALETTE = [NAVY, TEAL, GOLD, SLATE, BURGUNDY, GREEN]

_tpl = copy.deepcopy(pio.templates["plotly_white"])
_tpl.layout.colorway = PALETTE
_tpl.layout.font = dict(family="Inter, Segoe UI, Arial, sans-serif", size=13, color="#1B2A41")
pio.templates["cv"] = _tpl
pio.templates.default = "cv"

HOVER_STYLE = dict(bgcolor="white", bordercolor="#C9D3E0", font_color="#1B2A41",
                   font_size=13, align="left")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Source+Serif+4:wght@500;600;700&display=swap');
.block-container { max-width: 1180px; padding-top: 2rem; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {
    font-family: 'Source Serif 4', Georgia, 'Times New Roman', serif !important;
    color: #1F3A5F; font-weight: 600;
}
.stApp [data-testid="stHeading"] h2 {
    border-bottom: 2px solid #1F3A5F; padding-bottom: .4rem; margin-bottom: 1rem;
}
section[data-testid="stSidebar"] { background: #F3F5F8; border-right: 1px solid #DDE3EC; }
div[data-testid="stMetric"] {
    background: #FFFFFF; border: 1px solid #DDE3EC; border-left: 3px solid #1F3A5F;
    border-radius: 4px; padding: 10px 14px;
}
div[data-testid="stMetricLabel"] p { color: #5B6B82; font-size: .85rem; }
.stButton > button { border-radius: 4px; font-weight: 500; }
.cv-banner {
    background: linear-gradient(135deg, #14284B 0%, #1F3A5F 100%); color: #FFFFFF;
    padding: 28px 34px; border-radius: 6px; margin-bottom: 18px;
}
.cv-banner-eyebrow { letter-spacing: .16em; font-size: 12px; color: #C9D3E0; text-transform: uppercase; }
.cv-banner-name { font-family: 'Source Serif 4', Georgia, serif; font-size: 34px; font-weight: 700; margin: 6px 0 2px; }
.cv-banner-title { font-size: 17px; color: #D9BE8C; font-weight: 500; }
.cv-banner-meta { font-size: 14px; color: #C9D3E0; margin-top: 6px; }
.kpi-card {
    background: #FFFFFF; border: 1px solid #DDE3EC; border-radius: 6px;
    padding: 16px 18px; margin-bottom: 14px; min-height: 168px;
    box-shadow: 0 1px 2px rgba(16, 24, 40, .05);
}
.kpi-chip {
    display: inline-block; font-size: 11px; letter-spacing: .08em; text-transform: uppercase;
    padding: 2px 8px; border-radius: 3px; color: #FFFFFF; font-weight: 600;
}
.kpi-label { font-weight: 600; margin-top: 10px; color: #1B2A41; }
.kpi-value { font-family: 'Source Serif 4', Georgia, serif; font-size: 34px; font-weight: 700; line-height: 1.2; }
.kpi-desc { color: #5B6B82; font-size: 13px; margin-top: 2px; }
.kpi-note { color: #1B2A41; font-size: 12.5px; margin-top: 8px; padding-top: 8px; border-top: 1px dashed #DDE3EC; }
.stApp [data-testid="stMain"], .stApp [data-testid="stAppViewContainer"] { scroll-behavior: smooth; }
.stApp [data-testid="stHeading"] { scroll-margin-top: 1rem; }
/* ---- Phông chữ ---- */
.stApp, .stApp p, .stApp label, .stApp li, .stApp button, .stApp input, .stApp textarea {
    font-family: 'Inter', 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
}
footer { visibility: hidden; }

/* ---- Màu nhấn thống nhất (navy) cho các widget ---- */
.stApp a { color: #1F5F8B; }
span[data-baseweb="tag"] { background-color: #1F3A5F !important; color: #FFFFFF !important; }
span[data-baseweb="tag"] span { color: #FFFFFF !important; }
div[data-baseweb="slider"] div[role="slider"] { background-color: #1F3A5F !important; }
[data-baseweb="tab-highlight"] { background-color: #1F3A5F !important; }
button[role="tab"][aria-selected="true"] { color: #1F3A5F !important; font-weight: 600; }
button[kind="primary"], button[data-testid="stBaseButton-primary"] {
    background-color: #1F3A5F !important; border-color: #1F3A5F !important; color: #FFFFFF !important;
}
button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover { background-color: #14284B !important; }
button[kind="secondary"], button[data-testid="stBaseButton-secondary"] { border-color: #C9D3E0; color: #1B2A41; }
button[kind="secondary"]:hover, button[data-testid="stBaseButton-secondary"]:hover {
    border-color: #1F3A5F; color: #1F3A5F;
}

/* ---- Khung nội dung ---- */
div[data-testid="stExpander"] { border: 1px solid #DDE3EC; border-radius: 6px; background: #FFFFFF; }
div[data-testid="stExpander"] summary { font-weight: 600; color: #1F3A5F; }
div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 6px; }
div[data-testid="stTabs"] button[role="tab"] { padding: 8px 18px; }

/* ---- Thanh bên: thương hiệu + mục lục ---- */
section[data-testid="stSidebar"] > div:first-child { padding-top: .5rem; }
.side-brand { padding: 14px 14px 12px; background: #1F3A5F; border-radius: 6px; margin-bottom: 18px; }
.side-brand-name { font-family: 'Source Serif 4', Georgia, serif; color: #FFFFFF; font-size: 18px; font-weight: 600; }
.side-brand-role { color: #D9BE8C; font-size: 13px; margin-top: 2px; }
.nav-title {
    font-size: 11px; letter-spacing: .16em; font-weight: 600; color: #5B6B82; text-transform: uppercase;
    margin: 14px 2px 6px;
}
.nav-list a {
    display: flex; align-items: baseline; gap: 10px; padding: 8px 10px; margin-bottom: 2px;
    border-radius: 4px; border-left: 3px solid transparent;
    color: #1B2A41 !important; text-decoration: none !important; font-size: 14px;
}
.nav-list a:hover { background: #E6ECF4; border-left-color: #1F3A5F; color: #1F3A5F !important; }
.nav-list a .nav-num { color: #7A8CA5; min-width: 1.5em; font-variant-numeric: tabular-nums; }
.nav-list a.nav-top { font-weight: 600; }
.st-key-nav button {
    justify-content: flex-start; text-align: left; border: none; border-left: 3px solid transparent;
    border-radius: 4px; background: transparent; box-shadow: none; padding: 6px 10px; min-height: 0;
}
.st-key-nav button p { text-align: left; width: 100%; font-size: 14px; }
.st-key-nav button[kind="secondary"], .st-key-nav button[data-testid="stBaseButton-secondary"] { background: transparent; }
.st-key-nav button[kind="secondary"]:hover, .st-key-nav button[data-testid="stBaseButton-secondary"]:hover {
    background: #E6ECF4; border-left-color: #1F3A5F;
}
.st-key-nav button[kind="primary"], .st-key-nav button[data-testid="stBaseButton-primary"] {
    background-color: #1F3A5F !important; color: #FFFFFF !important; border-left-color: #D9BE8C !important;
}

/* ---- Chân trang ---- */
.cv-footer {
    margin-top: 2.5rem; padding-top: 12px; border-top: 1px solid #DDE3EC;
    color: #5B6B82; font-size: 12.5px; text-align: center;
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data" if (BASE_DIR / "data" / "skills.csv").exists() else BASE_DIR

DATA_FILES = ["skills.csv", "projects.csv", "certifications.csv", "profile.json", "education.json"]


def data_signature(folder: Path) -> tuple:
    """Thời điểm sửa của 5 file dữ liệu. Làm khóa cache: file đổi -> dữ liệu và KPI tự tính lại."""
    return tuple((n, (folder / n).stat().st_mtime_ns if (folder / n).exists() else 0) for n in DATA_FILES)


SIG = data_signature(DATA_DIR)

# Mô tả cho từng nhóm kỹ năng (khớp với cột skill_category trong skills.csv)
GROUP_META = {
    "Programming Language": {
        "desc": "Ngôn ngữ lập trình dùng để thu thập, xử lý và tự động hóa các tác vụ dữ liệu.",
    },
    "Database & Query": {
        "desc": "Truy vấn, tổng hợp và quản lý dữ liệu trong cơ sở dữ liệu quan hệ.",
    },
    "Data Processing": {
        "desc": "Làm sạch, biến đổi và chuẩn hóa dữ liệu thô thành dữ liệu sẵn sàng phân tích.",
    },
    "Data Analysis": {
        "desc": "Khám phá dữ liệu, phân tích thống kê và tìm ra insight phục vụ ra quyết định.",
    },
    "Data Visualization": {
        "desc": "Xây dựng biểu đồ, mô hình đo lường và dashboard trực quan hóa dữ liệu.",
    },
}
DEFAULT_META = {"desc": "Nhóm kỹ năng chuyên môn."}

# Ánh xạ kỹ năng -> môn học (education.json) để lấy "điểm học tập".
# Đây là cách gán thủ công, bạn có thể chỉnh lại cho phù hợp.
SKILL_SUBJECTS = {
    "Python": ["Lập trình Python", "Nhập môn lập trình"],
    "SQL": ["SQL Cơ bản", "SQL Nâng cao"],
    "Pandas": ["Phân tích dữ liệu với Pandas"],
    "NumPy": ["Phân tích dữ liệu với NumPy"],
    "Power BI": ["Trực quan dữ liệu cơ bản", "Trực quan dữ liệu nâng cao"],
    "DAX": ["Trực quan dữ liệu nâng cao"],
    "Data Cleaning": ["Phân tích dữ liệu cơ bản", "Phân tích dữ liệu với Pandas"],
    "Statistical Analysis": ["Xác suất và thống kê", "Phân tích dữ liệu nâng cao"],
    "Exploratory Data Analysis (EDA)": ["Phân tích dữ liệu cơ bản", "Phân tích dữ liệu nâng cao"],
    "Dashboard Design": ["Trực quan dữ liệu nâng cao", "Câu chuyện dữ liệu"],
}

DATASETS = ["Tổng hợp", "Kinh nghiệm thực hành", "Điểm học tập (GPA)", "Mức độ dùng trong dự án"]
COLORS = {
    "Tổng hợp": "#1F3A5F",
    "Kinh nghiệm thực hành": "#2A7F9E",
    "Điểm học tập (GPA)": "#B08D57",
    "Mức độ dùng trong dự án": "#7A8CA5",
}


# Mục lục: (khóa, tên hiển thị, mô tả hiện khi rê chuột vào dấu "?" cạnh ô chọn)
SECTIONS = [
    ("intro", "1. Giới thiệu cá nhân",
     "Thông tin liên hệ, giới thiệu bản thân, mục tiêu nghề nghiệp, học vấn và chứng chỉ."),
    ("kpi", "2. Chỉ số KPI cá nhân",
     "Thẻ KPI: số kỹ năng, dự án, chứng chỉ, GPA tích lũy, số tín chỉ, tỷ lệ hoàn thành mục tiêu."),
    ("academic", "3. Kết quả học tập",
     "Thống kê GPA theo học kỳ, môn đạt/chưa đạt, heatmap điểm và so sánh hai học kỳ."),
    ("overview", "4. Tổng quan năng lực",
     "Các nhóm kỹ năng dạng thẻ: mô tả, số lượng kỹ năng, bấm để xem chi tiết từng nhóm."),
    ("radar", "5. Biểu đồ Radar",
     "Radar năng lực 0–100: chọn nhóm kỹ năng và bật/tắt các bộ dữ liệu để so sánh."),
    ("skilldev", "6. Phát triển kỹ năng",
     "Số kỹ năng theo nhóm, mức độ thường xuyên sử dụng, diễn biến theo học kỳ/tháng, kỹ năng tiến bộ nhất."),
    ("competency", "7. Nhóm năng lực nổi bật",
     "Chấm điểm 6 nhóm năng lực theo tiêu chí, xếp hạng và nêu ba nhóm nổi bật nhất."),
    ("certproj", "8. Chứng chỉ và dự án",
     "Thống kê chứng chỉ (lĩnh vực, năm, đơn vị cấp) và dự án (lĩnh vực, công nghệ, trạng thái, thời gian)."),
    ("filter", "9. Lọc dự án theo công nghệ",
     "Lọc dự án theo ngôn ngữ, công cụ, phương pháp, loại dữ liệu; có đếm số dự án sau lọc."),
    ("detail", "10. Chi tiết dự án",
     "Xem chi tiết một dự án: bài toán, dataset, tiền xử lý, EDA, biểu đồ, kết quả, công cụ."),
    ("tooltip", "11. Tooltip biểu đồ",
     "Các biểu đồ minh họa tooltip: phân tích kỹ năng, điểm GPA theo môn, timeline dự án."),
]


def hex_to_rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


# Mô tả ngắn của từng kỹ năng (dùng trong tooltip của biểu đồ)
SKILL_DESC = {
    "Python": "Ngôn ngữ lập trình dùng để thu thập, xử lý và tự động hóa phân tích dữ liệu.",
    "SQL": "Truy vấn, lọc, nối và tổng hợp dữ liệu trong cơ sở dữ liệu quan hệ.",
    "Pandas": "Thư viện Python để làm sạch, biến đổi và phân tích dữ liệu dạng bảng.",
    "NumPy": "Thư viện Python cho tính toán số học và xử lý mảng nhiều chiều.",
    "Power BI": "Công cụ BI để mô hình hóa dữ liệu và xây dựng báo cáo, dashboard tương tác.",
    "DAX": "Ngôn ngữ công thức trong Power BI để tạo measure và cột tính toán.",
    "Data Cleaning": "Xử lý giá trị thiếu, trùng lặp, sai định dạng để chuẩn hóa dữ liệu.",
    "Statistical Analysis": "Dùng thống kê mô tả và suy diễn để rút ra kết luận từ dữ liệu.",
    "Exploratory Data Analysis (EDA)": "Khám phá phân phối, xu hướng và quan hệ giữa các biến trước khi phân tích sâu.",
    "Dashboard Design": "Thiết kế bố cục, chỉ số và trải nghiệm tương tác của dashboard.",
}


def wrap_tip(text, width: int = 40) -> str:
    """Ngắt dòng bằng <br> để tooltip của Plotly không bị quá dài."""
    return "<br>".join(textwrap.wrap(str(text), width=width)) or "—"


# ------------------------------------------------------------------ #
# ĐỌC DỮ LIỆU
# ------------------------------------------------------------------ #
@st.cache_data
def load_data(data_dir: str, signature: tuple = ()):
    d = Path(data_dir)
    skills = pd.read_csv(d / "skills.csv", encoding="utf-8-sig")
    projects = pd.read_csv(d / "projects.csv", encoding="utf-8-sig")
    certs = pd.read_csv(d / "certifications.csv", encoding="utf-8-sig")
    with open(d / "profile.json", encoding="utf-8") as f:
        profile = json.load(f)
    with open(d / "education.json", encoding="utf-8") as f:
        education = json.load(f)

    projects["start_dt"] = pd.to_datetime(projects["start_date"], format="%d/%m/%Y", errors="coerce")
    projects["end_dt"] = pd.to_datetime(projects["end_date"], format="%d/%m/%Y", errors="coerce")
    certs["issue_dt"] = pd.to_datetime(certs["issue_date"], format="%d/%m/%Y", errors="coerce")

    skills["last_used_date"] = pd.to_datetime(
        skills["last_used_date"], format="%d/%m/%Y", errors="coerce"
    )
    skills["related_projects"] = skills["related_projects"].fillna("")
    skills["project_list"] = skills["related_projects"].apply(
        lambda s: [p.strip() for p in str(s).split(",") if p.strip()]
    )
    skills["project_count"] = skills["project_list"].apply(len)

    # GPA tốt nhất của từng môn (môn học lại lấy lần cao nhất, bỏ môn chưa có điểm)
    subject_gpa = {}
    for edu in education:
        for sub in edu.get("subjects", []):
            if sub.get("gpa") is not None:
                name = sub["subject_name"]
                subject_gpa[name] = max(subject_gpa.get(name, 0), sub["gpa"])

    return skills, projects, certs, profile, subject_gpa


@st.cache_data
def load_education(data_dir: str, signature: tuple = ()):
    with open(Path(data_dir) / "education.json", encoding="utf-8") as f:
        return json.load(f)


def build_scores(skills: pd.DataFrame, subject_gpa: dict, n_projects: int, months_for_100: int):
    """Tính điểm 0–100 cho từng kỹ năng theo 3 tiêu chí + điểm tổng hợp."""
    df = skills.copy()

    df["Kinh nghiệm thực hành"] = (df["experience_months"] / months_for_100 * 100).clip(upper=100)

    df["Mức độ dùng trong dự án"] = df["project_count"] / max(n_projects, 1) * 100

    def gpa_score(skill_name):
        vals = [subject_gpa[s] for s in SKILL_SUBJECTS.get(skill_name, []) if s in subject_gpa]
        return sum(vals) / len(vals) / 4 * 100 if vals else None

    df["Điểm học tập (GPA)"] = df["skill_name"].apply(gpa_score)

    base = ["Kinh nghiệm thực hành", "Điểm học tập (GPA)", "Mức độ dùng trong dự án"]
    df["Tổng hợp"] = df[base].mean(axis=1, skipna=True)
    df[DATASETS] = df[DATASETS].astype(float).round(1)
    return df


# ------------------------------------------------------------------ #
# TẢI DỮ LIỆU
# ------------------------------------------------------------------ #
try:
    skills_raw, projects, certs, profile, subject_gpa = load_data(str(DATA_DIR), SIG)
except FileNotFoundError as e:
    st.error(f"Không tìm thấy file dữ liệu: {e.filename}. Hãy đặt 5 file CV cùng thư mục với app.")
    st.stop()

# ------------------------------------------------------------------ #
# THANH BÊN: MỤC LỤC + THIẾT LẬP
# ------------------------------------------------------------------ #
SECTION_KEYS = [k for k, _, _ in SECTIONS]
st.session_state.setdefault("nav_section", SECTION_KEYS[0])


def go_section(key: str):
    st.session_state["nav_section"] = key


def split_label(label: str):
    m = re.match(r"^(\d+)\.\s*(.*)$", label)
    return (m.group(1) + ".", m.group(2)) if m else ("", label)


with st.sidebar:
    st.markdown(
        '<div class="side-brand">'
        f'<div class="side-brand-name">{html.escape(str(profile.get("full_name", "")))}</div>'
        f'<div class="side-brand-role">{html.escape(str(profile.get("job_title", "")))}</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    st.markdown('<div class="nav-title">Mục lục</div>', unsafe_allow_html=True)
    _modes = ["Toàn bộ", "Từng mục"]
    _mode_help = ("Toàn bộ: hiển thị mọi mục trên một trang, bấm tên mục để cuộn tới đó. "
                  "Từng mục: mỗi lần chỉ hiển thị một mục được chọn.")
    if hasattr(st, "segmented_control"):
        view_mode = st.segmented_control("Chế độ xem", _modes, default=_modes[0], key="view_mode",
                                         label_visibility="collapsed", help=_mode_help) or _modes[0]
    else:
        view_mode = st.radio("Chế độ xem", _modes, horizontal=True, key="view_mode",
                             label_visibility="collapsed", help=_mode_help)

    if view_mode == "Từng mục":
        active = {k: (k == st.session_state["nav_section"]) for k in SECTION_KEYS}
        with st.container(key="nav"):
            for k, label, desc in SECTIONS:
                st.button(label, key=f"nav_{k}", on_click=go_section, args=(k,), width="stretch",
                          type="primary" if active[k] else "secondary", help=desc)
        st.caption("Bộ lọc dữ liệu ở đầu trang áp dụng cho mọi mục.")
    else:
        active = {k: True for k in SECTION_KEYS}
        items = ['<a class="nav-top" href="#top" target="_self"><span class="nav-num"></span>Đầu trang</a>',
                 '<a class="nav-top" href="#sec-filters" target="_self" title="Khoảng thời gian, học kỳ, '
                 'lĩnh vực dự án, công nghệ, nhóm kỹ năng, lĩnh vực chứng chỉ.">'
                 '<span class="nav-num"></span>Bộ lọc dữ liệu</a>']
        for k, label, desc in SECTIONS:
            num, text = split_label(label)
            items.append(f'<a href="#sec-{k}" target="_self" title="{html.escape(desc)}">'
                         f'<span class="nav-num">{num}</span>{html.escape(text)}</a>')
        st.markdown('<nav class="nav-list">' + "".join(items) + "</nav>", unsafe_allow_html=True)

    st.markdown('<div class="nav-title">Thiết lập</div>', unsafe_allow_html=True)
    with st.expander("Cách tính điểm 0–100"):
        months_for_100 = st.slider("Số tháng kinh nghiệm tương ứng 100 điểm", 6, 36, 12, step=3)
        st.caption(
            "- **Kinh nghiệm**: `experience_months / số tháng chuẩn × 100`\n"
            "- **GPA**: điểm trung bình các môn liên quan `/ 4 × 100`\n"
            "- **Dự án**: `số dự án dùng kỹ năng / tổng số dự án × 100`\n"
            "- **Tổng hợp**: trung bình 3 tiêu chí trên"
        )
    with st.expander("Thiết lập đánh giá"):
        st.caption("Các giá trị mặc định là giả định của ứng dụng, hãy chỉnh theo quy chế của trường.")
        pass_th = st.number_input("Ngưỡng điểm đạt môn (thang 4)", 0.0, 4.0, 2.0, 0.25,
                                  help="Môn có điểm từ ngưỡng này trở lên được tính là Đạt.")
        good_th = st.number_input("Ngưỡng kết quả tốt (thang 4)", 0.0, 4.0, 3.2, 0.05,
                                  help="Môn có điểm từ ngưỡng này trở lên được tính là kết quả tốt.")
        default_credits = st.number_input("Số tín chỉ mặc định mỗi môn", 0, 10, 0, 1,
                                          help="Dữ liệu chưa có số tín chỉ. Nhập số > 0 để áp dụng cho mọi môn "
                                               "chưa khai báo riêng; để 0 nếu chưa biết.")
        target_gpa = st.slider("Mục tiêu GPA", 2.0, 4.0, 3.5, 0.05)
        target_skill = st.slider("Mục tiêu điểm kỹ năng (0–100)", 20, 100, 60, 5,
                                 help="Kỹ năng đạt mục tiêu khi điểm tổng hợp từ mức này trở lên.")
    st.button("Tải lại dữ liệu từ file", on_click=st.cache_data.clear, width="stretch",
              help="Xóa bộ nhớ đệm và đọc lại 5 file dữ liệu để cập nhật mọi chỉ số.")

# ------------------------------------------------------------------ #
# TIÊU ĐỀ
# ------------------------------------------------------------------ #
_edu0 = (load_education(str(DATA_DIR), SIG) or [{}])[0]
_meta = " · ".join(x for x in (_edu0.get("school"), _edu0.get("major")) if x)
_contact = " · ".join(str(x) for x in (profile.get("email"), profile.get("github_url")) if x)
st.markdown(
    '<div class="cv-banner" id="top">'
    '<div class="cv-banner-eyebrow">Hồ sơ năng lực · Phân tích dữ liệu</div>'
    f'<div class="cv-banner-name">{html.escape(str(profile.get("full_name", "")))}</div>'
    f'<div class="cv-banner-title">{html.escape(str(profile.get("job_title", "")))}</div>'
    f'<div class="cv-banner-meta">{html.escape(_meta)}</div>'
    f'<div class="cv-banner-meta">{html.escape(_contact)}</div>'
    "</div>",
    unsafe_allow_html=True,
)


# ================================================================== #
# BỘ LỌC DỮ LIỆU TOÀN CỤC (áp dụng cho KPI và các biểu đồ liên quan)
# ================================================================== #
SEASON_ORDER = {"Spring": 0, "Summer": 1, "Fall": 2}
# Giả định thời gian học kỳ: Spring T1–T4, Summer T5–T8, Fall T9–T12
SEMESTER_MONTHS = {"Spring": (1, 4), "Summer": (5, 8), "Fall": (9, 12)}


def semester_range(sem: str):
    season, year = sem.split()
    m0, m1 = SEMESTER_MONTHS[season]
    return pd.Timestamp(int(year), m0, 1), pd.Timestamp(int(year), m1, 1) + pd.offsets.MonthEnd(0)


def sem_sort_key(sem: str):
    season, year = sem.split()
    return int(year), SEASON_ORDER[season]


def split_techs(value) -> list:
    return [t.strip() for t in str(value).split(",") if t.strip()]


projects_all, certs_all = projects, certs  # từ đây `projects`, `certs` là bản đã lọc

_edu_raw = load_education(str(DATA_DIR), SIG)
all_sems = sorted({sub["semester"] for e in _edu_raw for sub in e["subjects"]}, key=sem_sort_key)
all_years = sorted({int(x.split()[1]) for x in all_sems})
all_pcats = sorted(projects_all["project_category"].dropna().unique().tolist())
all_techs = sorted({t for v in projects_all["technologies"] for t in split_techs(v)}, key=str.lower)
all_groups = list(dict.fromkeys(skills_raw["skill_category"]))
all_ccats = sorted(certs_all["cert_category"].dropna().unique().tolist())

_bounds = [semester_range(all_sems[0])[0], semester_range(all_sems[-1])[1]]
_bounds += projects_all["start_dt"].dropna().tolist() + projects_all["end_dt"].dropna().tolist()
_bounds += certs_all["issue_dt"].dropna().tolist()
dmin, dmax = min(_bounds).date(), max(_bounds).date()

FILTER_KEYS = ["f_dates", "ac_scope", "ac_sem", "ac_year", "f_pcat", "f_tech", "f_group", "f_ccat"]


def reset_filters():
    for k in FILTER_KEYS:
        st.session_state.pop(k, None)


st.markdown('<div id="sec-filters"></div>', unsafe_allow_html=True)
with st.expander("Bộ lọc dữ liệu", expanded=True):
    st.caption("Bộ lọc áp dụng cho KPI, thống kê học tập, biểu đồ kỹ năng, chứng chỉ và dự án bên dưới.")
    fc1, fc2, fc3 = st.columns([1.2, 1, 1.6])
    dates = fc1.date_input(
        "Khoảng thời gian", value=(dmin, dmax), min_value=dmin, max_value=dmax,
        key="f_dates", format="DD/MM/YYYY",
        help="Áp dụng cho học kỳ, dự án (giao với khoảng thời gian), chứng chỉ (ngày cấp) và các mốc diễn biến kỹ năng.",
    )
    scope = fc2.radio("Học kỳ / năm học", ["Tất cả", "Theo học kỳ", "Theo năm"], key="ac_scope")
    if scope == "Theo học kỳ":
        sel_sems = fc3.multiselect("Chọn học kỳ", all_sems, default=all_sems, key="ac_sem")
    elif scope == "Theo năm":
        _years = fc3.multiselect("Chọn năm", all_years, default=all_years, key="ac_year")
        sel_sems = [x for x in all_sems if int(x.split()[1]) in _years]
    else:
        sel_sems = list(all_sems)
        fc3.caption("Đang dùng tất cả học kỳ.")

    g1, g2, g3, g4 = st.columns(4)
    f_pcat = g1.multiselect("Lĩnh vực dự án", all_pcats, key="f_pcat", placeholder="Tất cả")
    f_tech = g2.multiselect("Công nghệ dự án", all_techs, key="f_tech", placeholder="Tất cả")
    f_group = g3.multiselect("Nhóm kỹ năng", all_groups, key="f_group", placeholder="Tất cả")
    f_ccat = g4.multiselect("Lĩnh vực chứng chỉ", all_ccats, key="f_ccat", placeholder="Tất cả")
    st.button("Đặt lại bộ lọc", on_click=reset_filters)
    summary_slot = st.empty()

# ---- Áp dụng bộ lọc ----
if isinstance(dates, (list, tuple)) and len(dates) == 2:
    range_start, range_end = pd.Timestamp(dates[0]), pd.Timestamp(dates[1])
elif isinstance(dates, (list, tuple)) and len(dates) == 1:
    range_start, range_end = pd.Timestamp(dates[0]), pd.Timestamp(dmax)
else:
    range_start, range_end = pd.Timestamp(dmin), pd.Timestamp(dmax)

sel_semesters = [x for x in sel_sems
                 if semester_range(x)[0] <= range_end and semester_range(x)[1] >= range_start]

_mask_p = (projects_all["start_dt"] <= range_end) & (projects_all["end_dt"] >= range_start)
if f_pcat:
    _mask_p &= projects_all["project_category"].isin(f_pcat)
if f_tech:
    _mask_p &= projects_all["technologies"].apply(lambda v: bool(set(split_techs(v)) & set(f_tech)))
projects = projects_all[_mask_p].reset_index(drop=True)

_mask_c = certs_all["issue_dt"].between(range_start, range_end)
if f_ccat:
    _mask_c &= certs_all["cert_category"].isin(f_ccat)
certs = certs_all[_mask_c].reset_index(drop=True)

sel_groups = f_group or all_groups

RECENCY_WINDOW_DAYS = 180


def add_frequency(df: pd.DataFrame, ref_date: pd.Timestamp) -> pd.DataFrame:
    """Điểm 0–100 cho mức độ thường xuyên sử dụng = trung bình của 3 thành phần."""
    out = df.copy()
    days = (ref_date - out["last_used_date"]).dt.days.clip(lower=0)
    out["Độ gần đây"] = (100 - days / RECENCY_WINDOW_DAYS * 100).clip(lower=0).round(1)
    comps = ["Độ gần đây", "Mức độ dùng trong dự án", "Kinh nghiệm thực hành"]
    out["Tần suất sử dụng"] = out[comps].mean(axis=1).round(1)
    return out


skills_all = build_scores(skills_raw, subject_gpa, len(projects_all), months_for_100)
ref_date = skills_all["last_used_date"].max()  # mốc tham chiếu: lần dùng kỹ năng gần nhất trong dữ liệu
skills_all = add_frequency(skills_all, ref_date)
skills = skills_all[skills_all["skill_category"].isin(sel_groups)].reset_index(drop=True)
project_names = dict(zip(projects_all["project_id"], projects_all["project_name"]))
groups = list(dict.fromkeys(skills["skill_category"]))  # giữ thứ tự xuất hiện

# ------------------------------------------------------------------ #
# DỮ LIỆU HỌC TẬP + HÀM TÍNH KPI
# ------------------------------------------------------------------ #

# education.json không có số tín chỉ. Có thể khai báo tại đây, ví dụ {"Lập trình Python": 3},
# hoặc thêm khóa "credits" cho từng môn trong education.json.
SUBJECT_CREDITS: dict = {}

STATUS_COLORS = {"Đạt": NAVY, "Chưa đạt": BURGUNDY, "Đang học": "#9AA5B5"}


def build_academic(edu_list, pass_th, good_th, default_credits) -> pd.DataFrame:
    rows = []
    for e in edu_list:
        for sub in e["subjects"]:
            season, year = sub["semester"].split()
            gpa = sub["gpa"]
            credits = sub.get("credits") or SUBJECT_CREDITS.get(sub["subject_name"]) or (default_credits or None)
            if gpa is None:
                status = "Đang học"
            elif gpa >= pass_th:
                status = "Đạt"
            else:
                status = "Chưa đạt"
            rows.append({
                "subject": sub["subject_name"], "semester": sub["semester"], "year": int(year),
                "sem_key": int(year) * 3 + SEASON_ORDER[season], "gpa": gpa,
                "credits": credits, "status": status,
                "good": gpa is not None and gpa >= good_th,
            })
    df = pd.DataFrame(rows)
    df["gpa"] = pd.to_numeric(df["gpa"])
    df["credits"] = pd.to_numeric(df["credits"])
    return df.sort_values("sem_key", kind="stable").reset_index(drop=True)


def best_attempts(df: pd.DataFrame) -> pd.DataFrame:
    """Mỗi môn lấy lần có điểm cao nhất (môn học lại không bị tính trùng)."""
    g = df[df["gpa"].notna()]
    return g.sort_values("gpa").groupby("subject", as_index=False).tail(1)


def gpa_overall(df: pd.DataFrame):
    b = best_attempts(df)
    if b.empty:
        return None
    if b["credits"].notna().all() and b["credits"].sum() > 0:  # đủ dữ liệu tín chỉ -> trọng số tín chỉ
        return float((b["gpa"] * b["credits"]).sum() / b["credits"].sum())
    return float(b["gpa"].mean())


def credits_completed(df: pd.DataFrame):
    b = best_attempts(df)
    b = b[b["status"] == "Đạt"]
    if b.empty:
        return 0
    if b["credits"].isna().any():
        return None  # thiếu dữ liệu tín chỉ
    return int(b["credits"].sum())


def semester_stats(df: pd.DataFrame) -> dict:
    g = df[df["gpa"].notna()]
    return {
        "n_subjects": len(df), "n_graded": len(g),
        "gpa": float(g["gpa"].mean()) if len(g) else None,
        "n_pass": int((df["status"] == "Đạt").sum()),
        "n_fail": int((df["status"] == "Chưa đạt").sum()),
        "n_ongoing": int((df["status"] == "Đang học").sum()),
        "good_rate": float(g["good"].sum() / len(g)) if len(g) else None,
        "credits": credits_completed(df),
    }


def subject_lines(df: pd.DataFrame) -> str:
    """Danh sách 'môn: điểm' dùng trong tooltip."""
    return "<br>".join(
        f"{r.subject}: <b>{r.gpa:.2f}</b>" if pd.notna(r.gpa) else f"{r.subject}: đang học"
        for r in df.itertuples()
    )


def fmt_num(x, spec: str = ".2f", unit: str = "") -> str:
    return "—" if x is None or (isinstance(x, float) and pd.isna(x)) else f"{x:{spec}}{unit}"


acad_all = build_academic(load_education(str(DATA_DIR), SIG), pass_th, good_th, default_credits)
acad = acad_all[acad_all["semester"].isin(sel_semesters)].reset_index(drop=True)  # theo bộ lọc
sem_order = acad.drop_duplicates("semester")["semester"].tolist()  # đã sắp theo thời gian

summary_slot.caption(
    f"Đang áp dụng: {len(sel_semesters)}/{len(all_sems)} học kỳ · {len(projects)}/{len(projects_all)} dự án · "
    f"{len(certs)}/{len(certs_all)} chứng chỉ · {len(skills)}/{len(skills_all)} kỹ năng · "
    f"{range_start:%d/%m/%Y} – {range_end:%d/%m/%Y}"
)


# ================================================================== #
# MỤC 1: GIỚI THIỆU CÁ NHÂN
# ================================================================== #
def fmt_date(value, fmt_in: str = "%Y-%m-%d") -> str:
    try:
        return pd.to_datetime(value, format=fmt_in).strftime("%d/%m/%Y")
    except (ValueError, TypeError):
        return str(value or "")


def find_avatar():
    """Ưu tiên file avatar.png/jpg cạnh app; nếu không có thì dùng avatar_url (Google Drive)."""
    for folder in (BASE_DIR, DATA_DIR, BASE_DIR / "images", DATA_DIR / "images"):
        for ext in ("png", "jpg", "jpeg", "webp"):
            f = folder / f"avatar.{ext}"
            if f.exists():
                return str(f)
    url = profile.get("avatar_url") or ""
    m = re.search(r"/d/([\w-]+)", url) or re.search(r"[?&]id=([\w-]+)", url)
    if m:  # link Drive dạng thumbnail để nhúng được (file cần chia sẻ công khai)
        return f"https://drive.google.com/thumbnail?id={m.group(1)}&sz=w600"
    return url or None


if active["intro"]:
    st.write("")
    st.header("1. Giới thiệu cá nhân", anchor="sec-intro")

    col_img, col_info = st.columns([1, 3])
    with col_img:
        avatar = find_avatar()
        if avatar:
            st.image(avatar, width=220)
        else:
            parts = str(profile.get("full_name", "?")).split()
            initials = "".join(w[0] for w in parts[-2:]).upper()
            st.markdown(
                "<div style='width:160px;height:160px;border-radius:50%;background:#636EFA;color:white;"
                f"display:flex;align-items:center;justify-content:center;font-size:56px;'>{initials}</div>",
                unsafe_allow_html=True,
            )

    with col_info:
        st.markdown(f"## {profile.get('full_name', '')}")
        st.markdown(f"**{profile.get('job_title', '')}**")
        dob = profile.get("date_of_birth") or profile.get("data_of_birth")  # file gốc ghi "data_of_birth"
        info = []
        if dob:
            info.append(f"**Ngày sinh:** {fmt_date(dob)}")
        if profile.get("email"):
            info.append(f"**Email:** [{profile['email']}](mailto:{profile['email']})")
        if profile.get("phone"):
            info.append(f"**Điện thoại:** {profile['phone']}")
        if profile.get("address"):
            info.append(f"**Địa chỉ:** {profile['address']}")
        st.markdown("  \n".join(info))

        links = [("GitHub", profile.get("github_url")), ("LinkedIn", profile.get("linkedin_url")),
                 ("Portfolio", profile.get("portfolio_url"))]
        links = [(n, u) for n, u in links if u]
        if links:
            for c, (n, u) in zip(st.columns(len(links)), links):
                c.link_button(n, u, width="stretch")

    a1, a2 = st.columns(2)
    with a1:
        with st.container(border=True):
            st.markdown("#### Giới thiệu bản thân")
            st.write(profile.get("about_me", ""))
    with a2:
        with st.container(border=True):
            st.markdown("#### Mục tiêu nghề nghiệp")
            st.write(profile.get("career_objective", ""))

    # Học vấn
    st.markdown("#### Học vấn")
    for e in load_education(str(DATA_DIR), SIG):
        n_graded = sum(1 for sub in e["subjects"] if sub["gpa"] is not None)
        st.markdown(
            f"**{e['school']}** · {e['major']} ({e['degree']})  \n"
            f"{fmt_date(e['start_date'])} – {fmt_date(e['end_date'])} · "
            f"{n_graded} lượt môn đã có điểm"
        )

    with st.expander(f"Chứng chỉ ({len(certs_all)})"):
        cdf = certs_all.copy()
        cdf["issue_dt"] = pd.to_datetime(cdf["issue_date"], format="%d/%m/%Y", errors="coerce")
        cdf = cdf.sort_values("issue_dt", ascending=False)
        st.dataframe(
            cdf[["cert_name", "issuing_organization", "cert_category", "issue_dt", "credential_url"]]
            .rename(columns={"cert_name": "Chứng chỉ", "issuing_organization": "Đơn vị cấp",
                             "cert_category": "Lĩnh vực", "issue_dt": "Ngày cấp",
                             "credential_url": "Liên kết"}),
            hide_index=True, width="stretch",
            column_config={
                "Ngày cấp": st.column_config.DateColumn("Ngày cấp", format="DD/MM/YYYY"),
                "Liên kết": st.column_config.LinkColumn("Liên kết", display_text="Xem"),
            },
        )
    st.markdown("[Về đầu trang](#top)")


# ================================================================== #
# MỤC 2: CHỈ SỐ KPI CÁ NHÂN
# ================================================================== #
def kpi_html(group, color, label, value, desc, note=""):
    note_html = f'<div class="kpi-note">{html.escape(note)}</div>' if note else ""
    return (
        f'<div class="kpi-card" style="border-top:4px solid {color}">'
        f'<span class="kpi-chip" style="background:{color}">{html.escape(group)}</span>'
        f'<div class="kpi-label">{html.escape(label)}</div>'
        f'<div class="kpi-value" style="color:{color}">{html.escape(str(value))}</div>'
        f'<div class="kpi-desc">{html.escape(desc)}</div>{note_html}</div>'
    )


if active["kpi"]:
    st.write("")
    st.header("2. Chỉ số KPI cá nhân", anchor="sec-kpi")
    st.caption("Các chỉ số tự tính lại khi dữ liệu trong 5 file, bộ lọc dữ liệu hoặc phần thiết lập ở thanh bên thay đổi.")

    gpa_all = gpa_overall(acad)
    credits_done = credits_completed(acad)
    n_skill_ok = int((skills["Tổng hợp"] >= target_skill).sum())
    skill_prog = n_skill_ok / len(skills) if len(skills) else 0.0
    gpa_prog = min(gpa_all / target_gpa, 1.0) if gpa_all else 0.0
    goal_rate = (gpa_prog + skill_prog) / 2

    cards = [
        kpi_html("Kỹ năng", NAVY, "Tổng số kỹ năng", len(skills),
                 "Số lượng kỹ năng đã học và tích lũy.",
                 f"{skills['skill_category'].nunique()} nhóm kỹ năng"),
        kpi_html("Dự án", TEAL, "Tổng số dự án", len(projects),
                 "Số dự án đã tham gia hoặc hoàn thành.",
                 (f"Quy mô nhóm từ {projects['team_size'].min()} đến {projects['team_size'].max()} thành viên"
                  if len(projects) else "Không có dự án trong bộ lọc")),
        kpi_html("Chứng chỉ", GOLD, "Tổng số chứng chỉ", len(certs),
                 "Số chứng chỉ đã đạt được.",
                 f"{certs['cert_category'].nunique()} lĩnh vực"),
        kpi_html("Học tập", BURGUNDY, "GPA tích lũy", f"{fmt_num(gpa_all)} / 4.00",
                 "Điểm trung bình tích lũy trên thang 4.",
                 f"Tính trên {len(best_attempts(acad))} môn đã có điểm"),
        kpi_html("Học tập", SLATE, "Số tín chỉ hoàn thành",
                 credits_done if credits_done is not None else "Chưa có dữ liệu",
                 "Tổng số tín chỉ của các môn đã đạt.",
                 "" if credits_done is not None
                 else "Khai báo tín chỉ trong education.json hoặc nhập số tín chỉ mặc định ở thanh bên."),
        kpi_html("Mục tiêu", GREEN, "Tỷ lệ hoàn thành mục tiêu", f"{goal_rate:.0%}",
                 "Tỷ lệ mục tiêu học tập và kỹ năng đã đạt.",
                 f"Học tập {gpa_prog:.0%} · Kỹ năng {skill_prog:.0%} ({n_skill_ok}/{len(skills)} đạt)"),
    ]
    for row in (cards[:3], cards[3:]):
        for col, card in zip(st.columns(3), row):
            col.markdown(card, unsafe_allow_html=True)

    with st.expander("Cách tính các chỉ số"):
        st.markdown(
            f"- **GPA tích lũy**: trung bình điểm các môn đã có điểm; môn học lại lấy lần cao nhất. "
            f"Nếu mọi môn đều có số tín chỉ thì tính trọng số theo tín chỉ.\n"
            f"- **Số tín chỉ**: tổng tín chỉ của các môn đạt (điểm ≥ {pass_th:.2f}).\n"
            f"- **Mục tiêu học tập**: `GPA tích lũy / mục tiêu GPA ({target_gpa:.2f})`, tối đa 100%.\n"
            f"- **Mục tiêu kỹ năng**: tỷ lệ kỹ năng có điểm tổng hợp ≥ {target_skill}.\n"
            f"- **Tỷ lệ hoàn thành mục tiêu**: trung bình của hai tỷ lệ trên."
        )
    st.markdown("[Về đầu trang](#top)")


# ================================================================== #
# MỤC 3: THỐNG KÊ VÀ ĐÁNH GIÁ KẾT QUẢ HỌC TẬP
# ================================================================== #
if active["academic"]:
    st.write("")
    st.header("3. Thống kê và đánh giá kết quả học tập", anchor="sec-academic")

    st.caption("Phạm vi thống kê lấy theo Bộ lọc dữ liệu ở đầu trang (khoảng thời gian, học kỳ / năm học).")
    view = acad

    if view.empty:
        st.info("Chưa có dữ liệu cho phạm vi đã chọn. Hãy mở rộng khoảng thời gian hoặc chọn thêm học kỳ trong Bộ lọc dữ liệu.")
    else:
        stats = semester_stats(view)
        view_sems = [x for x in sem_order if x in set(view["semester"])]

        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("GPA trung bình", fmt_num(stats["gpa"]), help="Trung bình điểm các môn có điểm trong phạm vi chọn.")
        k2.metric("Tín chỉ hoàn thành", fmt_num(stats["credits"], "d") if stats["credits"] is not None else "—",
                  help="Cần khai báo số tín chỉ (xem mục 2).")
        k3.metric("Môn đạt", stats["n_pass"])
        k4.metric("Môn chưa đạt", stats["n_fail"], help=f"Điểm dưới {pass_th:.2f}.")
        k5.metric("Tỷ lệ môn kết quả tốt", fmt_num(stats["good_rate"] * 100 if stats["good_rate"] is not None else None, ".1f", "%"),
                  help=f"Tỷ lệ môn có điểm từ {good_th:.2f} trong số môn đã có điểm.")
        if stats["n_ongoing"]:
            st.caption(f"{stats['n_ongoing']} môn đang học, chưa có điểm, không tính vào GPA.")

        # ---- Thống kê theo học kỳ ----
        sem_rows = []
        for sem in view_sems:
            part = view[view["semester"] == sem]
            st_ = semester_stats(part)
            cum = gpa_overall(acad_all[acad_all["sem_key"] <= part["sem_key"].iloc[0]])
            sem_rows.append({"semester": sem, "gpa": st_["gpa"], "cum": cum, "n_graded": st_["n_graded"],
                             "n_subjects": st_["n_subjects"], "lines": subject_lines(part)})
        sem_df = pd.DataFrame(sem_rows)

        # Biểu đồ cột: GPA từng học kỳ
        best_idx = sem_df["gpa"].idxmax() if sem_df["gpa"].notna().any() else None
        bar_colors = [GOLD if i == best_idx else NAVY for i in sem_df.index]
        fig_bar = go.Figure(go.Bar(
            x=sem_df["semester"], y=sem_df["gpa"], marker_color=bar_colors,
            text=sem_df["gpa"].map(lambda v: fmt_num(v)), textposition="outside",
            customdata=sem_df[["n_graded", "n_subjects", "lines"]].values,
            hovertemplate="<b>%{x}</b><br>GPA trung bình: <b>%{y:.2f}</b><br>"
                          "Số môn có điểm: %{customdata[0]} / %{customdata[1]}<br>"
                          "──────────<br>%{customdata[2]}<extra></extra>",
        ))
        fig_bar.update_layout(title=dict(text="So sánh GPA giữa các học kỳ", x=0), height=380,
                              yaxis=dict(range=[0, 4.4], title="GPA (thang 4)"),
                              xaxis=dict(categoryorder="array", categoryarray=view_sems),
                              hoverlabel=HOVER_STYLE, margin=dict(l=10, r=10, t=50, b=10))

        # Biểu đồ đường: xu hướng GPA
        fig_line = go.Figure()
        fig_line.add_trace(go.Scatter(
            x=sem_df["semester"], y=sem_df["gpa"], mode="lines+markers", name="GPA học kỳ",
            line=dict(color=NAVY, width=3), marker=dict(size=9),
            customdata=sem_df[["lines"]].values,
            hovertemplate="<b>%{x}</b><br>GPA học kỳ: <b>%{y:.2f}</b><br>──────────<br>"
                          "%{customdata[0]}<extra></extra>"))
        fig_line.add_trace(go.Scatter(
            x=sem_df["semester"], y=sem_df["cum"], mode="lines+markers", name="GPA tích lũy",
            line=dict(color=GOLD, width=2, dash="dash"), marker=dict(size=7),
            hovertemplate="<b>%{x}</b><br>GPA tích lũy: <b>%{y:.2f}</b><extra></extra>"))
        fig_line.update_layout(title=dict(text="Xu hướng GPA theo thời gian", x=0), height=380,
                               yaxis=dict(range=[0, 4.4], title="GPA (thang 4)"),
                               xaxis=dict(categoryorder="array", categoryarray=view_sems),
                               legend=dict(orientation="h", y=-0.2), hoverlabel=HOVER_STYLE,
                               margin=dict(l=10, r=10, t=50, b=10))

        c1, c2 = st.columns(2)
        c1.plotly_chart(fig_bar, width="stretch", theme=None)
        c2.plotly_chart(fig_line, width="stretch", theme=None)

        # Biểu đồ donut: tỷ lệ môn đạt / chưa đạt
        counts = view["status"].value_counts()
        labels_d = [x for x in ("Đạt", "Chưa đạt", "Đang học") if x in counts.index]

        def _names(status):
            names = view.loc[view["status"] == status, "subject"].tolist()
            return "<br>".join(names[:6]) + ("<br>…" if len(names) > 6 else "")

        fig_donut = go.Figure(go.Pie(
            labels=labels_d, values=[int(counts[x]) for x in labels_d], hole=0.58, sort=False,
            marker=dict(colors=[STATUS_COLORS[x] for x in labels_d], line=dict(color="white", width=2)),
            customdata=[_names(x) for x in labels_d], textinfo="label+percent",
            hovertemplate="<b>%{label}</b>: %{value} môn (%{percent})<br>──────────<br>"
                          "%{customdata}<extra></extra>"))
        fig_donut.update_layout(title=dict(text="Tỷ lệ môn đạt và chưa đạt", x=0), height=400,
                                showlegend=False, hoverlabel=HOVER_STYLE,
                                margin=dict(l=10, r=10, t=50, b=10),
                                annotations=[dict(text=f"{len(view)}<br>môn", showarrow=False, font_size=18)])

        # Heatmap: điểm theo môn học và học kỳ
        piv = view.pivot_table(index="subject", columns="semester", values="gpa",
                               aggfunc="mean", dropna=False)
        piv = piv[[x for x in view_sems if x in piv.columns]]
        order = view.sort_values("sem_key", kind="stable").drop_duplicates("subject")["subject"].tolist()
        piv = piv.reindex(order)
        fig_heat = go.Figure(go.Heatmap(
            z=piv.values, x=piv.columns.tolist(), y=piv.index.tolist(), zmin=0, zmax=4,
            colorscale=[[0, "#F1E4E4"], [0.5, "#A9BCD3"], [1, NAVY]], xgap=2, ygap=2,
            texttemplate="%{z:.2f}", hoverongaps=False,
            colorbar=dict(title="GPA", thickness=12),
            hovertemplate="<b>%{y}</b><br>Học kỳ: %{x}<br>Điểm: <b>%{z:.2f}</b><extra></extra>"))
        fig_heat.update_layout(title=dict(text="Điểm số theo môn học và học kỳ", x=0),
                               height=max(400, 30 * len(piv) + 120), hoverlabel=HOVER_STYLE,
                               yaxis=dict(autorange="reversed"), margin=dict(l=10, r=10, t=50, b=10))

        c3, c4 = st.columns([2, 3])
        c3.plotly_chart(fig_donut, width="stretch", theme=None)
        c4.plotly_chart(fig_heat, width="stretch", theme=None)

        # Điểm trung bình từng môn
        st.markdown("#### Điểm trung bình của từng môn học")
        per_subject = (view[view["gpa"].notna()].groupby("subject")
                       .agg(gpa=("gpa", "mean"), attempts=("gpa", "size"), last=("semester", "last"))
                       .sort_values("gpa", ascending=False).reset_index())
        st.dataframe(
            per_subject.rename(columns={"subject": "Môn học", "gpa": "Điểm trung bình",
                                        "attempts": "Số lần học", "last": "Học kỳ gần nhất"}),
            hide_index=True, width="stretch",
            column_config={"Điểm trung bình": st.column_config.ProgressColumn(
                "Điểm trung bình", min_value=0, max_value=4, format="%.2f")},
        )

    # ---- So sánh hai học kỳ (dùng toàn bộ dữ liệu) ----
    st.markdown("#### So sánh kết quả giữa hai học kỳ")
    if len(sem_order) < 2:
        st.info("Cần ít nhất hai học kỳ để so sánh.")
    else:
        sa, sb = st.columns(2)
        sem_a = sa.selectbox("Học kỳ A (mốc so sánh)", sem_order, index=max(len(sem_order) - 2, 0), key="cmp_a")
        sem_b = sb.selectbox("Học kỳ B", sem_order, index=len(sem_order) - 1, key="cmp_b")
        da, db = acad[acad["semester"] == sem_a], acad[acad["semester"] == sem_b]
        ta, tb = semester_stats(da), semester_stats(db)

        def _delta(x, y, spec="+.2f", scale=1.0, unit=""):
            if x is None or y is None:
                return None
            return f"{(y - x) * scale:{spec}}{unit}"

        ma, mb = st.columns(2)
        with ma:
            st.markdown(f"**{sem_a}**")
            st.metric("GPA trung bình", fmt_num(ta["gpa"]))
            st.metric("Số môn có điểm", ta["n_graded"])
            st.metric("Số môn đạt", ta["n_pass"])
            st.metric("Tỷ lệ môn kết quả tốt", fmt_num(ta["good_rate"] * 100 if ta["good_rate"] is not None else None, ".1f", "%"))
            st.dataframe(da[["subject", "gpa"]].rename(columns={"subject": "Môn học", "gpa": "Điểm"}),
                         hide_index=True, width="stretch")
        with mb:
            st.markdown(f"**{sem_b}** (chênh lệch so với {sem_a})")
            st.metric("GPA trung bình", fmt_num(tb["gpa"]), delta=_delta(ta["gpa"], tb["gpa"]))
            st.metric("Số môn có điểm", tb["n_graded"], delta=f"{tb['n_graded'] - ta['n_graded']:+d}")
            st.metric("Số môn đạt", tb["n_pass"], delta=f"{tb['n_pass'] - ta['n_pass']:+d}")
            st.metric("Tỷ lệ môn kết quả tốt", fmt_num(tb["good_rate"] * 100 if tb["good_rate"] is not None else None, ".1f", "%"),
                      delta=_delta(ta["good_rate"], tb["good_rate"], "+.1f", 100, "%"))
            st.dataframe(db[["subject", "gpa"]].rename(columns={"subject": "Môn học", "gpa": "Điểm"}),
                         hide_index=True, width="stretch")
    st.markdown("[Về đầu trang](#top)")


# ================================================================== #
# MỤC 4: KHU VỰC TỔNG QUAN – CARD CÁC NHÓM KỸ NĂNG
# ================================================================== #
if active["overview"]:
    st.write("")
    st.header("4. Tổng quan năng lực xử lý dữ liệu", anchor="sec-overview")

    if st.session_state.get("selected_group") not in groups:  # nhóm đang chọn không còn trong bộ lọc
        st.session_state.selected_group = groups[0]

    CARDS_PER_ROW = 3
    for row_start in range(0, len(groups), CARDS_PER_ROW):
        cols = st.columns(CARDS_PER_ROW)
        for col, group in zip(cols, groups[row_start : row_start + CARDS_PER_ROW]):
            meta = GROUP_META.get(group, DEFAULT_META)
            g_skills = skills[skills["skill_category"] == group]
            is_selected = st.session_state.selected_group == group
            with col:
                with st.container(border=True):
                    st.markdown(f"#### {group}")
                    st.metric("Số kỹ năng", len(g_skills))
                    st.write(meta["desc"])
                    st.markdown(" ".join(f"`{n}`" for n in g_skills["skill_name"]))
                    if st.button(
                        "Đang xem" if is_selected else "Xem chi tiết",
                        key=f"btn_{group}",
                        width="stretch",
                        type="primary" if is_selected else "secondary",
                    ):
                        st.session_state.selected_group = group
                        st.rerun()

    # ---- Chi tiết nhóm đang chọn ----
    selected = st.session_state.selected_group
    sel_df = skills[skills["skill_category"] == selected]
    sel_meta = GROUP_META.get(selected, DEFAULT_META)

    st.subheader(f"Chi tiết nhóm: {selected}")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Số kỹ năng", len(sel_df))
    m2.metric("Kinh nghiệm TB (tháng)", f"{sel_df['experience_months'].mean():.1f}")
    m3.metric("Điểm tổng hợp TB", f"{sel_df['Tổng hợp'].mean():.1f} / 100")
    m4.metric("Lần dùng gần nhất", sel_df["last_used_date"].max().strftime("%d/%m/%Y"))

    detail = pd.DataFrame(
        {
            "Kỹ năng": sel_df["skill_name"],
            "Kinh nghiệm (tháng)": sel_df["experience_months"],
            "Dùng gần nhất": sel_df["last_used_date"].dt.strftime("%d/%m/%Y"),
            "Dự án liên quan": sel_df["project_list"].apply(lambda l: ", ".join(l) if l else "—"),
            "Điểm tổng hợp": sel_df["Tổng hợp"],
        }
    )
    st.dataframe(
        detail,
        hide_index=True,
        width="stretch",
        column_config={
            "Điểm tổng hợp": st.column_config.ProgressColumn(
                "Điểm tổng hợp", min_value=0, max_value=100, format="%.1f"
            )
        },
    )

    related_ids = sorted({p for lst in sel_df["project_list"] for p in lst})
    if related_ids:
        with st.expander(f"Các dự án sử dụng nhóm kỹ năng này ({len(related_ids)})"):
            for pid in related_ids:
                st.markdown(f"**{pid}** – {project_names.get(pid, 'Không rõ')}")
    st.markdown("[Về đầu trang](#top)")



# ================================================================== #
# MỤC 5: BIỂU ĐỒ RADAR
# ================================================================== #
if active["radar"]:
    st.write("")
    st.header("5. Biểu đồ Radar năng lực chuyên môn", anchor="sec-radar")

    c1, c2 = st.columns(2)
    with c1:
        chosen_groups = st.multiselect(
            "Chọn nhóm kỹ năng hiển thị", groups, default=groups, key="radar_groups"
        )
    with c2:
        chosen_sets = st.multiselect(
            "Bật/tắt bộ dữ liệu để so sánh",
            DATASETS,
            default=["Tổng hợp", "Kinh nghiệm thực hành", "Điểm học tập (GPA)"],
            key="radar_sets",
        )

    radar_df = skills[skills["skill_category"].isin(chosen_groups)]

    if radar_df.empty or not chosen_sets:
        st.info("Hãy chọn ít nhất một nhóm kỹ năng và một bộ dữ liệu.")
    else:
        if len(radar_df) < 3:
            st.warning("Biểu đồ Radar cần ít nhất 3 kỹ năng (3 trục) để hiển thị rõ ràng. "
                       "Hãy chọn thêm nhóm kỹ năng.")

        theta = radar_df["skill_name"].tolist()
        fig = go.Figure()
        for name in chosen_sets:
            fig.add_trace(
                go.Scatterpolar(
                    r=radar_df[name].fillna(0).tolist(),
                    theta=theta,
                    fill="toself",
                    name=name,
                    fillcolor=hex_to_rgba(COLORS[name], 0.25),
                    line=dict(color=COLORS[name]),
                    customdata=radar_df.assign(
                        desc=radar_df["skill_name"].map(lambda n: wrap_tip(SKILL_DESC.get(n, "—")))
                    )[["skill_category", "desc", "experience_months"]].values,
                    hovertemplate="<b>%{theta}</b> · %{customdata[0]}<br>"
                                  + name + ": <b>%{r:.1f}</b> / 100<br>"
                                  "Kinh nghiệm: %{customdata[2]} tháng<br>"
                                  "<i>%{customdata[1]}</i><extra></extra>",
                )
            )

        # Tùy chỉnh dữ liệu / hiển thị của các trace
        fig.update_traces(mode="lines+markers", marker=dict(size=7), line=dict(width=2))

        # Tùy chỉnh giao diện
        fig.update_layout(
            polar=dict(
                radialaxis=dict(visible=True, range=[0, 100], tickvals=[0, 20, 40, 60, 80, 100],
                                gridcolor="rgba(128,128,128,0.3)"),
                angularaxis=dict(tickfont=dict(size=12)),
                bgcolor="rgba(0,0,0,0)",
            ),
            showlegend=True,  # bấm vào legend cũng bật/tắt được từng bộ dữ liệu
            legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5),
            margin=dict(l=80, r=80, t=40, b=60),
            height=600,
            paper_bgcolor="rgba(0,0,0,0)",
            hoverlabel=dict(bgcolor="white", font_color="black", font_size=13, align="left"),
        )
        st.plotly_chart(fig, width="stretch", theme=None)

        with st.expander("Xem bảng điểm chi tiết"):
            st.dataframe(
                radar_df[["skill_name", "skill_category"] + DATASETS].rename(
                    columns={"skill_name": "Kỹ năng", "skill_category": "Nhóm"}
                ),
                hide_index=True,
                width="stretch",
            )
    st.markdown("[Về đầu trang](#top)")


# ================================================================== #
# MỤC 6: PHÂN TÍCH MỨC ĐỘ PHÁT TRIỂN KỸ NĂNG
# ================================================================== #
LINE_COLORS = PALETTE + ["#C77C48", "#5E548E", "#3D9970", "#B5838D"]
SKILL_COMPONENTS = ["Kinh nghiệm thực hành", "Điểm học tập (GPA)", "Mức độ dùng trong dự án"]


def timeline_points(gran: str):
    """Các mốc thời gian (nhãn, ngày) theo học kỳ hoặc theo tháng, nằm trong bộ lọc."""
    if gran == "Theo học kỳ":
        return [(x, semester_range(x)[1]) for x in sel_semesters]
    start = max(range_start, semester_range(all_sems[0])[0])
    end = min(range_end, semester_range(all_sems[-1])[1])
    if start > end:
        return []
    return [(p.strftime("%m/%Y"), p.end_time.normalize()) for p in pd.period_range(start, end, freq="M")]


def build_skill_timeline(skills_df, points) -> pd.DataFrame:
    """Mức thành thạo ước tính của từng kỹ năng tại mỗi mốc thời gian.

    Dùng cùng công thức với điểm "Tổng hợp", nhưng chỉ tính bằng bằng chứng có được đến mốc đó:
    - kinh nghiệm tích lũy (từ ngày bắt đầu = lần dùng gần nhất trừ số tháng kinh nghiệm),
    - dự án đã kết thúc,
    - điểm các môn liên quan đã học xong.
    """
    sem_gpa = {}
    for r in acad_all[acad_all["gpa"].notna()].itertuples():
        sem_gpa.setdefault(r.subject, []).append((semester_range(r.semester)[1], r.gpa))
    proj_end = dict(zip(projects_all["project_id"], projects_all["end_dt"]))
    n_proj = max(len(projects_all), 1)

    rows = []
    for sk in skills_df.to_dict("records"):
        exp_total = float(sk["experience_months"])
        start = sk["last_used_date"] - pd.DateOffset(months=int(exp_total))
        for label, when in points:
            upper = min(when, sk["last_used_date"])
            exp_m = min(max((upper - start).days / 30.4375, 0.0), exp_total)
            parts = [
                min(exp_m / months_for_100 * 100, 100.0),
                sum(1 for p in sk["project_list"] if p in proj_end and proj_end[p] <= when) / n_proj * 100,
            ]
            vals = []
            for sub in SKILL_SUBJECTS.get(sk["skill_name"], []):
                got = [g for e, g in sem_gpa.get(sub, []) if e <= when]
                if got:
                    vals.append(max(got))
            if vals:
                parts.append(sum(vals) / len(vals) / 4 * 100)
            rows.append({"label": label, "skill_name": sk["skill_name"],
                         "skill_category": sk["skill_category"], "score": sum(parts) / len(parts)})
    return pd.DataFrame(rows)


if active["skilldev"]:
    st.write("")
    st.header("6. Phân tích mức độ phát triển kỹ năng", anchor="sec-skilldev")
    st.caption("Theo dõi sự phát triển kỹ năng chuyên môn theo thời gian. Dữ liệu lấy theo Bộ lọc dữ liệu ở đầu trang.")

    if skills.empty:
        st.info("Không có kỹ năng nào trong bộ lọc hiện tại.")
    else:
        # ---- 6.1 Số lượng kỹ năng theo nhóm + radar so sánh các nhóm ----
        grp = (skills.groupby("skill_category", sort=False)
               .agg(n=("skill_name", "size"), freq=("Tần suất sử dụng", "mean"), prof=("Tổng hợp", "mean"),
                    names=("skill_name", lambda x: "<br>".join(x)))
               .reset_index())

        radar_sets = st.multiselect(
            "Chỉ số hiển thị trên radar so sánh các nhóm",
            ["Mức độ thường xuyên sử dụng", "Mức thành thạo tổng hợp"],
            default=["Mức độ thường xuyên sử dụng", "Mức thành thạo tổng hợp"], key="sd_radar",
        )
        r1, r2 = st.columns(2)

        fig_cnt = go.Figure(go.Bar(
            x=grp["skill_category"], y=grp["n"], marker_color=NAVY, text=grp["n"], textposition="outside",
            customdata=grp[["names", "freq"]].values,
            hovertemplate="<b>%{x}</b><br>Số kỹ năng: <b>%{y}</b><br>"
                          "Tần suất sử dụng TB: %{customdata[1]:.1f} / 100<br>"
                          "──────────<br>%{customdata[0]}<extra></extra>",
        ))
        fig_cnt.update_layout(title=dict(text="Số lượng kỹ năng theo nhóm", x=0), height=420,
                              yaxis=dict(title="Số kỹ năng", dtick=1, range=[0, int(grp["n"].max()) + 1]),
                              hoverlabel=HOVER_STYLE, margin=dict(l=10, r=10, t=50, b=10))
        r1.plotly_chart(fig_cnt, width="stretch", theme=None)

        fig_grp = go.Figure()
        for name, col, color in (("Mức độ thường xuyên sử dụng", "freq", NAVY),
                                 ("Mức thành thạo tổng hợp", "prof", GOLD)):
            if name in radar_sets:
                fig_grp.add_trace(go.Scatterpolar(
                    r=grp[col].round(1).tolist(), theta=grp["skill_category"].tolist(), name=name,
                    fill="toself", fillcolor=hex_to_rgba(color, 0.22), line=dict(color=color, width=2),
                    customdata=grp[["names"]].values,
                    hovertemplate="<b>%{theta}</b><br>" + name + ": <b>%{r:.1f}</b> / 100<br>"
                                  "──────────<br>%{customdata[0]}<extra></extra>",
                ))
        fig_grp.update_traces(mode="lines+markers", marker=dict(size=7))
        fig_grp.update_layout(
            title=dict(text="So sánh giữa các nhóm kỹ năng", x=0), height=420,
            polar=dict(radialaxis=dict(range=[0, 100], tickvals=[0, 25, 50, 75, 100]), bgcolor="rgba(0,0,0,0)"),
            legend=dict(orientation="h", y=-0.12), hoverlabel=HOVER_STYLE, margin=dict(l=60, r=60, t=60, b=40),
        )
        if len(grp) < 3:
            r2.warning("Radar cần ít nhất 3 nhóm kỹ năng. Hãy mở rộng bộ lọc Nhóm kỹ năng.")
        r2.plotly_chart(fig_grp, width="stretch", theme=None)

        # ---- 6.2 Mức độ thường xuyên sử dụng của từng kỹ năng ----
        fq = skills.assign(**{"Dùng gần nhất": skills["last_used_date"].dt.strftime("%d/%m/%Y")}) \
                   .sort_values("Tần suất sử dụng")
        fig_fq = px.bar(
            fq, x="Tần suất sử dụng", y="skill_name", color="skill_category", orientation="h",
            hover_name="skill_name", range_x=[0, 100], text="Tần suất sử dụng",
            hover_data={"skill_category": True, "Tần suất sử dụng": ":.1f", "Độ gần đây": ":.1f",
                        "Mức độ dùng trong dự án": ":.1f", "Kinh nghiệm thực hành": ":.1f",
                        "Dùng gần nhất": True, "skill_name": False},
            category_orders={"skill_name": fq["skill_name"].tolist()},
            labels={"skill_category": "Nhóm", "skill_name": "Kỹ năng", "Tần suất sử dụng": "Tần suất sử dụng (0–100)"},
        )
        fig_fq.update_layout(title=dict(text="Mức độ thường xuyên sử dụng của từng kỹ năng (thang 0–100)", x=0),
                             height=max(360, 38 * len(fq) + 120), legend_title_text="Nhóm kỹ năng",
                             yaxis_title="", hoverlabel=HOVER_STYLE, margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig_fq, width="stretch", theme=None)
        st.caption(
            f"Tần suất sử dụng = trung bình của: độ gần đây (100 điểm nếu dùng vào ngày {ref_date:%d/%m/%Y}, "
            f"giảm dần về 0 sau {RECENCY_WINDOW_DAYS} ngày không dùng), mức độ dùng trong dự án và kinh nghiệm thực hành."
        )

        # ---- 6.3 Diễn biến mức độ thành thạo theo thời gian ----
        st.markdown("#### Diễn biến mức độ thành thạo theo thời gian")
        t1, t2 = st.columns(2)
        gran = t1.radio("Mốc thời gian", ["Theo học kỳ", "Theo tháng"], horizontal=True, key="sd_gran")
        target = t2.radio("Đối tượng", ["Theo nhóm kỹ năng", "Từng kỹ năng"], horizontal=True, key="sd_target")

        points = timeline_points(gran)
        if not points:
            st.info("Khoảng thời gian hoặc học kỳ đã chọn không có mốc nào để hiển thị.")
        else:
            tl_df = build_skill_timeline(skills, points)
            order = [p[0] for p in points]
            if target == "Theo nhóm kỹ năng":
                plot_df = (tl_df.groupby(["label", "skill_category"], sort=False)["score"].mean()
                           .reset_index().rename(columns={"skill_category": "series"}))
            else:
                plot_df = tl_df.rename(columns={"skill_name": "series"})

            fig_line = go.Figure()
            for i, (name, g) in enumerate(plot_df.groupby("series", sort=False)):
                g = g.set_index("label").reindex(order).reset_index()
                fig_line.add_trace(go.Scatter(
                    x=g["label"], y=g["score"], mode="lines+markers", name=name,
                    line=dict(color=LINE_COLORS[i % len(LINE_COLORS)], width=2.5), marker=dict(size=7),
                    hovertemplate="<b>" + name + "</b><br>%{x}<br>Mức thành thạo: <b>%{y:.1f}</b> / 100<extra></extra>",
                ))
            fig_line.update_layout(
                title=dict(text="Mức thành thạo ước tính theo thời gian", x=0), height=440,
                yaxis=dict(range=[0, 100], title="Điểm (0–100)"),
                xaxis=dict(categoryorder="array", categoryarray=order, title=""),
                legend=dict(orientation="h", y=-0.18), hoverlabel=HOVER_STYLE, margin=dict(l=10, r=10, t=50, b=10),
            )
            st.plotly_chart(fig_line, width="stretch", theme=None)
            st.caption(
                "Mức thành thạo tại mỗi mốc được ước tính từ kinh nghiệm đã tích lũy, dự án đã kết thúc và điểm các môn "
                "liên quan đã học xong. Ngày bắt đầu của kỹ năng được suy ra: lần dùng gần nhất trừ đi số tháng kinh nghiệm."
            )

            # ---- 6.4 Kỹ năng tiến bộ nhiều nhất / cần cải thiện ----
            st.markdown("#### Kỹ năng tiến bộ nhiều nhất và kỹ năng cần cải thiện")
            if len(points) < 2:
                st.info("Cần ít nhất hai mốc thời gian để xác định mức tiến bộ. Hãy mở rộng bộ lọc.")
            else:
                first = tl_df[tl_df["label"] == order[0]].set_index("skill_name")["score"]
                last = tl_df[tl_df["label"] == order[-1]].set_index("skill_name")["score"]
                prog = pd.DataFrame({"first": first, "last": last})
                prog["delta"] = prog["last"] - prog["first"]
                prog = prog.join(skills.set_index("skill_name")[["skill_category"] + SKILL_COMPONENTS])

                best = prog["delta"].idxmax()
                weakest = prog.sort_values("last").head(3)
                m1, m2 = st.columns(2)
                m1.metric(f"Tiến bộ nhiều nhất ({order[0]} → {order[-1]})", best,
                          delta=f"{prog.loc[best, 'delta']:+.1f} điểm")
                m2.metric("Cần cải thiện nhất (điểm hiện tại thấp nhất)", weakest.index[0],
                          delta=f"{weakest['last'].iloc[0]:.1f} / 100", delta_color="off")

                p1, p2 = st.columns(2)
                pd_sorted = prog.sort_values("delta")
                fig_delta = go.Figure(go.Bar(
                    x=pd_sorted["delta"], y=pd_sorted.index, orientation="h",
                    marker_color=[NAVY if v >= 0 else BURGUNDY for v in pd_sorted["delta"]],
                    customdata=pd_sorted[["first", "last", "skill_category"]].values,
                    hovertemplate="<b>%{y}</b> · %{customdata[2]}<br>Đầu kỳ: %{customdata[0]:.1f}<br>"
                                  "Cuối kỳ: %{customdata[1]:.1f}<br>Thay đổi: <b>%{x:+.1f}</b> điểm<extra></extra>",
                ))
                fig_delta.update_layout(title=dict(text="Mức thay đổi điểm theo kỹ năng", x=0),
                                        height=max(320, 34 * len(pd_sorted) + 100), xaxis_title="Điểm thay đổi",
                                        hoverlabel=HOVER_STYLE, margin=dict(l=10, r=10, t=50, b=10))
                p1.plotly_chart(fig_delta, width="stretch", theme=None)

                weak_tbl = weakest.copy()
                weak_tbl["Điểm yếu nhất ở"] = weak_tbl[SKILL_COMPONENTS].astype(float).idxmin(axis=1)
                p2.markdown("**Ba kỹ năng có điểm hiện tại thấp nhất**")
                p2.dataframe(
                    weak_tbl.reset_index().rename(columns={"skill_name": "Kỹ năng", "skill_category": "Nhóm",
                                                           "last": "Điểm hiện tại"})
                    [["Kỹ năng", "Nhóm", "Điểm hiện tại", "Điểm yếu nhất ở"]],
                    hide_index=True, width="stretch",
                    column_config={"Điểm hiện tại": st.column_config.ProgressColumn(
                        "Điểm hiện tại", min_value=0, max_value=100, format="%.1f")},
                )
    st.markdown("[Về đầu trang](#top)")


# ================================================================== #
# MỤC 7: THỐNG KÊ VÀ PHÂN TÍCH CÁC NHÓM NĂNG LỰC NỔI BẬT (BONUS)
# ================================================================== #
CERT_TARGET = 3      # số chứng chỉ liên quan để đạt 100 điểm tiêu chí chứng chỉ
PROJECT_TARGET = 3   # số dự án để đạt 100 điểm tiêu chí số dự án
TEAM_TARGET = 4      # quy mô nhóm trung bình tương ứng 100 điểm

# Mỗi nhóm năng lực được chấm trên các tiêu chí lấy từ dữ liệu CV. Có thể chỉnh danh sách bên dưới.
COMPETENCIES = [
    {"name": "Năng lực lập trình và xử lý dữ liệu",
     "criteria": ["skills", "gpa", "projects", "certs"],
     "skill_categories": ["Programming Language", "Data Processing", "Database & Query"],
     "subjects": ["Nhập môn lập trình", "Lập trình Python", "SQL Cơ bản", "SQL Nâng cao",
                  "Phân tích dữ liệu với Pandas", "Phân tích dữ liệu với NumPy"],
     "cert_categories": ["Python", "Data Warehouse", "Excel"]},
    {"name": "Năng lực phân tích và khai phá dữ liệu",
     "criteria": ["skills", "gpa", "projects", "certs"],
     "skill_categories": ["Data Analysis"],
     "subjects": ["Phân tích dữ liệu cơ bản", "Phân tích dữ liệu nâng cao", "Xác suất và thống kê",
                  "Nhập môn xử lý dữ liệu"],
     "cert_categories": ["Data Analysis", "Statistics"]},
    {"name": "Năng lực trực quan hóa dữ liệu",
     "criteria": ["skills", "gpa", "projects", "certs"],
     "skill_categories": ["Data Visualization"],
     "subjects": ["Trực quan dữ liệu cơ bản", "Trực quan dữ liệu nâng cao", "Câu chuyện dữ liệu",
                  "Trực quan dữ liệu với Python"],
     "cert_categories": ["Data Visualization", "Power BI"]},
    {"name": "Năng lực xây dựng mô hình Machine Learning",
     "criteria": ["skills", "gpa", "projects", "certs"],
     "skill_categories": ["Machine Learning"],
     "subjects": [],
     "cert_categories": ["Machine Learning"]},
    {"name": "Năng lực nghiên cứu và giải quyết vấn đề",
     "criteria": ["gpa", "project_count", "certs"],
     "skill_categories": [],
     "subjects": ["Dự án mẫu (XLDL)", "Dự án 1 (XLDL)", "Khởi sự doanh nghiệp", "Câu chuyện dữ liệu"],
     "cert_categories": ["Business"]},
    {"name": "Năng lực làm việc nhóm và quản lý dự án",
     "criteria": ["gpa", "team_share", "team_size"],
     "skill_categories": [],
     "subjects": ["Dự án mẫu (XLDL)", "Dự án 1 (XLDL)", "Khởi sự doanh nghiệp"],
     "cert_categories": []},
]
CRITERIA_LABELS = {
    "skills": "Kỹ năng chuyên môn", "gpa": "Kết quả học tập", "projects": "Thực hành dự án",
    "certs": "Chứng chỉ", "project_count": "Số dự án thực hiện",
    "team_share": "Dự án làm việc nhóm", "team_size": "Quy mô nhóm",
}
CRITERIA_DESC = {
    "skills": "Điểm tổng hợp trung bình của các kỹ năng thuộc nhóm.",
    "gpa": "GPA trung bình (thang 4 quy về 100) của các môn liên quan, lấy lần học cao nhất.",
    "projects": "Tỷ lệ dự án có sử dụng ít nhất một kỹ năng thuộc nhóm.",
    "certs": f"Số chứng chỉ thuộc lĩnh vực liên quan so với mức chuẩn {CERT_TARGET} chứng chỉ.",
    "project_count": f"Số dự án đã thực hiện so với mức chuẩn {PROJECT_TARGET} dự án.",
    "team_share": "Tỷ lệ dự án có từ 2 thành viên trở lên.",
    "team_size": f"Quy mô nhóm trung bình so với mức chuẩn {TEAM_TARGET} thành viên.",
}


def mean_or_none(vals):
    vals = [v for v in vals if v is not None]
    return sum(vals) / len(vals) if vals else None


def competency_table(skills_df, acad_df, projects_df, certs_df) -> pd.DataFrame:
    best = best_attempts(acad_df)
    gpa_map = dict(zip(best["subject"], best["gpa"]))
    proj_ids = set(projects_df["project_id"])
    rows = []
    for c in COMPETENCIES:
        sk = skills_df[skills_df["skill_category"].isin(c["skill_categories"])]
        crit = {}
        for key in c["criteria"]:
            val = None
            if key == "skills":
                val = float(sk["Tổng hợp"].mean()) if len(sk) else None
            elif key == "gpa":
                got = [gpa_map[x] for x in c["subjects"] if x in gpa_map]
                val = mean_or_none(got) / 4 * 100 if got else None
            elif key == "projects":
                used = set().union(*sk["project_list"]) & proj_ids if len(sk) else set()
                val = len(used) / len(proj_ids) * 100 if proj_ids and len(sk) else None
            elif key == "certs":
                n = int(certs_df["cert_category"].isin(c["cert_categories"]).sum())
                val = min(n / CERT_TARGET, 1.0) * 100
            elif key == "project_count":
                val = min(len(proj_ids) / PROJECT_TARGET, 1.0) * 100 if proj_ids else None
            elif key == "team_share":
                val = float((projects_df["team_size"] >= 2).mean() * 100) if len(projects_df) else None
            elif key == "team_size":
                val = min(float(projects_df["team_size"].mean()) / TEAM_TARGET, 1.0) * 100 if len(projects_df) else None
            crit[key] = val
        # Chứng chỉ bằng 0 không phải là bằng chứng: nếu chỉ có tiêu chí chứng chỉ thì coi như chưa có dữ liệu
        evidence = [v for k, v in crit.items() if v is not None and not (k == "certs" and v == 0)]
        total = mean_or_none([v for v in crit.values() if v is not None]) if evidence else None
        rows.append({"name": c["name"], "crit": crit, "total": total})
    return pd.DataFrame(rows)


if active["competency"]:
    st.write("")
    st.header("7. Thống kê và phân tích các nhóm năng lực nổi bật", anchor="sec-competency")
    st.caption("Mỗi nhóm năng lực được chấm theo các tiêu chí lấy từ dữ liệu CV (kỹ năng, học tập, dự án, chứng chỉ). "
               "Điểm tổng hợp là trung bình cộng các tiêu chí có dữ liệu. Tính trên dữ liệu đang lọc.")

    comp = competency_table(skills, acad, projects, certs)
    ranked = comp[comp["total"].notna()].sort_values("total", ascending=False).reset_index(drop=True)
    unranked = comp[comp["total"].isna()]

    if ranked.empty:
        st.info("Chưa đủ dữ liệu để đánh giá. Hãy mở rộng Bộ lọc dữ liệu.")
    else:
        def best_crit(crit: dict) -> str:
            valid = {k: v for k, v in crit.items() if v is not None}
            k = max(valid, key=valid.get)
            return f"Cao nhất ở: {CRITERIA_LABELS[k]} ({valid[k]:.0f}/100)"

        st.markdown("#### Ba nhóm năng lực nổi bật nhất")
        rank_colors = [GOLD, SLATE, "#8C6A4B"]
        top = ranked.head(3)
        for col, (i, r) in zip(st.columns(3), top.iterrows()):
            col.markdown(
                kpi_html(f"Hạng {i + 1}", rank_colors[i], r["name"], f"{r['total']:.1f} / 100",
                         "Điểm đánh giá tổng hợp của nhóm năng lực.", best_crit(r["crit"])),
                unsafe_allow_html=True,
            )

        st.markdown("#### Xếp hạng các nhóm năng lực")

        def crit_lines(crit: dict) -> str:
            return "<br>".join(f"{CRITERIA_LABELS[k]}: <b>{v:.0f}</b>" for k, v in crit.items() if v is not None)

        rk = ranked.sort_values("total")
        fig_rank = go.Figure(go.Bar(
            x=rk["total"], y=rk["name"], orientation="h",
            marker_color=[GOLD if n in set(top["name"]) else NAVY for n in rk["name"]],
            text=rk["total"].map(lambda v: f"{v:.1f}"), textposition="outside",
            customdata=[crit_lines(c) for c in rk["crit"]],
            hovertemplate="<b>%{y}</b><br>Điểm tổng hợp: <b>%{x:.1f}</b> / 100<br>──────────<br>"
                          "%{customdata}<extra></extra>",
        ))
        fig_rank.update_layout(height=max(320, 56 * len(rk) + 100), xaxis=dict(range=[0, 110], title="Điểm (0–100)"),
                               yaxis_title="", hoverlabel=HOVER_STYLE, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_rank, width="stretch", theme=None)

        tbl = pd.DataFrame({
            "Hạng": range(1, len(ranked) + 1),
            "Nhóm năng lực": ranked["name"],
            **{CRITERIA_LABELS[k]: [c.get(k) for c in ranked["crit"]] for k in CRITERIA_LABELS
               if any(c.get(k) is not None for c in ranked["crit"])},
            "Điểm tổng hợp": ranked["total"].round(1),
        })
        crit_cols = {col: st.column_config.NumberColumn(col, format="%.0f")
                     for col in tbl.columns if col not in ("Hạng", "Nhóm năng lực", "Điểm tổng hợp")}
        st.dataframe(
            tbl, hide_index=True, width="stretch",
            column_config={**crit_cols, "Điểm tổng hợp": st.column_config.ProgressColumn(
                "Điểm tổng hợp", min_value=0, max_value=100, format="%.1f")},
        )
        if len(unranked):
            st.caption("Chưa có dữ liệu để đánh giá: " + "; ".join(unranked["name"]) +
                       ". Các nhóm này không được xếp hạng.")

    with st.expander("Tiêu chí đánh giá"):
        st.markdown("\n".join(f"- **{CRITERIA_LABELS[k]}**: {v}" for k, v in CRITERIA_DESC.items()))
        st.markdown("Việc gán kỹ năng, môn học và lĩnh vực chứng chỉ cho từng nhóm nằm trong danh sách "
                    "`COMPETENCIES` của mã nguồn, có thể chỉnh lại.")
    st.markdown("[Về đầu trang](#top)")


# ================================================================== #
# MỤC 8: THỐNG KÊ CHỨNG CHỈ VÀ DỰ ÁN CÁ NHÂN
# ================================================================== #
def donut(labels, values, details, title, colors=None, height=360):
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.55, sort=False, customdata=details, textinfo="label+percent",
        marker=dict(colors=colors or (PALETTE * 4)[:len(labels)], line=dict(color="white", width=2)),
        hovertemplate="<b>%{label}</b>: %{value} (%{percent})<br>──────────<br>%{customdata}<extra></extra>",
    ))
    fig.update_layout(title=dict(text=title, x=0), height=height, showlegend=False,
                      hoverlabel=HOVER_STYLE, margin=dict(l=10, r=10, t=50, b=10))
    return fig


def name_list(names, limit: int = 6) -> str:
    names = list(names)
    return "<br>".join(wrap_tip(n, 48) for n in names[:limit]) + ("<br>…" if len(names) > limit else "")


PROJECT_STATUS_COLORS = {"Hoàn thành": NAVY, "Đang thực hiện": TEAL, "Chưa bắt đầu": "#9AA5B5"}

if active["certproj"]:
    st.write("")
    st.header("8. Thống kê chứng chỉ và dự án cá nhân", anchor="sec-certproj")
    tab_c, tab_p = st.tabs(["Chứng chỉ", "Dự án"])

    # ---------------------------- CHỨNG CHỈ ---------------------------- #
    with tab_c:
        if certs.empty:
            st.info("Không có chứng chỉ nào trong bộ lọc hiện tại.")
        else:
            cc = certs.assign(year=certs["issue_dt"].dt.year)
            by_cat = cc.groupby("cert_category").agg(n=("cert_id", "size"), names=("cert_name", list)) \
                       .sort_values("n", ascending=False).reset_index()
            by_year = cc.groupby("year").agg(n=("cert_id", "size"), names=("cert_name", list)).reset_index()
            by_org = cc.groupby("issuing_organization").agg(n=("cert_id", "size"), names=("cert_name", list)) \
                       .sort_values("n").reset_index()

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Tổng số chứng chỉ đã đạt", len(cc))
            m2.metric("Số lĩnh vực", cc["cert_category"].nunique())
            m3.metric("Số đơn vị cấp", cc["issuing_organization"].nunique())
            m4.metric("Năm đạt nhiều nhất", int(by_year.sort_values("n", ascending=False)["year"].iloc[0]))

            c1, c2 = st.columns(2)
            c1.plotly_chart(
                donut(by_cat["cert_category"], by_cat["n"], [name_list(x) for x in by_cat["names"]],
                      "Cơ cấu chứng chỉ theo lĩnh vực"),
                width="stretch", theme=None)
            fig_year = go.Figure(go.Bar(
                x=by_year["year"].astype(int).astype(str), y=by_year["n"], marker_color=NAVY,
                text=by_year["n"], textposition="outside",
                customdata=[name_list(x) for x in by_year["names"]],
                hovertemplate="<b>Năm %{x}</b><br>Số chứng chỉ: <b>%{y}</b><br>──────────<br>%{customdata}<extra></extra>",
            ))
            fig_year.update_layout(title=dict(text="Số chứng chỉ theo năm đạt được", x=0), height=360,
                                   yaxis=dict(title="Số chứng chỉ", dtick=1, range=[0, int(by_year["n"].max()) + 2]),
                                   hoverlabel=HOVER_STYLE, margin=dict(l=10, r=10, t=50, b=10))
            c2.plotly_chart(fig_year, width="stretch", theme=None)

            c3, c4 = st.columns(2)
            fig_org = go.Figure(go.Bar(
                x=by_org["n"], y=by_org["issuing_organization"], orientation="h", marker_color=TEAL,
                text=by_org["n"], textposition="outside",
                customdata=[name_list(x) for x in by_org["names"]],
                hovertemplate="<b>%{y}</b><br>Số chứng chỉ: <b>%{x}</b><br>──────────<br>%{customdata}<extra></extra>",
            ))
            fig_org.update_layout(title=dict(text="Thống kê đơn vị cấp chứng chỉ", x=0), height=360,
                                  xaxis=dict(dtick=1, range=[0, int(by_org["n"].max()) + 2]), yaxis_title="",
                                  hoverlabel=HOVER_STYLE, margin=dict(l=10, r=10, t=50, b=10))
            c3.plotly_chart(fig_org, width="stretch", theme=None)

            # Theo dõi chứng chỉ đã đạt và đang theo học
            c4.markdown("**Theo dõi chứng chỉ: đã đạt và đang theo học**")
            ongoing = acad[acad["status"] == "Đang học"]
            names_l = [n.lower() for n in certs_all["cert_name"]]
            track = pd.DataFrame([
                {"Môn học": r.subject, "Học kỳ": r.semester,
                 "Trạng thái": ("Đã có chứng chỉ, chờ điểm môn"
                                if any(r.subject.lower() in n for n in names_l) else "Đang theo học")}
                for r in ongoing.itertuples()
            ], columns=["Môn học", "Học kỳ", "Trạng thái"])
            n_studying = int((track["Trạng thái"] == "Đang theo học").sum())
            t1, t2 = c4.columns(2)
            t1.metric("Đã đạt", len(cc))
            t2.metric("Đang theo học", n_studying,
                      help="Môn đang học, chưa có điểm và chưa có chứng chỉ tương ứng. "
                           "Dữ liệu không có trạng thái chứng chỉ riêng nên được suy ra từ education.json.")
            if track.empty:
                c4.caption("Không có môn nào đang học trong phạm vi lọc.")
            else:
                c4.dataframe(track, hide_index=True, width="stretch")

            with st.expander("Danh sách chứng chỉ đã đạt"):
                st.dataframe(
                    cc.sort_values("issue_dt", ascending=False)[
                        ["cert_name", "issuing_organization", "cert_category", "issue_dt", "credential_url"]]
                    .rename(columns={"cert_name": "Chứng chỉ", "issuing_organization": "Đơn vị cấp",
                                     "cert_category": "Lĩnh vực", "issue_dt": "Ngày cấp",
                                     "credential_url": "Liên kết"}),
                    hide_index=True, width="stretch",
                    column_config={
                        "Ngày cấp": st.column_config.DateColumn("Ngày cấp", format="DD/MM/YYYY"),
                        "Liên kết": st.column_config.LinkColumn("Liên kết", display_text="Xem"),
                    },
                )

    # ------------------------------ DỰ ÁN ------------------------------ #
    with tab_p:
        if projects.empty:
            st.info("Không có dự án nào trong bộ lọc hiện tại.")
        else:
            pj = projects.copy()
            pj["category"] = pj["project_category"].fillna("Khác")
            pj["days"] = (pj["end_dt"] - pj["start_dt"]).dt.days + 1
            _today = pd.Timestamp.today().normalize()
            pj["status"] = pj.apply(
                lambda r: "Hoàn thành" if r["end_dt"] <= _today
                else ("Đang thực hiện" if r["start_dt"] <= _today else "Chưa bắt đầu"), axis=1)
            pj["techs"] = pj["technologies"].apply(split_techs)
            pj["name_w"] = pj["project_name"].apply(lambda t: wrap_tip(t, 45))
            pj["tech_w"] = pj["techs"].apply(lambda l: wrap_tip(", ".join(l), 40))

            m1, m2, m3, m4, m5 = st.columns(5)
            m1.metric("Tổng số dự án", len(pj))
            m2.metric("Số lĩnh vực", pj["category"].nunique())
            m3.metric("Số công nghệ", len({t for l in pj["techs"] for t in l}))
            m4.metric("Thời gian TB (ngày)", f"{pj['days'].mean():.0f}")
            m5.metric("Đã hoàn thành", f"{int((pj['status'] == 'Hoàn thành').sum())}/{len(pj)}",
                      help="Trạng thái được suy ra từ ngày kết thúc so với hôm nay (dữ liệu không có cột trạng thái).")

            p1, p2 = st.columns(2)
            by_pcat = pj.groupby("category").agg(n=("project_id", "size"), names=("project_name", list)).reset_index()
            p1.plotly_chart(
                donut(by_pcat["category"], by_pcat["n"], [name_list(x) for x in by_pcat["names"]],
                      "Phân loại dự án theo lĩnh vực"),
                width="stretch", theme=None)
            by_stat = pj.groupby("status").agg(n=("project_id", "size"), names=("project_name", list)).reset_index()
            p2.plotly_chart(
                donut(by_stat["status"], by_stat["n"], [name_list(x) for x in by_stat["names"]],
                      "Dự án theo trạng thái hoàn thành",
                      colors=[PROJECT_STATUS_COLORS[x] for x in by_stat["status"]]),
                width="stretch", theme=None)

            p3, p4 = st.columns(2)
            tech_rows = [(t, r.project_id) for r in pj.itertuples() for t in r.techs]
            tech_df = (pd.DataFrame(tech_rows, columns=["tech", "pid"]).groupby("tech")
                       .agg(n=("pid", "size"), ids=("pid", lambda x: "<br>".join(x))).sort_values("n").reset_index())
            fig_tech = go.Figure(go.Bar(
                x=tech_df["n"], y=tech_df["tech"], orientation="h", marker_color=NAVY,
                text=tech_df["n"], textposition="outside", customdata=tech_df["ids"],
                hovertemplate="<b>%{y}</b><br>Số dự án sử dụng: <b>%{x}</b><br>──────────<br>%{customdata}<extra></extra>",
            ))
            fig_tech.update_layout(title=dict(text="Số lượng dự án theo công nghệ", x=0),
                                   height=max(340, 32 * len(tech_df) + 100),
                                   xaxis=dict(dtick=1, range=[0, int(tech_df["n"].max()) + 1]), yaxis_title="",
                                   hoverlabel=HOVER_STYLE, margin=dict(l=10, r=10, t=50, b=10))
            p3.plotly_chart(fig_tech, width="stretch", theme=None)

            dur = pj.sort_values("days")
            fig_dur = go.Figure(go.Bar(
                x=dur["days"], y=dur["project_id"], orientation="h", marker_color=TEAL,
                text=dur["days"], textposition="outside",
                customdata=dur[["name_w", "start_dt", "end_dt", "team_size"]].assign(
                    start_dt=dur["start_dt"].dt.strftime("%d/%m/%Y"), end_dt=dur["end_dt"].dt.strftime("%d/%m/%Y")).values,
                hovertemplate="<b>%{y}</b><br>%{customdata[0]}<br>──────────<br>"
                              "Thời gian thực hiện: <b>%{x}</b> ngày<br>%{customdata[1]} → %{customdata[2]}<br>"
                              "Nhóm: %{customdata[3]} người<extra></extra>",
            ))
            fig_dur.update_layout(title=dict(text="Thời gian thực hiện của từng dự án (ngày)", x=0),
                                  height=max(340, 32 * len(dur) + 100), yaxis_title="", xaxis_title="Số ngày",
                                  hoverlabel=HOVER_STYLE, margin=dict(l=10, r=10, t=50, b=10))
            p4.plotly_chart(fig_dur, width="stretch", theme=None)

            fig_gantt = px.timeline(
                pj, x_start="start_dt", x_end="end_dt", y="project_id", color="status",
                color_discrete_map=PROJECT_STATUS_COLORS,
                custom_data=["name_w", "tech_w", "days", "team_size", "status"],
            )
            fig_gantt.update_traces(hovertemplate=(
                "<b>%{y}</b> · %{customdata[4]}<br>%{customdata[0]}<br>──────────<br>"
                "Công nghệ: %{customdata[1]}<br>Thời gian: <b>%{customdata[2]}</b> ngày<br>"
                "Nhóm: <b>%{customdata[3]}</b> người<extra></extra>"))
            fig_gantt.update_layout(title=dict(text="Quá trình tham gia và hoàn thành dự án", x=0), height=300,
                                    yaxis=dict(title="", autorange="reversed"), xaxis_title="Thời gian",
                                    legend_title_text="Trạng thái", hoverlabel=HOVER_STYLE,
                                    margin=dict(l=10, r=10, t=50, b=10))
            st.plotly_chart(fig_gantt, width="stretch", theme=None)

            cat_sum = pj.groupby("category")["days"].sum()
            cats = cat_sum.index.tolist()
            fig_tree = go.Figure(go.Treemap(
                labels=["Dự án"] + cats + pj["project_id"].tolist(),
                parents=[""] + ["Dự án"] * len(cats) + pj["category"].tolist(),
                values=[int(pj["days"].sum())] + [int(cat_sum[c]) for c in cats] + pj["days"].astype(int).tolist(),
                customdata=[""] + [""] * len(cats) + (pj["name_w"] + "<br>Công nghệ: " + pj["tech_w"]).tolist(),
                branchvalues="total", textinfo="label+value",
                marker=dict(colors=[NAVY] + [TEAL] * len(cats) + [SLATE] * len(pj)),
                hovertemplate="<b>%{label}</b><br>%{value} ngày<br>%{customdata}<extra></extra>",
            ))
            fig_tree.update_layout(title=dict(text="Phân bố dự án theo lĩnh vực (kích thước theo số ngày thực hiện)", x=0),
                                   height=380, hoverlabel=HOVER_STYLE, margin=dict(l=10, r=10, t=50, b=10))
            st.plotly_chart(fig_tree, width="stretch", theme=None)
    st.markdown("[Về đầu trang](#top)")


# ================================================================== #
# MỤC 9: LỌC DỰ ÁN XỬ LÝ DỮ LIỆU THEO CÔNG NGHỆ
# ================================================================== #

# Các lựa chọn lọc theo đề bài
LANGUAGE_OPTIONS = ["Python", "R", "SQL"]
TOOL_OPTIONS = ["Pandas", "NumPy", "Excel", "Power BI", "Tableau"]
METHOD_OPTIONS = ["Data Cleaning", "EDA", "Statistical Analysis", "Machine Learning"]
DATATYPE_OPTIONS = ["Structured Data", "Text Data", "Time Series", "Image Data"]

# Tên kỹ năng trong skills.csv -> tên phương pháp
SKILL_TO_METHOD = {
    "Data Cleaning": "Data Cleaning",
    "Exploratory Data Analysis (EDA)": "EDA",
    "Statistical Analysis": "Statistical Analysis",
    "Machine Learning": "Machine Learning",
}
# Từ khóa trong cột technologies -> tên phương pháp
TECH_TO_METHOD = {"Statistics": "Statistical Analysis"}

# ------------------------------------------------------------------ #
# THÔNG TIN BỔ SUNG CHO TỪNG DỰ ÁN
# 5 file CV không có các cột: nguồn dữ liệu, số bản ghi/thuộc tính, kết quả,
# loại dữ liệu, hình minh họa -> khai báo thêm ở đây. Mục nào để None thì app
# hiển thị "Chưa cập nhật". Các giá trị dưới đây được suy ra từ cột description,
# bạn hãy kiểm tra và chỉnh lại cho đúng thực tế.
#
#   dataset_source : nguồn dữ liệu
#   dataset_file   : đường dẫn file dữ liệu (tương đối với thư mục app). Nếu có,
#                    app tự đếm số bản ghi + số thuộc tính
#   n_records / n_attributes : nhập tay nếu không có dataset_file
#   data_types     : danh sách trong DATATYPE_OPTIONS
#   results        : kết quả đạt được
#   image          : đường dẫn ảnh minh họa; nếu bỏ trống, app tự tìm images/<project_id>.png|jpg
# ------------------------------------------------------------------ #
PROJECT_EXTRA = {
    "PRJ001": {
        "dataset_source": "Kaggle – dữ liệu bán hàng chuỗi siêu thị Walmart 2021–2024",
        "dataset_file": None,
        "n_records": None,
        "n_attributes": None,
        "data_types": ["Structured Data", "Time Series"],
        "results": "Báo cáo Dashboard Power BI phân tích cơ hội tăng trưởng và chiến thuật vận hành "
                   "của chuỗi Walmart tại các bang ở Hoa Kỳ.",
        "image": None,
    },
    "PRJ002": {
        "dataset_source": None,
        "dataset_file": None,
        "n_records": None,
        "n_attributes": None,
        "data_types": ["Structured Data", "Time Series"],
        "results": "Báo cáo Power BI phân tích bán hàng & vận hành của doanh nghiệp phân phối "
                   "thực phẩm bổ sung (2020 – quý I/2025).",
        "image": None,
    },
    "PRJ003": {
        "dataset_source": "OpenF1 API (thu thập bằng Python qua HTTP Request), giải đua F1 2023–2026",
        "dataset_file": None,
        "n_records": None,
        "n_attributes": None,
        "data_types": ["Structured Data", "Time Series"],
        "results": "Báo cáo Power BI phân tích chiến thuật thi đấu và hiệu suất vận hành của các đội đua.",
        "image": None,
    },
}
NA_TEXT = "_Chưa cập nhật_"


@st.cache_data
def count_dataset(path: str):
    """Đếm số bản ghi và số thuộc tính của file dữ liệu (CSV/Excel)."""
    p = Path(path)
    df = pd.read_csv(p) if p.suffix.lower() == ".csv" else pd.read_excel(p)
    return len(df), df.shape[1]


def find_image(pid: str, custom=None):
    if custom and (BASE_DIR / custom).exists():
        return str(BASE_DIR / custom)
    for folder in (BASE_DIR / "images", DATA_DIR / "images"):
        for ext in ("png", "jpg", "jpeg", "webp"):
            f = folder / f"{pid}.{ext}"
            if f.exists():
                return str(f)
    return None


def build_project_table(projects_df: pd.DataFrame, skills_df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, p in projects_df.iterrows():
        pid = p["project_id"]
        extra = PROJECT_EXTRA.get(pid, {})
        techs = [t.strip() for t in str(p["technologies"]).split(",") if t.strip()]

        # Kỹ năng được gán cho dự án qua cột related_projects của skills.csv
        linked = skills_df[skills_df["project_list"].apply(lambda l, pid=pid: pid in l)]
        names = {n.lower() for n in techs} | {n.lower() for n in linked["skill_name"]}

        languages = [x for x in LANGUAGE_OPTIONS if x.lower() in names]
        tools = [x for x in TOOL_OPTIONS if x.lower() in names]

        methods = {SKILL_TO_METHOD[n] for n in linked["skill_name"] if n in SKILL_TO_METHOD}
        methods |= {TECH_TO_METHOD[t] for t in techs if t in TECH_TO_METHOD}
        methods = [m for m in METHOD_OPTIONS if m in methods]

        n_rec, n_attr = extra.get("n_records"), extra.get("n_attributes")
        if extra.get("dataset_file") and (BASE_DIR / extra["dataset_file"]).exists():
            n_rec, n_attr = count_dataset(str(BASE_DIR / extra["dataset_file"]))

        rows.append(
            {
                "project_id": pid,
                "name": p["project_name"],
                "description": p["description"],
                "start": p["start_date"],
                "end": p["end_date"],
                "team_size": p["team_size"],
                "technologies": techs,
                "languages": languages,
                "tools": tools,
                "methods": methods,
                "data_types": extra.get("data_types", []),
                "dataset_source": extra.get("dataset_source"),
                "n_records": n_rec,
                "n_attributes": n_attr,
                "results": extra.get("results"),
                "image": find_image(pid, extra.get("image")),
                "github_url": p["github_url"] if pd.notna(p["github_url"]) else None,
                "demo_url": p["demo_url"] if pd.notna(p["demo_url"]) else None,
            }
        )
    cols = ["project_id", "name", "description", "start", "end", "team_size", "technologies", "languages",
            "tools", "methods", "data_types", "dataset_source", "n_records", "n_attributes", "results",
            "image", "github_url", "demo_url"]
    return pd.DataFrame(rows, columns=cols)


proj_df = build_project_table(projects, skills_raw)
proj_df = proj_df.astype(object).where(proj_df.notna(), None)  # NaN -> None để kiểm tra `if value` đúng

if active["filter"]:
    st.write("")
    st.header("9. Lọc dự án xử lý dữ liệu theo công nghệ", anchor="sec-filter")
    if proj_df.empty:
        st.info("Không có dự án nào khớp Bộ lọc dữ liệu ở đầu trang.")
    else:
        # ---------------------------- BỘ LỌC ------------------------------- #
        top1, top2 = st.columns([1, 2])
        with top1:
            show_all = st.checkbox("Hiển thị tất cả dự án", value=False, key="flt_all",
                                   help="Bỏ qua mọi điều kiện lọc bên dưới.")
        with top2:
            match_mode = st.radio(
                "Khi chọn nhiều giá trị trong cùng một bộ lọc",
                ["Có bất kỳ (OR)", "Có tất cả (AND)"],
                horizontal=True,
                key="flt_mode",
                disabled=show_all,
                help="Giữa các bộ lọc khác nhau, điều kiện luôn được kết hợp bằng AND.",
            )

        f1, f2, f3, f4 = st.columns(4)
        sel_lang = f1.multiselect("Ngôn ngữ", LANGUAGE_OPTIONS, key="flt_lang", disabled=show_all)
        sel_tool = f2.multiselect("Công cụ", TOOL_OPTIONS, key="flt_tool", disabled=show_all)
        sel_method = f3.multiselect("Phương pháp", METHOD_OPTIONS, key="flt_method", disabled=show_all)
        sel_dtype = f4.multiselect("Loại dữ liệu", DATATYPE_OPTIONS, key="flt_dtype", disabled=show_all)


        def matches(selected, values) -> bool:
            if not selected:  # không chọn gì = không lọc theo nhóm này
                return True
            if match_mode.startswith("Có bất kỳ"):
                return bool(set(selected) & set(values))
            return set(selected) <= set(values)


        if show_all:
            filtered = proj_df
        else:
            mask = proj_df.apply(
                lambda r: matches(sel_lang, r["languages"])
                and matches(sel_tool, r["tools"])
                and matches(sel_method, r["methods"])
                and matches(sel_dtype, r["data_types"]),
                axis=1,
            )
            filtered = proj_df[mask]

        st.success(f"Hiển thị **{len(filtered)} / {len(proj_df)}** dự án sau khi lọc")

        # ------------------------- DANH SÁCH DỰ ÁN ------------------------- #
        if filtered.empty:
            st.info("Không có dự án nào khớp các điều kiện lọc. Hãy bỏ bớt điều kiện hoặc bật "
                    "“Hiển thị tất cả dự án”.")

        def request_detail(pid: str):
            """Callback của nút 'Xem chi tiết': chọn dự án và mở modal ở mục 10."""
            st.session_state["detail_pid"] = pid
            st.session_state["open_detail"] = pid
            st.session_state["nav_section"] = "detail"  # chế độ Từng mục: chuyển sang mục Chi tiết dự án


        for _, p in filtered.iterrows():
            with st.container(border=True):
                st.subheader(f"{p['project_id']} · {p['name']}")
                st.caption(f"{p['start']} → {p['end']} · {p['team_size']} thành viên")

                left, right = st.columns([3, 2])
                with left:
                    st.markdown("**Mô tả bài toán dữ liệu**")
                    st.write(p["description"])

                    st.markdown("**Nguồn dữ liệu (Dataset)**")
                    st.markdown(p["dataset_source"] or NA_TEXT)

                    st.markdown("**Số lượng bản ghi và thuộc tính**")
                    if p["n_records"] is not None and p["n_attributes"] is not None:
                        st.markdown(f"{int(p['n_records']):,} bản ghi · {int(p['n_attributes'])} thuộc tính")
                    else:
                        st.markdown(NA_TEXT)

                    st.markdown("**Công nghệ sử dụng**")
                    st.markdown(" ".join(f"`{t}`" for t in p["technologies"]) or NA_TEXT)

                    st.markdown("**Phương pháp xử lý và phân tích**")
                    st.markdown(" ".join(f"`{m}`" for m in p["methods"]) or NA_TEXT)

                    st.markdown("**Kết quả đạt được**")
                    st.markdown(p["results"] or NA_TEXT)

                    links = []
                    if p["github_url"]:
                        links.append(f"[GitHub]({p['github_url']})")
                    if p["demo_url"]:
                        links.append(f"[Demo]({p['demo_url']})")
                    if links:
                        st.markdown("" + " · ".join(links))
                    st.button("Xem chi tiết dự án", key=f"detail_btn_{p['project_id']}",
                              on_click=request_detail, args=(p["project_id"],))

                with right:
                    st.markdown("**Hình ảnh biểu đồ / báo cáo minh họa**")
                    if p["image"]:
                        st.image(p["image"], width="stretch")
                    else:
                        st.info(f"Chưa có hình minh họa. Thêm file `images/{p['project_id']}.png` "
                                "(hoặc khai báo trong PROJECT_EXTRA) để hiển thị ở đây.")
    st.markdown("[Về đầu trang](#top)")


# ================================================================== #
# MỤC 10: XEM CHI TIẾT TỪNG DỰ ÁN PHÂN TÍCH DỮ LIỆU
# ================================================================== #

# ------------------------------------------------------------------ #
# NỘI DUNG CHI TIẾT BỔ SUNG CHO TỪNG DỰ ÁN
# Các mục dưới đây chưa có trong 5 file CV nên khai báo thêm. Nội dung đã điền
# được tóm tắt từ cột description; mục nào chưa có (danh sách rỗng / None) thì app
# hiển thị "Chưa cập nhật" – bạn hãy bổ sung bằng kết quả thực tế của dự án.
#
#   objective      : mục tiêu và vấn đề cần giải quyết
#   preprocessing  : các bước làm sạch / tiền xử lý
#   eda            : các phát hiện từ quá trình khám phá dữ liệu
#   visualizations : danh sách các biểu đồ sử dụng
#   remarks        : nhận xét về kết quả
#   notebook_url / colab_url : liên kết Notebook / Google Colab (nếu có)
# Ảnh biểu đồ: đặt vào images/<project_id>.png hoặc images/<project_id>_1.png, _2.png...
# ------------------------------------------------------------------ #
PROJECT_DETAIL = {
    "PRJ001": {
        "objective": "Phân tích dữ liệu bán hàng của chuỗi siêu thị Walmart giai đoạn 2021–2024 để tìm "
                     "cơ hội tăng trưởng và chiến thuật vận hành tại các bang ở Hoa Kỳ.",
        "preprocessing": [
            "Thu thập dữ liệu bán hàng Walmart 2021–2024 từ Kaggle",
            "Làm sạch và chuẩn hoá dữ liệu bằng Power Query",
        ],
        "eda": [],
        "visualizations": ["Dashboard Power BI phân tích bán hàng và vận hành theo bang"],
        "remarks": None,
        "notebook_url": None,
        "colab_url": None,
    },
    "PRJ002": {
        "objective": "Phân tích hoạt động kinh doanh và vận hành của doanh nghiệp phân phối thực phẩm bổ "
                     "sung trên nhiều nền tảng và khu vực địa lý (2020 – quý I/2025).",
        "preprocessing": ["Làm sạch và biến đổi dữ liệu bằng Power Query"],
        "eda": [],
        "visualizations": ["Dashboard Power BI phân tích bán hàng và vận hành"],
        "remarks": None,
        "notebook_url": None,
        "colab_url": None,
    },
    "PRJ003": {
        "objective": "Phân tích chiến thuật thi đấu và hiệu suất vận hành của các đội đua Công thức 1 "
                     "giai đoạn 2023–2026.",
        "preprocessing": [
            "Thu thập dữ liệu từ OpenF1 API bằng Python (HTTP Request)",
            "Làm sạch và biến đổi dữ liệu bằng Power Query",
        ],
        "eda": [],
        "visualizations": ["Báo cáo Power BI phân tích chiến thuật và hiệu suất đội đua"],
        "remarks": None,
        "notebook_url": None,
        "colab_url": None,
    },
}


def find_images(pid: str):
    """Tìm các ảnh biểu đồ: images/<pid>.png, images/<pid>_1.png, ..."""
    files = []
    for folder in (BASE_DIR / "images", DATA_DIR / "images"):
        if folder.exists():
            files += sorted(folder.glob(f"{pid}.*")) + sorted(folder.glob(f"{pid}_*.*"))
    imgs = [str(f) for f in files if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
    return list(dict.fromkeys(imgs))


@st.cache_data
def load_sample(path: str):
    """Đọc dataset mẫu: 20 dòng đầu, kiểu dữ liệu từng cột, số dòng, số cột."""
    p = Path(path)
    df = pd.read_csv(p) if p.suffix.lower() == ".csv" else pd.read_excel(p)
    return df.head(20), {c: str(t) for c, t in df.dtypes.items()}, len(df), df.shape[1]


def show_list(items, hint: str):
    if items:
        st.markdown("\n".join(f"{i}. {t}" for i, t in enumerate(items, 1)))
    else:
        st.markdown(NA_TEXT)
        st.caption(hint)


def render_project_detail(pid: str):
    p = proj_df[proj_df["project_id"] == pid].iloc[0]
    d = PROJECT_DETAIL.get(pid, {})
    extra = PROJECT_EXTRA.get(pid, {})

    st.markdown(f"### {p['name']}")
    st.caption(f"{pid} · {p['start']} → {p['end']} · {p['team_size']} thành viên")

    tabs = st.tabs(["Giới thiệu", "Dataset", "Preprocessing", "EDA",
                    "Visualization", "Results", "Tools"])

    # 1. Giới thiệu bài toán
    with tabs[0]:
        st.markdown("**Mục tiêu và vấn đề cần giải quyết**")
        st.write(d.get("objective") or p["description"])
        with st.expander("Mô tả đầy đủ"):
            st.write(p["description"])

    # 2. Dataset
    with tabs[1]:
        sample = None
        if extra.get("dataset_file") and (BASE_DIR / extra["dataset_file"]).exists():
            sample = load_sample(str(BASE_DIR / extra["dataset_file"]))

        st.markdown("**Nguồn dữ liệu**")
        st.markdown(p["dataset_source"] or NA_TEXT)

        m1, m2, m3 = st.columns(3)
        m1.metric("Số dòng", f"{int(p['n_records']):,}" if p["n_records"] is not None else "—")
        m2.metric("Số cột", f"{int(p['n_attributes'])}" if p["n_attributes"] is not None else "—")
        m3.metric("Kiểu dữ liệu", ", ".join(p["data_types"]) or "—")

        if sample:
            head, dtypes, _, _ = sample
            st.markdown("**Kiểu dữ liệu từng cột**")
            st.dataframe(
                pd.DataFrame({"Cột": list(dtypes), "Kiểu": list(dtypes.values())}),
                hide_index=True, width="stretch",
            )
            with st.expander("Xem dataset mẫu (20 dòng đầu)"):
                st.dataframe(head, width="stretch")
        else:
            st.caption("Chưa có file dữ liệu. Khai báo `dataset_file` trong PROJECT_EXTRA "
                       "để xem dataset mẫu và kiểu dữ liệu từng cột.")

    # 3. Data Preprocessing
    with tabs[2]:
        st.markdown("**Các bước làm sạch và tiền xử lý dữ liệu**")
        show_list(d.get("preprocessing"), "Bổ sung danh sách `preprocessing` trong PROJECT_DETAIL.")

    # 4. EDA
    with tabs[3]:
        st.markdown("**Các phát hiện từ quá trình khám phá dữ liệu**")
        if p["methods"]:
            st.markdown("Phương pháp: " + " ".join(f"`{m}`" for m in p["methods"]))
        show_list(d.get("eda"), "Bổ sung các phát hiện EDA vào `eda` trong PROJECT_DETAIL.")

    # 5. Data Visualization
    with tabs[4]:
        st.markdown("**Các biểu đồ sử dụng để phân tích**")
        for v in d.get("visualizations", []):
            st.markdown(f"- {v}")
        imgs = find_images(pid)
        if imgs:
            for i in range(0, len(imgs), 2):
                cols = st.columns(2)
                for c, img in zip(cols, imgs[i : i + 2]):
                    c.image(img, width="stretch")
        else:
            st.info(f"Chưa có ảnh biểu đồ. Thêm file `images/{pid}.png` (hoặc `{pid}_1.png`, "
                    f"`{pid}_2.png`...) để hiển thị ở đây.")

    # 6. Results
    with tabs[5]:
        st.markdown("**Kết quả**")
        st.markdown(p["results"] or NA_TEXT)
        st.markdown("**Nhận xét**")
        st.markdown(d.get("remarks") or NA_TEXT)

    # 7. Tools & Technologies
    with tabs[6]:
        st.markdown("**Công cụ và thư viện đã sử dụng**")
        st.markdown(" ".join(f"`{t}`" for t in p["technologies"]) or NA_TEXT)
        st.markdown("**Liên kết**")
        links = [("GitHub", p["github_url"]), ("Demo", p["demo_url"]),
                 ("Notebook", d.get("notebook_url")), ("Google Colab", d.get("colab_url"))]
        links = [(n, u) for n, u in links if u]
        if links:
            for col, (n, u) in zip(st.columns(len(links)), links):
                col.link_button(n, u, width="stretch")
        else:
            st.markdown(NA_TEXT)


@st.dialog("Chi tiết dự án", width="large")
def project_dialog(pid: str):
    render_project_detail(pid)


def short_name(name: str, n: int = 75) -> str:
    return name if len(name) <= n else name[: n - 1] + "…"


if active["detail"]:
    st.write("")
    st.header("10. Chi tiết từng dự án phân tích dữ liệu", anchor="sec-detail")
    if proj_df.empty:
        st.info("Không có dự án nào khớp Bộ lọc dữ liệu ở đầu trang.")
    else:
        view_mode = st.radio(
            "Cách hiển thị chi tiết",
            ["Modal (cửa sổ pop-up)", "Trang chi tiết (ngay trên trang)"],
            horizontal=True, key="detail_mode",
        )
        ids = proj_df["project_id"].tolist()
        labels = {r.project_id: f"{r.project_id} · {short_name(r.name)}" for r in proj_df.itertuples()}
        detail_pid = st.selectbox("Chọn dự án", ids, format_func=lambda x: labels[x], key="detail_pid")

        requested = st.session_state.pop("open_detail", None)  # từ nút "Xem chi tiết" ở mục 9
        if requested:
            project_dialog(requested)
        elif view_mode.startswith("Modal"):
            if st.button("Mở chi tiết dự án", key="open_modal_btn"):
                project_dialog(detail_pid)
        else:
            with st.container(border=True):
                render_project_detail(detail_pid)
    st.markdown("[Về đầu trang](#top)")


# ================================================================== #
# MỤC 11: TOOLTIP KHI TƯƠNG TÁC VỚI BIỂU ĐỒ
# ================================================================== #
if active["tooltip"]:
    st.write("")
    st.header("11. Tooltip khi tương tác với biểu đồ", anchor="sec-tooltip")
    st.caption("Rê chuột lên điểm / cột / thanh để xem tooltip. "
               "Biểu đồ Radar (mục 5) cũng đã có tooltip: tên kỹ năng, điểm đánh giá, "
               "mô tả kỹ năng, nhóm và số tháng kinh nghiệm.")


    # ---- 5.1 Biểu đồ phân tích dữ liệu (Plotly Express + hover_data) ---- #
    st.subheader("11.1 Biểu đồ phân tích dữ liệu")
    tab_a, tab_b = st.tabs(["Kỹ năng: kinh nghiệm vs điểm học tập", "Điểm GPA theo môn học"])

    with tab_a:
        sc = skills.copy()
        sc["Điểm học tập (GPA)"] = sc["Điểm học tập (GPA)"].fillna(0)
        sc["Dùng gần nhất"] = sc["last_used_date"].dt.strftime("%d/%m/%Y")
        sc["Số dự án"] = sc["project_count"]
        fig_sc = px.scatter(
            sc,
            x="experience_months",
            y="Điểm học tập (GPA)",
            size="Tổng hợp",
            color="skill_category",
            hover_name="skill_name",  # tiêu đề tooltip
            hover_data={                # các dòng thông tin kèm theo
                "experience_months": True,
                "Điểm học tập (GPA)": ":.1f",
                "Tổng hợp": ":.1f",
                "Số dự án": True,
                "Dùng gần nhất": True,
                "skill_category": False,  # đã thể hiện bằng màu
            },
            labels={"experience_months": "Kinh nghiệm (tháng)", "skill_category": "Nhóm kỹ năng",
                    "Tổng hợp": "Điểm tổng hợp"},
            size_max=40,
        )
        fig_sc.update_layout(hoverlabel=HOVER_STYLE, height=480,
                             yaxis=dict(range=[0, 110]), legend_title_text="Nhóm kỹ năng")
        st.plotly_chart(fig_sc, width="stretch", theme=None)
        st.caption("Kích thước bong bóng = điểm tổng hợp của kỹ năng.")

    with tab_b:
        with open(DATA_DIR / "education.json", encoding="utf-8") as f:
            edu = json.load(f)
        season_order = {"Spring": 0, "Summer": 1, "Fall": 2}
        rows = []
        for e in edu:
            for sub in e["subjects"]:
                if sub["gpa"] is not None and (not sel_semesters or sub["semester"] in sel_semesters):
                    season, year = sub["semester"].split()
                    rows.append({"Môn học": sub["subject_name"], "GPA": sub["gpa"],
                                 "Học kỳ": sub["semester"], "_k": (int(year), season_order[season])})
        gdf = pd.DataFrame(rows).sort_values("_k").reset_index(drop=True)
        avg_gpa = gdf["GPA"].mean()
        gdf["Chênh lệch so với TB"] = (gdf["GPA"] - avg_gpa).round(2)
        gdf["Nhãn"] = gdf["Môn học"] + " (" + gdf["Học kỳ"] + ")"
        fig_g = px.bar(
            gdf, x="GPA", y="Nhãn", color="Học kỳ", orientation="h",
            hover_name="Môn học",
            hover_data={"GPA": ":.2f", "Học kỳ": True, "Chênh lệch so với TB": ":+.2f", "Nhãn": False},
            category_orders={"Nhãn": gdf["Nhãn"].tolist()},
        )
        fig_g.add_vline(x=avg_gpa, line_dash="dash", annotation_text=f"TB = {avg_gpa:.2f}")
        fig_g.update_layout(hoverlabel=HOVER_STYLE, height=max(420, 26 * len(gdf)),
                            xaxis=dict(range=[0, 4.2], title="GPA (thang 4)"),
                            yaxis=dict(title="", autorange="reversed"))
        st.plotly_chart(fig_g, width="stretch", theme=None)

    # ---- 5.2 Biểu đồ dự án (customdata + hovertemplate) ---- #
    st.subheader("11.2 Biểu đồ dự án")
    if proj_df.empty:
        st.info("Không có dự án nào khớp Bộ lọc dữ liệu ở đầu trang.")
    else:
        tl = proj_df.copy()
        tl["start_dt"] = pd.to_datetime(tl["start"], format="%d/%m/%Y")
        tl["end_dt"] = pd.to_datetime(tl["end"], format="%d/%m/%Y")
        tl["days"] = (tl["end_dt"] - tl["start_dt"]).dt.days
        tl["name_wrapped"] = tl["name"].apply(lambda t: wrap_tip(t, 45))
        tl["tech_text"] = tl["technologies"].apply(lambda l: wrap_tip(", ".join(l), 40))
        tl["n_skills"] = tl["project_id"].apply(
            lambda pid: int(skills_raw["project_list"].apply(lambda l: pid in l).sum())
        )

        fig_tl = px.timeline(
            tl, x_start="start_dt", x_end="end_dt", y="project_id", color="project_id",
            custom_data=["name_wrapped", "tech_text", "days", "team_size", "n_skills"],
        )
        fig_tl.update_traces(
            hovertemplate=(
                "<b>%{y}</b><br>%{customdata[0]}<br>"
                "──────────<br>"
                "Công nghệ: %{customdata[1]}<br>"
                "Thời gian: <b>%{customdata[2]}</b> ngày<br>"
                "Nhóm: <b>%{customdata[3]}</b> người<br>"
                "Số kỹ năng liên quan: <b>%{customdata[4]}</b>"
                "<extra></extra>"
            )
        )
        fig_tl.update_layout(hoverlabel=HOVER_STYLE, height=320, showlegend=False,
                             yaxis=dict(title="", autorange="reversed"), xaxis_title="Thời gian thực hiện")
        st.plotly_chart(fig_tl, width="stretch", theme=None)
    st.markdown("[Về đầu trang](#top)")


# ------------------------------------------------------------------ #
# CHÂN TRANG
# ------------------------------------------------------------------ #
_last_update = dt.datetime.fromtimestamp(max(m for _, m in SIG) / 1e9) if any(m for _, m in SIG) else None
st.markdown(
    '<div class="cv-footer">'
    f'Hồ sơ năng lực · {html.escape(str(profile.get("full_name", "")))}'
    + (f' · Dữ liệu cập nhật lần cuối: {_last_update:%d/%m/%Y %H:%M}' if _last_update else "")
    + "</div>",
    unsafe_allow_html=True,
)
