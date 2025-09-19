import streamlit as st
import pandas as pd

st.set_page_config(page_title="Conferência de DAVs x Vendas Fechadas", layout="wide")

st.title("Conferência de DAVs x Vendas Fechadas")
st.caption(
    "• Cruzamento diário pelo **nº da venda**  • Validação de **valores**  • "
    "Resumo **por vendedor**  • **Dashboards** operacionais"
)

uploaded_mov = st.file_uploader("Upload Movimento Diário", type=["xlsx"], key="mov")
uploaded_vendas = st.file_uploader("Upload Minhas Vendas", type=["xlsx"], key="vendas")

def attach_vendedor_from_header_rows(df: pd.DataFrame) -> pd.DataFrame:
    text_cols = [c for c in df.columns if df[c].dtype == "object"]
    vend_col = None
    for c in text_cols:
        if df[c].astype(str).str.contains(r'^\s*Vendedor:\s*\d+\s*-\s*', na=False).any():
            vend_col = c
            break
    if vend_col is None:
        return df

    serie = df[vend_col].astype(str)
    mask_header = serie.str.contains(r'^\s*Vendedor:\s*\d+\s*-\s*', na=False)
    extra = serie.where(mask_header).str.extract(r'^\s*Vendedor:\s*(\d+)\s*-\s*(.+)$')
    df["vendedor_codigo"] = extra[0]
    df["vendedor_nome"]   = extra[1]
    df["vendedor_codigo"] = df["vendedor_codigo"].ffill()
    df["vendedor_nome"]   = df["vendedor_nome"].ffill()
    df = df[~mask_header].copy()
    df["vendedor_codigo"] = pd.to_numeric(df["vendedor_codigo"], errors="coerce").astype("Int64")
    df["vendedor_nome"] = df["vendedor_nome"].astype(str).str.strip()
    return df

if uploaded_mov and uploaded_vendas:
    try:
        df_mov = pd.read_excel(uploaded_mov, engine="openpyxl")
        df_vendas = pd.read_excel(uploaded_vendas, engine="openpyxl")

        if not {"vendedor_codigo", "vendedor_nome"}.issubset(df_mov.columns):
            if "Vendedor" in df_mov.columns:
                df_mov["vendedor_codigo"] = pd.to_numeric(
                    df_mov["Vendedor"].astype(str).str.extract(r"(\d+)")[0], errors="coerce"
                ).astype("Int64")
                df_mov["vendedor_nome"] = (
                    df_mov["Vendedor"].astype(str)
                    .str.replace(r"^\s*\d+\s*-\s*", "", regex=True)
                    .str.strip()
                )
            else:
                df_mov = attach_vendedor_from_header_rows(df_mov)

        if not {"vendedor_codigo", "vendedor_nome"}.issubset(df_mov.columns):
            st.error("Não foi possível identificar os vendedores no Movimento Diário.")
            st.stop()

        df_mov = df_mov.dropna(subset=["vendedor_codigo"])

        vendedores_unicos = (
            df_mov[["vendedor_codigo", "vendedor_nome"]]
            .drop_duplicates()
            .sort_values("vendedor_nome", kind="stable")
        )
        vendedores_opts = [f"{int(cod)} - {nome}" for cod, nome in vendedores_unicos.to_numpy()]
        sel_vendedores_lbl = st.multiselect(
            "Filtrar vendedor(es)",
            options=vendedores_opts,
            default=vendedores_opts,
        )
        sel_codigos = {int(lbl.split(" - ", 1)[0]) for lbl in sel_vendedores_lbl}
        df_mov_filtrado = df_mov[df_mov["vendedor_codigo"].isin(sel_codigos)]

        qtd_vendas = df_vendas.shape[0]
        qtd_mov = df_mov_filtrado.shape[0]
        ticket_vendas = df_vendas["valor"].mean() if "valor" in df_vendas else 0
        ticket_mov = df_mov_filtrado["Valor do documento"].mean() if "Valor do documento" in df_mov_filtrado else 0

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Qtd Vendas (Vendas)", qtd_vendas)
        col2.metric("Qtd Vendas (Movimento)", qtd_mov)
        col3.metric("Ticket Médio (Vendas)", f"{ticket_vendas:.2f}")
        col4.metric("Ticket Médio (Mov.)", f"{ticket_mov:.2f}")

        st.subheader("Resumo por Vendedor (Movimento Diário)")
        if "Valor do documento" in df_mov_filtrado.columns and "Doc/Emp" in df_mov_filtrado.columns:
            resumo_vend = (
                df_mov_filtrado.groupby(["vendedor_codigo", "vendedor_nome"], as_index=False)
                .agg(
                    qtd_vendas=("Doc/Emp", "count"),
                    total_mov=("Valor do documento", "sum"),
                )
                .assign(ticket_medio_mov=lambda d: d["total_mov"] / d["qtd_vendas"].replace(0, 1))
            )
            st.dataframe(resumo_vend, use_container_width=True)
        else:
            st.warning("As colunas esperadas ('Doc/Emp' e 'Valor do documento') não foram encontradas.")

    except Exception as e:
        st.error(f"Erro ao processar as planilhas: {e}")
else:
    st.info("Faça upload das duas planilhas para iniciar a análise.")
