"""
Dashboard năng lực xử lý dữ liệu – CV cá nhân (Streamlit + Plotly)

Chạy:
    pip install streamlit plotly pandas
    streamlit run cv_dashboard.py

Đặt cùng thư mục với file này (hoặc thư mục con "data/") 5 file:
    profile.json, education.json, skills.csv, projects.csv, certifications.csv
"""

import json
import re
import textwrap
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ------------------------------------------------------------------ #
# CẤU HÌNH CHUNG
# ------------------------------------------------------------------ #
st.set_page_config(
    page_title="Năng lực xử lý dữ liệu",
    page_icon="📊",
    layout="wide",
)

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data" if (BASE_DIR / "data" / "skills.csv").exists() else BASE_DIR

# Mô tả + icon cho từng nhóm kỹ năng (khớp với cột skill_category trong skills.csv)
GROUP_META = {
    "Programming Language": {
        "icon": "🐍",
        "desc": "Ngôn ngữ lập trình dùng để thu thập, xử lý và tự động hóa các tác vụ dữ liệu.",
    },
    "Database & Query": {
        "icon": "🗄️",
        "desc": "Truy vấn, tổng hợp và quản lý dữ liệu trong cơ sở dữ liệu quan hệ.",
    },
    "Data Processing": {
        "icon": "🧹",
        "desc": "Làm sạch, biến đổi và chuẩn hóa dữ liệu thô thành dữ liệu sẵn sàng phân tích.",
    },
    "Data Analysis": {
        "icon": "🔍",
        "desc": "Khám phá dữ liệu, phân tích thống kê và tìm ra insight phục vụ ra quyết định.",
    },
    "Data Visualization": {
        "icon": "📈",
        "desc": "Xây dựng biểu đồ, mô hình đo lường và dashboard trực quan hóa dữ liệu.",
    },
}
DEFAULT_META = {"icon": "🧩", "desc": "Nhóm kỹ năng chuyên môn."}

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
    "Tổng hợp": "#636EFA",
    "Kinh nghiệm thực hành": "#EF553B",
    "Điểm học tập (GPA)": "#00CC96",
    "Mức độ dùng trong dự án": "#AB63FA",
}


# Mục lục: (khóa, tên hiển thị, mô tả hiện khi rê chuột vào dấu "?" cạnh ô chọn)
SECTIONS = [
    ("intro", "👤 Giới thiệu cá nhân",
     "Thông tin liên hệ, giới thiệu bản thân, mục tiêu nghề nghiệp, học vấn và chứng chỉ."),
    ("overview", "1. Tổng quan năng lực",
     "Các nhóm kỹ năng dạng card: mô tả, số lượng kỹ năng, bấm để xem chi tiết từng nhóm."),
    ("radar", "2. Biểu đồ Radar",
     "Radar năng lực 0–100: chọn nhóm kỹ năng và bật/tắt các bộ dữ liệu để so sánh."),
    ("filter", "3. Lọc dự án theo công nghệ",
     "Lọc dự án theo ngôn ngữ, công cụ, phương pháp, loại dữ liệu; có đếm số dự án sau lọc."),
    ("detail", "4. Chi tiết dự án",
     "Xem chi tiết một dự án: bài toán, dataset, tiền xử lý, EDA, biểu đồ, kết quả, công cụ."),
    ("tooltip", "5. Tooltip biểu đồ",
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
def load_data(data_dir: str):
    d = Path(data_dir)
    skills = pd.read_csv(d / "skills.csv", encoding="utf-8-sig")
    projects = pd.read_csv(d / "projects.csv", encoding="utf-8-sig")
    certs = pd.read_csv(d / "certifications.csv", encoding="utf-8-sig")
    with open(d / "profile.json", encoding="utf-8") as f:
        profile = json.load(f)
    with open(d / "education.json", encoding="utf-8") as f:
        education = json.load(f)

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
    skills_raw, projects, certs, profile, subject_gpa = load_data(str(DATA_DIR))
except FileNotFoundError as e:
    st.error(f"Không tìm thấy file dữ liệu: {e.filename}. Hãy đặt 5 file CV cùng thư mục với app.")
    st.stop()

# ------------------------------------------------------------------ #
# MỤC LỤC + CHỌN PHẦN HIỂN THỊ (thanh bên)
# ------------------------------------------------------------------ #
for _key, _, _ in SECTIONS:
    st.session_state.setdefault(f"sec_{_key}", True)  # mặc định hiện tất cả


def set_all_sections(value: bool):
    for k, _, _ in SECTIONS:
        st.session_state[f"sec_{k}"] = value


active = {}
with st.sidebar:
    st.header("📑 Mục lục")
    st.caption("Tick để hiện/ẩn từng phần. Rê chuột vào dấu **?** để xem mô tả của phần đó.")
    for k, label, desc in SECTIONS:
        active[k] = st.checkbox(label, key=f"sec_{k}", help=desc)
    b1, b2 = st.columns(2)
    b1.button("Chọn tất cả", on_click=set_all_sections, args=(True,), width="stretch")
    b2.button("Bỏ chọn hết", on_click=set_all_sections, args=(False,), width="stretch")

    visible = [(k, label) for k, label, _ in SECTIONS if active[k]]
    if visible:
        st.markdown("**Đi tới phần:**")
        st.markdown("\n".join(f"- [{label}](#sec-{k})" for k, label in visible))
    st.divider()

with st.sidebar:
    st.header("⚙️ Cách tính điểm 0–100")
    months_for_100 = st.slider("Số tháng kinh nghiệm tương ứng 100 điểm", 6, 36, 12, step=3)
    st.caption(
        "- **Kinh nghiệm**: `experience_months / số tháng chuẩn × 100`\n"
        "- **GPA**: điểm trung bình các môn liên quan `/ 4 × 100`\n"
        "- **Dự án**: `số dự án dùng kỹ năng / tổng số dự án × 100`\n"
        "- **Tổng hợp**: trung bình 3 tiêu chí trên"
    )

skills = build_scores(skills_raw, subject_gpa, len(projects), months_for_100)
project_names = dict(zip(projects["project_id"], projects["project_name"]))
groups = list(dict.fromkeys(skills["skill_category"]))  # giữ thứ tự xuất hiện

# ------------------------------------------------------------------ #
# TIÊU ĐỀ
# ------------------------------------------------------------------ #
st.title("📊 Năng lực xử lý dữ liệu", anchor="top")
st.caption(f"{profile.get('full_name', '')} · {profile.get('job_title', '')}")

with st.container(border=True):
    st.markdown("**📑 Mục lục**")
    visible = [(k, label) for k, label, _ in SECTIONS if active[k]]
    if visible:
        st.markdown(" · ".join(f"[{label}](#sec-{k})" for k, label in visible))
    else:
        st.info("Chưa chọn phần nào. Hãy tick ít nhất một phần ở thanh bên (Mục lục).")

# ================================================================== #
# GIỚI THIỆU CÁ NHÂN
# ================================================================== #
@st.cache_data
def load_education(data_dir: str):
    with open(Path(data_dir) / "education.json", encoding="utf-8") as f:
        return json.load(f)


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
    st.divider()
    st.header("👤 Giới thiệu cá nhân", anchor="sec-intro")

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
            info.append(f"🎂 **Ngày sinh:** {fmt_date(dob)}")
        if profile.get("email"):
            info.append(f"📧 **Email:** [{profile['email']}](mailto:{profile['email']})")
        if profile.get("phone"):
            info.append(f"📞 **Điện thoại:** {profile['phone']}")
        if profile.get("address"):
            info.append(f"📍 **Địa chỉ:** {profile['address']}")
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
    st.markdown("#### 🎓 Học vấn")
    for e in load_education(str(DATA_DIR)):
        n_graded = sum(1 for sub in e["subjects"] if sub["gpa"] is not None)
        st.markdown(
            f"**{e['school']}** · {e['major']} ({e['degree']})  \n"
            f"🗓️ {fmt_date(e['start_date'])} – {fmt_date(e['end_date'])} · "
            f"{n_graded} lượt môn đã có điểm"
        )

    mm1, mm2, mm3, mm4 = st.columns(4)
    mm1.metric("Kỹ năng", len(skills_raw))
    mm2.metric("Dự án", len(projects))
    mm3.metric("Chứng chỉ", len(certs))
    mm4.metric(
        "GPA trung bình (thang 4)",
        f"{sum(subject_gpa.values()) / len(subject_gpa):.2f}",
        help="Trung bình các môn đã có điểm, môn học lại lấy lần điểm cao nhất.",
    )

    with st.expander(f"🏅 Chứng chỉ ({len(certs)})"):
        cdf = certs.copy()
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
    st.markdown("[⬆ Về đầu trang](#top)")


# ================================================================== #
# PHẦN 1: KHU VỰC TỔNG QUAN – CARD CÁC NHÓM KỸ NĂNG
# ================================================================== #
if active["overview"]:
    st.divider()
    st.header("1. Tổng quan năng lực xử lý dữ liệu", anchor="sec-overview")

    if "selected_group" not in st.session_state:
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
                    st.markdown(f"### {meta['icon']} {group}")
                    st.metric("Số kỹ năng", len(g_skills))
                    st.write(meta["desc"])
                    st.markdown(" ".join(f"`{n}`" for n in g_skills["skill_name"]))
                    if st.button(
                        "✅ Đang xem" if is_selected else "Xem chi tiết",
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

    st.subheader(f"Chi tiết: {sel_meta['icon']} {selected}")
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
    st.markdown("[⬆ Về đầu trang](#top)")



# ================================================================== #
# PHẦN 2: BIỂU ĐỒ RADAR
# ================================================================== #
if active["radar"]:
    st.divider()
    st.header("2. Biểu đồ Radar năng lực chuyên môn", anchor="sec-radar")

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
        st.plotly_chart(fig, width="stretch")

        with st.expander("Xem bảng điểm chi tiết"):
            st.dataframe(
                radar_df[["skill_name", "skill_category"] + DATASETS].rename(
                    columns={"skill_name": "Kỹ năng", "skill_category": "Nhóm"}
                ),
                hide_index=True,
                width="stretch",
            )
    st.markdown("[⬆ Về đầu trang](#top)")


# ================================================================== #
# PHẦN 3: LỌC DỰ ÁN XỬ LÝ DỮ LIỆU THEO CÔNG NGHỆ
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
    return pd.DataFrame(rows)


proj_df = build_project_table(projects, skills_raw)
proj_df = proj_df.astype(object).where(proj_df.notna(), None)  # NaN -> None để kiểm tra `if value` đúng

if active["filter"]:
    st.divider()
    st.header("3. Lọc dự án xử lý dữ liệu theo công nghệ", anchor="sec-filter")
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

    st.success(f"📁 Hiển thị **{len(filtered)} / {len(proj_df)}** dự án sau khi lọc")

    # ------------------------- DANH SÁCH DỰ ÁN ------------------------- #
    if filtered.empty:
        st.info("Không có dự án nào khớp các điều kiện lọc. Hãy bỏ bớt điều kiện hoặc bật "
                "“Hiển thị tất cả dự án”.")

    def request_detail(pid: str):
        """Callback của nút 'Xem chi tiết': chọn dự án và mở modal ở Phần 4."""
        st.session_state["detail_pid"] = pid
        st.session_state["open_detail"] = pid
        st.session_state["sec_detail"] = True  # đảm bảo phần Chi tiết dự án đang hiển thị


    for _, p in filtered.iterrows():
        with st.container(border=True):
            st.subheader(f"{p['project_id']} · {p['name']}")
            st.caption(f"🗓️ {p['start']} → {p['end']} · 👥 {p['team_size']} thành viên")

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
                    st.markdown("🔗 " + " · ".join(links))
                st.button("🔍 Xem chi tiết dự án", key=f"detail_btn_{p['project_id']}",
                          on_click=request_detail, args=(p["project_id"],))

            with right:
                st.markdown("**Hình ảnh biểu đồ / báo cáo minh họa**")
                if p["image"]:
                    st.image(p["image"], width="stretch")
                else:
                    st.info(f"Chưa có hình minh họa. Thêm file `images/{p['project_id']}.png` "
                            "(hoặc khai báo trong PROJECT_EXTRA) để hiển thị ở đây.")
    st.markdown("[⬆ Về đầu trang](#top)")


# ================================================================== #
# PHẦN 4: XEM CHI TIẾT TỪNG DỰ ÁN PHÂN TÍCH DỮ LIỆU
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
    st.caption(f"{pid} · 🗓️ {p['start']} → {p['end']} · 👥 {p['team_size']} thành viên")

    tabs = st.tabs(["🎯 Giới thiệu", "🗂️ Dataset", "🧹 Preprocessing", "🔎 EDA",
                    "📊 Visualization", "✅ Results", "🛠️ Tools"])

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
    st.divider()
    st.header("4. Chi tiết từng dự án phân tích dữ liệu", anchor="sec-detail")
    view_mode = st.radio(
        "Cách hiển thị chi tiết",
        ["Modal (cửa sổ pop-up)", "Trang chi tiết (ngay trên trang)"],
        horizontal=True, key="detail_mode",
    )
    ids = proj_df["project_id"].tolist()
    labels = {r.project_id: f"{r.project_id} · {short_name(r.name)}" for r in proj_df.itertuples()}
    detail_pid = st.selectbox("Chọn dự án", ids, format_func=lambda x: labels[x], key="detail_pid")

    requested = st.session_state.pop("open_detail", None)  # từ nút "Xem chi tiết" ở Phần 3
    if requested:
        project_dialog(requested)
    elif view_mode.startswith("Modal"):
        if st.button("🔍 Mở chi tiết dự án", key="open_modal_btn"):
            project_dialog(detail_pid)
    else:
        with st.container(border=True):
            render_project_detail(detail_pid)
    st.markdown("[⬆ Về đầu trang](#top)")


# ================================================================== #
# PHẦN 5: TOOLTIP KHI TƯƠNG TÁC VỚI BIỂU ĐỒ
# ================================================================== #
if active["tooltip"]:
    st.divider()
    st.header("5. Tooltip khi tương tác với biểu đồ", anchor="sec-tooltip")
    st.caption("Rê chuột lên điểm / cột / thanh để xem tooltip. "
               "Biểu đồ Radar (Phần 2) cũng đã có tooltip: tên kỹ năng, điểm đánh giá, "
               "mô tả kỹ năng, nhóm và số tháng kinh nghiệm.")

    HOVER_STYLE = dict(bgcolor="white", font_color="black", font_size=13, align="left")

    # ---- 5.1 Biểu đồ phân tích dữ liệu (Plotly Express + hover_data) ---- #
    st.subheader("5.1 Biểu đồ phân tích dữ liệu")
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
        st.plotly_chart(fig_sc, width="stretch")
        st.caption("Kích thước bong bóng = điểm tổng hợp của kỹ năng.")

    with tab_b:
        with open(DATA_DIR / "education.json", encoding="utf-8") as f:
            edu = json.load(f)
        season_order = {"Spring": 0, "Summer": 1, "Fall": 2}
        rows = []
        for e in edu:
            for sub in e["subjects"]:
                if sub["gpa"] is not None:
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
        st.plotly_chart(fig_g, width="stretch")

    # ---- 5.2 Biểu đồ dự án (customdata + hovertemplate) ---- #
    st.subheader("5.2 Biểu đồ dự án")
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
            "🛠️ Công nghệ: %{customdata[1]}<br>"
            "⏱️ Thời gian: <b>%{customdata[2]}</b> ngày<br>"
            "👥 Nhóm: <b>%{customdata[3]}</b> người<br>"
            "🎯 Số kỹ năng liên quan: <b>%{customdata[4]}</b>"
            "<extra></extra>"
        )
    )
    fig_tl.update_layout(hoverlabel=HOVER_STYLE, height=320, showlegend=False,
                         yaxis=dict(title="", autorange="reversed"), xaxis_title="Thời gian thực hiện")
    st.plotly_chart(fig_tl, width="stretch")
    st.markdown("[⬆ Về đầu trang](#top)")
