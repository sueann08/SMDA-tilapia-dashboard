"""
Reusable SNA + Malay NLP Analytics Engine (Swiss International Style Edition)
Supports preloaded Tilapia Aquaculture datasets and live user CSV uploads.
"""
import re
from collections import Counter
import numpy as np
import pandas as pd
import networkx as nx
from networkx.algorithms.community import louvain_communities
from scipy.stats import spearmanr
import plotly.graph_objects as go

REQUIRED_UPLOAD_COLS = ["author", "target_author", "text"]
OPTIONAL_UPLOAD_COLS = ["item_id", "platform", "role", "quarter"]

SWISS_ACCENT = "#004E89"
SWISS_BLACK = "#000000"
SWISS_DARK = "#52525B"
SWISS_MID = "#A1A1AA"
SWISS_LIGHT = "#D4D4D8"

SLANG_MAP = {
    "tk": "tidak", "tak": "tidak", "x": "tidak", "xde": "tiada", "xda": "tiada",
    "nk": "nak", "mkn": "makan", "sgt": "sangat", "blh": "boleh", "bleh": "boleh",
    "kwn": "kawan", "kwn2": "kawan", "slmt": "selamat", "lmbt": "lambat", "tnya": "tanya",
    "dgn": "dengan", "yg": "yang", "utk": "untuk", "sy": "saya", "sya": "saya",
    "kt": "dekat", "kat": "dekat", "dkt": "dekat", "dlm": "dalam", "dr": "dari",
    "tp": "tapi", "tpi": "tapi", "klu": "kalau", "kalu": "kalau", "skilo": "sekilo",
    "mhl": "mahal", "brp": "berapa", "bpe": "berapa", "sbb": "sebab", "org": "orang",
    "bgi": "bagi", "bg": "bagi", "dh": "dah", "blm": "belum", "skrg": "sekarang",
    "wssp": "whatsapp", "ws": "whatsapp", "wasap": "whatsapp", "wassap": "whatsapp",
    "talapia": "tilapia", "talapiya": "tilapia", "nila": "tilapia",
    "pelet": "pellet", "palet": "pellet", "kolm": "kolam", "tngki": "tangki",
    "trnak": "ternak", "pternak": "penternak", "bnh": "benih", "hrga": "harga",
    "aslm": "assalamualaikum", "asalam": "assalamualaikum", "tq": "terima kasih",
    "mcm": "macam", "mn": "mana", "byk": "banyak", "skit": "sikit", "knp": "kenapa",
}

THEME_PATTERNS = {
    "T1_Feed_Input_Costs": (
        "Feed & Input Costs",
        r"\b(?:dedak|pellet|makanan ikan|kos|modal|azolla|duckweed|fcr|protein|starter|grower|finisher|bahan mentah|bsf|maggot|hampas|soya|jagung|mesin)\b",
    ),
    "T2_Water_Pond_RAS_Setup": (
        "Water Quality, Pond & RAS",
        r"\b(?:air|kolam|tangki|polytank|kanvas|ras|systemras|sistemras|bioflok|biofloc|pam|pump|oksigen|aerator|filter|penapis|ph|ammonia|kualiti air|tukar air|hanyir|lumpur|hujan|banjir|sangkar|akuakultur|aquaculture)\b",
    ),
    "T3_Disease_Mortality_Distress": (
        "Disease, Mortality & Distress",
        r"\b(?:mati|kematian|penyakit|sakit|kulat|bakteria|stress|stres|rugi|kerugian|masalah|tolong|bantu|punca|rawat|rawatan|ubat|garam|luka|busuk|terapung|lemas|gagal|susah|lingkup|bangkai)\b",
    ),
    "T4_Seed_Trade_Pricing": (
        "Seed, Trade & Pricing",
        r"\b(?:benih|anak ikan|induk|jual|beli|pembeli|pembekal|borong|harga|rm\d+|kilo|sekilo|kg|stok|order|whatsapp|pm|cod|delivery|pasaran|pasar|kedai|hasil|tuai|saiz|gram|ekor)\b",
    ),
    "T5_Culinary_Consumer_Demand": (
        "Culinary & Consumer Demand",
        r"\b(?:masak|goreng|bakar|stim|steam|sambal|sedap|resepi|resipi|lauk|nasi|kuah|pedas|cili|lemak|asam|tiga rasa|kicap|tempoyak|pais|salai|crispy|rangup|makan|restoran|warung)\b",
    ),
    "T6_Agency_Extension_Support": (
        "Agency & Extension Support",
        r"\b(?:jabatan|perikanan|dof|ppa|kursus|bantuan|geran|lesen|kerajaan|program|latihan|mygap|kementerian|pegawai|pejabat|pusat pengembangan|subsidi|insentif|seminar|bengkel|pendaftaran)\b",
    ),
}

HIGH_DISTRESS_PAT = r"\b(?:mati|kematian|rugi|kerugian|bangkai|lingkup|gagal|penyakit|kulat|bakteria|lemas|terapung|banjir|racun|busuk|teruk|rosak|hilang|jatuh harga|dedak mahal|kos tinggi)\b"
MOD_DISTRESS_PAT = r"\b(?:masalah|susah|mahal|hanyir|lumpur|sakit|stress|stres|tolong|bantu|punca|kenapa|lambat besar|tidak makan|kurang|risau|pening|keliru|buntu)\b"
POS_PROMO_PAT = r"\b(?:sedap|mantap|padu|terbaik|berjaya|untung|lumayan|cantik|sihat|subur|segar|murah|berbaloi|tahniah|syabas|hebat|bagus|gemuk|laju|jom|alhamdulillah|terima kasih|suka|minat|enak)\b"


def normalize_malay(text: str) -> str:
    t = str(text).lower()
    t = re.sub(r"\[user\]", " ", t)
    t = re.sub(r"http\S+|www\.\S+", " ", t)
    t = re.sub(r"fyp[p]+", " ", t)
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    return " ".join(SLANG_MAP.get(tok, tok) for tok in t.split())


def validate_uploaded_df(df: pd.DataFrame):
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = [c for c in REQUIRED_UPLOAD_COLS if c not in df.columns]
    if missing:
        return None, f"Missing required column(s): {', '.join(missing)}. Download the CSV template to match the schema."

    if "item_id" not in df.columns:
        df["item_id"] = [f"ROW_{i+1:05d}" for i in range(len(df))]
    if "platform" not in df.columns:
        df["platform"] = "Uploaded"
    if "role" not in df.columns:
        df["role"] = "Community"
    if "quarter" not in df.columns:
        df["quarter"] = "Q1"

    for col in ["author", "target_author", "text", "platform", "role", "quarter"]:
        df[col] = df[col].fillna("").astype(str).str.strip()

    df = df[(df["author"] != "") & (df["target_author"] != "")].reset_index(drop=True)
    if len(df) == 0:
        return None, "No valid interaction rows found where both 'author' and 'target_author' are non-empty."
    return df, None


def run_nlp_pipeline(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["norm_text"] = out["text"].map(normalize_malay)
    for col, (_, pat) in THEME_PATTERNS.items():
        out[col] = out["norm_text"].str.contains(pat, regex=True)

    hi = out["norm_text"].str.count(HIGH_DISTRESS_PAT)
    mo = out["norm_text"].str.count(MOD_DISTRESS_PAT)
    po = out["norm_text"].str.count(POS_PROMO_PAT)

    labels = []
    for h_v, m_v, p_v in zip(hi, mo, po):
        if h_v >= 1:
            labels.append("High Distress")
        elif m_v >= 1 and p_v == 0:
            labels.append("Moderate Distress")
        elif p_v >= 1 and h_v == 0:
            labels.append("Positive / Promotional")
        else:
            labels.append("Neutral / Informational")

    out["distress_sentiment"] = labels
    out["is_distress"] = out["distress_sentiment"].isin(["High Distress", "Moderate Distress"])
    return out


def extract_top_hashtags(texts, top_n: int = 15) -> pd.DataFrame:
    tags = []
    for t in texts:
        tags.extend(re.findall(r"#\w+", str(t).lower()))
    if not tags:
        return pd.DataFrame(columns=["Hashtag", "Count"])
    return pd.DataFrame(Counter(tags).most_common(top_n), columns=["Hashtag", "Count"])


def run_sna_pipeline(df: pd.DataFrame):
    e_raw = df[df["author"] != df["target_author"]].copy()
    if len(e_raw) == 0:
        return None, None, None, None, "All rows are self-loops (author == target_author)."

    role_sets = {}
    plat_map = {}
    for r in e_raw.itertuples():
        for acc in (r.author, r.target_author):
            role_sets.setdefault(acc, set()).add(r.role if r.role else "Community")
            plat_map.setdefault(acc, r.platform if r.platform else "Uploaded")

    u = e_raw["author"].where(e_raw["author"] < e_raw["target_author"], e_raw["target_author"])
    v = e_raw["target_author"].where(e_raw["author"] < e_raw["target_author"], e_raw["author"])
    edges_df = pd.DataFrame({"Source": u, "Target": v}).groupby(["Source", "Target"]).size().reset_index(name="Weight")

    G = nx.Graph()
    for r in edges_df.itertuples():
        G.add_edge(r.Source, r.Target, weight=int(r.Weight))

    N = G.number_of_nodes()
    M = G.number_of_edges()

    deg_map = dict(G.degree())
    wdeg_map = dict(G.degree(weight="weight"))
    btw_map = nx.betweenness_centrality(G, normalized=True) if N <= 1500 else nx.betweenness_centrality(G, k=200, normalized=True, seed=42)

    try:
        eig_map = nx.eigenvector_centrality(G, max_iter=1500, tol=1e-5, weight="weight")
    except Exception:
        eig_map = {n: 0.0 for n in G.nodes()}

    kcore_map = nx.core_number(G)
    avg_clust = nx.average_clustering(G)

    comms = louvain_communities(G, weight="weight", seed=42)
    mod_q = nx.community.modularity(G, comms, weight="weight")
    comm_of = {node: cid for cid, cset in enumerate(comms) for node in cset}
    comm_sizes = {cid: len(cset) for cid, cset in enumerate(comms)}

    cbc_map = {}
    for node in G.nodes():
        d_ic = {}
        for nbr in G.neighbors(node):
            c = comm_of[nbr]
            d_ic[c] = d_ic.get(c, 0) + 1
        cbc_map[node] = round(sum(cnt * (comm_sizes[c] / N) for c, cnt in d_ic.items()), 4)

    node_rows = []
    for node in G.nodes():
        rset = sorted(role_sets.get(node, {"Community"}))
        node_rows.append({
            "Account": node,
            "Platform": plat_map.get(node, "Uploaded"),
            "Roles_Active": ", ".join(rset),
            "Is_MultiRole_Bridge": len(rset) >= 2,
            "Community_ID": comm_of[node],
            "Degree": int(deg_map[node]),
            "Weighted_Degree": int(wdeg_map[node]),
            "Betweenness": round(float(btw_map[node]), 5),
            "Eigenvector": round(float(eig_map[node]), 5),
            "K_Core": int(kcore_map[node]),
            "CbC": cbc_map[node],
        })
    nodes_df = pd.DataFrame(node_rows)

    cutoff = max(1.0, 0.10 * N)
    hits = np.zeros(len(nodes_df), dtype=int)
    for col in ["Weighted_Degree", "Betweenness", "Eigenvector", "K_Core"]:
        hits += (nodes_df[col].rank(ascending=False, method="average") <= cutoff).astype(int)
    nodes_df["Key_Influencer"] = hits >= 2
    nodes_df = nodes_df.sort_values(["CbC", "Degree"], ascending=False).reset_index(drop=True)

    corr_cols = ["Weighted_Degree", "Betweenness", "Eigenvector", "K_Core", "CbC"]
    corr_df = pd.DataFrame(index=corr_cols, columns=corr_cols, dtype=float)
    for c1 in corr_cols:
        for c2 in corr_cols:
            if c1 == c2:
                corr_df.loc[c1, c2] = 1.0
            else:
                rho, _ = spearmanr(nodes_df[c1], nodes_df[c2])
                corr_df.loc[c1, c2] = round(float(rho), 3) if not np.isnan(rho) else 0.0

    lcc_size = len(max(nx.connected_components(G), key=len)) if N > 0 else 0
    summary = {
        "nodes": N,
        "edges": M,
        "interactions": int(edges_df["Weight"].sum()),
        "density": round(nx.density(G), 5),
        "modularity_Q": round(mod_q, 3),
        "communities": len(comms),
        "lcc_pct": round(100.0 * lcc_size / N, 1) if N > 0 else 0.0,
        "avg_clustering": round(avg_clust, 4),
        "max_k_core": int(nodes_df["K_Core"].max()),
        "key_influencers": int(nodes_df["Key_Influencer"].sum()),
        "multirole_bridges": int(nodes_df["Is_MultiRole_Bridge"].sum()),
    }
    return G, nodes_df, edges_df, (summary, corr_df), None


def build_plotly_network(G: nx.Graph, nodes_df: pd.DataFrame, size_by: str = "CbC", max_nodes: int = 120):
    """Swiss-styled interactive network graph (Single accent #004E89 + monochrome hierarchy)."""
    top_accounts = nodes_df.sort_values([size_by, "Degree"], ascending=False).head(max_nodes)["Account"].tolist()
    subG = G.subgraph(top_accounts).copy()
    if subG.number_of_nodes() == 0:
        return go.Figure()

    pos = nx.spring_layout(subG, k=0.45, iterations=50, seed=42)
    meta = nodes_df.set_index("Account")

    edge_x, edge_y = [], []
    for u, v in subG.edges():
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x, y=edge_y,
        line=dict(width=0.8, color=SWISS_LIGHT),
        hoverinfo="none",
        mode="lines",
    )

    node_x, node_y, node_sizes, node_colors, node_texts, hover_texts = [], [], [], [], [], []
    vals = [float(meta.loc[n, size_by]) for n in subG.nodes()]
    vmax = max(vals) if vals and max(vals) > 0 else 1.0
    top_10_set = set(nodes_df.sort_values([size_by, "Degree"], ascending=False).head(10)["Account"])
    top_15_set = set(nodes_df.sort_values([size_by, "Degree"], ascending=False).head(15)["Account"])

    for n in subG.nodes():
        x, y = pos[n]
        row = meta.loc[n]
        v = float(row[size_by])
        node_x.append(x)
        node_y.append(y)
        node_sizes.append(9 + 34 * (v / vmax) ** 0.55)
        # Strict Swiss hierarchy: #004E89 for top-10 hubs / bridges, #000000 for secondary, #A1A1AA for periphery
        if n in top_10_set or bool(row["Is_MultiRole_Bridge"]):
            node_colors.append(SWISS_ACCENT)
        elif int(row["Degree"]) >= 3:
            node_colors.append(SWISS_BLACK)
        else:
            node_colors.append(SWISS_MID)
        node_texts.append(n if n in top_15_set else "")
        hover_texts.append(
            f"<b>{n}</b><br>"
            f"Role(s): {row['Roles_Active']}<br>"
            f"Community: #{int(row['Community_ID'])}<br>"
            f"Degree: {int(row['Degree'])} | WDeg: {int(row['Weighted_Degree'])}<br>"
            f"Betweenness: {row['Betweenness']:.4f} | K-Core: {int(row['K_Core'])}<br>"
            f"CbC: {row['CbC']:.3f} | Bridge: {'Yes' if row['Is_MultiRole_Bridge'] else 'No'}"
        )

    node_trace = go.Scatter(
        x=node_x, y=node_y,
        mode="markers+text",
        text=node_texts,
        textposition="top center",
        textfont=dict(family="Helvetica Neue, Inter, Helvetica, Arial, sans-serif", size=10, color=SWISS_BLACK),
        hovertext=hover_texts,
        hoverinfo="text",
        marker=dict(
            size=node_sizes,
            color=node_colors,
            line=dict(width=1.2, color="#FFFFFF"),
            opacity=0.95,
        ),
    )

    fig = go.Figure(
        data=[edge_trace, node_trace],
        layout=go.Layout(
            title=dict(
                text=f"TOP {subG.number_of_nodes()} INTERACTION SUBGRAPH — SIZED BY {size_by.upper()} (COBALT: TOP-10 / BRIDGES · BLACK: DEG >= 3 · GREY: PERIPHERY)",
                x=0,
                xanchor="left",
                font=dict(family="Helvetica Neue, Inter, Helvetica, Arial, sans-serif", size=11.5, color=SWISS_BLACK),
            ),
            font=dict(family="Helvetica Neue, Inter, Helvetica, Arial, sans-serif", size=11, color=SWISS_BLACK),
            hoverlabel=dict(
                bgcolor="#FFFFFF",
                bordercolor=SWISS_BLACK,
                font=dict(family="Helvetica Neue, Inter, Helvetica, Arial, sans-serif", size=11, color=SWISS_BLACK),
            ),
            showlegend=False,
            hovermode="closest",
            margin=dict(b=10, l=10, r=10, t=42),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            height=540,
        ),
    )
    return fig
