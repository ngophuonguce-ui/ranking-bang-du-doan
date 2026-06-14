import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="Ranking Bảng Dự Đoán", layout="wide")
st.title("🏆 RANKING BẢNG DỰ ĐOÁN")

# ================== LINK GOOGLE SHEET ==================
SHEET_URL = "https://docs.google.com/spreadsheets/d/1diyCsAs02ke2731hE3sqYUotqWmwwMuc9E5MXmVxX3k/export?format=csv&gid=0"

@st.cache_data(ttl=5)
def load_data():
    try:
        df = pd.read_csv(SHEET_URL)
        df.columns = [col.strip() for col in df.columns]
        return df
    except Exception:
        st.error("❌ Không đọc được Google Sheet.")
        st.info("✅ Vào Google Sheet → Share → Anyone with the link → Viewer")
        st.stop()

df = load_data()

# --- TẠO BẢN ĐỒ MÀU ĐỒNG BỘ CHO TẤT CẢ BIỂU ĐỒ ---
non_player_cols = ['Tên', 'Cột 1', 'Cột 2']
player_cols = [col for col in df.columns if col not in non_player_cols]

CHART_COLORS = ['#636EFA', '#EF553B', '#00CC96', '#AB63FA', '#FFA15A', '#19D3F3', '#FF6692', '#B6E880', '#FF97FF', '#FECB52']
player_color_map = {player: CHART_COLORS[i % len(CHART_COLORS)] for i, player in enumerate(player_cols)}
# ---------------------------------------------------

# ====================== BẢNG XẾP HẠNG ======================
st.subheader("🏅 BẢNG XẾP HẠNG")

totals = df[player_cols].sum(numeric_only=True)
sorted_totals = totals.sort_values(ascending=False)

# 1. Thuật toán Đồng Hạng (Tie-breaker)
ranks = sorted_totals.rank(method='min', ascending=False).astype(int)

ranking_df = pd.DataFrame({
    'Xếp hạng': ranks.values,
    'Người chơi': sorted_totals.index,
    'Tổng điểm': sorted_totals.values
}).reset_index(drop=True)

# 2. Thêm Huy Hiệu Trực Quan cho Top 3
def add_medal(row):
    rank = row['Xếp hạng']
    if rank == 1: return f"🥇 {row['Người chơi']}"
    elif rank == 2: return f"🥈 {row['Người chơi']}"
    elif rank == 3: return f"🥉 {row['Người chơi']}"
    return row['Người chơi']

ranking_df['Người chơi'] = ranking_df.apply(add_medal, axis=1)

col1, col2 = st.columns([3, 2])

with col1:
    # 3. Ép Font Size to và Nền trong suốt
    def highlight_top3(row):
        base = 'font-size: 16px; ' 
        rank = row['Xếp hạng']
        
        if rank == 1:
            return [base + 'background-color: rgba(255, 215, 0, 0.15); color: #D4AF37; font-weight: bold; font-size: 19px;'] * len(row)
        elif rank == 2:
            return [base + 'background-color: rgba(192, 192, 192, 0.15); color: #9E9E9E; font-weight: bold; font-size: 18px;'] * len(row)
        elif rank == 3:
            return [base + 'background-color: rgba(205, 127, 50, 0.15); color: #CD7F32; font-weight: bold; font-size: 18px;'] * len(row)
        return [base] * len(row)

    styled_ranking = (ranking_df.style
                      .apply(highlight_top3, axis=1)
                      .format({"Tổng điểm": "{:.1f}"})
                      .hide(axis="index"))
    
    table_html = styled_ranking.to_html()
    
    # 4. ÉP SÁT LỀ TRÁI CHUỖI HTML ĐỂ TRÁNH LỖI MARKDOWN CODE BLOCK CỦA STREAMLIT
    custom_css = f"""
<style>
.custom-table table {{ width: 100%; border-collapse: collapse; text-align: left; }}
.custom-table th, .custom-table td {{ padding: 12px 15px; border-bottom: 1px solid rgba(150, 150, 150, 0.15); }}
.custom-table th {{ font-size: 16px; font-weight: bold; opacity: 0.7; border-bottom: 2px solid rgba(150, 150, 150, 0.3); }}
.custom-table tr:hover {{ background-color: rgba(255, 255, 255, 0.05); }}
</style>
<div class="custom-table">
{table_html}
</div>
"""
    st.markdown(custom_css, unsafe_allow_html=True)

with col2:
    # --- VẼ BIỂU ĐỒ CỘT BẰNG PLOTLY ---
    bar_colors = [player_color_map[p] for p in sorted_totals.index]
    
    fig_bar = go.Figure(go.Bar(
        x=sorted_totals.index,
        y=sorted_totals.values,
        marker_color=bar_colors,
        text=sorted_totals.values,
        textposition='auto'
    ))
    
    fig_bar.update_layout(
        height=380,
        margin=dict(l=0, r=0, t=20, b=0),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)"
    )
    st.plotly_chart(fig_bar, use_container_width=True)

st.caption(f"🔄 Cập nhật lần cuối: {pd.Timestamp.now().strftime('%d/%m/%Y %H:%M:%S')}")

st.divider()

# ====================== BIỂU ĐỒ ĐƯỜNG TIẾN TRIỂN (PLOTLY) ======================
st.subheader("📈 Tiến Triển Điểm Số Qua Từng Trận")

valid_data = df[player_cols].dropna(how='all')
cumulative = valid_data.fillna(0).cumsum()
cumulative.index = range(1, len(cumulative) + 1)
cumulative.index.name = 'Trận'

last_match = cumulative.index[-1]
final_scores = cumulative.iloc[-1].fillna(0)
line_ranks = final_scores.rank(method='min', ascending=False).astype(int) 

score_counts = {}
for p in player_cols:
    s = final_scores[p]
    if s not in score_counts:
        score_counts[s] = []
    score_counts[s].append(p)

player_yshift = {}
for s, players in score_counts.items():
    n = len(players)
    for j, p in enumerate(players):
        player_yshift[p] = 10 + (n - 1 - j) * 15

fig = go.Figure()

for player in player_cols:
    color = player_color_map[player]
    
    fig.add_trace(go.Scatter(
        x=cumulative.index,
        y=cumulative[player],
        mode='lines',
        name=player,
        line=dict(color=color, width=3)
    ))
    
    fig.add_annotation(
        x=last_match,
        y=final_scores[player],
        text=f" <b>#{line_ranks[player]} {player}</b>",
        showarrow=False,
        xanchor='left',
        xshift=15, 
        yshift=player_yshift[player], 
        font=dict(color=color, size=13)
    )

fig.update_layout(
    height=550,
    margin=dict(r=150), 
    xaxis=dict(title="Trận", tickmode='linear', dtick=1), 
    yaxis=dict(title="Điểm số"),
    showlegend=False, 
    hovermode="x unified", 
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)"
)

st.plotly_chart(fig, use_container_width=True)

st.divider()

# ====================== BẢNG DỰ ĐOÁN ======================
st.subheader("📋 Bảng Dự Đoán Chi Tiết")
st.dataframe(df, use_container_width=True, height=700)

st.markdown("**Hướng dẫn:** Chỉnh sửa điểm trên Google Sheet → Refresh trang để xem cập nhật.")